"""Name the prod models a prod build left older than their inputs, so a merge request build rebuilds them.

A merge request build defers to prod for every model it does not build. When a prod build was cut
short (an errored node, and every node below it skipped, or an interrupted run), a prod model can be
older than a parent table, and a deferred read then meets a child that no longer matches its inputs.
A table model is stale when one of its parent tables was modified after it. Seeds and sources are
not compared; a view or an ephemeral model is passed through to its table parents.

Reads the prod manifest the job compiles and the last-modified times in BigQuery's `__TABLES__`
metadata (no table data is read). Prints a dbt selection, `<model>+` per stale model, on one line.

Only the nightly (the Cloud Run job fdp-nightly) builds prod, so after a merge prod keeps the
previous version of every model the merge changed until the next night that builds. A subcommand
names the commit prod was built from, so a merge request build compares against it:

`commit <manifest> <target-sha>` prints `<sha> [<model>+ ...]` on one line: the main commit prod's
models were built from, then the table models that run did not build. The newest last-modified time
among prod's table models falls inside one fdp-nightly execution, and that execution's image digest
carries the commit SHA as its tag (build:nightly-image pushes `fdp-nightly:<sha>`). A table model
older than the execution's start, or missing, was not built by it. Reads `__TABLES__` metadata, the
Cloud Run executions list and the Artifact Registry image record; no table data.

`reads <manifest> <built> <behind>` prints `<node>+` for each node in the <behind> file that is an
ancestor of a node in the <built> file or of a test on one, and not in it, on one line. A node it
adds is built with its descendants, so their ancestors and tests are searched again until nothing
is added: a rebuilt node is never tested against a deferred prod child older than it. <built> holds
every node the build selects, tests included, one unique id per line, as `dbt ls --output json
--output-keys unique_id` writes them; <behind> holds model and seed names, one per line, as
`dbt ls --output name` writes them. <manifest> is the merge request's own, so a model it adds is
seen with its parents. <behind> holds the nodes main changed since the commit prod was built from,
and those that build did not build.

Anything that cannot be resolved exits 1: a merge request is never tested against a prod model it
cannot place.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import bigquery

PASS_THROUGH = frozenset({"view", "ephemeral"})
IDENTIFIER = re.compile(r"^[A-Za-z0-9_-]+$")
GCP_PROJECT_ID = "football-data-pipeline-gcp"
REGION = "europe-west1"
JOB = "fdp-nightly"
EXECUTIONS_URL = (
    f"https://run.googleapis.com/v2/projects/{GCP_PROJECT_ID}/locations/{REGION}/jobs/{JOB}/executions"
)
ARTIFACTS_URL = "https://artifactregistry.googleapis.com/v1/"
IMAGE = re.compile(
    r"^(?P<location>[a-z0-9-]+)-docker\.pkg\.dev/(?P<project>[^/]+)/(?P<repo>[^/]+)/"
    r"(?P<name>[^@:]+)(?:@(?P<digest>sha256:[0-9a-f]{64})|:(?P<tag>[\w.-]+))$"
)
COMMIT = re.compile(r"^[0-9a-f]{40}$")
REQUEST_TIMEOUT_SECONDS = 30
MAX_PAGES = 20


class Unresolved(Exception):
    """Prod's build cannot be placed; the merge request build stops."""


def _models(manifest: dict) -> dict[str, dict]:
    return {uid: node for uid, node in manifest["nodes"].items() if node["resource_type"] == "model"}


def _relation(node: dict) -> tuple[str, str]:
    return node["schema"], node.get("alias") or node["name"]


def _table_parents(uid: str, models: dict[str, dict]) -> list[str]:
    """The table models a model reads, looking through views and ephemeral models."""
    found: list[str] = []
    for parent in models[uid]["depends_on"]["nodes"]:
        if parent not in models:
            continue
        if models[parent]["config"].get("materialized") in PASS_THROUGH:
            found.extend(_table_parents(parent, models))
        else:
            found.append(parent)
    return found


def stale_models(manifest: dict, modified: dict[tuple[str, str], int]) -> list[str]:
    """The names of the table models older than a parent table, or missing from the warehouse."""
    models = _models(manifest)
    stale = []
    for uid, node in models.items():
        if node["config"].get("materialized") in PASS_THROUGH:
            continue
        own = modified.get(_relation(node))
        if own is None:
            stale.append(node["name"])
            continue
        parents = (modified.get(_relation(models[p])) for p in _table_parents(uid, models))
        if any(p is not None and p > own for p in parents):
            stale.append(node["name"])
    return sorted(stale)


