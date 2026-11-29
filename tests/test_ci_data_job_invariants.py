"""Pin CI data-job invariants that can be broken while every pipeline stays green.

Values come from PARSED YAML, never raw file text, because the `.gitlab-ci.yml` comments name the
flags they document.
"""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CI_FILE = ROOT / ".gitlab-ci.yml"

# The inputs that can change what dbt COMPILES. A merge request touching any of these
# must be built against prod, so .data_paths_mr has to keep covering them.
DBT_COMPILE_INPUTS = frozenset(
    {
        "dbt_project/models/**/*",
        "dbt_project/macros/**/*",
        "dbt_project/seeds/**/*",
        "dbt_project/snapshots/**/*",
        "dbt_project/tests/**/*",
        "dbt_project/*.yml",
    }
)


def _ci_config() -> dict:
    return yaml.safe_load(CI_FILE.read_text(encoding="utf-8"))


def _script_lines(config: dict) -> list[str]:
    lines: list[str] = []
    for node in config.values():
        if not isinstance(node, dict):
            continue
        for section in ("before_script", "script", "after_script"):
            for entry in node.get(section) or []:
                if isinstance(entry, str):
                    # A `|` block scalar arrives as one multi-line string.
                    lines.extend(entry.splitlines())
    return lines


def _script_lines_by_job(config: dict) -> dict[str, list[str]]:
    """Same as `_script_lines` but keeps the job boundary."""
    per_job: dict[str, list[str]] = {}
    for name, node in config.items():
        if not isinstance(node, dict):
            continue
        lines: list[str] = []
        for section in ("before_script", "script", "after_script"):
            for entry in node.get(section) or []:
                if isinstance(entry, str):
                    lines.extend(entry.splitlines())
        if lines:
            per_job[name] = lines
    return per_job


def _declared_variables(config: dict) -> list[tuple[str, str]]:
    """Every (name, value) from a `variables:` mapping — global, `default:`, or per job."""
    found: list[tuple[str, str]] = []

    def collect(where: str, block) -> None:
        if isinstance(block, dict):
            for name, value in block.items():
                found.append((f"{where}.{name}", str(value)))

    collect("<global>", config.get("variables"))
    for key, node in config.items():
        if isinstance(node, dict):
            collect(key, node.get("variables"))
    return found


def test_ci_never_disables_the_ingest_lock():
    config = _ci_config()

    offenders = [
        line.strip()
        for line in _script_lines(config)
        if "API_FOOTBALL_SKIP_INGEST_LOCK" in line
    ]
    offenders += [
        f"variables: {name}={value}"
        for name, value in _declared_variables(config)
        if "API_FOOTBALL_SKIP_INGEST_LOCK" in name
    ]

    assert offenders == [], (
        "API_FOOTBALL_SKIP_INGEST_LOCK is set in .gitlab-ci.yml. It disables the BigQuery "
        "ingest lease, and docs/operations_guide.md:149 restricts it to local debugging. CI "
        "ingests write the production `raw` dataset (ingestion/api_football/settings.py), so "
        f"this is production. Offending: {offenders}"
    )


def test_the_mr_trigger_still_covers_every_dbt_compile_input():
    mr_paths = _ci_config().get(".data_paths_mr")
    assert isinstance(mr_paths, list) and mr_paths, ".data_paths_mr is missing or not a list"
    missing = DBT_COMPILE_INPUTS - set(mr_paths)
    assert not missing, f".data_paths_mr no longer covers {sorted(missing)}, so such a change merges unbuilt."


PROD_WRITE = re.compile(
    r"\bdbt\s+(build|run|seed|snapshot)\b(?:[^\n]|\\\n)*(?<!\S)(?:--target|-t)(?:\s+|=)prod\b"
)


