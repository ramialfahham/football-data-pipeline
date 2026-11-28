"""Delete the scratch datasets of merge requests that are merged, and those older than 14 days.

    python scripts/drop_merged_mr_datasets.py [--dry-run]

`data:build:mr` writes `ci_mr<IID>_<SHA>` and its layer datasets. A dataset is deleted only when its
name is `ci_mr<IID>` or `ci_mr<IID>_<suffix>`, and either merge request <IID> is merged or the
dataset was created more than 14 days ago. A merge is read from git: the last line of a
first-parent commit of HEAD is GitLab's merge line `See merge request <project path>!<IID>`, which
only a merge into main writes. The age rule covers closed merge requests, which leave no trace in
git. Every other dataset is kept.

Reads the dataset list and each remaining scratch dataset's creation time (metadata, no query)
and the git history; run it on main.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

PROJECT = "football-data-pipeline-gcp"
PROJECT_PATH = os.environ.get("CI_PROJECT_PATH", "rami.al-fahham/football-data-pipeline")
MAX_AGE = timedelta(days=14)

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


def to_drop(
    datasets: list[str],
    merged: set[int],
    created: Callable[[str], datetime | None] = lambda name: None,
    now: datetime | None = None,
) -> list[str]:
    """Return the scratch datasets whose merge request is merged or that are older than MAX_AGE, sorted.

    `created` is asked only for a scratch dataset of a merge request that is not merged.
    """
    now = now or datetime.now(timezone.utc)
    drop: list[str] = []
    for name in datasets:
        iid = scratch_iid(name)
        if iid is None:
            continue
        if iid in merged or ((born := created(name)) is not None and now - born > MAX_AGE):
            drop.append(name)
    return sorted(drop)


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
    drop = to_drop(datasets, merged, lambda name: client.get_dataset(f"{PROJECT}.{name}").created)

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
