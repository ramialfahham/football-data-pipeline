"""Out-of-band raw-data staleness sentinel. GitLab #39 Stage 2.

WHY THIS EXISTS
---------------
Every check that lives inside the nightly only runs when the nightly runs. The failure that
cost six days of stale data was the nightly NOT RUNNING AT ALL — a cron silently dropped by a
platform migration. Nothing inside the pipeline can see that.

This runs on its own schedule and measures the thing the product actually cares about: HOW OLD
IS THE DATA. It does not care whether the nightly ran, succeeded, or exists. A pipeline that
"succeeds" every night while writing nothing is stale, and this catches that too — job success
is a proxy, data age is the real signal.

WHY NOT AN ALERT ON THE JOB ITSELF
----------------------------------
That was the first design, and it does not work. Cloud Monitoring caps `conditionAbsent` at
23h30m and MQL `absent_for` at 1d1h, and for a DAILY job every value at or below 24h fires
before each run — so the only usable number was 25h, a ceiling rather than a choice. Running
THIS hourly dissolves that: absence detection on an hourly job needs a 3h window, far inside
the cap, and the staleness threshold itself is ours to set.

WHAT IT CHECKS
  raw      each raw table's age, from `client.get_table()` metadata: no query, nothing billed.
  marts    the age of every mart the repo builds, from `marts.__TABLES__`: a metadata query
           that bills 0 bytes. A partial dbt build leaves some marts old.
  site     the live site's age, from `generated_at` in its `export-manifest.json`. A 404 means
           no nightly site deploy has run yet, which is not a finding.
  leagues  the age per active league of the raw tables the ingest writes for every league every
           night. One query; it bills the 10 MB minimum per table it reads.

THE RAW THRESHOLDS ARE NOT DEFINED HERE. They are read from
`dbt_project/models/1_staging/api_football/sources.yml`, which already declares
`freshness.error_after` per source and is what `dbt source freshness` uses. A second copy would
drift, and the drifted one would be the one nobody noticed.

EXIT CODES
  0  every check is within its threshold (warnings are logged, not fatal)
  1  at least one check is past its threshold — Cloud Run marks the execution FAILED, which
     is what the alert policy fires on
  2  a check could not run (unreadable config, BigQuery or the site unreachable). Deliberately
     NOT 0: a sentinel that cannot check must never look healthy.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from scripts.nightly_site_deploy import fetch_live_manifest  # noqa: E402

SOURCES_YML = REPO / "dbt_project" / "models" / "1_staging" / "api_football" / "sources.yml"
MARTS_DIR = REPO / "dbt_project" / "models" / "5_marts"
INCLUDE_IN_PROGRESS_ENV = "API_FOOTBALL_INCLUDE_IN_PROGRESS"
NIGHTLY_INCLUDE_IN_PROGRESS = "1"

MARTS_ERROR_AFTER_HOURS = 26.0
# The export stamps `generated_at`; the site goes live only after the build and deploy that follow.
SITE_ERROR_AFTER_HOURS = 30.0
PER_LEAGUE_TABLES = ("RAW_APIF_FIXTURES_NEXT", "RAW_APIF_LEAGUES")
PER_LEAGUE_WINDOW_DAYS = 7

_PERIOD_TO_HOURS = {"minute": 1 / 60, "hour": 1, "day": 24}


def _to_hours(spec: dict) -> float | None:
    """`{count: 54, period: hour}` -> 54.0. None when the spec is absent or unusable."""
    if not isinstance(spec, dict):
        return None
    count, period = spec.get("count"), spec.get("period")
    if count is None or period not in _PERIOD_TO_HOURS:
        return None
    return float(count) * _PERIOD_TO_HOURS[period]


def load_thresholds(path: Path | None = None) -> dict[str, dict[str, float]]:
    """Read per-table freshness thresholds from the dbt sources file.

    `path` resolves to SOURCES_YML at call time so that rebinding the module attribute takes effect.

    Only tables carrying a `freshness:` block are returned; a table without one is not checked.
    """
    doc = yaml.safe_load((path or SOURCES_YML).read_text(encoding="utf-8"))
    out: dict[str, dict[str, float]] = {}
    for source in doc.get("sources") or []:
        for table in source.get("tables") or []:
            fresh = (table.get("config") or {}).get("freshness")
            if not fresh:
                continue
            error_h = _to_hours(fresh.get("error_after") or {})
            if error_h is None:
                continue
            entry = {"error_after_hours": error_h}
            warn_h = _to_hours(fresh.get("warn_after") or {})
            if warn_h is not None:
                entry["warn_after_hours"] = warn_h
            # `identifier` is the physical upper-case table name; the dbt source name is lowercase.
            out[table.get("identifier") or table["name"]] = entry
    return out


def table_age_hours(client, project: str, dataset: str, table: str, now: datetime) -> float:
    """Hours since the table was last written, from its METADATA. No query, no cost."""
    meta = client.get_table(f"{project}.{dataset}.{table}")
    return (now - meta.modified).total_seconds() / 3600.0


def evaluate(ages: dict[str, float], thresholds: dict[str, dict[str, float]]) -> tuple[list, list]:
    """Pure split into (stale, warning). Separated from I/O so it is testable without BigQuery."""
    stale, warning = [], []
    for table, limits in sorted(thresholds.items()):
        age = ages.get(table)
        if age is None:
            continue
        if age > limits["error_after_hours"]:
            stale.append((table, age, limits["error_after_hours"]))
        elif "warn_after_hours" in limits and age > limits["warn_after_hours"]:
            warning.append((table, age, limits["warn_after_hours"]))
    return stale, warning


def mart_names(marts_dir: Path | None = None) -> set[str]:
    """The marts the repo builds: one table per model file, named after the file."""
    return {p.stem for p in (marts_dir or MARTS_DIR).rglob("*.sql")}


def mart_ages_hours(client, project: str, dataset: str, now: datetime) -> dict[str, float]:
    """Hours since each table in the marts dataset was last written. `__TABLES__` bills 0 bytes."""
    rows = client.query(
        f"select table_id, last_modified_time from `{project}.{dataset}.__TABLES__`"
    ).result()
    return {
        r.table_id: (now - datetime.fromtimestamp(r.last_modified_time / 1000, timezone.utc)).total_seconds() / 3600.0
        for r in rows
    }


def stale_marts(ages: dict[str, float], names: set[str], limit_hours: float) -> list[tuple[str, float | None]]:
    """(mart, age) past the limit; age None when prod has no table for a mart the repo builds."""
    out = []
    for name in sorted(names):
        age = ages.get(name)
        if age is None or age > limit_hours:
            out.append((name, age))
    return out


def site_age_hours(manifest: dict | None, now: datetime) -> float | None:
    """Hours since the live site's export; None when no manifest is published yet."""
    if manifest is None:
        return None
    generated = datetime.fromisoformat(str(manifest["generated_at"]).replace("Z", "+00:00"))
    if generated.tzinfo is None:
        raise ValueError(f"generated_at has no time zone: {manifest['generated_at']}")
    return (now - generated).total_seconds() / 3600.0