@pytest.mark.parametrize("line", [
    "dbt build --select x \\\n  --target prod",
    "dbt build --target=prod",
    "dbt run -t prod",
    "dbt seed -t=prod --full-refresh",
])
def test_every_spelling_of_a_prod_write_is_seen(line):
    assert PROD_WRITE.search(line)


@pytest.mark.parametrize("line", [
    "dbt build --target ci\ndbt docs generate --target prod",
    "dbt build --target production_like",
    "dbt build --select x-t prod",
])
def test_a_non_prod_target_is_not_a_prod_write(line):
    assert not PROD_WRITE.search(line)


def test_no_ci_job_but_the_nightly_writes_the_prod_warehouse():
    """The 04:00 nightly is the only prod build; a merge to main builds nothing into prod."""
    config = _ci_config()
    assert "data:build:main" not in config
    writers = sorted(job for job, lines in _script_lines_by_job(config).items()
                     if PROD_WRITE.search("\n".join(lines)))
    assert writers == ["data:nightly"], f"jobs that build into prod: {writers}"
    assert ".data_paths_prod" not in config


def test_every_worktree_add_is_preceded_by_a_prune():
    """The runner keeps the project dir but not /tmp, so a stale registration breaks `add`."""
    offenders = []
    for job, lines in _script_lines_by_job(_ci_config()).items():
        add_at = next(
            (i for i, line in enumerate(lines) if "git worktree add" in line), None
        )
        if add_at is None:
            continue
        prune_at = next(
            (i for i, line in enumerate(lines) if "git worktree prune" in line), None
        )
        if prune_at is None or prune_at > add_at:
            offenders.append(
                f"{job}: `git worktree add` at script index {add_at}, prune "
                + ("absent" if prune_at is None else f"at {prune_at} (too late)")
            )

    assert offenders == [], (
        "A job adds a git worktree without pruning stale registrations first. The self-hosted "
        "runner keeps the project directory between jobs while each job gets a fresh /tmp, so the "
        "registration in .git/worktrees/ outlives its directory and `git worktree add` exits 128 "
        "with 'missing but already registered worktree' (GitLab #65). This does not fail the "
        "pipeline that removes the prune — it fails the NEXT one on that runner slot. "
        f"Offending: {offenders}"
    )


def test_mr_data_build_never_ingests():
    """An MR ingest would write production `raw` from an unmerged branch; checked per job."""
    jobs = _script_lines_by_job(_ci_config())
    assert "data:build:mr" in jobs, (
        "data:build:mr not found in .gitlab-ci.yml. If the job was renamed, update this test "
        f"rather than deleting it. Jobs seen: {sorted(jobs)}"
    )

    forbidden = ("ingestion.api_football.main", "get_new_league_codes")
    offenders = [
        line.strip()
        for line in jobs["data:build:mr"]
        if any(token in line for token in forbidden)
    ]

    assert offenders == [], (
        "data:build:mr invokes the API-Football ingest. That writes the PRODUCTION `raw` dataset "
        "from an unmerged branch. The nightly ingests every active league, a new one included, "
        "so nothing needs this here. "
        f"Offending: {offenders}"
    )


def _dbt_lines(job: str, verb: str) -> list[str]:
    """The job's `dbt <verb>` invocations; each is a `>-` scalar or a plain line, so one line."""
    jobs = _script_lines_by_job(_ci_config())
    assert job in jobs, (
        f"{job} not found in .gitlab-ci.yml. If the job was renamed, update this test "
        f"rather than deleting it. Jobs seen: {sorted(jobs)}"
    )
    lines = [" ".join(line.split()) for line in jobs[job]]
    return [ln for ln in lines if ln.startswith(f"dbt {verb} ")]