def last_modified(client: bigquery.Client, manifest: dict) -> dict[tuple[str, str], int]:
    """Last-modified milliseconds of every table in the datasets the manifest's models live in."""
    datasets = sorted({(n["database"], n["schema"]) for n in _models(manifest).values()})
    for part in (p for d in datasets for p in d):
        if not IDENTIFIER.match(part):
            raise ValueError(f"not a project or dataset identifier: {part!r}")
    sql = " union all ".join(
        f"select '{schema}' as dataset, table_id, last_modified_time from `{database}.{schema}.__TABLES__`"
        for database, schema in datasets
    )
    return {(r.dataset, r.table_id): int(r.last_modified_time) for r in client.query(sql).result()}


def _ms(stamp: str) -> int:
    """RFC 3339 (nanoseconds and a trailing Z allowed) to epoch milliseconds."""
    stamp = re.sub(r"(\.\d{6})\d+", r"\1", stamp).replace("Z", "+00:00")
    return int(datetime.fromisoformat(stamp).astimezone(timezone.utc).timestamp() * 1000)


def table_models(manifest: dict) -> dict[str, tuple[str, str]]:
    """Model name -> (dataset, table) for every model that is a table in the warehouse."""
    return {
        node["name"]: _relation(node)
        for node in _models(manifest).values()
        if node["config"].get("materialized") not in PASS_THROUGH
    }


def building_execution(executions: list[dict], newest_ms: int) -> dict | None:
    """The execution running when prod's newest table was written, the latest-started if several."""
    holding = [
        e for e in executions
        if e.get("startTime") and _ms(e["startTime"]) <= newest_ms
        and (not e.get("completionTime") or newest_ms <= _ms(e["completionTime"]))
    ]
    return max(holding, key=lambda e: _ms(e["startTime"]), default=None)


def not_built(tables: dict[str, tuple[str, str]], modified: dict[tuple[str, str], int], since_ms: int) -> list[str]:
    """The table models missing from prod or last written before `since_ms`."""
    return sorted(name for name, rel in tables.items() if modified.get(rel, -1) < since_ms)


def image_parts(uri: str) -> dict[str, str]:
    match = IMAGE.match(uri)
    if not match:
        raise Unresolved(f"not an Artifact Registry image reference: {uri}")
    return match.groupdict()


def ancestor_commit(tags: list[str], target_sha: str, is_ancestor) -> str:
    """The one tag that is a commit in the target commit's history."""
    found = sorted({t for t in tags if COMMIT.match(t) and is_ancestor(t, target_sha)})
    if not found:
        raise Unresolved(
            f"the image's tags {tags} name no commit in {target_sha}'s history. A re-run of "
            "build:nightly-image moves the commit tag to a new digest and leaves the one prod was "
            "built from untagged; data:build:mr fails until the next fdp-nightly night that builds. "
            "See docs/operations_guide.md"
        )
    if len(found) > 1:
        raise Unresolved(f"the image's tags {tags} name {len(found)} commits in {target_sha}'s history, not one")
    return found[0]


def _git_is_ancestor(commit: str, target: str) -> bool:
    result = subprocess.run(["git", "merge-base", "--is-ancestor", commit, target], capture_output=True)
    if result.returncode not in (0, 1):
        raise Unresolved(f"git cannot compare {commit} with {target}: {result.stderr.decode().strip()}")
    return result.returncode == 0


def _session():
    import google.auth
    from google.auth.transport.requests import AuthorizedSession

    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    return AuthorizedSession(credentials)


