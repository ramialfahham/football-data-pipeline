"""scripts/stale_prod_nodes.py — the prod models a cut-short prod build left older than their inputs."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("stale_prod_nodes", REPO_ROOT / "scripts" / "stale_prod_nodes.py")
stale_prod_nodes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stale_prod_nodes)

PROJECT = "proj"


def _model(name: str, schema: str, parents: list[str], materialized: str = "table") -> dict:
    return {
        "resource_type": "model",
        "name": name,
        "schema": schema,
        "database": PROJECT,
        "config": {"materialized": materialized},
        "depends_on": {"nodes": parents},
    }


def _manifest() -> dict:
    return {
        "nodes": {
            "seed.s": {"resource_type": "seed", "name": "s", "depends_on": {"nodes": []}},
            "model.a": _model("a", "staging", ["seed.s", "source.raw"]),
            "model.v": _model("v", "staging", ["model.a"], materialized="view"),
            "model.b": _model("b", "core", ["model.v"]),
            "model.c": _model("c", "marts", ["model.b"]),
            "model.d": _model("d", "marts", ["seed.s"]),
        }
    }


def _times(a: int, b: int, c: int, d: int = 10) -> dict:
    return {("staging", "a"): a, ("staging", "v"): 1, ("core", "b"): b, ("marts", "c"): c, ("marts", "d"): d}


def test_a_whole_build_has_no_stale_model():
    assert stale_prod_nodes.stale_models(_manifest(), _times(a=100, b=110, c=120)) == []


def test_models_skipped_after_an_upstream_rebuild_are_stale():
    assert stale_prod_nodes.stale_models(_manifest(), _times(a=200, b=110, c=120)) == ["b"]
    assert stale_prod_nodes.stale_models(_manifest(), _times(a=200, b=110, c=105)) == ["b", "c"]


def test_a_view_is_looked_through_to_its_table_parents():
    times = _times(a=100, b=110, c=120)
    times[("staging", "v")] = 999
    assert stale_prod_nodes.stale_models(_manifest(), times) == []


def test_a_seed_never_makes_a_model_stale():
    times = _times(a=100, b=110, c=120)
    times[("staging", "s")] = 999
    assert stale_prod_nodes.stale_models(_manifest(), times) == []


def test_a_model_missing_from_the_warehouse_is_stale():
    times = _times(a=100, b=110, c=120)
    del times[("core", "b")]
    assert stale_prod_nodes.stale_models(_manifest(), times) == ["b"]


def test_a_view_is_never_itself_listed():
    times = _times(a=100, b=110, c=120)
    del times[("staging", "v")]
    assert stale_prod_nodes.stale_models(_manifest(), times) == []


def test_an_alias_names_the_relation():
    manifest = _manifest()
    manifest["nodes"]["model.b"]["alias"] = "b_table"
    times = _times(a=100, b=0, c=120)
    times[("core", "b_table")] = 110
    assert stale_prod_nodes.stale_models(manifest, times) == []


def _client(rows):
    client = SimpleNamespace()
    client.query = lambda sql: SimpleNamespace(result=lambda: rows, sql=sql)
    return client


def test_last_modified_reads_the_metadata_of_each_dataset_once():
    seen = []
    rows = [SimpleNamespace(dataset="core", table_id="b", last_modified_time="110")]

    def query(sql):
        seen.append(sql)
        return SimpleNamespace(result=lambda: rows)

    client = SimpleNamespace(query=query)
    assert stale_prod_nodes.last_modified(client, _manifest()) == {("core", "b"): 110}
    assert len(seen) == 1
    for dataset in ("staging", "core", "marts"):
        assert f"`proj.{dataset}.__TABLES__`" in seen[0]


def test_a_schema_that_is_not_an_identifier_is_refused():
    manifest = _manifest()
    manifest["nodes"]["model.b"]["schema"] = "core`; drop"
    with pytest.raises(ValueError):
        stale_prod_nodes.last_modified(_client([]), manifest)


def test_main_prints_one_selection_line(tmp_path, monkeypatch, capsys):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(_manifest()), encoding="utf-8")
    monkeypatch.setattr(stale_prod_nodes, "last_modified", lambda client, manifest: _times(a=200, b=110, c=105))
    monkeypatch.setattr(stale_prod_nodes.bigquery, "Client", lambda project: object())
    assert stale_prod_nodes.main(["stale_prod_nodes.py", str(path)]) == 0
    out = capsys.readouterr()
    assert out.out == "b+ c+\n"
    assert "2 stale prod model(s): b, c" in out.err


def test_main_prints_an_empty_selection_when_nothing_is_stale(tmp_path, monkeypatch, capsys):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(_manifest()), encoding="utf-8")
    monkeypatch.setattr(stale_prod_nodes, "last_modified", lambda client, manifest: _times(a=100, b=110, c=120))
    monkeypatch.setattr(stale_prod_nodes.bigquery, "Client", lambda project: object())
    assert stale_prod_nodes.main(["stale_prod_nodes.py", str(path)]) == 0
    assert capsys.readouterr().out == "\n"


pbn = stale_prod_nodes
SHA_A = "a" * 40
SHA_B = "b" * 40
TARGET = "f" * 40
DIGEST = "sha256:" + "9" * 64
IMAGE = f"europe-west1-docker.pkg.dev/football-data-pipeline-gcp/cloud-run-source-deploy/fdp-nightly@{DIGEST}"


def _execution(name: str, start: str, end: str | None, image: str = IMAGE) -> dict:
    found = {"name": f"jobs/fdp-nightly/executions/{name}", "startTime": start,
             "template": {"containers": [{"image": image}]}}
    if end:
        found["completionTime"] = end
    return found


EXECUTIONS = [
    _execution("today", "2026-11-28T04:01:43.256275Z", "2026-11-28T04:20:00.123456789Z"),
    _execution("yesterday", "2026-11-27T04:00:10Z", "2026-11-27T05:29:54Z"),
]


def test_the_execution_whose_window_holds_the_newest_table_built_prod():
    inside_yesterday = pbn._ms("2026-11-27T05:00:00Z")
    assert pbn.building_execution(EXECUTIONS, inside_yesterday)["name"].endswith("yesterday")
    inside_today = pbn._ms("2026-11-28T04:10:00Z")
    assert pbn.building_execution(EXECUTIONS, inside_today)["name"].endswith("today")


def test_a_table_written_outside_every_execution_places_nothing():
    """A quiet night writes no table, so a table from 06:00 came from something else."""
    assert pbn.building_execution(EXECUTIONS, pbn._ms("2026-11-28T06:00:00Z")) is None


def test_a_running_execution_holds_any_later_table():
    running = [_execution("now", "2026-11-28T04:00:00Z", None)]
    assert pbn.building_execution(running, pbn._ms("2026-11-28T09:00:00Z"))["name"].endswith("now")


def test_nanosecond_stamps_parse():
    assert pbn._ms("2026-11-28T04:20:00.123456789Z") == pbn._ms("2026-11-28T04:20:00.123456Z")


def test_table_models_the_run_did_not_build_are_behind():
    tables = {"fct_a": ("core", "fct_a"), "fct_b": ("core", "fct_b"), "fct_new": ("core", "fct_new")}
    modified = {("core", "fct_a"): 2_000, ("core", "fct_b"): 500}
    assert pbn.not_built(tables, modified, since_ms=1_000) == ["fct_b", "fct_new"]


def test_views_and_ephemeral_models_are_not_tables():
    manifest = {"nodes": {
        "model.p.t": {"resource_type": "model", "name": "t", "schema": "core", "config": {"materialized": "table"}},
        "model.p.v": {"resource_type": "model", "name": "v", "schema": "core", "config": {"materialized": "view"}},
        "seed.p.s": {"resource_type": "seed", "name": "s", "schema": "dbt_analytics", "config": {}},
    }}
    assert pbn.table_models(manifest) == {"t": ("core", "t")}


def test_the_image_digest_and_a_tagged_reference_both_parse():
    assert pbn.image_parts(IMAGE)["digest"] == DIGEST
    tagged = pbn.image_parts(IMAGE.replace(f"@{DIGEST}", f":{SHA_A}"))
    assert tagged["tag"] == SHA_A and tagged["repo"] == "cloud-run-source-deploy"
    with pytest.raises(pbn.Unresolved):
        pbn.image_parts("gcr.io/other/fdp-nightly:latest")


def test_the_commit_is_the_one_tag_in_the_target_history():
    history = {SHA_A}
    assert pbn.ancestor_commit(["latest", SHA_A, SHA_B], "t", lambda c, t: c in history) == SHA_A


@pytest.mark.parametrize("tags", [[], ["latest"], [SHA_A, SHA_B]])
def test_no_commit_or_two_commits_is_unresolved(tags):
    with pytest.raises(pbn.Unresolved):
        pbn.ancestor_commit(tags, "t", lambda c, t: True)


def test_an_untagged_digest_names_the_image_rebuild_and_the_runbook():
    with pytest.raises(pbn.Unresolved, match="re-run of build:nightly-image.*docs/operations_guide.md"):
        pbn.ancestor_commit(["latest"], "t", lambda c, t: True)


class _Response:
    def __init__(self, body: dict):
        self._body = body

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return self._body


class _Session:
    """Cloud Run's executions list in two pages, and one Artifact Registry image record."""

    def __init__(self, executions: list[dict], tags: list[str]):
        self.pages = [{"executions": executions[:1], "nextPageToken": "p2"}, {"executions": executions[1:]}]
        self.tags = tags
        self.image_urls: list[str] = []

    def get(self, url, params=None, timeout=None):
        if url == pbn.EXECUTIONS_URL:
            return _Response(self.pages[1] if (params or {}).get("pageToken") == "p2" else self.pages[0])
        self.image_urls.append(url)
        return _Response({"tags": self.tags})