def active_league_codes() -> set[str]:
    """The leagues the nightly ingests: the ingest's own selection, run with the nightly's in-progress setting."""
    from ingestion.api_football import registry

    previous = os.environ.get(INCLUDE_IN_PROGRESS_ENV)
    os.environ[INCLUDE_IN_PROGRESS_ENV] = NIGHTLY_INCLUDE_IN_PROGRESS
    try:
        selected, _ = registry.selected_competitions()
    finally:
        if previous is None:
            os.environ.pop(INCLUDE_IN_PROGRESS_ENV, None)
        else:
            os.environ[INCLUDE_IN_PROGRESS_ENV] = previous
    return {c.league_code for c in selected}


def league_ages_hours(client, project: str, dataset: str, tables, now: datetime) -> dict[str, dict[str, float]]:
    """Hours since each league's last row, per table, over the last PER_LEAGUE_WINDOW_DAYS days."""
    sql = " union all ".join(
        f"select '{t}' as table_name, league_code, max(ingested_at) as last_ingested_at "
        f"from `{project}.{dataset}.{t}` "
        f"where ingested_at >= timestamp_sub(current_timestamp(), interval {PER_LEAGUE_WINDOW_DAYS} day) "
        f"group by league_code"
        for t in tables
    )
    out: dict[str, dict[str, float]] = {t: {} for t in tables}
    for r in client.query(sql).result():
        out[r.table_name][r.league_code] = (now - r.last_ingested_at).total_seconds() / 3600.0
    return out


