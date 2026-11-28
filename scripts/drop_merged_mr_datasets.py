"""Delete the scratch datasets of merge requests that are merged.

    python scripts/drop_merged_mr_datasets.py [--dry-run]

`data:build:mr` writes `ci_mr<IID>_<SHA>` and its layer datasets. A dataset is deleted only when its
name is `ci_mr<IID>` or `ci_mr<IID>_<suffix>` and merge request <IID> is merged: the last line of
a first-parent commit of HEAD is GitLab's merge line `See merge request <project path>!<IID>`,
which only a merge into main writes. Every other dataset is kept, those of open and closed merge requests
included.

Reads the dataset list (metadata, no query) and the git history; run it on main.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

PROJECT = "football-data-pipeline-gcp"
PROJECT_PATH = os.environ.get("CI_PROJECT_PATH", "rami.al-fahham/football-data-pipeline")

SCRATCH_NAME = re.compile(r"ci_mr(?P<iid>[0-9]+)(?:_[A-Za-z0-9_]+)?")


def scratch_iid(name: str) -> int | None:
    """Return the merge request IID of a scratch dataset name, else None."""
    m = SCRATCH_NAME.fullmatch(name)
    return int(m["iid"]) if m else None


def merged_iids(log: str, project_path: str) -> set[int]:
    """Return the IIDs that `git log --format=%x00%B` output names in each commit's last line."""
    line = re.compile(rf"See merge request {re.escape(project_path)}!(?P<iid>[0-9]+)")
    iids: set[int] = set()
    for message in log.split("\x00"):
        lines = message.strip().splitlines()
        if lines and (m := line.fullmatch(lines[-1].strip())):
            iids.add(int(m["iid"]))
    return iids


def to_drop(datasets: list[str], merged: set[int]) -> list[str]:
    """Return the scratch datasets whose merge request is merged, sorted."""
    return sorted(n for n in datasets if (iid := scratch_iid(n)) is not None and iid in merged)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="list what would be deleted, delete nothing")
    args = parser.parse_args(argv)

    log = subprocess.run(
        ["git", "log", "--first-parent", "--format=%x00%B", "HEAD"], capture_output=True, text=True, check=True
    ).stdout
    merged = merged_iids(log, PROJECT_PATH)
    if not merged:
        sys.exit("no merge line found in the history of HEAD; is this a shallow clone of main?")

    from google.cloud import bigquery

    client = bigquery.Client(project=PROJECT)
    datasets = [d.dataset_id for d in client.list_datasets(PROJECT)]
    drop = to_drop(datasets, merged)

    def delete(name: str) -> str:
        client.delete_dataset(f"{PROJECT}.{name}", delete_contents=True, not_found_ok=True)
        return name

    if args.dry_run:
        for name in drop:
            print(name)
    else:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for name in pool.map(delete, drop):
                print(f"deleted {name}")
    verb = "would be deleted" if args.dry_run else "deleted"
    print(f"{len(drop)} of {len(datasets)} datasets {verb}.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