def _commit_case(monkeypatch, tmp_path, executions: list[dict], times: dict, tags: list[str]) -> tuple[str, _Session]:
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(_manifest()), encoding="utf-8")
    session = _Session(executions, tags)
    monkeypatch.setattr(pbn, "last_modified", lambda client, manifest: times)
    monkeypatch.setattr(pbn.bigquery, "Client", lambda project: object())
    monkeypatch.setattr(pbn, "_session", lambda: session)
    monkeypatch.setattr(pbn, "_git_is_ancestor", lambda commit, target: commit == SHA_A and target == TARGET)
    return str(path), session


def test_the_commit_command_prints_the_commit_and_every_table_model_the_run_did_not_build(
    tmp_path, monkeypatch, capsys
):
    """a is prod's newest table, inside today's run; b was written after the run started, so it was
    built; c is from yesterday and d is missing, so neither was built by today's run."""
    executions = [
        _execution("yesterday", "2026-11-27T04:00:00Z", "2026-11-27T05:00:00Z", IMAGE.replace(f"@{DIGEST}", f":{SHA_B}")),
        _execution("today", "2026-11-28T04:00:00Z", "2026-11-28T05:00:00Z"),
    ]
    times = {
        ("staging", "a"): pbn._ms("2026-11-28T04:30:00Z"),
        ("core", "b"): pbn._ms("2026-11-28T04:10:00Z"),
        ("marts", "c"): pbn._ms("2026-11-27T04:30:00Z"),
    }
    path, session = _commit_case(monkeypatch, tmp_path, executions, times, ["latest", SHA_A])
    assert pbn.main(["stale_prod_nodes.py", "commit", path, TARGET]) == 0
    out = capsys.readouterr()
    assert out.out == f"{SHA_A} c+ d+\n"
    assert session.image_urls == [
        pbn.ARTIFACTS_URL + "projects/football-data-pipeline-gcp/locations/europe-west1/repositories/"
        f"cloud-run-source-deploy/dockerImages/fdp-nightly@{DIGEST}"
    ]
    assert "built from " + SHA_A + " by today; 2 table model(s) not built by it: c, d" in out.err


