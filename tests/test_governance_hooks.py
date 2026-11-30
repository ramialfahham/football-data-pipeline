"""Offline tests that run the governance hook scripts against a throwaway git repo."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

HOOKS = os.path.join(os.path.dirname(__file__), "..", ".claude", "hooks")
TASK_ID = "1-test"

CONTRACT_NO_IMPACT = """# Task contract — test
objective: >
  test
refs: test

scope_paths:
  - dbt_project/models/allowed.sql
  - dbt_project/models/new.sql
  - dbt_project/models/t*st.sql
  - tests/test_fix.py
  - docs/allowed_dir/

depends_on:
  - none: no open MR is a base of this test
shared_files:
  - none: no shared file changes

decisions_taken: >
  test
decisions_reserved:
  - none
done_when:
  - test
amendments: (none)
"""

# The default CONTRACT carries an impact_map so edits to structural paths are allowed.
_IMPACT_BLOCK = (
    "impact_map: >\n"
    "  writers: loader_x. downstream (dbt ls --select allowed+): none (leaf).\n"
    "  layer_rules: staging partitions by league_code only.\n"
    "  deploy_order: rebuilds on next CI; no shared-warehouse break.\n"
    "  blast_radius: none (leaf mart).\n\n"
)
CONTRACT = CONTRACT_NO_IMPACT.replace(
    "decisions_taken:", _IMPACT_BLOCK + "decisions_taken:")


def run_hook(script: str, event: dict, repo: str) -> tuple[str, str]:
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo))
    r = subprocess.run(
        [sys.executable, os.path.join(HOOKS, script)],
        input=json.dumps(event), capture_output=True, text=True, env=env,
        cwd=str(repo), timeout=60,
    )
    return r.stdout, r.stderr


def bash_event(cmd: str, hook_event: str = "PreToolUse") -> dict:
    return {"hook_event_name": hook_event, "tool_name": "Bash",
            "tool_input": {"command": cmd}}


def denied(out: str) -> bool:
    return '"permissionDecision": "deny"' in out


@pytest.fixture(scope="session")
def _repo_template(tmp_path_factory):
    """Built once per session; each `repo` copies it, since a git repo is path-independent."""
    base = tmp_path_factory.mktemp("repo_template")
    subprocess.run(["git", "init", "-q"], cwd=base, check=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=base, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=base, check=True)
    (base / ".claude" / "task" / TASK_ID).mkdir(parents=True)
    (base / "dbt_project" / "models").mkdir(parents=True)
    (base / "dbt_project" / "models" / "allowed.sql").write_text("select 1")
    subprocess.run(["git", "add", "-A"], cwd=base, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=base, check=True)
    return base


@pytest.fixture()
def repo(_repo_template, tmp_path):
    dst = tmp_path / "repo"
    shutil.copytree(_repo_template, dst)
    return dst


def write_contract(repo, text: str = CONTRACT) -> None:
    (repo / ".claude" / "task" / TASK_ID / "contract.md").write_text(text)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "contract"], cwd=repo, check=True)


def test_stop_allowed_when_clean(repo):
    write_contract(repo)
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop"}, repo)
    assert out.strip() == ""


def test_stop_never_loops(repo):
    write_contract(repo)
    (repo / "stray.md").write_text("drift")
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop", "stop_hook_active": True}, repo)
    assert out.strip() == ""


# --- git_discipline: flag denies ---
@pytest.mark.parametrize("cmd", [
    "git commit --amend",
    "git commit --no-verify -m x",
    "git commit -n -m x",
    "git config core.hooksPath /tmp/x",
    "git config --global core.hooksPath /tmp/x",
    "git config --unset core.hooksPath",
    "if true; then git config core.hooksPath /tmp/x; fi",
])
def test_forbidden_git_commands_denied(repo, cmd):
    out, _ = run_hook("git_discipline.py", bash_event(cmd), repo)
    assert denied(out)


@pytest.mark.parametrize("cmd", [
    "git config core.hooksPath",
    "git config --get core.hooksPath",
    "git config --get-all core.hooksPath",
    "git config --list",
    "git config get core.hooksPath",
])
def test_reading_the_hooks_path_is_allowed(repo, cmd):
    out, _ = run_hook("git_discipline.py", bash_event(cmd), repo)
    assert not denied(out)


def test_commit_message_mentioning_flags_not_denied(repo):
    cmd = 'git commit -m "docs: explain why --amend and --no-verify are blocked"'
    out, _ = run_hook("git_discipline.py", bash_event(cmd), repo)
    assert not denied(out)


def test_normal_commit_not_denied(repo):
    out, _ = run_hook("git_discipline.py", bash_event('git commit -m "feat: x"'), repo)
    assert not denied(out)


# --- the real routing file: these tests load it and enumerate the real tree ---
REAL_ROUTING_PATH = os.path.join(
    os.path.dirname(__file__), "..", ".claude", "review_routing.json")


def test_copy_gate_parses_the_real_strings_file():
    """If the entry regex silently matches nothing, the gate passes over zero strings."""
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    try:
        import check_copy_gate as gate
    finally:
        sys.path.pop(0)
    text = gate.STRINGS.read_text(encoding="utf-8")
    dicts = gate._dicts(text)
    for loc in gate.LOCALES:
        assert loc in dicts, f"copy gate found no `{loc}` dictionary in strings.ts"
        assert len(dicts[loc]) >= 20, (
            f"copy gate extracted only {len(dicts[loc])} {loc} strings — the entry "
            "regex has stopped matching. A gate over zero strings always passes.")
    assert len(dicts["en"]) == len(dicts["de"]) == len(dicts["fi"]), (
        "locale dictionaries differ in size; the gate's completeness check must "
        "be the thing that reports that, not this test")


def _health():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    try:
        import report_process_health as health
    finally:
        sys.path.pop(0)
    return health


def _fake_git(files_by_sha: dict[str, list[str]]):
    """Stand in for `report_process_health._git`, dispatching on the subcommand."""
    def run(*args: str) -> str:
        if args[0] == "log":
            return "\n".join(files_by_sha) + "\n"
        if args[0] == "diff-tree":
            return "\n".join(files_by_sha.get(args[-1], [])) + "\n"
        return ""
    return run


def test_health_report_surfaces_a_dead_reviewer(monkeypatch):
    """Hermetic: a shallow CI clone has no usable history, so `_git` is faked."""
    health = _health()
    monkeypatch.setattr(health, "_git", _fake_git({
        "sha1": ["dbt_project/models/x.sql"],
        "sha2": [".claude/hooks/git_discipline.py"],
    }))
    total, hits = health.activation(n=2)

    assert total == 2
    briefs = {p.stem for p in (health.REPO_ROOT / ".claude" / "agents").glob("*.md")
              if p.stem != "README"}
    assert briefs <= set(hits), (
        f"reviewers with a brief but absent from the roster: {briefs - set(hits)}. "
        "A role missing from the roster can never be seen to be dead.")
    assert hits["seo-expert-reviewer"] == 0, (
        "a brief with no routing row must appear at zero, not be absent — that is "
        "the whole point of seeding the counter")
    assert hits["scope-auditor"] == 0, "a brief with no routing row counts zero"
    assert hits["analytics-engineer-reviewer"] == 1, (
        "the counting itself is now pinned, not only the roster")


def test_health_report_survives_a_shallow_clone(monkeypatch, capsys):
    """An empty commit range is the realistic CI shape, so `main()` must report and exit 0."""
    health = _health()
    monkeypatch.setattr(health, "_git", _fake_git({}))
    assert health.main() == 0
    assert "no file-bearing commits in range" in capsys.readouterr().out


def test_copy_gate_floor_is_in_the_gate_not_only_in_this_test(tmp_path, monkeypatch):
    """Backtick-template values match `_DICT_RE` but yield zero entries, so the gate's own floor must fail."""
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    try:
        import check_copy_gate as gate
    finally:
        sys.path.pop(0)

    broken = tmp_path / "strings.ts"
    broken.write_text(
        "\n".join(
            f"const {loc}: Dict = {{\n" + "".join(
                f"  key{i}: `value {i}`,\n" for i in range(40)) + "};\n"
            for loc in ("EN", "DE", "FI")
        ), encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", broken)

    assert gate._dicts(broken.read_text(encoding="utf-8")).keys() >= {"en", "de", "fi"}, (
        "the fixture must reproduce the real failure: dictionaries FOUND but EMPTY")
    assert gate.main() == 1, (
        "the gate must FAIL on a file it extracted no strings from; a clean pass "
        "over zero strings is worse than no gate at all")


def _copy_gate():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    try:
        import check_copy_gate as gate
    finally:
        sys.path.pop(0)
    return gate


def _strings_fixture(chrome_values='"v{i}"', metric_values='"m{i}"', metric_n=18,
                     metric_locales=("EN", "DE", "FI")):
    """A synthetic strings.ts: three healthy chrome dicts, metric-term words for `metric_locales`, one METRIC_TERMS block, one PER_90 block."""
    out = []
    for loc in ("EN", "DE", "FI"):
        body = "".join(f"  key{i}: {chrome_values.format(i=i)},\n" for i in range(40))
        if loc in metric_locales:
            body += "".join(f"  term{i}: {metric_values.format(i=i)},\n" for i in range(metric_n))
            body += '  per90: "p90",\n'
        out.append(f"const {loc}: Dict = {{\n{body}}};\n")
    body = "".join(f'  "metrics.m{i}.label": "term{i}",\n' for i in range(metric_n))
    out.append(f"const METRIC_TERMS: Record<string, string> = {{\n{body}}};\n")
    out.append('const PER_90 = new Set([\n  "metrics.m0.label",\n]);\n')
    return "\n".join(out)


def test_copy_gate_metric_floor_is_in_the_gate_not_only_in_a_test(tmp_path, monkeypatch):
    """Keeps the chrome dicts healthy so only the metric floor can fire; backtick values resolve no term."""
    gate = _copy_gate()
    broken = tmp_path / "strings.ts"
    broken.write_text(_strings_fixture(metric_values="`m{i}`"), encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", broken)

    text = broken.read_text(encoding="utf-8")
    assert len(gate._dicts(text)["en"]) >= gate.MIN_KEYS, (
        "the fixture must clear the CHROME floor, or this test passes for the wrong reason")
    assert gate._metric_labels(text).keys() >= {"en", "de", "fi"}, (
        "the fixture must reproduce the real failure: metric blocks FOUND but EMPTY")
    assert all(v == {} for v in gate._metric_labels(text).values())
    assert gate.main() == 1, (
        "the gate must FAIL when it extracted no metric labels; otherwise 54 "
        "user-visible strings skip the em dash and completeness checks silently")


def test_copy_gate_fails_when_a_locale_lacks_its_metric_words(tmp_path, monkeypatch):
    """A locale losing the words its metric terms name must fail rather than go unchecked."""
    gate = _copy_gate()
    partial = tmp_path / "strings.ts"
    text = _strings_fixture(metric_locales=("EN", "DE"))
    partial.write_text(text, encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", partial)

    assert gate._metric_labels(text)["fi"] == {}, "fixture must actually drop the FI words"
    assert gate.main() == 1, "a locale with no metric words must fail the gate"


def test_copy_gate_fails_when_the_metric_terms_block_is_absent(tmp_path, monkeypatch):
    """`missing_metric_locales`: without a METRIC_TERMS block no metric name is checked."""
    gate = _copy_gate()
    f = tmp_path / "strings.ts"
    text = _strings_fixture().split("const METRIC_TERMS")[0]
    f.write_text(text, encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", f)

    assert gate._metric_labels(text) == {}
    assert gate.main() == 1, "a strings.ts with no METRIC_TERMS block must fail the gate"


def test_copy_gate_fails_when_the_per_90_block_is_absent(tmp_path, monkeypatch):
    """A per-90 name without its PER_90 list would lose the per-90 word unseen, so the gate fails."""
    gate = _copy_gate()
    f = tmp_path / "strings.ts"
    text = _strings_fixture().split("const PER_90")[0]
    f.write_text(text, encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", f)

    assert gate._metric_labels(text) == {}
    assert gate.main() == 1, "a strings.ts with no PER_90 block must fail the gate"


def test_copy_gate_names_a_per_90_metric_with_the_per_90_word():
    text = _strings_fixture()
    assert _copy_gate()._metric_labels(text)["de"]["metrics.m0.label"] == "m0 p90"
    assert _copy_gate()._metric_labels(text)["de"]["metrics.m1.label"] == "m1"


def test_copy_gate_metric_parser_agrees_with_the_real_consumers():
    """The Python parser must see every `metrics.X.label` key the page asks for, as the JS parsers do."""
    import pathlib
    import re as _re

    gate = _copy_gate()
    root = pathlib.Path(__file__).resolve().parents[1]
    parsed = gate._metric_labels(gate.STRINGS.read_text(encoding="utf-8"))
    assert set(parsed) == {"en", "de", "fi"}

    pattern = _re.compile(r'"(metrics\.[A-Za-z0-9_]+\.label)"')
    asked = set()
    for rel in ("site_v2/src/data/metric_rows.json",
                "site_v2/src/components/team/TeamDeserved.astro"):
        asked |= set(pattern.findall((root / rel).read_text(encoding="utf-8")))
    assert len(asked) >= 18, f"only {len(asked)} keys found in the consumers"

    for loc in ("en", "de", "fi"):
        missing = sorted(asked - set(parsed[loc]))
        assert not missing, (
            f"the Python parser does not see {missing} for {loc}, but a component asks for it — "
            "either the regex drifted or a label is genuinely absent")


def test_copy_gate_sees_the_player_metric_namespace_too():
    """`_METRIC_ENTRY_RE` must see `playerMetrics.*`, not only `metrics.*.label`; board labels come from the catalogue."""
    import csv
    import pathlib
    import re as _re

    gate = _copy_gate()
    root = pathlib.Path(__file__).resolve().parents[1]

    block = _re.search(
        r"_HOME_PLAYER_BOARDS\s*=\s*\(([^)]*)\)",
        (root / "scripts" / "export_site_data.py").read_text(encoding="utf-8"))
    assert block, "could not find _HOME_PLAYER_BOARDS in scripts/export_site_data.py"
    board_ids = _re.findall(r'"([a-z0-9_]+)"', block.group(1))
    assert len(board_ids) >= 4, f"parsed only {len(board_ids)} board ids — the tuple regex broke"

    with open(root / "dbt_project" / "seeds" / "metric_catalogue.csv", encoding="utf-8") as f:
        catalogue = [r for r in csv.DictReader(f) if r.get("entity") == "player"]
    by_id = {r["metric_id"]: r.get("label_i18n_key") for r in catalogue}
    asked = []
    for metric_id in board_ids:
        key = by_id.get(metric_id)
        assert key, f"no player catalogue row with a label_i18n_key for board {metric_id}"
        asked.append(key)
    assert any(not k.startswith("metrics.") for k in asked), (
        "this test proves nothing unless at least one board label sits OUTSIDE the metrics.* "
        "namespace — that is the case the widening exists for")

    parsed = gate._metric_labels(gate.STRINGS.read_text(encoding="utf-8"))
    for loc in ("en", "de", "fi"):
        missing = sorted(set(asked) - set(parsed[loc]))
        assert not missing, (
            f"the gate does not see {missing} for {loc}, but the Home page titles a board with it — "
            "either _METRIC_ENTRY_RE narrowed again or the label is genuinely absent")


def test_copy_gate_sees_metric_labels_as_ordinary_copy(tmp_path, monkeypatch):
    """Metric labels are merged into `dicts`, so an em dash in a metric name is reported like any other."""
    gate = _copy_gate()
    f = tmp_path / "strings.ts"
    text = _strings_fixture().replace('term3: "m3"', 'term3: "a — b"')
    f.write_text(text, encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", f)
    assert gate.main() == 1, "an em dash inside a metric label must be reported like any other"


def test_copy_gate_passes_only_the_exact_approved_identical_text(tmp_path, monkeypatch):
    """Check 4's one exemption passes only the approved locale, key and exact value; a changed text fails."""
    gate = _copy_gate()
    f = tmp_path / "strings.ts"
    monkeypatch.setattr(gate, "STRINGS", f)
    monkeypatch.setattr(gate, "SEED_LABEL_FILES", (_seed_fixture(tmp_path, ["key1"]),))
    f.write_text(_strings_fixture().replace('key5: "v5"', 'key5: "kick off time"'), encoding="utf-8")
    monkeypatch.setattr(gate, "APPROVED_IDENTICAL", {})
    assert gate.main() == 1, "a text identical to English with no approval must fail"

    approved = {(loc, "key5"): ("kick off time", "#1 note 1") for loc in ("de", "fi")}
    monkeypatch.setattr(gate, "APPROVED_IDENTICAL", approved)
    assert gate.main() == 0, "the approved value at the approved key must pass"

    f.write_text(_strings_fixture().replace('key5: "v5"', 'key5: "kick-off time"'), encoding="utf-8")
    assert gate.main() == 1, "a changed text no longer matches its approval and must fail again"


def test_copy_gate_approved_identical_texts_are_the_live_values():
    """The list holds no approval for a text the site no longer shows."""
    gate = _copy_gate()
    dicts = gate._dicts(gate.STRINGS.read_text(encoding="utf-8"))
    for (loc, key), (value, note) in gate.APPROVED_IDENTICAL.items():
        assert note.startswith("#"), f"{loc}.{key} names no approving issue note"
        assert dicts[loc].get(key) == value == dicts["en"].get(key), (
            f"{loc}.{key} no longer holds the approved identical text {value!r}")


def _seed_fixture(tmp_path, keys):
    """A one-file seed carrying `label_i18n_key` values."""
    p = tmp_path / "competition_types.csv"
    p.write_text("competition_type,label_i18n_key,label_en\n"
                 + "".join(f"t{i},{k},Label {i}\n" for i, k in enumerate(keys)),
                 encoding="utf-8")
    return p


def test_copy_gate_fails_on_a_seed_key_no_locale_carries(tmp_path, monkeypatch):
    """A seed key present in no locale is invisible to the locale-comparison checks, so the gate reads the seed."""
    gate = _copy_gate()
    f = tmp_path / "strings.ts"
    f.write_text(_strings_fixture(), encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", f)
    monkeypatch.setattr(gate, "SEED_LABEL_FILES", (_seed_fixture(tmp_path, ["key1", "compTypeGhost"]),))

    text = f.read_text(encoding="utf-8")
    dicts = gate._dicts(text)
    assert all("compTypeGhost" not in dicts[loc] for loc in ("en", "de", "fi")), (
        "the fixture must reproduce the blind spot: the key is in NO locale, so check 2 is silent")
    assert gate.main() == 1, "a seed-published key absent from every locale must fail the gate"


def test_copy_gate_passes_when_every_seed_key_resolves(tmp_path, monkeypatch):
    """A blank `label_i18n_key` cell is left to the seed's own not_null test."""
    gate = _copy_gate()
    f = tmp_path / "strings.ts"
    f.write_text(_strings_fixture(), encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", f)
    monkeypatch.setattr(gate, "SEED_LABEL_FILES", (_seed_fixture(tmp_path, ["key1", "key7", ""]),))
    assert gate._seed_label_keys() == {"competition_types.csv": ["key1", "key7"]}
    assert gate.main() == 0


def test_copy_gate_fails_closed_on_a_seed_without_the_key_column(tmp_path, monkeypatch):
    """A gate over zero keys always passes, so a missing column or file must end in the gate's FAIL line."""
    gate = _copy_gate()
    f = tmp_path / "strings.ts"
    f.write_text(_strings_fixture(), encoding="utf-8")
    monkeypatch.setattr(gate, "STRINGS", f)

    renamed = tmp_path / "competition_types.csv"
    renamed.write_text("competition_type,i18n_key,label_en\nt0,key1,Label 0\n", encoding="utf-8")
    monkeypatch.setattr(gate, "SEED_LABEL_FILES", (renamed,))
    with pytest.raises(KeyError):
        gate._seed_label_keys()
    assert gate.main() == 1, "a seed without the key column must fail the gate, not pass over zero keys"

    monkeypatch.setattr(gate, "SEED_LABEL_FILES", (tmp_path / "does_not_exist.csv",))
    assert gate.main() == 1, "an absent seed file must fail the gate with its own message"

    # A decode error is a ValueError, not an OSError, and must land on the same FAIL line.
    latin = tmp_path / "competition_types.csv"
    latin.write_bytes("competition_type,label_i18n_key,label_en\nt0,key1,Nationale Superpokale \xe4\n".encode("cp1252"))
    monkeypatch.setattr(gate, "SEED_LABEL_FILES", (latin,))
    assert gate.main() == 1, "a non-UTF-8 seed must fail the gate, not raise through it"


def test_copy_gate_reads_the_real_seeds():
    """An absent seed file must raise, not pass over zero keys."""
    gate = _copy_gate()
    keys = gate._seed_label_keys()
    assert set(keys) == {"competition_types.csv", "confederations.csv", "round_names.csv"}
    assert len(keys["competition_types.csv"]) >= 14 and len(keys["confederations.csv"]) >= 7
    assert len(keys["round_names.csv"]) >= 60
    dicts = gate._dicts(gate.STRINGS.read_text(encoding="utf-8"))
    for name, ks in keys.items():
        for k in ks:
            for loc in ("en", "de", "fi"):
                assert k in dicts[loc], f"{name}: {k} missing from {loc}"


def test_routing_has_no_duplicate_keys():
    """`json.load` keeps the last of two identical keys, silently dropping the other reviewer requirement."""
    def reject_dupes(pairs):
        seen = set()
        for key, _ in pairs:
            assert key not in seen, f"duplicate JSON key silently collapsed: {key!r}"
            seen.add(key)
        return dict(pairs)

    with open(REAL_ROUTING_PATH, encoding="utf-8") as fh:
        json.loads(fh.read(), object_pairs_hook=reject_dupes)


# Each `if:` condition mapped to the pipeline contexts in which it holds. Contexts:
#   schedule  — a scheduled pipeline (runs on main)
#   web       — a manual dispatch from the UI (runs on main)
#   mr        — a merge-request pipeline (CI_COMMIT_BRANCH is unset)
#   push_main — an ordinary push to main
# `changes:` is ignored because GitLab evaluates it as true on any pipeline that is not a push or an MR.
_CONDITION_TRUTH = {
    '$CI_PIPELINE_SOURCE == "schedule"': {"schedule"},
    '$CI_PIPELINE_SOURCE == "web"': {"web"},
    '$CI_PIPELINE_SOURCE == "merge_request_event"': {"mr"},
    "$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH": {"schedule", "web", "push_main"},
    '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_PIPELINE_SOURCE == "push"':
        {"push_main"},
}


def _ci_cond(rule: dict) -> str | None:
    """Normalise a rule's `if:` for quote style and whitespace only."""
    cond = rule.get("if")
    if cond is None:
        return None
    return " ".join(cond.replace("'", '"').split())


def _matches(cond: str | None, context: str) -> bool:
    """An unrecognised condition raises, because assuming it is false would let a guard test stop guarding."""
    if cond is None:
        return True
    if cond in _CONDITION_TRUTH:
        return context in _CONDITION_TRUTH[cond]
    raise AssertionError(
        f"unrecognised CI rule condition {cond!r}. These tests reason about pipeline "
        f"reachability by classifying conditions, and an unknown one must not be "
        f"assumed harmless. Add it to _CONDITION_TRUTH in this file, deciding "
        f"deliberately which of schedule/web/mr/push_main it holds in.")


def _when_in(job: dict, context: str) -> str:
    """The effective `when:` for `job` in `context`; the first matching rule wins, else never."""
    for rule in (job.get("rules") or [{}]):
        if _matches(_ci_cond(rule), context):
            return rule.get("when", "on_success")
    return "never"


def test_a_web_dispatch_never_auto_starts_a_warehouse_build():
    """A web dispatch may offer expensive warehouse work as a button but must not start it."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    # Warehouse jobs are identified by what they run. The regex matches a dbt command in command
    # position, not prose in an echo; `deps`, `parse` and `compile` are absent because they touch no data.
    import re as _re
    _dbt_cmd = _re.compile(
        r"(?m)(?:^|&&|;|\|)\s*\(?\s*(?:cd \S+\s*&&\s*)*"
        r"dbt\s+(build|test|seed|run|snapshot)\b")

    def spends_warehouse_money(job: dict) -> bool:
        return any(_dbt_cmd.search(step) for step in (job.get("script") or []))

    checked = 0
    for name, job in ci.items():
        if name.startswith(".") or not isinstance(job, dict) or "script" not in job:
            continue
        if not spends_warehouse_money(job):
            continue
        checked += 1
        assert _when_in(job, "web") in ("manual", "never"), (
            f"job {name!r} AUTO-STARTS on a web dispatch and spends warehouse money "
            f"(when={_when_in(job, 'web')!r}). A manual pipeline must not begin an "
            f"expensive build the user did not ask for — make it `when: manual`. "
            f"rules={job.get('rules')!r}")

    assert checked >= 2, (
        f"only {checked} warehouse-spending jobs recognised — this test has probably "
        f"stopped seeing them, which makes it pass vacuously")


def test_the_firebase_deploy_is_reachable_only_by_deliberate_dispatch():
    """`when: manual` alone excludes nothing by source, so a deploy job must be unreachable except by web dispatch.

    The two nightly-image jobs and the two site-image jobs are excluded by name, since a property-based
    exclusion could be met by accident."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    everyday = ("mr", "push_main", "schedule")

    auto_deploy_jobs = {"build:nightly-image", "deploy:nightly-image", "build:site-image", "deploy:site-image"}

    deploy_jobs = [k for k, v in ci.items()
                   if not k.startswith(".") and isinstance(v, dict)
                   and v.get("stage") == "deploy" and k not in auto_deploy_jobs]
    assert deploy_jobs, "no deploy-stage jobs found — this test has gone stale"
    assert auto_deploy_jobs <= ci.keys(), (
        f"{auto_deploy_jobs - ci.keys()} named as the deliberate exception no longer "
        f"exist — remove them from auto_deploy_jobs or this exclusion is dead code")

    for name in deploy_jobs:
        rules = ci[name].get("rules") or []
        assert rules, f"deploy job {name!r} has no rules, so every pipeline carries it"
        for context in everyday:
            assert _when_in(ci[name], context) == "never", (
                f"deploy job {name!r} is reachable on a {context} pipeline. A Firebase "
                f"deploy would appear as a play button on ordinary merge requests / "
                f"pushes. Scope it to `if: $CI_PIPELINE_SOURCE == \"web\"` with a "
                f"`when: never` fallback. rules={rules!r}")


def test_the_nightly_image_jobs_are_reachable_only_on_a_push_to_main():
    """The nightly-image jobs run automatically on a push to main and are unreachable from MR, schedule or web."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    for name in ("build:nightly-image", "deploy:nightly-image"):
        assert name in ci, f"{name} is missing — GitLab #74's fix has been removed"
        job = ci[name]

        for context in ("mr", "schedule", "web"):
            assert _when_in(job, context) == "never", (
                f"{name} is reachable on a {context!r} pipeline "
                f"(when={_when_in(job, context)!r}). It must only ever run "
                f"automatically on a push to main.")
        assert _when_in(job, "push_main") == "on_success", (
            f"{name} no longer runs automatically on a push to main "
            f"(when={_when_in(job, 'push_main')!r}) — the #74 defect (image never "
            f"tracks main) is back, just with a green pipeline instead of a red one.")

    # GitLab refuses to build a pipeline where a `needs:` target's own `rules:` excluded it.
    assert ci["build:nightly-image"]["rules"] == ci["deploy:nightly-image"]["rules"], (
        "build:nightly-image and deploy:nightly-image have DIFFERENT rules: — "
        "deploy:nightly-image needs: [build:nightly-image], so if a pipeline ever "
        "creates one without the other, GitLab refuses to construct it at all.")

    # Without `needs:` the deploy could pin a tag the build has not pushed yet; without the shared
    # resource_group two concurrent builds race on the same Artifact Registry tag.
    assert ci["deploy:nightly-image"].get("needs") == ["build:nightly-image"], (
        "deploy:nightly-image must `needs: [\"build:nightly-image\"]` — without it, "
        f"the two jobs can run concurrently. needs={ci['deploy:nightly-image'].get('needs')!r}")
    build_rg = ci["build:nightly-image"].get("resource_group")
    deploy_rg = ci["deploy:nightly-image"].get("resource_group")
    assert build_rg and build_rg == deploy_rg, (
        "build:nightly-image and deploy:nightly-image must share ONE resource_group — "
        f"got build={build_rg!r}, deploy={deploy_rg!r}. Without it, concurrent pipelines "
        "can build/deploy this image at the same time.")

    # A job scheduled off `needs:` starts as soon as its own edges finish, regardless of stage, so
    # every gate must be an edge or a failing push could still be built into the image.
    required_gates = {"validate:governance", "test:python", "validate:secrets", "lint:python"}
    build_needs = set(ci["build:nightly-image"].get("needs") or [])
    missing = required_gates - build_needs
    assert not missing, (
        f"build:nightly-image's needs: is missing {sorted(missing)} — a push to main that "
        f"fails one of these can still have its content built into the prod image and pushed "
        f"before the failure is visible. needs={ci['build:nightly-image'].get('needs')!r}")


def test_the_site_image_jobs_are_reachable_only_on_a_push_to_main_and_gated_like_the_nightly_image():
    """The `fdp-site` image pair builds the nightly site deploy's image; it has the nightly pair's shape."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    for name in ("build:site-image", "deploy:site-image"):
        assert name in ci, f"{name} is missing"
        for context in ("mr", "schedule", "web"):
            assert _when_in(ci[name], context) == "never", f"{name} is reachable on a {context!r} pipeline"
        assert _when_in(ci[name], "push_main") == "on_success", f"{name} no longer runs on a push to main"

    assert ci["build:site-image"]["rules"] == ci["deploy:site-image"]["rules"]
    assert ci["deploy:site-image"].get("needs") == ["build:site-image"]
    assert ci["build:site-image"].get("resource_group") == ci["deploy:site-image"].get("resource_group")
    required_gates = {"validate:governance", "test:python", "validate:secrets", "lint:python"}
    assert required_gates <= set(ci["build:site-image"].get("needs") or [])


def test_the_site_image_paths_cover_what_the_nightly_site_job_runs():
    """A path missing from `.site_image_paths` fails silently, since the image just does not rebuild."""
    import fnmatch
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))
    paths = ci.get(".site_image_paths")
    assert isinstance(paths, list) and paths

    def covered(path: str) -> bool:
        return any(fnmatch.fnmatch(path, p) for pattern in paths for p in (pattern, pattern.replace("**/", "")))

    for path in ("scripts/nightly_site_deploy.py", "scripts/export_site_data.py", "deploy/site/Dockerfile",
                 "deploy/site/Dockerfile.dockerignore", "site_v2/src/pages/index.astro", "requirements.txt",
                 "dbt_project/seeds/metric_catalogue.csv", "dbt_project/seeds/metric_map.csv",
                 "dbt_project/models/5_marts/mart_x.sql", "dbt_project/models/3_core/dim_x.sql",
                 "docs/competition_registry.yml", "docs/design/components.yml"):
        assert covered(path), f"{path} is baked into the fdp-site image but is not in .site_image_paths"


def test_data_paths_image_covers_what_the_nightly_image_actually_runs():
    """A path missing from `.data_paths_image` fails silently, since the image just does not rebuild."""
    import pathlib
    import re
    import fnmatch

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))
    image_paths = ci.get(".data_paths_image")
    assert isinstance(image_paths, list) and image_paths, (
        ".data_paths_image is missing or not a list")

    entrypoint = (root / "deploy" / "nightly" / "entrypoint.sh").read_text(encoding="utf-8")
    invoked_scripts = sorted(set(re.findall(r"python\s+(scripts/\S+\.py)", entrypoint)))
    assert invoked_scripts, (
        "no `python scripts/*.py` invocation found in entrypoint.sh — this test has probably "
        "stopped recognising them, which makes it pass vacuously")

    for script in invoked_scripts:
        assert any(fnmatch.fnmatch(script, pat) for pat in image_paths), (
            f"entrypoint.sh runs {script!r}, but no pattern in .data_paths_image matches it — "
            f"a change there would not rebuild the image. patterns={image_paths!r}")

    # Non-script inputs: the image build itself and the two deploy/nightly files the container needs at runtime.
    for fixed in ("Dockerfile", ".dockerignore",
                  "deploy/nightly/entrypoint.sh", "deploy/nightly/profiles.yml"):
        assert fixed in image_paths, (
            f"{fixed!r} is an image input (Dockerfile COPY / kaniko build-context / "
            f"entrypoint dependency) but is missing from .data_paths_image. "
            f"patterns={image_paths!r}")
    assert ".gcloudignore" not in image_paths, (
        ".gcloudignore has no effect on what kaniko builds and must not trigger a rebuild — "
        "see the anchor's own comment in .gitlab-ci.yml for why.")


def test_every_job_using_gcp_auth_declares_id_tokens():
    """GitLab sets `$GITLAB_OIDC_TOKEN` only for a job that declares `id_tokens:` itself, and Google rejects a wrong `aud`."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    expected_aud = "https://gitlab.com"
    checked = 0
    for name, job in ci.items():
        if name.startswith(".") or not isinstance(job, dict) or "script" not in job:
            continue
        # The anchor expands inline, so its body identifies a consumer, not its name.
        if not any("GITLAB_OIDC_TOKEN" in step for step in (job.get("script") or [])):
            continue
        checked += 1
        aud = (job.get("id_tokens") or {}).get("GITLAB_OIDC_TOKEN", {}).get("aud")
        assert aud, (
            f"job {name!r} expands *gcp_auth but declares no id_tokens block, so "
            f"$GITLAB_OIDC_TOKEN will be empty and the job dies at the auth guard. "
            f"Merge the shared anchor: `<<: [*python, *gcp_job]`.")
        assert aud == expected_aud, (
            f"job {name!r} requests an id_token with aud={aud!r}, but the GCP provider "
            f"allows {expected_aud!r}. Google rejects the token exchange on a mismatch.")

    assert checked >= 3, (
        f"only {checked} jobs found using *gcp_auth — this test has probably stopped "
        f"recognising them, which makes it pass vacuously")


def test_every_job_except_the_nightly_is_guarded_against_schedules():
    """A scheduled pipeline runs on main, so any job matching the default branch would silently double the build."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    nightly = "data:nightly"
    jobs = {k: v for k, v in ci.items()
            if not k.startswith(".") and isinstance(v, dict) and "script" in v}
    assert nightly in jobs, f"{nightly} is missing — the schedule has nothing to run"

    def runs_on_a_schedule(job: dict) -> bool:
        """Evaluate `rules:` as GitLab would for a scheduled pipeline on main, whatever the rule order."""
        return _when_in(job, "schedule") != "never"

    for name, job in jobs.items():
        if name == nightly:
            continue
        assert not runs_on_a_schedule(job), (
            f"job {name!r} WILL RUN on a scheduled pipeline. Rules are first-match-wins "
            f"and a schedule is on main, so `$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH` "
            f"matches and `changes:` does not filter it, so the job runs every night, silently. Put "
            f"`*not_on_schedule` first, or scope the job to an explicit source. "
            f"rules={job.get('rules')!r}")

    assert runs_on_a_schedule(jobs[nightly]), (
        f"{nightly} does not run on a schedule — the nightly build would never fire")


def test_no_pipeline_on_main_is_auto_cancelled_by_a_newer_commit():
    """A cancelled main pipeline never builds prod or the nightly image; MR pipelines keep the default."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    workflow = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))["workflow"]

    def on_new_commit(context: str) -> str | None:
        """The effective setting: the first matching workflow rule's, else the workflow default."""
        rule = next(r for r in workflow["rules"] if _matches(_ci_cond(r), context))
        setting = rule.get("auto_cancel") or workflow.get("auto_cancel") or {}
        return setting.get("on_new_commit")

    for context in ("push_main", "web", "schedule"):
        assert on_new_commit(context) == "none", (
            f"a {context} pipeline on main can be auto-cancelled by the next merge "
            f"(on_new_commit={on_new_commit(context)!r}), and then its prod data build and "
            f"nightly image deploy never run. Keep `auto_cancel: on_new_commit: none` on the "
            f"workflow rule `$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH`.")

    assert on_new_commit("mr") is None, (
        f"merge-request pipelines carry on_new_commit={on_new_commit('mr')!r}; a new push to "
        f"an MR should still cancel its stale pipeline under GitLab's default.")


def test_governance_clones_the_full_history_for_the_research_fix_step():
    """The research-fix step reads the target branch and its merge base, which a shallow clone lacks."""
    import pathlib

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    job = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))["validate:governance"]
    assert any("check_research_fix_mr.py" in line for line in job["script"])
    assert str(job["variables"]["GIT_DEPTH"]) == "0"


def test_ci_writes_the_dbt_profile_where_sqlfluff_looks_for_it():
    """dbt honours `DBT_PROFILES_DIR` but sqlfluff reads `profiles_dir` from `dbt_project/.sqlfluff`, so the two must agree.

    The comparison is textual so it runs offline."""
    import configparser
    import pathlib
    import re as _re

    import yaml

    root = pathlib.Path(__file__).resolve().parents[1]
    ci = yaml.safe_load((root / ".gitlab-ci.yml").read_text(encoding="utf-8"))

    assert "DBT_PROFILES_DIR" not in (ci.get("variables") or {}), (
        "DBT_PROFILES_DIR is set again in .gitlab-ci.yml `variables:`. It moves dbt "
        "WITHOUT moving sqlfluff, whose profiles_dir is pinned in dbt_project/.sqlfluff. "
        "Write the profile to the default ~/.dbt instead.")

    written = _re.search(r"cat\s*>\s*(\S+)/profiles\.yml", ci[".dbt_profile"])
    assert written, ".dbt_profile no longer writes a profiles.yml — this test is stale"
    ci_dir = written.group(1).rstrip("/")

    # Read as config, not grepped, so a moved key or changed section fails instead of passing silently.
    cfg = configparser.ConfigParser()
    cfg.read(root / "dbt_project" / ".sqlfluff", encoding="utf-8")
    lint_dir = cfg["sqlfluff:templater:dbt"]["profiles_dir"].strip().rstrip("/")

    assert ci_dir == lint_dir, (
        f"CI writes the dbt profile to {ci_dir!r} but dbt_project/.sqlfluff tells "
        f"sqlfluff to read it from {lint_dir!r}. `dbt deps` will pass and `sqlfluff "
        f"lint` will fail. Change the CI path, NOT .sqlfluff — local development reads "
        f"that file too.")

    # GitLab runs `script:` items in list order, so the profile must be written before the first dbt/sqlfluff call.
    # `\(?` matters: `data:build:mr` invokes dbt inside a subshell.
    marker = f"cat > {ci_dir}/profiles.yml"
    runs_tool = _re.compile(r"(?m)^\s*\(?\s*(cd \S+ && )?(dbt|sqlfluff)\s")
    for name, job in ci.items():
        if name.startswith(".") or not isinstance(job, dict):
            continue
        script = job.get("script") or []
        tool_at = next((i for i, s in enumerate(script) if runs_tool.search(s)), None)
        if tool_at is None:
            continue
        profile_at = next((i for i, s in enumerate(script) if marker in s), None)
        assert profile_at is not None, (
            f"job {name!r} runs dbt/sqlfluff but never writes the profile — it is "
            f"missing the *dbt_profile anchor")
        assert profile_at < tool_at, (
            f"job {name!r} writes the dbt profile at script step {profile_at} but "
            f"already invokes dbt/sqlfluff at step {tool_at}. GitLab runs script items "
            f"in order, so the profile must be written first or the run fails with "
            f"\"Could not find profile named 'football_data_pipeline'\".")


def blocked(out: str) -> bool:
    return '"decision": "block"' in out


# --- fail-open: a hook bug must never wedge a session ---

@pytest.mark.parametrize("script", [
    "handover_in.py",
])
@pytest.mark.parametrize("junk", ["", "not json", "null", "[]", '{"tool_name": 5}'])
def test_hooks_fail_open_on_malformed_input(repo, script, junk, tmp_path):
    # A failing fake `glab` keeps the handover hook off the network on every machine.
    base = _fake_glab(tmp_path, fail=True) if script == "handover_in.py" else os.environ
    env = dict(base, CLAUDE_PROJECT_DIR=str(repo))
    r = subprocess.run(
        [sys.executable, os.path.join(HOOKS, script)],
        input=junk, capture_output=True, text=True, env=env, cwd=str(repo), timeout=60,
    )
    assert r.returncode == 0
    assert not denied(r.stdout) and not blocked(r.stdout)


# --- handover_in: these tests put a fake `glab` first on PATH ---

def _fake_glab(tmp_path, body=None, fail=False, sleep=0):
    """A `glab` that answers `body` as the issue description or exits 1, and records its arguments."""
    bindir = tmp_path / "fakebin"
    bindir.mkdir()
    impl = bindir / "glab_fake.py"
    impl.write_text(
        "import json, sys, time\n"
        "open(%r, 'w', encoding='utf-8').write(' '.join(sys.argv[1:]))\n"
        "time.sleep(%r)\n"
        "if %r:\n    sys.exit(1)\n"
        "sys.stdout.buffer.write(json.dumps({'description': %r}).encode('utf-8'))\n"
        % (str(tmp_path / "glab_args.txt"), sleep, fail, body),
        encoding="utf-8")
    if os.name == "nt":
        (bindir / "glab.cmd").write_text('@"%s" "%s" %%*\n' % (sys.executable, impl))
    else:
        launcher = bindir / "glab"
        launcher.write_text('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, impl))
        launcher.chmod(0o755)
    return dict(os.environ, PATH=str(bindir) + os.pathsep + os.environ.get("PATH", ""))


def _handover(repo, env, event=None, cwd=None) -> str:
    r = subprocess.run(
        [sys.executable, os.path.join(HOOKS, "handover_in.py")],
        input=json.dumps({"cwd": str(repo)} if event is None else event),
        capture_output=True, text=True, cwd=str(cwd or repo),
        env=dict(env, CLAUDE_PROJECT_DIR=str(repo)), timeout=60,
    )
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]


CACHE = (".claude", "handover.cache.md")


def test_handover_injected_from_the_issue_and_saved(repo, tmp_path):
    body = "# Active work\nTHE GOAL: ship the site."
    ctx = _handover(repo, _fake_glab(tmp_path, body))
    assert "THE GOAL: ship the site." in ctx and "BEGIN HANDOVER" in ctx and "#157" in ctx
    assert (tmp_path / "glab_args.txt").read_text(encoding="utf-8") == "api projects/85168767/issues/157"
    assert repo.joinpath(*CACHE).read_text(encoding="utf-8") == body


def test_handover_cache_lands_at_the_project_root_from_a_subdirectory(repo, tmp_path):
    """A session started below the repo root must save and find the same copy."""
    sub = repo / "dbt_project" / "models"
    ctx = _handover(repo, _fake_glab(tmp_path, "THE GOAL: ship the site."), event={}, cwd=sub)
    assert "THE GOAL: ship the site." in ctx
    assert repo.joinpath(*CACHE).is_file() and not sub.joinpath(*CACHE).exists()


def test_handover_falls_back_to_the_saved_copy_when_gitlab_is_down(repo, tmp_path):
    repo.joinpath(*CACHE).write_text("SAVED COPY: ship the site.", encoding="utf-8")
    ctx = _handover(repo, _fake_glab(tmp_path, fail=True))
    assert "SAVED COPY: ship the site." in ctx
    assert "could not be reached" in ctx and "UTC" in ctx
    assert repo.joinpath(*CACHE).read_text(encoding="utf-8") == "SAVED COPY: ship the site.", (
        "a failed read must never overwrite the saved copy")


def test_handover_says_so_when_neither_exists(repo, tmp_path):
    ctx = _handover(repo, _fake_glab(tmp_path, fail=True))
    assert "No handover could be read" in ctx and "BEGIN HANDOVER" not in ctx


def test_an_empty_saved_copy_counts_as_none(repo, tmp_path):
    repo.joinpath(*CACHE).write_text("  \n", encoding="utf-8")
    ctx = _handover(repo, _fake_glab(tmp_path, fail=True))
    assert "No handover could be read" in ctx and "BEGIN HANDOVER" not in ctx


def test_the_handover_check_refuses_a_host_address_or_an_oversize_draft(tmp_path):
    """The address is assembled at run time because a literal one in this file is forbidden."""
    tool = os.path.join(os.path.dirname(__file__), "..", "design-mocks", "check_handover.py")
    drafts = {
        "clean": "# Active work\nNothing open. The runner is ci-runner-01.\n",
        "address": "# Active work\nThe runner answers on %s.\n" % ".".join(str(o) for o in (8, 8, 4, 4)),
        "oversize": "y" * 16001,
    }
    codes = {}
    for name, text in drafts.items():
        path = tmp_path / ("%s.md" % name)
        path.write_text(text, encoding="utf-8")
        codes[name] = subprocess.run([sys.executable, tool, str(path)], capture_output=True, text=True,
                                     env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=60).returncode
    assert codes == {"clean": 0, "address": 1, "oversize": 1}, codes


def test_a_hanging_gitlab_read_times_out(tmp_path, monkeypatch):
    """Without the timeout a hanging GitLab holds the hook until the harness kills it, so no saved copy is used."""
    spec = importlib.util.spec_from_file_location("handover_in_under_test", os.path.join(HOOKS, "handover_in.py"))
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    monkeypatch.setattr(hook, "FETCH_TIMEOUT_S", 1)
    env = _fake_glab(tmp_path, "LATE ANSWER", sleep=5)
    monkeypatch.setenv("PATH", env["PATH"])
    assert hook.fetch() is None


def test_handover_announces_truncation(repo, tmp_path):
    ctx = _handover(repo, _fake_glab(tmp_path, "y" * 20000))
    assert "TRUNCATED" in ctx


def test_handover_under_the_cap_is_not_called_truncated_when_multibyte(repo, tmp_path):
    """The cap counts characters; a multibyte text under it but over the byte count must not be truncated."""
    text = "⭐" * 15900
    assert len(text) < 16000 < len(text.encode("utf-8"))
    ctx = _handover(repo, _fake_glab(tmp_path, text))
    assert "TRUNCATED" not in ctx
    assert text in ctx


def test_fast_gates_and_validate_local_agree(repo):
    """The FAST_GATES list and the validate-local skill describe the same turn-end set."""
    root = os.path.join(os.path.dirname(__file__), "..")
    sys.path.insert(0, HOOKS)
    import stop_gate  # noqa: E402
    skill = open(os.path.join(root, ".claude", "skills", "validate-local", "SKILL.md"),
                 encoding="utf-8").read()

    # Set equality over the marked region: each name appears several times elsewhere in SKILL.md.
    block = re.search(r"<!-- FAST_GATES:START -->(.*?)<!-- FAST_GATES:END -->",
                      skill, re.S)
    assert block, (
        "the FAST_GATES markers are gone from validate-local's SKILL.md; without them "
        "nothing states which gates run at turn end and this test cannot check anything"
    )
    documented = set(re.findall(r"`([A-Za-z0-9_]+)`", block.group(1)))
    actual = {os.path.basename(g)[: -len(".py")] for g in stop_gate.FAST_GATES}
    assert documented == actual, (
        f"validate-local documents {sorted(documented)} as the turn-end set but "
        f"FAST_GATES is {sorted(actual)}"
    )

    for rel in stop_gate.FAST_GATES:
        assert os.path.isfile(os.path.join(root, rel)), f"{rel} does not exist"


def _install_fast_gate(repo, body: str) -> None:
    """Commit a stub fast gate, because an uncommitted one is out of scope and the scope check fires first."""
    scripts = repo / "scripts"
    scripts.mkdir(exist_ok=True)
    (scripts / "check_layer_contract.py").write_text(body)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "fast gate stub"], cwd=repo, check=True)
    write_contract(repo)


