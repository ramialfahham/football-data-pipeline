"""/players/profiles covers every player of a match line-up; /players/teams does not."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ingestion.api_football.loads import player_universe as pu

_SAMPLE = Path(__file__).parent / "fixtures" / "apif" / "fixture_details_sample.json"


class _Rows:
    def __init__(self, rows):
        self._rows = rows

    def result(self):
        return self._rows


class _Client:
    """Line-up rows for the RAW_APIF_FIXTURE_DETAILS query, held ids for the target table."""

    def __init__(self, lineup, held):
        self.lineup = lineup
        self.held = held
        self.queries: list[str] = []

    def query(self, sql, job_config=None):
        self.queries.append(sql)
        if "RAW_APIF_FIXTURE_DETAILS" in sql:
            return _Rows(
                [{"player_id": p, "provenance_league_code": lc} for p, lc in self.lineup]
            )
        return _Rows([{"player_id": p} for p in self.held])


def _lineup_sql() -> str:
    client = _Client([], [])
    pu._query_lineup_players(client, 2025)
    return client.queries[0]


def test_lineup_players_missing_from_the_universe_are_added():
    client = _Client(lineup=[(10, "UCL"), (30, "UCL"), (40, "CDF"), (50, "CDF")], held=[40])
    out = pu.players_needing(
        client,
        "PLAYER_PROFILES",
        universe=[(10, "BL1"), (20, "BL1")],
        include_lineup_players=True,
    )
    # 10 keeps its universe provenance, 30 and 50 come from their line-up, 40 is already held.
    assert out == {"BL1": [10, 20], "UCL": [30], "CDF": [50]}


def test_without_the_flag_no_lineup_is_read():
    client = _Client(lineup=[(30, "UCL")], held=[])
    out = pu.players_needing(client, "PLAYER_TEAMS", universe=[(10, "BL1")])
    assert out == {"BL1": [10]}
    assert not any("RAW_APIF_FIXTURE_DETAILS" in q for q in client.queries)


def test_a_failed_shared_read_still_gets_the_full_universe(monkeypatch):
    monkeypatch.setattr(pu, "_query_universe", lambda client, ms: [(10, "BL1")])
    client = _Client(lineup=[(30, "UCL")], held=[])
    out = pu.players_needing(client, "PLAYER_PROFILES", universe=None, include_lineup_players=True)
    assert out == {"BL1": [10], "UCL": [30]}


def test_the_lineup_query_takes_both_starters_and_substitutes_from_the_season_floor():
    sql = _lineup_sql()
    assert "@min_season" in sql
    assert set(re.findall(r"'(\$\.[\w.]+)'", sql)) == {
        "$.lineups",
        "$.startXI",
        "$.substitutes",
        "$.player.id",
        "$.league.season",
    }


def test_the_lineup_query_paths_resolve_in_a_fixture_payload():
    # A raw RAW_APIF_FIXTURE_DETAILS row stores one /fixtures?ids= item as its payload.
    payload = json.loads(_SAMPLE.read_text(encoding="utf-8"))["response"][0]
    assert isinstance(payload["league"]["season"], int)
    ids = [
        line["player"]["id"]
        for lineup in payload["lineups"]
        for line in lineup["startXI"] + lineup["substitutes"]
    ]
    starters = sum(len(lineup["startXI"]) for lineup in payload["lineups"])
    assert starters and len(ids) > starters
    assert all(isinstance(i, int) for i in ids)


def test_a_missing_fixture_details_table_keeps_the_rostered_players():
    class _NoDetails(_Client):
        def query(self, sql, job_config=None):
            if "RAW_APIF_FIXTURE_DETAILS" in sql:
                from google.api_core.exceptions import NotFound

                raise NotFound("RAW_APIF_FIXTURE_DETAILS")
            return super().query(sql, job_config)

    out = pu.players_needing(
        _NoDetails(lineup=[], held=[]),
        "PLAYER_PROFILES",
        universe=[(10, "BL1")],
        include_lineup_players=True,
    )
    assert out == {"BL1": [10]}