def test_a_tagged_execution_image_names_its_commit_without_a_registry_call(tmp_path, monkeypatch, capsys):
    """deploy:nightly-image points the job at `fdp-nightly:<sha>`, so an execution can carry the tag form."""
    tagged = IMAGE.replace(f"@{DIGEST}", f":{SHA_A}")
    executions = [_execution("today", "2026-11-28T04:00:00Z", "2026-11-28T05:00:00Z", tagged)]
    times = {
        ("staging", "a"): pbn._ms("2026-11-28T04:30:00Z"),
        ("core", "b"): pbn._ms("2026-11-28T04:10:00Z"),
        ("marts", "c"): pbn._ms("2026-11-28T04:20:00Z"),
        ("marts", "d"): pbn._ms("2026-11-27T04:20:00Z"),
    }
    path, session = _commit_case(monkeypatch, tmp_path, executions, times, [])
    assert pbn.main(["stale_prod_nodes.py", "commit", path, TARGET]) == 0
    assert capsys.readouterr().out == f"{SHA_A} d+\n"
    assert session.image_urls == []


def test_the_commit_command_fails_when_prod_holds_no_table_model(tmp_path, monkeypatch, capsys):
    path, _ = _commit_case(monkeypatch, tmp_path, EXECUTIONS, {}, [SHA_A])
    assert pbn.main(["stale_prod_nodes.py", "commit", path, TARGET]) == 1
    assert "prod holds none of the manifest's table models" in capsys.readouterr().err