def stale_leagues(ages: dict[str, dict[str, float]], expected: set[str],
                  thresholds: dict[str, dict[str, float]]) -> list[tuple[str, str, float | None, float]]:
    """(table, league, age, limit) past the table's `error_after`; age None when no row is in the window."""
    out = []
    for table in sorted(ages):
        limit = thresholds[table]["error_after_hours"]
        for league in sorted(expected):
            age = ages[table].get(league)
            if age is None or age > limit:
                out.append((table, league, age, limit))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default="football-data-pipeline-gcp")
    parser.add_argument("--dataset", default="raw")
    parser.add_argument("--marts-dataset", default="marts")
    args = parser.parse_args(argv)

    try:
        thresholds = load_thresholds()
    except Exception as e:  # noqa: BLE001 - any failure here means we cannot check at all
        print(f"[freshness] EXIT 2 — CANNOT CHECK: unreadable thresholds: {e}", file=sys.stderr)
        return 2
    if not thresholds:
        print("[freshness] EXIT 2 — CANNOT CHECK: no source declares an error_after threshold.", file=sys.stderr)
        return 2

    try:
        from google.cloud import bigquery

        client = bigquery.Client(project=args.project)
    except Exception as e:  # noqa: BLE001
        print(f"[freshness] EXIT 2 — CANNOT CHECK: BigQuery client unavailable: {e}", file=sys.stderr)
        return 2

    now = datetime.now(timezone.utc)
    ages: dict[str, float] = {}
    unreadable: list[str] = []
    for table in sorted(thresholds):
        try:
            ages[table] = table_age_hours(client, args.project, args.dataset, table, now)
        except Exception as e:  # noqa: BLE001
            unreadable.append(f"{table}: {e}")

    stale, warning = evaluate(ages, thresholds)
    findings = [f"raw table {t} is {a:.1f}h old (error_after {lim:.0f}h)" for t, a, lim in stale]

    for table in sorted(ages):
        print(f"[freshness] {table:<38} age={ages[table]:6.1f}h "
              f"error_after={thresholds[table]['error_after_hours']:.0f}h")

    for table, age, limit in warning:
        print(f"[freshness] WARN  {table} is {age:.1f}h old (warn_after {limit:.0f}h)")

    try:
        names = mart_names()
        if not names:
            raise ValueError(f"no mart model file under {MARTS_DIR}")
        marts = mart_ages_hours(client, args.project, args.marts_dataset, now)
        oldest = max((marts[n] for n in names if n in marts), default=None)
        print(f"[freshness] marts: {len(names)} built by the repo, oldest "
              f"{'none' if oldest is None else f'{oldest:.1f}h'} (error_after {MARTS_ERROR_AFTER_HOURS:.0f}h)")
        for name, age in stale_marts(marts, names, MARTS_ERROR_AFTER_HOURS):
            findings.append(f"mart {name} " + ("is missing from prod" if age is None else
                            f"is {age:.1f}h old (error_after {MARTS_ERROR_AFTER_HOURS:.0f}h)"))
    except Exception as e:  # noqa: BLE001
        unreadable.append(f"marts: {e}")

    try:
        site_age = site_age_hours(fetch_live_manifest(), now)
        if site_age is None:
            print("[freshness] site: no export-manifest.json is live; no nightly site deploy has run yet")
        else:
            print(f"[freshness] site: live export is {site_age:.1f}h old (error_after {SITE_ERROR_AFTER_HOURS:.0f}h)")
            if site_age > SITE_ERROR_AFTER_HOURS:
                findings.append(f"live site is {site_age:.1f}h old (error_after {SITE_ERROR_AFTER_HOURS:.0f}h)")
    except Exception as e:  # noqa: BLE001
        unreadable.append(f"site manifest: {e}")

    try:
        leagues = league_ages_hours(client, args.project, args.dataset, PER_LEAGUE_TABLES, now)
        expected = active_league_codes()
        late = stale_leagues(leagues, expected, thresholds)
        print(f"[freshness] leagues: {len(expected)} active, checked in {', '.join(PER_LEAGUE_TABLES)}")
        for table, league, age, limit in late:
            findings.append(f"league {league} in {table} " + (
                f"has no row in {PER_LEAGUE_WINDOW_DAYS} days" if age is None else
                f"is {age:.1f}h old (error_after {limit:.0f}h)"))
    except Exception as e:  # noqa: BLE001
        unreadable.append(f"per-league ages: {e}")

    # Cloud Run's execution metric carries no exit code, so the log lines have to say which.
    for f in findings:
        print(f"[freshness] STALE {f}", file=sys.stderr)
    for u in unreadable:
        print(f"[freshness] CANNOT CHECK {u}", file=sys.stderr)
    if findings:
        print(f"[freshness] EXIT 1 — STALE: {len(findings)} finding(s). The data the product serves "
              "is out of date.", file=sys.stderr)
        return 1
    if unreadable:
        # A check we cannot run is not a check we can call fresh.
        print(f"[freshness] EXIT 2 — CANNOT CHECK: {len(unreadable)} check(s) could not run.", file=sys.stderr)
        return 2

    print(f"[freshness] OK — {len(ages)} source(s), the marts, the site and the leagues within threshold.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
