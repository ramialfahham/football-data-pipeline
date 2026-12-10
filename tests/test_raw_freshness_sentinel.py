"""Tests for `scripts/check_raw_freshness.py`, the out-of-band sentinel for a stopped nightly."""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import scripts.check_raw_freshness as mod  # noqa: E402
from scripts.check_raw_freshness import (  # noqa: E402
    PER_LEAGUE_TABLES,
    active_league_codes,
    evaluate,
    load_thresholds,
    main,
    mart_names,
    site_age_hours,
    stale_leagues,
    stale_marts,
)

REPO = Path(__file__).resolve().parents[1]
SOURCES_YML = REPO / "dbt_project" / "models" / "1_staging" / "api_football" / "sources.yml"


@pytest.fixture(autouse=True)
def _no_live_site(monkeypatch):
    """No test reaches the network: the live manifest is absent unless a test says otherwise."""
    monkeypatch.setattr(mod, "fetch_live_manifest", lambda *a, **k: None)


def test_thresholds_come_from_sources_yml_and_match_it():
    """The sentinel derives its table set from sources.yml rather than keeping its own list."""
    doc = yaml.safe_load(SOURCES_YML.read_text(encoding="utf-8"))
    expected = {
        (t.get("identifier") or t["name"])
        for s in doc["sources"] for t in s["tables"] if t.get("config", {}).get("freshness")
    }
    assert load_thresholds() .keys() == expected, (
        "the sentinel's table set diverged from sources.yml. It must be derived, never listed."
    )
    assert expected, "sources.yml declares no freshness thresholds; the sentinel would no-op."


def test_sources_without_a_threshold_are_never_checked():
    """Sources with `loaded_at_field` but no thresholds refresh rarely, so one would false-alarm."""
    doc = yaml.safe_load(SOURCES_YML.read_text(encoding="utf-8"))
    without = {
        (t.get("identifier") or t["name"])
        for s in doc["sources"] for t in s["tables"]
        if t.get("config", {}).get("loaded_at_field") and not t.get("config", {}).get("freshness")
    }
    assert without, "expected some sources to be deliberately threshold-free; sources.yml changed"
    assert not (without & load_thresholds().keys()), (
        f"the sentinel would check {sorted(without & load_thresholds().keys())}, which "
        "deliberately have no thresholds."
    )


def test_a_stale_source_is_reported_stale():
    thresholds = {"T": {"error_after_hours": 54.0, "warn_after_hours": 30.0}}
    stale, warning = evaluate({"T": 55.0}, thresholds)
    assert [t for t, _, _ in stale] == ["T"], "a source past error_after was not flagged stale"
    assert not warning


def test_a_fresh_source_is_neither_stale_nor_warned():
    thresholds = {"T": {"error_after_hours": 54.0, "warn_after_hours": 30.0}}
    stale, warning = evaluate({"T": 1.0}, thresholds)
    assert not stale and not warning


def test_a_warning_is_not_an_error():
    """`warn_after` must not fail the job, or every run 30h after the last ingest would page."""
    thresholds = {"T": {"error_after_hours": 54.0, "warn_after_hours": 30.0}}
    stale, warning = evaluate({"T": 31.0}, thresholds)
    assert not stale, "a warn-level age was escalated to stale; this would page routinely"
    assert [t for t, _, _ in warning] == ["T"]


def test_the_boundary_is_strictly_greater_than():
    thresholds = {"T": {"error_after_hours": 54.0}}
    assert not evaluate({"T": 54.0}, thresholds)[0]
    assert evaluate({"T": 54.01}, thresholds)[0]


class _Rows:
    def __init__(self, rows):
        self._rows = rows

    def result(self):
        return self._rows


def _install_bigquery(monkeypatch, raw_age=1.0, mart_age=1.0, league_age=1.0, missing_marts=(),
                      missing_leagues=(), get_table_error=None, query_error=None):
    """A fake BigQuery answering every read the sentinel makes, at the given ages in hours."""
    now = datetime.now(timezone.utc)

    class _Meta:
        modified = now - timedelta(hours=raw_age)

    class _Client:
        def __init__(self, *a, **k):
            pass

        def get_table(self, _ref):
            if get_table_error:
                raise get_table_error
            return _Meta()

        def query(self, sql):
            if query_error:
                raise query_error
            if "__TABLES__" in sql:
                ms = (now - timedelta(hours=mart_age)).timestamp() * 1000
                return _Rows([SimpleNamespace(table_id=n, last_modified_time=ms)
                              for n in mart_names() if n not in missing_marts])
            return _Rows([SimpleNamespace(table_name=t, league_code=c,
                                          last_ingested_at=now - timedelta(hours=league_age))
                          for t in PER_LEAGUE_TABLES for c in active_league_codes()
                          if c not in missing_leagues])

    import google.cloud.bigquery as bq

    monkeypatch.setattr(bq, "Client", _Client)


