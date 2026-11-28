"""scripts/drop_merged_mr_datasets.py deletes merged merge requests' scratch datasets and nothing else."""

from __future__ import annotations

import importlib.util
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("drop_merged", REPO_ROOT / "scripts" / "drop_merged_mr_datasets.py")
drop_merged = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(drop_merged)

PROJECT_PATH = "rami.al-fahham/football-data-pipeline"

# Every dataset in the project that is not a merge request's scratch set, read on 28 Nov 2026,
# plus names one character away from the pattern.
NEVER_SCRATCH = (
    "core", "dbt_analytics", "dbt_scratch", "dbt_test__audit", "dev_scratch", "dev_staging",
    "intermediate", "lightdash_lab", "marts", "raw", "raw_archive", "snapshots", "staging",
    "ci_analytics", "ci_core", "ci_intermediate", "ci_marts", "ci_staging",
    "ci_mrshared", "ci_mr", "ci_mr_12", "ci_mr12x", "xci_mr12", "ci_mr12_", "ci_mr12-1", "CI_MR12",
    "ci_mr12_marts.x", "marts_ci_mr12",
)


def test_scratch_names_give_their_merge_request():
    assert drop_merged.scratch_iid("ci_mr445_1a2b3c4d") == 445
    assert drop_merged.scratch_iid("ci_mr445_1a2b3c4d_marts") == 445
    assert drop_merged.scratch_iid("ci_mr445_1a2b3c4d_dbt_test__audit") == 445
    assert drop_merged.scratch_iid("ci_mr114") == 114
    assert drop_merged.scratch_iid("ci_mr114_marts") == 114


@pytest.mark.parametrize("name", NEVER_SCRATCH)
def test_no_other_dataset_is_a_scratch_name(name):
    assert drop_merged.scratch_iid(name) is None


def test_only_merged_merge_requests_lose_their_datasets():
    datasets = list(NEVER_SCRATCH) + [
        "ci_mr10_aaaaaaaa", "ci_mr10_aaaaaaaa_marts", "ci_mr10", "ci_mr11_bbbbbbbb", "ci_mr12_cccccccc_core",
    ]
    merged = {10, 12} | set(range(0, 1000))
    merged.discard(11)
    assert drop_merged.to_drop(datasets, merged) == [
        "ci_mr10", "ci_mr10_aaaaaaaa", "ci_mr10_aaaaaaaa_marts", "ci_mr12_cccccccc_core",
    ]


NOW = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)


def test_a_scratch_dataset_older_than_14_days_goes_without_a_merge():
    born = {
        "ci_mr20_aaaaaaaa": NOW - timedelta(days=14, seconds=1),
        "ci_mr20_aaaaaaaa_marts": NOW - timedelta(days=30),
        "ci_mr21_bbbbbbbb": NOW - timedelta(days=14),
        "ci_mr22_cccccccc": NOW - timedelta(days=1),
    }
    assert drop_merged.to_drop(list(born), set(), born.get, NOW) == ["ci_mr20_aaaaaaaa", "ci_mr20_aaaaaaaa_marts"]


def test_age_never_reaches_a_dataset_outside_the_pattern():
    asked: list[str] = []

    def created(name: str) -> datetime:
        asked.append(name)
        return NOW - timedelta(days=3650)

    assert drop_merged.to_drop(list(NEVER_SCRATCH), set(), created, NOW) == []
    assert asked == []


def test_a_merged_dataset_needs_no_creation_time():
    asked: list[str] = []
    assert drop_merged.to_drop(["ci_mr10_aaaaaaaa"], {10}, lambda n: asked.append(n), NOW) == ["ci_mr10_aaaaaaaa"]
    assert asked == []


def _log(*messages: str) -> str:
    return "".join(f"\x00{m}\n" for m in messages)


def test_a_merge_is_read_from_the_last_line_of_its_commit():
    log = _log(
        f"Merge branch 'a' into 'main'\n\nTitle\n\nSee merge request {PROJECT_PATH}!546",
        f"Merge branch 'b' into 'main'\n\nSee merge request {PROJECT_PATH}!545  ",
    )
    assert drop_merged.merged_iids(log, PROJECT_PATH) == {545, 546}


def test_a_merge_line_anywhere_else_names_nothing():
    log = _log(
        f"Merge branch 'a' into 'main'\n\nSee merge request {PROJECT_PATH}!600\n\nSee merge request {PROJECT_PATH}!7",
        "fix: quote it\n\nSee merge request other/project!601",
        f"chore: see merge request {PROJECT_PATH}!602",
        f"See merge request {PROJECT_PATH}!603 and more",
    )
    assert drop_merged.merged_iids(log, PROJECT_PATH) == {7}


def test_a_history_without_merges_deletes_nothing(monkeypatch):
    monkeypatch.setattr(
        drop_merged.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout="\x00init\n")
    )
    with pytest.raises(SystemExit):
        drop_merged.main([])


def test_main_deletes_exactly_the_merged_and_old_scratch_datasets(monkeypatch):
    from google.cloud import bigquery

    log = _log(f"Merge\n\nSee merge request {drop_merged.PROJECT_PATH}!10")
    monkeypatch.setattr(drop_merged.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=log))
    deleted: list[tuple[str, bool]] = []

    class Dataset:
        def __init__(self, dataset_id: str) -> None:
            self.dataset_id = dataset_id

    class Client:
        def __init__(self, project: str) -> None:
            pass

        def list_datasets(self, project: str):
            names = ("marts", "dbt_analytics", "ci_mr10_aaaaaaaa", "ci_mr11_bbbbbbbb", "ci_mr12_cccccccc")
            return [Dataset(n) for n in names]

        def get_dataset(self, ref: str):
            assert ref.split(".")[-1] in ("ci_mr11_bbbbbbbb", "ci_mr12_cccccccc"), ref
            days = 20 if ref.endswith("ci_mr11_bbbbbbbb") else 2
            return type("Meta", (), {"created": datetime.now(timezone.utc) - timedelta(days=days)})()

        def delete_dataset(self, ref: str, delete_contents: bool, not_found_ok: bool) -> None:
            deleted.append((ref, delete_contents))

    monkeypatch.setattr(bigquery, "Client", Client)
    assert drop_merged.main([]) == 0
    assert sorted(deleted) == [
        (f"{drop_merged.PROJECT}.ci_mr10_aaaaaaaa", True), (f"{drop_merged.PROJECT}.ci_mr11_bbbbbbbb", True),
    ]

    deleted.clear()
    assert drop_merged.main(["--dry-run"]) == 0
    assert deleted == []