def test_the_mr_data_gate_is_its_lineage_build_alone() -> None:
    """A merge request is tested by the tests inside its lineage build, and by no separate suite."""
    builds = _dbt_lines("data:build:mr", "build")
    assert len(builds) == 1, f"expected exactly one `dbt build` in data:build:mr, saw {builds}"
    build = builds[0]

    assert _dbt_lines("data:build:mr", "test") == [], (
        "data:build:mr runs a separate `dbt test` again. It re-reads PRODUCTION for every node the "
        "merge request did not change, so a failure prod already has turns every merge request red, "
        "including the one that repairs it, and prod can only be repaired by merging. The full test "
        "suite runs in the nightly; a merge request runs the tests of its own "
        "lineage inside the build."
    )
    assert "state:modified+" in build, (
        "data:build:mr's `dbt build` no longer selects state:modified+. That selection brings in "
        "every test on a changed node and its descendants, and it is the whole of the merge "
        f"request's data gate. Line: {build}"
    )
    excluded = re.findall(r"--exclude((?:\s+(?!--)\S+)+)", build)
    assert [e.split() for e in excluded] == [["tag:freshness_check"]], (
        "data:build:mr's `dbt build` must run its tests: the only thing it may exclude is the "
        f"freshness_check tag. Line: {build}"
    )
    assert "--exclude-resource-type" not in build and "--resource-type" not in build, (
        f"data:build:mr's `dbt build` filters by resource type, which can drop the tests. Line: {build}"
    )
    for flag in ("--defer", "--favor-state", "--state /tmp/main-state"):
        assert flag in build, (
            f"data:build:mr's `dbt build` line lost `{flag}`. A model being built must take its "
            "upstreams from prod rather than from a superseded table (an earlier pipeline of THIS "
            "merge request can leave one), and deferral is the only reason an upstream this MR did "
            f"not build resolves at all. Line: {build}"
        )


STALE_STEP = "STALE_PROD_MODELS=$(python scripts/stale_prod_nodes.py /tmp/main-state/manifest.json) || exit 1"


def test_the_mr_data_build_rebuilds_the_prod_models_a_prod_build_left_stale() -> None:
    """A deferred read must meet only prod tables that match their inputs, so stale ones are built here."""
    jobs = _script_lines_by_job(_ci_config())
    lines = [" ".join(line.split()) for line in jobs["data:build:mr"]]
    assert STALE_STEP in lines, (
        "data:build:mr no longer computes the stale prod models from the prod manifest. Without "
        "them a prod that a build left partly built fails every merge request on tests that read "
        f"stale deferred prod tables. Expected line: {STALE_STEP}"
    )
    compile_at = next(i for i, ln in enumerate(lines) if "dbt compile --target prod --target-path /tmp/main-state" in ln)
    build_at = next(i for i, ln in enumerate(lines) if ln.startswith("dbt build "))
    assert compile_at < lines.index(STALE_STEP) < build_at, (
        "the stale-model step must run after the prod manifest is compiled and before the dbt build."
    )
    build = lines[build_at]
    assert "state:modified+" in build and "$STALE_PROD_MODELS" in build, (
        "data:build:mr's `dbt build` must select state:modified+ together with $STALE_PROD_MODELS, "
        f"or the stale prod models are never built into the merge request's datasets. Line: {build}"
    )
    assert "scripts/stale_prod_nodes.py" not in " ".join(jobs["data:nightly"]), (
        "data:nightly runs the stale-model step. It rebuilds every prod node, so there is nothing "
        "stale for it to defer to."
    )