def test_stop_gate_blocks_on_a_failing_fast_gate(repo):
    _install_fast_gate(repo, "import sys\nprint('- deliberate failure for the test')\nsys.exit(1)\n")
    # Dirty an in-scope file: correctness is only reached once the scope check passes.
    (repo / "dbt_project" / "models" / "allowed.sql").write_text("select 5\n")
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop"}, repo)
    assert '"decision": "block"' in out, out
    assert "correctness" in out
    assert "check_layer_contract.py" in out


def test_stop_gate_passes_when_fast_gates_pass(repo):
    _install_fast_gate(repo, "print('ok')\n")
    (repo / "dbt_project" / "models" / "allowed.sql").write_text("select 6\n")
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop"}, repo)
    assert out.strip() == "", out


def test_stop_gate_skips_correctness_on_a_clean_tree(repo):
    """A clean tree cannot have broken a passing gate, so a conversational turn skips the cost."""
    _install_fast_gate(repo, "import sys\nprint('would fail')\nsys.exit(1)\n")
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop"}, repo)
    assert out.strip() == "", "correctness ran on a clean tree"


def test_stop_gate_ignores_absent_fast_gates(repo):
    """Missing checker scripts are legitimate on other branches and worktrees."""
    write_contract(repo)
    (repo / "dbt_project" / "models" / "allowed.sql").write_text("select 8\n")
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop"}, repo)
    assert out.strip() == "", out