def _executions(session) -> list[dict]:
    found: list[dict] = []
    params = {"pageSize": 50}
    for _ in range(MAX_PAGES):
        response = session.get(EXECUTIONS_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        body = response.json()
        found.extend(body.get("executions", []))
        if not body.get("nextPageToken"):
            break
        params = {"pageSize": 50, "pageToken": body["nextPageToken"]}
    return found


def _image_tags(session, parts: dict[str, str]) -> list[str]:
    if parts["tag"]:
        return [parts["tag"]]
    name = (f"projects/{parts['project']}/locations/{parts['location']}/repositories/{parts['repo']}"
            f"/dockerImages/{parts['name'].replace('/', '%2F')}@{parts['digest']}")
    response = session.get(ARTIFACTS_URL + name, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json().get("tags", [])


def _closure(start: set[str], edges: dict[str, list[str]]) -> set[str]:
    seen: set[str] = set()
    stack = list(start)
    while stack:
        for nxt in edges.get(stack.pop(), []):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


def reads(manifest: dict, built: set[str], behind: set[str]) -> list[str]:
    """Names in `behind` that the build reads, excluding what it builds already.

    `built` holds unique ids or names; a test in it is searched like a test on a built node.

    The build reads the ancestors of what it builds and of every test on it, and it also builds
    what lies below each behind node it reads, so the search repeats until it adds nothing.
    """
    names = {uid: node["name"] for uid, node in manifest["nodes"].items()}
    by_name: dict[str, str] = {}
    for uid, name in names.items():
        if manifest["nodes"][uid]["resource_type"] in ("model", "seed", "snapshot"):
            if name in by_name:
                raise Unresolved(f"two nodes are named {name!r}; a selection by name is ambiguous")
            by_name[name] = uid
    unknown = sorted({b for b in built if b not in names and b not in by_name} | (behind - by_name.keys()))
    if unknown:
        raise Unresolved(f"not in the manifest: {', '.join(unknown[:5])}")
    parents = manifest["parent_map"]
    children: dict[str, list[str]] = {}
    for uid, ups in parents.items():
        for up in ups:
            children.setdefault(up, []).append(uid)
    tests = {uid for uid in names if uid.split(".")[0] == "test"}
    behind_uids = {by_name[n] for n in behind}
    selected = {b if b in names else by_name[b] for b in built}
    building = selected - tests
    selected_tests = selected & tests
    added: set[str] = set()
    while True:
        tested = selected_tests | {t for t in tests if building & set(parents.get(t, []))}
        found = (_closure(building | tested, parents) & behind_uids) - building - added
        if not found:
            break
        added |= found
        building |= found | (_closure(found, children) - tests)
    return sorted(names[uid] for uid in added - selected)


def _names(path: str) -> set[str]:
    """One entry per line: a name, or the `unique_id` of a `dbt ls --output json` line."""
    lines = (line.strip() for line in Path(path).read_text(encoding="utf-8").splitlines())
    return {json.loads(line)["unique_id"] if line.startswith("{") else line for line in lines if line}


def _commit(manifest_path: str, target_sha: str) -> str:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    tables = table_models(manifest)
    project = next(iter(_models(manifest).values()))["database"]
    modified = last_modified(bigquery.Client(project=project), manifest)
    stamps = [modified[rel] for rel in tables.values() if rel in modified]
    if not stamps:
        raise Unresolved("prod holds none of the manifest's table models")
    newest = max(stamps)

    session = _session()
    execution = building_execution(_executions(session), newest)
    if execution is None:
        raise Unresolved(
            f"prod's newest table was written at {newest} ms, inside no {JOB} execution; "
            "something other than the nightly wrote prod (a manual GitLab data:nightly run does). "
            f"data:build:mr fails until the next {JOB} night that builds"
        )
    image = execution["template"]["containers"][0]["image"]
    sha = ancestor_commit(_image_tags(session, image_parts(image)), target_sha, _git_is_ancestor)
    behind = not_built(tables, modified, _ms(execution["startTime"]))
    print(f"prod was built from {sha} by {execution['name'].rsplit('/', 1)[-1]}; "
          f"{len(behind)} table model(s) not built by it: {', '.join(behind) or 'none'}", file=sys.stderr)
    return " ".join([sha, *(f"{name}+" for name in behind)])


def _stale(manifest_path: str) -> int:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    project = next(iter(_models(manifest).values()))["database"]
    stale = stale_models(manifest, last_modified(bigquery.Client(project=project), manifest))
    print(f"{len(stale)} stale prod model(s): {', '.join(stale) or 'none'}", file=sys.stderr)
    print(" ".join(f"{name}+" for name in stale))
    return 0


def main(argv: list[str]) -> int:
    try:
        if len(argv) == 2 and argv[1] not in ("commit", "reads"):
            return _stale(argv[1])
        if len(argv) == 4 and argv[1] == "commit":
            print(_commit(argv[2], argv[3]))
            return 0
        if len(argv) == 5 and argv[1] == "reads":
            manifest = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
            behind = _names(argv[4])
            found = reads(manifest, _names(argv[3]), behind)
            print(f"{len(behind)} node(s) behind main: {', '.join(sorted(behind)) or 'none'}", file=sys.stderr)
            print(f"{len(found)} of them this build reads and rebuilds: {', '.join(found) or 'none'}",
                  file=sys.stderr)
            print(" ".join(f"{name}+" for name in found))
            return 0
    except Unresolved as exc:
        print(f"stale_prod_nodes: {exc}", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