def test_the_mr_data_build_triggers_only_on_what_it_builds_or_runs() -> None:
    """An MR changing no dbt input, dbt version, registry or step of this job gets no BigQuery build."""
    config = _ci_config()
    mr_paths = set(config[".data_paths_mr"])
    allowed = DBT_COMPILE_INPUTS | {
        "dbt_project/.sqlfluff",
        "docs/competition_registry.yml",
        "requirements.txt",
        ".gitlab-ci.yml",
    }
    job_lines = _script_lines_by_job(config)["data:build:mr"]
    run_scripts = set(re.findall(r"python (scripts/[\w.]+\.py)", "\n".join(job_lines)))
    own_scripts = {p for p in mr_paths if p.startswith("scripts/")}
    assert own_scripts == run_scripts, (
        f".data_paths_mr lists {sorted(own_scripts - run_scripts)} that data:build:mr does not run, "
        f"and omits {sorted(run_scripts - own_scripts)} that it runs. A script the job never runs "
        "cannot change its result, and one it runs must start it when it changes."
    )
    extra = mr_paths - allowed - own_scripts
    assert not extra, (
        f".data_paths_mr gained {sorted(extra)}. Each entry starts a BigQuery build, so it must be a "
        "dbt input, the dbt version, the registry, the CI file or a script this job runs; an offline "
        "gate, a reporting script or ingestion code is none of those."
    )
    missing = allowed - mr_paths
    assert not missing, f".data_paths_mr lost {sorted(missing)}, so a change to it no longer gets validated."
    for job in ("data:wait-prod-build", "data:build:mr"):
        rule = next(r for r in config[job]["rules"] if isinstance(r, dict) and "changes" in r)
        assert rule["changes"] == config[".data_paths_mr"], f"{job} no longer triggers on .data_paths_mr"


def test_the_nightly_runs_the_full_suite() -> None:
    """Dropping the suite from merge requests leaves it to the nightly, which must keep it."""
    entrypoint = (ROOT / "deploy" / "nightly" / "entrypoint.sh").read_text(encoding="utf-8")
    nightly = [ln.strip() for ln in entrypoint.splitlines() if ln.strip().startswith("dbt build")]
    assert nightly == ["dbt build --target prod"], (
        "the nightly (deploy/nightly/entrypoint.sh) no longer runs the whole project's tests with a "
        "bare `dbt build --target prod`; a merge request tests only its own lineage, so the nightly "
        f"is the place a test on an unchanged node runs. `dbt build` lines seen: {nightly}"
    )


def test_each_merge_request_builds_into_its_own_datasets() -> None:
    """Each merge request builds into its own datasets, isolated by target name and `dataset:`.

    `generate_schema_name` gives models with no `+schema` (the base layer and every seed) bare
    `target.schema`, so only the profile's `dataset:` line isolates them.
    """
    config = _ci_config()
    jobs = _script_lines_by_job(config)
    assert "data:build:mr" in jobs, (
        "data:build:mr not found in .gitlab-ci.yml. If the job was renamed, update this test "
        f"rather than deleting it. Jobs seen: {sorted(jobs)}"
    )
    lines = [" ".join(line.split()) for line in jobs["data:build:mr"]]

    # Asserted on the derivation rather than a literal name, so reformatting the export is safe.
    derivations = [ln for ln in lines if "DBT_CI_TARGET=" in ln]
    assert derivations, (
        "data:build:mr no longer derives DBT_CI_TARGET. Without it every merge request builds into "
        "the same datasets and one branch's tables become another's upstreams (#92)."
    )
    assert any("CI_MERGE_REQUEST_IID" in ln for ln in derivations), (
        "DBT_CI_TARGET is set without CI_MERGE_REQUEST_IID, so it is the same for every merge "
        f"request — the shared workspace is back. Derivation seen: {derivations}"
    )

    shared = [ln for ln in lines if ln.startswith("dbt ") and "--target ci" in ln]
    assert shared == [], (
        "a dbt invocation in data:build:mr targets a literal shared `ci` target. Every dbt command "
        'in this job must use "$DBT_CI_TARGET" so the merge request writes its own datasets. '
        f"Offending: {shared}"
    )
    for line in [ln for ln in lines if ln.startswith("dbt ")]:
        if line.startswith("dbt docs generate --no-compile --target prod "):
            continue
        assert "$DBT_CI_TARGET" in line, (
            f"a dbt invocation in data:build:mr does not use $DBT_CI_TARGET: {line}"
        )

    profile = "\n".join(_script_lines(config))
    dataset_lines = [
        " ".join(ln.split()) for ln in profile.splitlines()
        if ln.strip().startswith("dataset:")
    ]
    assert "dataset: ${DBT_CI_TARGET}" in dataset_lines, (
        "the CI profile's `dataset:` is not ${DBT_CI_TARGET}. The base models and every seed "
        "(metric_catalogue included) have no +schema, so generate_schema_name gives them bare "
        "target.schema — this line is the only thing isolating them per merge request. "
        f"dataset: lines seen: {dataset_lines}"
    )