_GATE_PASSES_ONLY_IN_REPO_VENV = (
    "import os, sys\n"
    "venv = os.path.realpath(os.path.join(os.getcwd(), '.venv'))\n"
    "if os.path.normcase(os.path.realpath(sys.prefix)) != os.path.normcase(venv):\n"
    "    print('- ran outside the repo .venv')\n"
    "    sys.exit(1)\n"
)


def test_stop_gate_runs_gates_with_the_repo_venv(repo):
    """The hook starts under the system Python, which lacks the gates' packages, so gates must run in the repo `.venv`."""
    import venv

    (repo / ".gitignore").write_text(".venv/\n")
    _install_fast_gate(repo, _GATE_PASSES_ONLY_IN_REPO_VENV)
    venv.create(repo / ".venv", with_pip=False)
    (repo / "dbt_project" / "models" / "allowed.sql").write_text("select 9\n")
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop"}, repo)
    assert out.strip() == "", out


def test_stop_gate_without_a_venv_runs_gates_with_its_own_python(repo):
    """With no `.venv` the gates run under the hook's own Python, and a failure still blocks."""
    _install_fast_gate(repo, _GATE_PASSES_ONLY_IN_REPO_VENV)
    (repo / "dbt_project" / "models" / "allowed.sql").write_text("select 10\n")
    out, _ = run_hook("stop_gate.py", {"hook_event_name": "Stop"}, repo)
    assert '"decision": "block"' in out, out
    assert "ran outside the repo .venv" in out
    assert sys.executable in out.replace("\\\\", "\\")