def test_the_commit_command_fails_when_no_nightly_run_wrote_prod(tmp_path, monkeypatch, capsys):
    executions = [_execution("today", "2026-11-28T04:00:00Z", "2026-11-28T05:00:00Z")]
    times = {("staging", "a"): pbn._ms("2026-11-28T09:00:00Z")}
    path, _ = _commit_case(monkeypatch, tmp_path, executions, times, [SHA_A])
    assert pbn.main(["stale_prod_nodes.py", "commit", path, TARGET]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "inside no fdp-nightly execution" in captured.err and "data:nightly" in captured.err


def _ancestry_repo(tmp_path) -> tuple[str, str, str]:
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    shas = []
    for name in ("first", "second"):
        (tmp_path / name).write_text(name, encoding="utf-8")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", name)
        shas.append(git("rev-parse", "HEAD"))
    git("checkout", "-q", "--orphan", "other")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "other")
    return shas[0], shas[1], git("rev-parse", "HEAD")


def test_git_ancestry_is_read_from_the_exit_code(tmp_path, monkeypatch):
    first, second, other = _ancestry_repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert pbn._git_is_ancestor(first, second) is True
    assert pbn._git_is_ancestor(other, second) is False
    with pytest.raises(pbn.Unresolved, match="git cannot compare"):
        pbn._git_is_ancestor("f" * 40, second)


@pytest.mark.parametrize("argv", [["x"], ["x", "commit"], ["x", "commit", "m.json"]])
def test_a_malformed_call_prints_the_usage(argv, capsys):
    assert pbn.main(argv) == 2
    assert "commit <manifest> <target-sha>" in capsys.readouterr().err




def _graph_manifest(edges: dict[str, list[str]], kinds: dict[str, str] | None = None) -> dict:
    kinds = kinds or {}
    uid = {n: f"{kinds.get(n, 'model')}.p.{n}" for n in edges}
    return {
        "nodes": {uid[n]: {"name": n, "resource_type": kinds.get(n, "model")} for n in edges},
        "parent_map": {uid[n]: [uid[p] for p in parents] for n, parents in edges.items()},
    }


# seed_s -> a -> b -> c (the merge request's model); x -> d, a child of c; y stands alone.
GRAPH = {"seed_s": [], "a": ["seed_s"], "b": ["a"], "c": ["b"], "x": [], "d": ["c", "x"], "y": []}


def test_a_build_reads_every_behind_ancestor_and_the_path_to_it():
    manifest = _graph_manifest(GRAPH, {"seed_s": "seed"})
    behind = {"a", "b", "c", "d", "x", "y", "seed_s"}
    assert pbn.reads(manifest, built={"c", "d"}, behind=behind) == ["a", "b", "seed_s", "x"]


