"""Kick-offs in the fan's time zone: the zone list and its labels hold what the warehouse and the
time zone database hold, and every kick-off the build prints carries its UTC instant."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from zoneinfo import available_timezones

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "site_v2" / "src"
ZONES = json.loads((SRC / "lib" / "timeZones.json").read_text(encoding="utf-8"))


def read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def test_the_labels_are_the_warehouse_seed_row_for_row() -> None:
    with (REPO / "dbt_project" / "seeds" / "time_zones.csv").open(encoding="utf-8", newline="") as f:
        seed = {r["time_zone"]: [r["label_standard"], r["label_daylight"]] for r in csv.DictReader(f)}
    assert ZONES["labels"] == seed


def test_every_city_is_a_zone_of_the_time_zone_database() -> None:
    known = available_timezones()
    assert ZONES["cities"]
    assert not [zone for zone in ZONES["cities"] if zone not in known]


def test_every_city_has_a_name_in_each_language() -> None:
    assert all(len(names) == 3 and all(names) for names in ZONES["cities"].values())


def test_only_a_timed_match_row_follows_the_zone_and_an_untimed_one_keeps_its_served_date() -> None:
    row = read("components/ui/MatchRow.astro")
    assert 'const timed = fx.status !== "TBD" && Boolean(fx.kickoff);' in row
    assert '? { "data-ko": fx.kickoff, "data-kof": "row" }' in row
    assert row.count('"data-ko"') == 1
    assert '{ "data-day": fx.kickoff.slice(0, 10), "data-day-text": formatDate(fx.kickoff, lang), "data-kotz": fx.kickoff }' in row
    assert '"data-day": kickoffDay(fx)' in row
    mast = read("components/fixture/Masthead.astro")
    assert 'const timed = fixture.status !== "TBD" && Boolean(fixture.kickoff);' in mast
    assert '(timed ? { "data-ko": fixture.kickoff' in mast


def test_the_match_header_prints_date_and_time_in_the_zone() -> None:
    mast = read("components/fixture/Masthead.astro")
    assert 'inZone("date")' in mast
    assert 'inZone("timeZone")' in mast


def test_the_matches_day_hides_the_neighbouring_rows_and_keeps_three_before_the_fold() -> None:
    day = read("components/matches/MatchesDay.astro")
    assert "data-kof-shown={VISIBLE_ROWS}" in day
    assert day.count("hidden={!fx.is_utc_day} />") == 2
    assert "data-matchday-empty hidden={ownMatches > 0}" in day


def test_every_page_applies_the_stored_zone() -> None:
    header = read("components/chrome/SiteHeader.astro")
    assert "applyZone(" in header
    assert "ZONE_KEY" in header