def test_the_mr_build_rebuilds_every_changed_seed() -> None:
    """dbt fingerprints a seed only up to 1 MB, so a larger changed seed needs a path selector."""
    build = _dbt_lines("data:build:mr", "build")[0]
    lines = [" ".join(line.split()) for line in _script_lines_by_job(_ci_config())["data:build:mr"]]

    def only(prefix: str) -> int:
        found = [i for i, ln in enumerate(lines) if ln.startswith(prefix)]
        assert len(found) == 1, (
            f"data:build:mr no longer has exactly one `{prefix}` line. Without it a changed seed "
            f"over 1 MB is invisible to state:modified+. Lines seen: {lines}"
        )
        return found[0]

    diff_at, seeds_at, build_at = only("SEED_DIFF="), only("CHANGED_SEEDS="), lines.index(build)
    diff, seeds = lines[diff_at], lines[seeds_at]
    for part in ("git diff", "${MR_TARGET_SHA:?}", "dbt_project/seeds/", "|| exit 1"):
        assert part in diff, (
            f"the SEED_DIFF line lost `{part}`: it must list the seeds this merge request changed "
            f"against the target commit it merged and stop the job when that fails. Line: {diff}"
        )
    # A pipe after `git diff` would report the last command's status and hide the failure.
    assert diff.replace("|| exit 1", "").count("|") == 0, (
        f"`git diff` feeds a pipe, so its failure no longer stops the job. Line: {diff}"
    )
    for part in ("$SEED_DIFF", "path:%s+", "${f#dbt_project/}"):
        assert part in seeds, (
            f"the CHANGED_SEEDS line lost `{part}`: each changed seed must become a path selector "
            f"with `+`, or its readers are not rebuilt. Line: {seeds}"
        )
    assert " $CHANGED_SEEDS " in build and '"$CHANGED_SEEDS"' not in build, (
        "data:build:mr's `dbt build` must pass $CHANGED_SEEDS unquoted, one selector per word, "
        f"next to state:modified+. Line: {build}"
    )
    assert "state:modified+" in build
    assert diff_at < seeds_at < build_at, (
        "SEED_DIFF, CHANGED_SEEDS and the `dbt build` that reads them are out of order."
    )


def _selection(line: str) -> str:
    """The `--select ... --exclude ...` part of a dbt line."""
    return re.search(r"--select (.*?) --exclude tag:freshness_check", line).group(1)


def test_the_mr_build_checks_the_projection_of_what_it_built() -> None:
    """Judged: this build's own models, from its own datasets' catalogue; prod's guards presence only."""
    lines = [" ".join(line.split()) for line in _script_lines_by_job(_ci_config())["data:build:mr"]]
    docs = [ln for ln in lines if ln.startswith("dbt docs generate")]
    assert docs == [
        "dbt docs generate --no-compile --target prod --target-path target/catalog-prod",
        'dbt docs generate --no-compile --target "$DBT_CI_TARGET" --target-path target/catalog-mr',
    ], f"data:build:mr must write prod's catalogue, then its own: {docs}"
    check = ('cd "$CI_PROJECT_DIR" && python scripts/check_yml_vs_projection.py '
             "--catalog dbt_project/target/catalog-prod/catalog.json "
             "--selected /tmp/mr-selected-models.txt "
             "--selected-catalog dbt_project/target/catalog-mr/catalog.json "
             "--behind /tmp/prod-behind.txt")
    build_at = next(i for i, ln in enumerate(lines) if ln.startswith("dbt build "))
    selected = [ln for ln in lines if ln.endswith("> /tmp/mr-selected-models.txt")]
    assert len(selected) == 1 and selected[0].startswith("dbt -q ls "), selected
    assert _selection(selected[0]) == _selection(lines[build_at]), (
        "the models judged must be the ones the build selected: the `dbt ls` and the `dbt build` "
        f"select differently.\n  ls:    {selected[0]}\n  build: {lines[build_at]}"
    )
    assert "--resource-type model" in selected[0] and "--state /tmp/main-state" in selected[0]
    docs_at = [lines.index(d) for d in docs]
    assert build_at < lines.index(selected[0]) < docs_at[0] < docs_at[1] < lines.index(check), (
        "the selection list and both catalogues follow the build, and the check follows them"
    )


