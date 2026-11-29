"""Typed key columns on RAW_APIF_PLAYERS and RAW_APIF_SQUADS, and the one-read latest payloads.

The skip lookups may read the key columns only once every row carries them; until then they read
the payload, so a table with older rows gives the same keys as before.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import types
from pathlib import Path

from google.cloud import bigquery
from google.cloud.exceptions import NotFound

from ingestion.api_football import bigquery as bq
from ingestion.api_football import completeness
from ingestion.api_football.loads import player_squads, player_universe, squads

UTC = dt.timezone.utc


def _players_row(team_id=7, season=2025, ids=(1, 2)):
    return {
        "league_code": "BL1",
        "response": [
            {
                "team_id": team_id,
                "season": season,
                "players_payload": [{"player": {"id": i}} for i in ids],
            }
        ],
    }


# --- what a loader writes ---


def test_players_keys_come_from_the_team_block():
    payload = _players_row(ids=(1, "2", None, "x", "²", "--5"))
    payload["response"][0]["players_payload"].append({"player": {}})

    assert bq.key_values("RAW_APIF_PLAYERS", payload) == {
        "keys_written": True,
        "team_seasons": [{"team_id": 7, "season": 2025, "player_ids": [1, 2]}],
    }


def test_a_players_row_with_two_blocks_keeps_each_team_season():
    """The payload lookups read every block, so the key columns hold every block too."""
    payload = _players_row()
    payload["response"].append(_players_row(team_id=8, season=2024, ids=(3,))["response"][0])

    assert bq.key_values("RAW_APIF_PLAYERS", payload)["team_seasons"] == [
        {"team_id": 7, "season": 2025, "player_ids": [1, 2]},
        {"team_id": 8, "season": 2024, "player_ids": [3]},
    ]


def test_a_row_without_keys_is_still_marked():
    """An unmarked row would keep the whole table on the payload path."""
    assert bq.key_values("RAW_APIF_PLAYERS", {"response": []}) == {
        "keys_written": True,
        "team_seasons": [],
    }
    assert bq.key_values("RAW_APIF_SQUADS", {"season": None, "response": []}) == {
        "keys_written": True,
        "season": None,
        "team_ids": [],
    }


def test_squads_keys_are_the_row_season_and_every_team():
    payload = {
        "league_code": "BL1",
        "season": 2025,
        "response": [{"team_id": 5, "squad_payload": []}, {"team_id": 6}, {"team_id": None}],
    }

    assert bq.key_values("RAW_APIF_SQUADS", payload) == {
        "keys_written": True,
        "season": 2025,
        "team_ids": [5, 6],
    }


class _LoadClient:
    def __init__(self):
        self.loads: list[tuple[str, list[dict], bigquery.LoadJobConfig]] = []

    def create_table(self, table, exists_ok=False):
        return table

    def load_table_from_file(self, fh, table_id, job_config=None):
        rows = [json.loads(line) for line in fh.read().decode("utf-8").splitlines()]
        self.loads.append((table_id, rows, job_config))
        return types.SimpleNamespace(result=lambda: None)


def test_players_load_writes_the_key_columns_and_may_add_them():
    client = _LoadClient()
    bq._partitioned_tables_ensured.add("RAW_APIF_PLAYERS")

    bq.load_json_payload_rows_to_bq(client, "RAW_APIF_PLAYERS", [_players_row()], league_code="BL1")

    _, rows, cfg = client.loads[0]
    assert rows[0]["keys_written"] is True
    assert rows[0]["team_seasons"] == [{"team_id": 7, "season": 2025, "player_ids": [1, 2]}]
    assert [f.name for f in cfg.schema] == [
        "league_code", "payload", "ingested_at", "keys_written", "team_seasons",
    ]
    assert cfg.schema_update_options == [bigquery.SchemaUpdateOption.ALLOW_FIELD_ADDITION]


def test_squads_load_writes_the_key_columns():
    client = _LoadClient()
    bq._partitioned_tables_ensured.add("RAW_APIF_SQUADS")
    payload = {"league_code": "BL1", "season": 2025, "response": [{"team_id": 5}]}

    bq.load_json_to_bq(
        client, "RAW_APIF_SQUADS", payload, as_json_payload=True, append=True, league_code="BL1"
    )

    _, rows, cfg = client.loads[0]
    assert rows[0]["keys_written"] is True
    assert rows[0]["season"] == 2025 and rows[0]["team_ids"] == [5]
    assert "team_ids" in [f.name for f in cfg.schema]


def test_other_tables_keep_three_columns_and_no_schema_change():
    client = _LoadClient()
    bq._partitioned_tables_ensured.add("RAW_APIF_TRANSFERS")

    bq.load_json_to_bq(
        client, "RAW_APIF_TRANSFERS", {"response": []}, as_json_payload=True, append=True,
        league_code="BL1",
    )

    _, rows, cfg = client.loads[0]
    assert set(rows[0]) == {"league_code", "payload", "ingested_at"}
    assert [f.name for f in cfg.schema] == ["league_code", "payload", "ingested_at"]
    assert not cfg.schema_update_options


# --- the keys of real payloads, read back the way the payload SQL reads them ---

_SAMPLES = Path(__file__).parent / "fixtures" / "apif"


def _json_value(node, path: str):
    """BigQuery JSON_VALUE: the scalar at `path` as a string, NULL for an object, array or gap."""
    for key in path.removeprefix("$").split(".")[1:]:
        node = node.get(key) if isinstance(node, dict) else None
    if node is None or isinstance(node, (dict, list)):
        return None
    if isinstance(node, bool):
        return "true" if node else "false"
    return str(node)


def _json_query_array(node, path: str) -> list:
    for key in path.removeprefix("$").split(".")[1:]:
        node = node.get(key) if isinstance(node, dict) else None
    return node if isinstance(node, list) else []


def _safe_int64(text):
    return int(text) if text is not None and re.fullmatch(r"[+-]?\d+", text) else None


def _landed(rows: list[dict]) -> list[tuple[dict, dict]]:
    """(payload as stored, key columns) of each row the load sent."""
    out = []
    for row in rows:
        payload = row["payload"] if isinstance(row["payload"], dict) else json.loads(row["payload"])
        out.append((payload, {k: v for k, v in row.items() if k not in ("league_code", "payload", "ingested_at")}))
    return out


def _payload_sql(cols, run) -> str:
    return _lookup_sql(_KeyClient(cols, missing=1), run)


def test_players_keys_of_the_real_sample_match_the_payload_lookups(monkeypatch):
    paths = {
        "captured_player_team_seasons": ("'$.response'", "'$.team_id'", "'$.season'"),
        "player universe": ("'$.response'", "'$.season'", "'$.players_payload'", "'$.player.id'"),
    }
    lookup_sql = {name: _payload_sql(*LOOKUPS[name]) for name in paths}
    sample = json.loads((_SAMPLES / "players_cwc_sample.json").read_text(encoding="utf-8"))
    by_key = {(b["team_id"], b["season"]): b["players_payload"] for b in sample["response"]}
    monkeypatch.setattr(
        squads, "players_response_for_team",
        lambda headers, team_id, season, errors, error_context="": (by_key.get((team_id, season), []), True),
    )
    monkeypatch.setattr(squads.errors_quota, "_http_quota_exhausted", False)
    monkeypatch.setattr(squads, "captured_player_team_seasons", lambda ctx: set())
    client = _LoadClient()
    bq._partitioned_tables_ensured.add("RAW_APIF_PLAYERS")
    ctx = types.SimpleNamespace(headers={}, errors=[], client=client, add_loaded=lambda n: None)

    squads.load_squad_players_batch(ctx, "CWC", [2016], {40, 49})

    landed = _landed(client.loads[0][1])
    for payload, keys in landed:
        assert keys["keys_written"] is True
        assert keys["team_seasons"] == [
            {
                "team_id": _safe_int64(_json_value(block, "$.team_id")),
                "season": _safe_int64(_json_value(block, "$.season")),
                "player_ids": [
                    pid
                    for el in _json_query_array(block, "$.players_payload")
                    if (pid := _safe_int64(_json_value(el, "$.player.id"))) is not None
                ],
            }
            for block in _json_query_array(payload, "$.response")
        ]
    assert sorted(
        (ts["team_id"], ts["season"], tuple(ts["player_ids"])) for _, k in landed for ts in k["team_seasons"]
    ) == [(40, 2016, (281,)), (49, 2016, (54,))]
    for name, wanted in paths.items():
        for path in wanted:
            assert path in lookup_sql[name], f"{name} no longer reads {path}: {lookup_sql[name]}"


def test_squads_keys_of_the_real_sample_match_the_payload_lookup(monkeypatch):
    sample = json.loads((_SAMPLES / "squads_cwc_sample.json").read_text(encoding="utf-8"))
    by_team = {b["team_id"]: b["squad_payload"] for b in sample["response"]}
    monkeypatch.setattr(
        player_squads, "squads_response_for_team",
        lambda headers, team_id, errors, error_context="": (by_team[team_id], True),
    )
    monkeypatch.setattr(player_squads.errors_quota, "_http_quota_exhausted", False)
    monkeypatch.delenv("API_FOOTBALL_SKIP_PLAYER_SQUADS", raising=False)
    client = _LoadClient()
    bq._partitioned_tables_ensured.add("RAW_APIF_SQUADS")
    ctx = types.SimpleNamespace(headers={}, errors=[], client=client, add_loaded=lambda n: None)

    player_squads.load_player_squads_batch(ctx, "CWC", set(by_team), sample["season"])

    [(payload, keys)] = _landed(client.loads[0][1])
    assert payload == sample
    assert keys == {
        "keys_written": True,
        "season": _safe_int64(_json_value(payload, "$.season")),
        "team_ids": [
            tid
            for block in _json_query_array(payload, "$.response")
            if (tid := _safe_int64(_json_value(block, "$.team_id"))) is not None
        ],
    }
    assert keys["season"] == 2025 and keys["team_ids"] == [40, 49, 50]
    sql = _payload_sql(*LOOKUPS["captured_team_seasons"])
    for path in ("'$.response'", "'$.team_id'", "'$.season'"):
        assert path in sql, f"captured_team_seasons no longer reads {path}: {sql}"


# --- when a lookup may skip the payload ---


class _KeyClient:
    """A raw table with or without key columns and a count of rows that lack them."""

    def __init__(self, columns=(), missing=0, exists=True):
        self.columns = columns
        self.missing = missing
        self.exists = exists
        self.queries: list[str] = []

    def get_table(self, table_id):
        if not self.exists:
            raise NotFound(table_id)
        return types.SimpleNamespace(schema=[types.SimpleNamespace(name=c) for c in self.columns])

    def query(self, sql, job_config=None):
        self.queries.append(sql)
        rows = [(self.missing,)] if "COUNTIF" in sql else []
        return types.SimpleNamespace(result=lambda: iter(rows))


PLAYER_COLS = ("league_code", "payload", "ingested_at", "keys_written", "team_seasons")
SQUAD_COLS = ("league_code", "payload", "ingested_at", "keys_written", "season", "team_ids")


def test_keys_are_incomplete_without_the_columns_and_issue_no_query():
    client = _KeyClient(columns=("league_code", "payload", "ingested_at"))
    assert bq.key_columns_complete(client, "RAW_APIF_PLAYERS") is False
    assert client.queries == []
    assert bq.key_columns_complete(_KeyClient(exists=False), "RAW_APIF_PLAYERS") is False


def test_keys_are_incomplete_while_one_older_row_lacks_them():
    assert bq.key_columns_complete(_KeyClient(PLAYER_COLS, missing=1), "RAW_APIF_PLAYERS") is False
    assert bq.key_columns_complete(_KeyClient(PLAYER_COLS, missing=0), "RAW_APIF_PLAYERS") is True


def test_the_check_counts_unmarked_rows_not_rows_without_keys():
    client = _KeyClient(SQUAD_COLS, missing=0)
    assert bq.key_columns_complete(client, "RAW_APIF_SQUADS") is True
    assert "COUNTIF(keys_written IS NULL)" in client.queries[0]


def _lookup_sql(client, run):
    run(client)
    return [q for q in client.queries if "COUNTIF" not in q][-1]


LOOKUPS = {
    "captured_player_team_seasons": (
        PLAYER_COLS,
        lambda c: squads.captured_player_team_seasons(types.SimpleNamespace(client=c, errors=[])),
    ),
    "captured_team_seasons": (
        SQUAD_COLS,
        lambda c: player_squads.captured_team_seasons(types.SimpleNamespace(client=c, errors=[])),
    ),
    "player universe": (PLAYER_COLS, lambda c: player_universe.query_player_universe(c, 2025)),
}


def test_each_lookup_reads_no_payload_once_every_row_has_keys():
    for name, (cols, run) in LOOKUPS.items():
        sql = _lookup_sql(_KeyClient(cols, missing=0), run)
        assert "payload" not in sql.lower(), f"{name} still reads the payload: {sql}"


def test_each_lookup_reads_the_payload_while_a_row_lacks_keys():
    for name, (cols, run) in LOOKUPS.items():
        sql = _lookup_sql(_KeyClient(cols, missing=3), run)
        assert "json_query_array" in sql.lower(), f"{name} skipped the payload: {sql}"


def test_per_team_coverage_reads_players_keys_not_payload(monkeypatch):
    monkeypatch.setattr(completeness, "_latest_snapshot_timestamps", lambda client, name: {})
    expectations = {"BL1": {"team_ids": {1}, "reference_season": 2025}}

    typed = _KeyClient(PLAYER_COLS, missing=0)
    completeness.read_per_team_coverage(typed, expectations)
    players_sql = [q for q in typed.queries if "'PLAYERS' AS entity" in q][0]
    assert "payload" not in players_sql and "ts.season = 2025" in players_sql

    legacy = _KeyClient(PLAYER_COLS, missing=1)
    completeness.read_per_team_coverage(legacy, expectations)
    players_sql = [q for q in legacy.queries if "'PLAYERS' AS entity" in q][0]
    assert "JSON_QUERY_ARRAY(p.payload" in players_sql


# --- latest payloads: one read per table for every league ---


class _Arrow:
    def __init__(self, rows):
        self._cols = {
            "league_code": [r[0] for r in rows],
            "ingested_at": [r[1] for r in rows],
            "payload": [r[2] for r in rows],
        }

    def column(self, name):
        return types.SimpleNamespace(to_pylist=lambda: self._cols[name])


class _LatestClient:
    def __init__(self, stamps, rows):
        self.stamps = stamps
        self.rows = rows
        self.calls: list[tuple[str, list]] = []

    def get_table(self, table_id):
        return types.SimpleNamespace(schema=[])

    def query(self, sql, job_config=None):
        params = list(job_config.query_parameters)
        self.calls.append((sql, params))
        if "MAX(ingested_at)" in sql:
            rows = [types.SimpleNamespace(league_code=lc, ts=ts) for lc, ts in self.stamps.items()]
            return types.SimpleNamespace(result=lambda: iter(rows))
        arrow = _Arrow(self.rows)
        return types.SimpleNamespace(
            result=lambda: types.SimpleNamespace(to_arrow=lambda create_bqstorage_client: arrow)
        )


def test_latest_payloads_take_two_queries_for_any_number_of_leagues():
    t1 = dt.datetime(2026, 11, 29, 4, 10, tzinfo=UTC)
    t0 = dt.datetime(2026, 11, 28, 4, 10, tzinfo=UTC)
    client = _LatestClient(
        {"BL1": t1, "PL": t0},
        [
            ("BL1", t1, json.dumps({"n": "BL1 new"})),
            ("PL", t0, {"n": "PL latest"}),
            # PL's older row shares BL1's timestamp, which is in the list; it is not PL's latest.
            ("PL", t1, {"n": "PL wrong"}),
        ],
    )

    out = bq.read_latest_payloads_by_league(client, "RAW_APIF_FIXTURES_NEXT", ["PL", "BL1", "PL"])

    assert out == {"BL1": {"n": "BL1 new"}, "PL": {"n": "PL latest"}}
    assert len(client.calls) == 2
    payload_sql, params = client.calls[1]
    assert "ingested_at IN UNNEST(@stamps)" in payload_sql
    stamps = next(p for p in params if p.name == "stamps")
    assert sorted(stamps.values) == [t0, t1]


def test_latest_payloads_issue_no_query_without_leagues():
    client = _LatestClient({}, [])
    assert bq.read_latest_payloads_by_league(client, "RAW_APIF_LEAGUES", []) == {}
    assert client.calls == []


def test_the_fixtures_cache_uses_the_payload_read_before_the_loop(monkeypatch):
    from ingestion.api_football.loads import fixtures

    def _no_read(*a, **k):
        raise AssertionError("fixtures read its own latest payload despite the pre-loop read")

    monkeypatch.setattr(fixtures, "read_latest_payload_json", _no_read)
    monkeypatch.setattr(fixtures.errors_quota, "_http_quota_exhausted", True)
    ctx = types.SimpleNamespace(client=None, errors=[], latest_fixtures={"BL1": {"response": []}})

    fixtures.fetch_merge_and_persist_fixtures(ctx, "BL1", 78, [2025])