def _install_healthy_bigquery(monkeypatch):
    """A BigQuery that always answers fresh, so `main()` returns 2 only via the branch tested."""
    _install_bigquery(monkeypatch)


def test_a_sentinel_that_cannot_read_its_thresholds_does_not_report_healthy(monkeypatch, tmp_path):
    """A sentinel that cannot check must exit 2, not 0; BigQuery is healthy here."""
    import scripts.check_raw_freshness as mod

    _install_healthy_bigquery(monkeypatch)
    monkeypatch.setattr(mod, "SOURCES_YML", tmp_path / "does-not-exist.yml")
    assert main([]) == 2, "an unreadable thresholds file reported success"


def test_an_empty_threshold_set_does_not_report_healthy(monkeypatch):
    """If sources.yml declares nothing, there is nothing to check and OK would be a lie."""
    import scripts.check_raw_freshness as mod

    _install_healthy_bigquery(monkeypatch)  # so 2 can only come from the branch under test
    monkeypatch.setattr(mod, "load_thresholds", lambda *a, **k: {})
    assert main([]) == 2, "an empty threshold set reported success"


@pytest.mark.parametrize("age_hours, expected_exit", [(1.0, 0), (100.0, 1)])
def test_end_to_end_exit_code_drives_the_alert(monkeypatch, age_hours, expected_exit):
    """Cloud Run marks a non-zero execution FAILED and the alert fires on that, so test `main()`."""
    _install_bigquery(monkeypatch, raw_age=age_hours)
    assert main([]) == expected_exit


def test_an_unreadable_table_is_not_treated_as_fresh(monkeypatch):
    """A table BigQuery will not answer for is unknown, not fresh."""
    _install_bigquery(monkeypatch, get_table_error=RuntimeError("404 Not found: Table T"))
    assert main([]) == 2, "an unreadable table reported success"


def test_every_mart_model_is_checked():
    """The mart set is derived from the model files, so a new mart is watched without an edit here."""
    files = {p.stem for p in (REPO / "dbt_project" / "models" / "5_marts").rglob("*.sql")}
    assert files and mart_names() == files


def test_a_mart_past_its_limit_or_missing_from_prod_is_stale():
    stale = stale_marts({"a": 27.0, "b": 1.0}, {"a", "b", "c"}, 26.0)
    assert stale == [("a", 27.0), ("c", None)]


def test_a_mart_prod_holds_but_the_repo_no_longer_builds_is_not_checked():
    assert stale_marts({"old": 900.0, "a": 1.0}, {"a"}, 26.0) == []


@pytest.mark.parametrize("mart_age, expected_exit", [(25.0, 0), (27.0, 1)])
def test_a_partial_build_that_leaves_the_marts_old_fails_the_run(monkeypatch, mart_age, expected_exit):
    """Raw tables can be fresh while the dbt build skipped the marts; the marts age must fire then."""
    _install_bigquery(monkeypatch, mart_age=mart_age)
    assert main([]) == expected_exit


def test_a_mart_missing_from_prod_fails_the_run(monkeypatch):
    _install_bigquery(monkeypatch, missing_marts={min(mart_names())})
    assert main([]) == 1


def test_no_live_manifest_means_not_deployed_yet_and_is_not_a_finding(monkeypatch):
    _install_bigquery(monkeypatch)
    assert site_age_hours(None, datetime.now(timezone.utc)) is None
    assert main([]) == 0, "a 404 on export-manifest.json was treated as a finding"


@pytest.mark.parametrize("site_age, expected_exit", [(29.0, 0), (31.0, 1)])
def test_the_live_site_age_drives_the_exit_code(monkeypatch, site_age, expected_exit):
    _install_bigquery(monkeypatch)
    generated = (datetime.now(timezone.utc) - timedelta(hours=site_age)).isoformat()
    monkeypatch.setattr(mod, "fetch_live_manifest", lambda *a, **k: {"generated_at": generated})
    assert main([]) == expected_exit


@pytest.mark.parametrize("manifest", [{"counts": {}}, {"generated_at": "2026-11-29T06:00:00"}])
def test_a_manifest_without_a_readable_time_cannot_be_checked(monkeypatch, manifest):
    _install_bigquery(monkeypatch)
    monkeypatch.setattr(mod, "fetch_live_manifest", lambda *a, **k: manifest)
    assert main([]) == 2


def test_a_site_that_does_not_answer_cannot_be_checked(monkeypatch):
    _install_bigquery(monkeypatch)

    def _down(*a, **k):
        raise OSError("connection refused")

    monkeypatch.setattr(mod, "fetch_live_manifest", _down)
    assert main([]) == 2


