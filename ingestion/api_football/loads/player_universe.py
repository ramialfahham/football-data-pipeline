"""Players still to fetch for the per-player endpoints, derived from RAW_APIF_PLAYERS and, for
/players/profiles, from the match line-ups in RAW_APIF_FIXTURE_DETAILS.

league_code on each player is ingest provenance (the MIN over leagues that surfaced them).
"""

from __future__ import annotations

import os

from google.cloud import bigquery
from google.api_core.exceptions import NotFound

from ..bigquery import key_columns_complete
from ..settings import DATASET_ID, GCP_PROJECT_ID, raw_table


def _min_season() -> int:
    raw = os.getenv("API_FOOTBALL_PLAYER_UNIVERSE_MIN_SEASON", "").strip()
    if raw:
        try:
            return int(raw)
        except ValueError:
            pass
    return 2025


def _fq(entity: str) -> str:
    return f"`{GCP_PROJECT_ID}.{DATASET_ID}.{raw_table(entity)}`"


def _query_universe(client: bigquery.Client, min_season: int) -> list[tuple[int, str]]:
    typed_sql = f"""
    select player_id, min(league_code) as provenance_league_code
    from {_fq('PLAYERS')}, unnest(team_seasons) as ts, unnest(ts.player_ids) as player_id
    where ts.season >= @min_season
    group by player_id
    """
    payload_sql = f"""
    with all_snapshots as (
        -- RAW_APIF_PLAYERS stores one row per (team, season); read ALL rows faithfully (no
        -- latest-snapshot qualify) — the universe is a player_id SET, deduped by the group by
        -- below, so reading every row only adds duplicates that collapse. Mirrors stg_apif__players.
        select payload, league_code
        from {_fq('PLAYERS')}
    ),
    players as (
        select
            all_snapshots.league_code,
            safe_cast(json_value(team_block, '$.season') as int64) as season,
            safe_cast(json_value(player_el, '$.player.id') as int64) as player_id
        from all_snapshots,
            unnest(json_query_array(json_query(all_snapshots.payload, '$.response'), '$')) as team_block,
            unnest(json_query_array(json_query(team_block, '$.players_payload'), '$')) as player_el
    )
    select player_id, min(league_code) as provenance_league_code
    from players
    where season >= @min_season and player_id is not null
    group by player_id
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("min_season", "INT64", min_season)]
    )
    sql = typed_sql if key_columns_complete(client, raw_table("PLAYERS")) else payload_sql
    return [
        (int(row["player_id"]), str(row["provenance_league_code"]))
        for row in client.query(sql, job_config=job_config).result()
    ]


def _query_lineup_players(client: bigquery.Client, min_season: int) -> list[tuple[int, str]]:
    """Every player of a match line-up, starting XI and substitutes; empty when the table does
    not exist yet.

    RAW_APIF_FIXTURE_DETAILS has no key columns, so this always reads the payload. It holds every
    fetch of a fixture; the group by collapses the repeats.
    """
    sql = f"""
    select player_id, min(fd.league_code) as provenance_league_code
    from {_fq('FIXTURE_DETAILS')} as fd,
        unnest(json_query_array(fd.payload, '$.lineups')) as lineup_el,
        unnest(array_concat(
            json_query_array(lineup_el, '$.startXI'), json_query_array(lineup_el, '$.substitutes')
        )) as line_el,
        unnest([safe_cast(json_value(line_el, '$.player.id') as int64)]) as player_id
    where safe_cast(json_value(fd.payload, '$.league.season') as int64) >= @min_season
        and player_id is not null
    group by player_id
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("min_season", "INT64", min_season)]
    )
    try:
        return [
            (int(row["player_id"]), str(row["provenance_league_code"]))
            for row in client.query(sql, job_config=job_config).result()
        ]
    except NotFound:
        return []


def _existing_player_ids(client: bigquery.Client, target_entity: str) -> set[int]:
    """Empty when the target table does not exist yet."""
    sql = f"""
    select distinct safe_cast(json_value(item, '$.player_id') as int64) as player_id
    from {_fq(target_entity)},
        unnest(json_query_array(json_query(payload, '$.response'), '$')) as item
    where safe_cast(json_value(item, '$.player_id') as int64) is not null
    """
    try:
        return {int(row["player_id"]) for row in client.query(sql).result()}
    except NotFound:
        return set()


def query_player_universe(
    client: bigquery.Client,
    min_season: int | None = None,
) -> list[tuple[int, str]]:
    """Lets the orchestrator compute the universe once and share it with both per-player loaders."""
    return _query_universe(client, _min_season() if min_season is None else min_season)


def players_needing(
    client: bigquery.Client,
    target_entity: str,
    min_season: int | None = None,
    universe: list[tuple[int, str]] | None = None,
    include_lineup_players: bool = False,
) -> dict[str, list[int]]:
    """Universe minus players already in the target, grouped by provenance league_code.

    `universe` is a shareable precomputed result; the target-table read is not, since the target
    differs per call and is written between them. `include_lineup_players` adds the line-up
    players the universe lacks, under the league of their line-up.
    """
    ms = _min_season() if min_season is None else min_season
    already = _existing_player_ids(client, target_entity)
    rows = _query_universe(client, ms) if universe is None else list(universe)
    if include_lineup_players:
        in_universe = {player_id for player_id, _ in rows}
        rows += [row for row in _query_lineup_players(client, ms) if row[0] not in in_universe]
    by_league: dict[str, list[int]] = {}
    for player_id, league_code in rows:
        if player_id in already:
            continue
        by_league.setdefault(league_code, []).append(player_id)
    for league_code in by_league:
        by_league[league_code].sort()
    return by_league