def test_a_test_on_the_build_and_a_rebuilt_descendant_read_their_behind_parents_too():
    # c is built; test t reads c and z; b is behind and rebuilt, so its child e is built and reads w.
    edges = {"z": [], "w": [], "b": [], "c": ["b"], "e": ["b", "w"], "t": ["c", "z"]}
    manifest = _graph_manifest(edges, {"t": "test"})
    assert pbn.reads(manifest, built={"c"}, behind={"b", "z", "w"}) == ["b", "w", "z"]


def test_a_build_that_reads_nothing_behind_adds_nothing():
    assert pbn.reads(_graph_manifest(GRAPH), built={"c", "d"}, behind={"y"}) == []
    assert pbn.reads(_graph_manifest(GRAPH), built=set(), behind={"a"}) == []


def test_two_nodes_with_one_name_are_unresolved():
    manifest = _graph_manifest({"a": [], "b": ["a"]})
    manifest["nodes"]["seed.p.a"] = {"name": "a", "resource_type": "seed"}
    with pytest.raises(pbn.Unresolved, match="two nodes are named 'a'"):
        pbn.reads(manifest, built={"b"}, behind={"a"})


@pytest.mark.parametrize("argv", [["x", "reads"], ["x", "reads", "m", "built"]])
def test_a_malformed_reads_call_prints_the_usage(argv, capsys):
    assert pbn.main(argv) == 2
    assert "reads <manifest> <built> <behind>" in capsys.readouterr().err


def test_a_name_the_manifest_lacks_is_unresolved():
    with pytest.raises(pbn.Unresolved):
        pbn.reads(_graph_manifest(GRAPH), built={"c"}, behind={"gone"})


def test_the_reads_command_prints_one_line_that_selects_each_node_with_its_descendants(tmp_path, capsys):
    (tmp_path / "m.json").write_text(json.dumps(_graph_manifest(GRAPH)), encoding="utf-8")
    (tmp_path / "built.txt").write_text("c\nd\n", encoding="utf-8")
    (tmp_path / "behind.txt").write_text("a\ny\n", encoding="utf-8")
    argv = ["x", "reads", str(tmp_path / "m.json"), str(tmp_path / "built.txt"), str(tmp_path / "behind.txt")]
    assert pbn.main(argv) == 0
    assert capsys.readouterr().out == "a+\n"


def test_an_unresolved_reads_command_fails_the_job(tmp_path):
    (tmp_path / "m.json").write_text(json.dumps(_graph_manifest(GRAPH)), encoding="utf-8")
    (tmp_path / "built.txt").write_text("c\n", encoding="utf-8")
    (tmp_path / "behind.txt").write_text("gone\n", encoding="utf-8")
    argv = ["x", "reads", str(tmp_path / "m.json"), str(tmp_path / "built.txt"), str(tmp_path / "behind.txt")]
    assert pbn.main(argv) == 1


def test_a_test_the_build_selects_reads_its_behind_parent_though_no_parent_is_built():
    # The merge request changes only test t on f; f is behind main, so it is rebuilt with its child g.
    edges = {"f": [], "g": ["f"], "t": ["f"]}
    manifest = _graph_manifest(edges, {"t": "test"})
    assert pbn.reads(manifest, built={"test.p.t"}, behind={"f", "g"}) == ["f"]
    assert pbn.reads(manifest, built=set(), behind={"f", "g"}) == []


def test_the_built_file_takes_dbt_ls_json_lines(tmp_path, capsys):
    edges = {"f": [], "t": ["f"]}
    (tmp_path / "m.json").write_text(json.dumps(_graph_manifest(edges, {"t": "test"})), encoding="utf-8")
    (tmp_path / "built.txt").write_text('{"unique_id": "test.p.t"}\n', encoding="utf-8")
    (tmp_path / "behind.txt").write_text("f\n", encoding="utf-8")
    argv = ["x", "reads", str(tmp_path / "m.json"), str(tmp_path / "built.txt"), str(tmp_path / "behind.txt")]
    assert pbn.main(argv) == 0
    assert capsys.readouterr().out == "f+\n"