def test_the_per_league_tables_carry_a_threshold_in_sources_yml():
    assert set(PER_LEAGUE_TABLES) <= load_thresholds().keys()


def test_the_expected_leagues_are_the_ones_the_nightly_ingests(monkeypatch):
    from ingestion.api_football import registry

    monkeypatch.setenv(mod.INCLUDE_IN_PROGRESS_ENV, mod.NIGHTLY_INCLUDE_IN_PROGRESS)
    selected, _ = registry.selected_competitions()
    monkeypatch.delenv(mod.INCLUDE_IN_PROGRESS_ENV)
    assert active_league_codes() == {c.league_code for c in selected}
    assert mod.INCLUDE_IN_PROGRESS_ENV not in os.environ, "the check left its setting behind"


def test_a_competition_the_ingest_skips_is_not_expected(monkeypatch):
    """`ingest_active: false` turns a league's ingest off, so its rows stop landing by design."""
    from ingestion.api_football import registry

    comps = [SimpleNamespace(league_code="ON", status="active", ingest_active=True),
             SimpleNamespace(league_code="OFF", status="active", ingest_active=False),
             SimpleNamespace(league_code="RUN", status="in_progress", ingest_active=True)]
    monkeypatch.setattr(registry, "_parse_competitions", lambda: comps)
    assert active_league_codes() == {"ON", "RUN"}


def test_the_sentinel_uses_the_nightlys_in_progress_setting():
    entrypoint = (REPO / "deploy" / "nightly" / "entrypoint.sh").read_text(encoding="utf-8")
    assert f"{mod.INCLUDE_IN_PROGRESS_ENV}={mod.NIGHTLY_INCLUDE_IN_PROGRESS} python -m ingestion.api_football.main" in entrypoint


def _runbook_commands() -> list[str]:
    """Each shell command of the runbook's bash blocks, continuation lines joined."""
    text = (REPO / "deploy" / "nightly" / "README.md").read_text(encoding="utf-8")
    blocks = [b.split("```", 1)[0] for b in text.split("```bash")[1:]]
    return [c for b in blocks for c in b.replace("\\\n", " ").splitlines() if c.strip()]


def test_the_runbook_gives_fdp_nightly_no_scheduler_retry():
    """A retried nightly trigger can start a second execution, which fails on the ingest lock."""
    nightly = [c for c in _runbook_commands() if "scheduler jobs" in c and "http fdp-nightly" in c]
    assert nightly, "the runbook lost its fdp-nightly scheduler command"
    assert not [c for c in nightly if "--max-retry" in c or " update " in c], nightly


def test_the_runbook_gives_fdp_freshness_scheduler_retries():
    freshness = [c for c in _runbook_commands() if "scheduler jobs" in c and "http fdp-freshness" in c]
    assert any("update" in c and "--max-retry-attempts 3" in c for c in freshness), freshness
    assert any("create" in c and "--max-retry-attempts 3" in c for c in freshness), freshness


def test_an_empty_mart_set_cannot_be_checked(monkeypatch):
    _install_bigquery(monkeypatch)
    monkeypatch.setattr(mod, "mart_names", lambda *a, **k: set())
    assert main([]) == 2, "a run that checked no mart reported success"


def test_a_finding_wins_over_a_check_that_could_not_run(monkeypatch):
    _install_bigquery(monkeypatch, raw_age=100.0)

    def _down(*a, **k):
        raise OSError("connection refused")

    monkeypatch.setattr(mod, "fetch_live_manifest", _down)
    assert main([]) == 1


def test_a_late_or_absent_league_is_stale_against_its_tables_error_after():
    thresholds = {"T": {"error_after_hours": 54.0}}
    ages = {"T": {"BL1": 13.0, "VL": 55.0}}
    assert stale_leagues(ages, {"BL1", "VL", "WC"}, thresholds) == [
        ("T", "VL", 55.0, 54.0),
        ("T", "WC", None, 54.0),
    ]


@pytest.mark.parametrize("league_age, expected_exit", [(13.0, 0), (55.0, 1)])
def test_one_late_league_fails_the_run_while_its_table_is_fresh(monkeypatch, league_age, expected_exit):
    """The table-level age is the newest league's, so it hides one league that stopped landing."""
    _install_bigquery(monkeypatch, league_age=league_age)
    assert main([]) == expected_exit


def test_a_league_with_no_row_in_the_window_fails_the_run(monkeypatch):
    _install_bigquery(monkeypatch, missing_leagues={min(active_league_codes())})
    assert main([]) == 1


def test_a_failed_query_cannot_be_checked(monkeypatch):
    _install_bigquery(monkeypatch, query_error=RuntimeError("Access Denied"))
    assert main([]) == 2