def test_the_mr_build_builds_what_it_reads_that_prod_holds_behind_main() -> None:
    """Prod is built only at night, so a model main changed since is built here when this build reads it."""
    lines = [" ".join(line.split()) for line in _script_lines_by_job(_ci_config())["data:build:mr"]]

    def at(text: str) -> int:
        found = [i for i, ln in enumerate(lines) if text in ln]
        assert len(found) == 1, f"expected one data:build:mr line with {text!r}, saw {len(found)}"
        return found[0]

    stale = at("STALE_PROD_MODELS=$(python scripts/stale_prod_nodes.py /tmp/main-state/manifest.json)")
    commit = at('python scripts/stale_prod_nodes.py commit /tmp/main-state/manifest.json "$MR_TARGET_SHA"')
    split = at("set -- $PROD_BUILT")
    settings = at('git diff --quiet "$PROD_SHA" "$MR_TARGET_SHA"')
    src = at('git worktree add --detach /tmp/prod-src "$PROD_SHA"')
    parse = at("dbt parse --target prod --target-path /tmp/prod-state")
    built = at("> /tmp/mr-build.txt")
    behind = at("> /tmp/prod-behind.txt")
    reads = at("python scripts/stale_prod_nodes.py reads")
    build = next(i for i, ln in enumerate(lines) if ln.startswith("dbt build "))
    assert stale < commit < split < settings < src < parse < built < behind < reads < build, (
        "the prod-behind steps must name prod's commit, parse it, list what this build selects and "
        "what is behind main, then intersect, all before the dbt build"
    )
    assert _selection(lines[built]) == "state:modified+ $CHANGED_SEEDS $STALE_PROD_MODELS"
    assert "--state /tmp/main-state" in lines[built]
    assert _selection(lines[build]) == "state:modified+ $CHANGED_SEEDS $STALE_PROD_MODELS $PROD_BEHIND_READ"
    assert "--select state:modified+ $NOT_BUILT_BY_PROD " in lines[behind]
    assert "--state /tmp/prod-state" in lines[behind]
    assert "dbt_project/target/manifest.json /tmp/mr-build.txt /tmp/prod-behind.txt" in lines[reads]
    assert lines[reads].endswith("|| exit 1") and lines[commit].endswith("|| exit 1"), (
        "an unresolved prod build must stop the job, not leave an empty selection"
    )


def test_the_nightly_judges_every_model_after_its_build() -> None:
    """The full projection check, every model against prod, runs in the nightly after the build."""
    lines = [" ".join(line.split()) for line in _script_lines_by_job(_ci_config())["data:nightly"]]
    build = lines.index("dbt build --target prod")
    docs = lines.index("dbt docs generate --no-compile --target prod")
    check = lines.index("python scripts/check_yml_vs_projection.py --catalog dbt_project/target/catalog.json")
    assert build < docs < check
    assert _ci_config()["data:build:mr"]["artifacts"]["paths"] == [
        "dbt_project/target/catalog-prod/catalog.json", "dbt_project/target/catalog-mr/catalog.json",
    ]


def test_the_merge_request_data_gate_runs_once_by_hand_and_blocks_the_merge() -> None:
    """The MR data build starts when the gate is started, and the pipeline is blocked until then."""
    config = _ci_config()
    gate = next(r for r in config["data:wait-prod-build"]["rules"] if "changes" in r)
    assert gate.get("when") == "manual" and gate.get("allow_failure") is False, (
        "data:wait-prod-build's merge request rule must be `when: manual` with `allow_failure: false`: "
        "without the first every push runs a billed build, without the second the pipeline is green and "
        f"mergeable with no data build. Rule: {gate}"
    )
    build = config["data:build:mr"]
    assert build["needs"] == ["data:wait-prod-build"], build["needs"]
    rule = next(r for r in build["rules"] if "changes" in r)
    assert rule.get("when", "on_success") == "on_success" and not rule.get("allow_failure"), (
        f"data:build:mr must follow the gate it needs and fail the pipeline when red. Rule: {rule}"
    )
    assert not build.get("allow_failure"), "data:build:mr may not fail without failing the pipeline"


def test_scratch_datasets_are_deleted_only_by_the_cleanup_job_on_main() -> None:
    config = _ci_config()
    jobs = _script_lines_by_job(config)
    runners = sorted(j for j, lines in jobs.items() if any("drop_merged_mr_datasets.py" in ln for ln in lines))
    assert runners == ["data:drop-merged-mr-datasets"], runners
    job = config["data:drop-merged-mr-datasets"]
    assert job["rules"] == [
        {"if": '$CI_PIPELINE_SOURCE == "schedule"', "when": "never"},
        {"if": '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH && $CI_PIPELINE_SOURCE == "push"'},
    ], f"the dataset cleanup must run on a push to main and nowhere else: {job['rules']}"
    assert job["variables"]["GIT_DEPTH"] == 0, "a shallow clone names only the latest merges"
    deleters = [
        f"{j}: {ln.strip()}" for j, lines in jobs.items() for ln in lines if re.search(r"\bbq\s+rm\b|delete_dataset", ln)
    ]
    assert deleters == [], f"a job deletes BigQuery objects outside the cleanup script: {deleters}"


SELECTORS_FILE = ROOT / "dbt_project" / "selectors.yml"


def _selector_paths(criteria: list) -> set[str]:
    return {c["value"] for c in criteria if isinstance(c, dict) and c.get("method") == "path"}


def test_the_staging_stage_excludes_every_layer_the_downstream_stage_builds() -> None:
    """A test joins a stage when any parent does, so the staging stage excludes later layers."""
    selectors = {
        s["name"]: s["definition"]
        for s in yaml.safe_load(SELECTORS_FILE.read_text(encoding="utf-8"))["selectors"]
    }
    downstream = _selector_paths(selectors["downstream"].get("union", []))
    staging = selectors["staging"].get("union", [selectors["staging"]])
    excluded = set().union(*(_selector_paths(c["exclude"]) for c in staging if "exclude" in c))
    assert "models/1_staging" in _selector_paths(staging)
    assert downstream, "the downstream selector builds no path"
    assert downstream <= excluded, (
        f"the staging selector does not exclude {sorted(downstream - excluded)}: a test reading one of "
        "those layers and a staging model would run in the staging stage against the previous build's table"
    )


def _mr_line(prefix: str) -> str:
    lines = [" ".join(line.split()) for line in _script_lines_by_job(_ci_config())["data:build:mr"]]
    found = [ln for ln in lines if ln.startswith(prefix)]
    assert len(found) == 1, f"expected one data:build:mr line starting {prefix!r}, saw {len(found)}"
    return found[0]


def _bash(line: str, cwd: pathlib.Path, **env: str) -> subprocess.CompletedProcess:
    return subprocess.run([shutil.which("bash"), "-c", line], cwd=cwd, env={**os.environ, **env},
                          capture_output=True, text=True, timeout=60)


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash to run the CI line")
@pytest.mark.parametrize("built, sha, not_built", [
    ("a" * 40 + " fct_c+ fct_d+", "a" * 40, "fct_c+ fct_d+"),
    ("a" * 40, "a" * 40, ""),
])
def test_the_commit_output_splits_into_the_sha_and_the_models_prod_did_not_build(tmp_path, built, sha, not_built):
    line = _mr_line("set -- $PROD_BUILT")
    proc = _bash(line + ' && printf "%s|%s" "$PROD_SHA" "$NOT_BUILT_BY_PROD"', tmp_path, PROD_BUILT=built)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == f"{sha}|{not_built}"


def _git(cwd: pathlib.Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def _settings_repo(tmp_path: pathlib.Path, changed: str | None) -> tuple[pathlib.Path, str, str]:
    repo = tmp_path / "repo"
    (repo / "dbt_project" / "models").mkdir(parents=True)
    _git(repo, "init", "-q")
    for name in ("dbt_project.yml", "packages.yml"):
        (repo / "dbt_project" / name).write_text("a: 1\n", encoding="utf-8")
    (repo / "dbt_project" / "models" / "m.sql").write_text("select 1\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "prod")
    prod = _git(repo, "rev-parse", "HEAD")
    (repo / "dbt_project" / (changed or "models/m.sql")).write_text("a: 2\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "main")
    return repo, prod, _git(repo, "rev-parse", "HEAD")


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash to run the CI line")
@pytest.mark.parametrize("changed", ["dbt_project.yml", "packages.yml"])
def test_a_dbt_settings_change_since_prod_stops_the_merge_request_build(tmp_path, changed):
    """dbt's state comparison misses a vars or packages change, so no behind list can be trusted."""
    repo, prod, target = _settings_repo(tmp_path, changed)
    proc = _bash(_mr_line('git diff --quiet "$PROD_SHA" "$MR_TARGET_SHA"'), repo, PROD_SHA=prod, MR_TARGET_SHA=target)
    assert proc.returncode == 1
    assert "dbt settings changed since prod's last build; re-run after the next building nightly" in proc.stdout


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash to run the CI line")
def test_a_model_change_since_prod_passes_the_settings_check(tmp_path):
    repo, prod, target = _settings_repo(tmp_path, None)
    proc = _bash(_mr_line('git diff --quiet "$PROD_SHA" "$MR_TARGET_SHA"'), repo, PROD_SHA=prod, MR_TARGET_SHA=target)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def _tracked_texts(*pathspecs: str) -> dict[str, str]:
    names = _git(ROOT, "ls-files", "--", *pathspecs).splitlines()
    assert names, f"git lists no file for {pathspecs}"
    return {name: (ROOT / name).read_text(encoding="utf-8") for name in names}


def test_the_selectors_header_names_every_document_that_says_to_run_a_selector() -> None:
    docs = _tracked_texts("*.md", ":!.github", ":!.claude/task")
    runners = {name for name, text in docs.items() if re.search(r"\bdbt\b.*--selector ", text)}
    header = SELECTORS_FILE.read_text(encoding="utf-8").splitlines()[0]
    assert header.startswith("#"), "selectors.yml does not open with the comment that names its readers"
    assert set(re.findall(r"[\w./-]+\.md", header)) == runners


def test_no_dbt_project_file_names_a_retired_job_or_a_dq_selector_run() -> None:
    """The nightly's `dbt build` names no selector, and CI has no job that builds prod after a merge."""
    retired = re.compile(r"data:build:main|dbt-scheduled|ci-data-build|dq selector")
    hits = [
        f"{name}:{number}: {line.strip()[:120]}"
        for name, text in _tracked_texts("dbt_project").items()
        if not name.endswith(".csv")
        for number, line in enumerate(text.splitlines(), 1)
        if retired.search(line)
    ]
    assert hits == []
