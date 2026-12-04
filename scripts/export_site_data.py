"""Per-entity export for the v2 site (#365, epic #361).

Turns the dbt marts into one JSON file per entity the website has a page for, so
the Astro build (#368) can render "one template x N entities". This is the engine
of the programmatic site: marts -> per-entity JSON -> templates -> pages.

ADDITIVE and isolated: it does not touch the legacy ``export_pages_data.py``.
The Matchday IQ MVP it once ran alongside is RETIRED (offline, Pages deleted,
``site/`` frozen), so there is no cutover to wait for; #377 is now the go-live of
v2 itself. Output is a build artifact (gitignored), not committed.

Contract: ``docs/site_architecture.md`` section 5 (template -> export file -> mart).
Data is locale-independent; display labels resolve at build time from the metric
catalogue i18n keys. Nulls are preserved (the UI renders "-", never a fake zero).

This first slice covers the two cleanest complete marts — team profiles and
player profiles (+ match log) — and establishes the framework (slug map +
manifest). Fixtures, competitions, standings, leaderboards and the landing feed
are fast-follows that reuse these helpers.

Run:
    python scripts/export_site_data.py --out artifacts/site_data
    python scripts/export_site_data.py --entities teams --sample 50   # quick check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import unicodedata
from datetime import datetime, timezone

GCP_PROJECT = "football-data-pipeline-gcp"
MARTS_DATASET = "marts"
DEFAULT_OUT = "artifacts/site_data"
ENTITY_TYPES = ("teams", "players", "fixtures", "competitions", "nav",
                "leaderboards", "glossary", "metric_groups", "metric_rows", "landing",
                "competition_index", "matches", "teams_index", "players_index")
# What each entity writes under the output folder, by top-level name (a folder ends in "/").
ENTITY_OUTPUTS = {
    "teams": ("teams/",),
    "players": ("players/", "player_pages.json", "player_peers/"),
    "fixtures": ("fixtures/",),
    "competitions": ("competitions/",),
    "nav": ("nav.json",),
    "leaderboards": ("leaderboards/",),
    "glossary": ("metrics.json",),
    "metric_groups": ("metric_groups.json",),
    "metric_rows": ("metric_rows.json", "player_metric_rows.json"),
    "landing": ("landing.json",),
    "competition_index": ("competition_index.json",),
    "matches": ("matches/",),
    "teams_index": ("teams_index.json",),
    "players_index": ("players_index.json",),
}
# The entities the built pages read: the deploy export and the nightly site job take exactly these.
DEPLOY_ENTITIES = tuple(e for e in ENTITY_TYPES if e not in ("nav", "leaderboards", "glossary"))
REGISTRY_PATH = "docs/competition_registry.yml"
CATALOGUE_SEED_PATH = "dbt_project/seeds/metric_catalogue.csv"
METRIC_MAP_PATH = "dbt_project/seeds/metric_map.csv"
COMPETITION_TYPES_SEED_PATH = "dbt_project/seeds/competition_types.csv"
STRINGS_PATH = "site_v2/src/i18n/strings.ts"
SENTENCE_LANGS = ("en", "de", "fi")

# The competition page's Rankings tab (GitLab #129, #151): the twelve team boards and the thirteen
# player boards. Each tuple is a filter; the payload carries its boards in the catalogue's order
# (`_in_catalogue_order`), and the page groups them by metric_group in metric_groups.json's order.
# These are the marts' own metric_key values; `tests/test_leaderboard_board_sets.py` pins each
# tuple to its mart's Jinja list and to the yml's accepted_values, so the three cannot drift.
_COMPETITION_TEAM_BOARDS = (
    "goals_per_match", "goals_against_per_match",
    "shots_on_goal_per_match", "shots_on_goal_against_per_match", "shots_on_goal_difference_per_match",
    "passes_per_match", "passes_accuracy_pct",
    "defensive_actions_per_match",
    "duels_per_match", "duels_won_pct",
    "cards_yellow", "cards_red",
)
_COMPETITION_PLAYER_BOARDS = (
    "goals_player", "assists_player",
    "shots_on_goal_player", "finishing_efficiency_player_pct",
    "passes_player", "passes_key_player", "passes_accuracy_player_pct",
    "dribbles_attempts_player", "duels_player",
    "defensive_actions_player",
    "cards_yellow_player", "cards_red_player",
    "saves_player",
)
# The metrics of the match page's Form comparison and of the player page's comparisons. Each set is a
# filter: a metric's place in the catalogue orders the rows and never decides whether a page shows it.
# `tests/test_form_comparison_metric_set.py` pins each set.
_FORM_COMPARISON_METRICS = frozenset({
    "goals_per_match", "goals_against_per_match", "clean_sheets",
    "shots_per_match", "shots_on_goal_per_match", "shots_on_goal_against_per_match",
    "shots_inside_box_per_match", "shots_inside_box_pct", "shots_on_goal_pct", "finishing_efficiency_pct",
    "passes_per_match", "passes_accurate_per_match", "passes_accuracy_pct", "passes_key_per_match",
    "passes_share_pct",
    "dribbles_attempts_per_match", "dribbles_success_per_match", "dribbles_success_pct",
    "duels_per_match", "duels_won_per_match", "duels_won_pct",
    "defensive_actions_per_match", "tackles_per_match", "interceptions_per_match", "blocks_per_match",
    "saves_per_match", "saves_pct",
    "corners_per_match", "corners_against_per_match", "free_kicks_per_match",
    "fouls_per_match", "offsides_per_match", "cards_yellow", "cards_red",
})
_PLAYER_COMPARISON_METRICS = frozenset({
    "goals_per90", "assists_per90", "scorer_points_per90",
    "shots_per90", "shots_on_goal_per90", "shots_on_goal_player_pct", "finishing_efficiency_player_pct",
    "passes_per90", "passes_accuracy_player_pct", "passes_key_per90", "ball_actions_per90",
    "dribbles_success_per90", "dribbles_success_player_pct", "duels_won_per90", "duels_won_player_pct",
    "defensive_actions_per90", "tackles_per90", "interceptions_per90", "blocks_per90",
    "saves_per90", "saves_player_pct", "goals_against_per90",
    "fouls_per90", "offsides_per90",
})
# The played match page's Match leaders: mart_leaderboards' match boards, a filter like the tuples
# above, carried in the catalogue's order. The warehouse cuts each board at three.
_MATCH_PLAYER_BOARDS = (
    "shots_player", "passes_player", "passes_key_player", "ball_actions_player", "dribbles_attempts_player",
    "duels_won_player", "defensive_actions_player", "fouls_player",
)
# Five rows per board on a competition page (#129 board rules); the warehouse ranks and orders,
# this is the cut.
_COMPETITION_BOARD_ROWS = 5
# The Statistics pages' boards, one per metric and form, as filters over the boards the two marts
# rank; the payload carries every ranked row of each, in the catalogue's order.
_STATISTICS_PLAYER_BOARDS = (
    "goals_player", "goals_per90", "assists_player", "assists_per90",
    "scorer_points_player", "scorer_points_per90", "goals_penalty_player", "contribution_player_pct",
    "shots_per90", "shots_on_goal_per90", "shots_on_goal_player_pct", "finishing_efficiency_player_pct",
    "passes_per90", "passes_accurate_per90", "passes_accuracy_player_pct", "passes_key_per90",
    "ball_actions_per90",
    "dribbles_attempts_per90", "dribbles_success_per90", "dribbles_success_player_pct",
    "duels_per90", "duels_won_per90", "duels_won_player_pct",
    "defensive_actions_per90", "tackles_per90", "interceptions_per90", "blocks_per90",
    "saves_player", "saves_per90", "saves_player_pct", "goals_against_per90",
    "cards_yellow_player", "cards_red_player", "penalty_committed_player", "fouls_per90", "offsides_per90",
)
_STATISTICS_TEAM_BOARDS = (
    "goals", "goals_per_match", "goals_against", "goals_against_per_match",
    "clean_sheets", "clean_sheets_pct", "goals_penalty",
    "shots_per_match", "shots_on_goal_per_match", "shots_inside_box_per_match", "shots_inside_box_pct",
    "shots_on_goal_pct", "finishing_efficiency_pct",
    "shots_on_goal_against_per_match", "shots_on_goal_difference_per_match",
    "passes_per_match", "passes_accurate_per_match", "passes_accuracy_pct", "passes_key_per_match",
    "passes_share_pct",
    "dribbles_attempts_per_match", "dribbles_success_per_match", "dribbles_success_pct",
    "duels_per_match", "duels_won_per_match", "duels_won_pct",
    "defensive_actions_per_match", "tackles_per_match", "interceptions_per_match", "blocks_per_match",
    "saves_per_match", "saves_pct",
    "corners_per_match", "corners_against_per_match",
    "cards_yellow", "cards_red", "fouls_per_match", "offsides_per_match",
)
STATISTICS_COMPETITIONS_SEED_PATH = "dbt_project/seeds/statistics_competitions.csv"
# The HOME page's Top players boards: four boards, one metric each, carried in the catalogue's order.
# ⚠ SEPARATE from _STATISTICS_PLAYER_BOARDS above, which serves the per-league leaderboards payload —
# a different consumer with a different board set. Sharing one list would couple two surfaces that
# have changed independently (the home set was cut from nine boards to four while the leaderboards
# set was not).
# ⚠ These are the MART's keys. #40's own table lists the CATALOGUE ids (`goals`, `passes_total`);
# the mart suffixes them `_player`. The board's NAME is its catalogue `label_i18n_key`'s entry in strings.ts.
_HOME_PLAYER_BOARDS = ("goals_player", "assists_player", "passes_player", "passes_key_player")
# The HOME page's Top teams boards: four boards carried in the catalogue's order, locked alongside
# the player set. These are `mart_team_leaderboards`' own `metric_key` values and the catalogue's team
# `metric_id`s — the same string, unlike the player boards where the mart suffixes `_player`.
# ⚠ They do NOT share a number format: goals and shots on goal are `decimal_1`, passes and duels are
# `decimal_0`. The format travels with each board from the catalogue for that reason.
_HOME_TEAM_BOARDS = (
    "goals_per_match", "shots_on_goal_per_match", "passes_per_match", "duels_per_match",
)
# Top 7 per board, raised from 5, and applying to Top teams as well.
_HOME_BOARD_ROWS = 7


# Join/identity keys dropped from each per-side block in the fixture payload
# (they live at the fixture top level or are join plumbing, not display data).
_W1_DROP = {"fixture_sk", "team_sk", "is_home"}
_W2_DROP = {"upcoming_fixture_sk", "team_sk", "is_home"}
_CTX_DROP = {"fixture_sk", "team_sk", "season_sk"}
_H2H_DROP = {"team_sk", "opponent_team_sk", "pair_key", "is_canonical"}
_FW_DROP = {"upcoming_fixture_sk", "team_sk", "entity_type", "season_api_year", "window_type"}
# Players to watch: its boards, carried in the catalogue's order, and the mart rank that places a
# side's players on each.
_MATCH_WATCH_BOARDS = ("scorer_points_player", "ball_actions_per90")
_PLAYERS_TO_WATCH_RANKS = {
    "scorer_points_player": "scorer_points_rank",
    "ball_actions_per90": "ball_actions_per90_rank",
}

# The competition_type -> nav group MAPPING now lives in the competition_types seed
# (display_group column, GAP-19.3), read via _display_group_of_type() — no hardcoded
# dict here. _GROUP_ORDER is the display ORDER of the groups (site_architecture.md
# section 4): a presentation constant, not a per-competition-type mapping.
_GROUP_ORDER = ["leagues", "cups", "continental-club", "national-teams"]
# Only these types get a country hub (real nations); international comps live in groups only.
_DOMESTIC_TYPES = {"domestic_league", "domestic_cup", "domestic_super_cup"}

# ⚠ `_HERO_FIXTURE_LIMIT = 12` USED TO LIVE HERE and is GONE. It was reasoned — 10_home.md measured
# that twelve filled the first screenful across two or three competitions on every day sampled —
# but it does not SCALE: as competitions are onboarded, twelve slots hold fewer and fewer of them,
# so the block narrows exactly as the site broadens. The ruling: show what there is; more matches
# come as more competitions are ingested.
#
# The replacement is the natural unit, not another number: every match on the NEXT DAY THAT HAS
# FOOTBALL (`group_upcoming_fixtures`). That does not reopen what GAP-02 settled — "today's
# matches" was rejected for rendering one row on some days, and "the next day that HAS matches" is
# never empty by construction.


# --------------------------------------------------------------------------- #
# Pure helpers (unit-tested without BigQuery)
# --------------------------------------------------------------------------- #
def _kebab(name: str | None) -> str:
    """Lowercase ASCII kebab of a name (accents folded; non-alphanumerics -> '-')."""
    base = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-zA-Z0-9]+", "-", base).strip("-").lower()


def player_slug_with_id(name: str | None, entity_id: int) -> str:
    """PLAYER URL slug: ``{kebab-name}-{id}``.

    Named for its one remaining caller on purpose. Team slugs are NOT built here any
    more -- they are derived in the warehouse and served on ``mart_team_profile`` as
    ``team_slug`` (#852), because assigning an identifier is derivation and this script
    is the consumption layer (#846). Calling this for a team would put the provider id
    back in a team URL, which is ruled out.

    Two things a reader should not trust from the old version of this docstring:
    it claimed the id suffix gave "stability across renames" -- it does not, because
    the name half is recomputed from the current name on every export, which is #843.
    And ``_kebab`` DELETES any character NFKD cannot decompose, so a player named
    Sigurðsson still loses a letter here. The transliteration fix landed for teams
    only; players inherit it when player slugs move to the warehouse.
    """
    base = _kebab(name)
    return f"{base}-{entity_id}" if base else str(entity_id)


def group_fixtures_by_round(rows: list[dict]) -> list[dict]:
    """A competition-season's fixtures as the Matchdays tab reads them: one entry per round, the
    rows in the warehouse's fixture_order (rounds in sequence, each round by kick-off), so the
    round order and the row order are both served. Every value is a served column of
    mart_competition_fixtures; the slug is the warehouse's, the played flag and the two matchday
    flags are carried through. Nothing is selected, ranked or computed here."""
    rounds: dict = {}
    for r in sorted(rows, key=lambda r: r["fixture_order"]):
        rnd = rounds.setdefault(r["round"], {
            "round": r["round"],
            "round_label_i18n_key": r.get("round_label_i18n_key"),
            "round_number": r.get("round_number"),
            "round_letter": r.get("round_letter"),
            "round_order": r.get("round_order"),
            "round_sequence": r.get("round_sequence"),
            "is_next_round": bool(r.get("is_next_round")),
            "fixtures": [],
        })
        rnd["fixtures"].append({k: v for k, v in r.items()
                                if k not in ("round", "round_label_i18n_key", "round_number",
                                             "round_letter", "round_order", "round_sequence",
                                             "is_next_round", "fixture_order")})
    return list(rounds.values())


def _drop(row: dict, keys: set[str]) -> dict:
    return {k: v for k, v in row.items() if k not in keys}


def _bigquery_rows_to_dicts(rows) -> list[dict]:
    return [dict(row.items()) for row in rows]


def _featured_season_row(rows: list[dict]) -> dict:
    """The row the entity's page opens on, and the row its top-level identity comes from.

    SELECTION of a served flag, never a decision. `is_featured_season` is computed in
    mart_team_profile / mart_player_profile (#846), because picking here was window selection in
    the consumption layer (layering.md) and because the same rule was written three times and had
    already drifted. It picked on recency alone, which is wrong for a player: their most recent
    football is genuinely the summer tournament, so a player who has just played one took their
    top-level position from that squad rather than from their club.

    Raises rather than falling back. A fallback to recency is the exact defect this removes, and a
    missing flag is a data gap to fix in the mart -- never to bridge here.
    """
    featured = [r for r in rows if r.get("is_featured_season")]
    if len(featured) != 1:
        raise ValueError(
            f"expected exactly 1 row with is_featured_season, found {len(featured)}. "
            "The warehouse decides the opening season (#846); the export must not choose one."
        )
    return featured[0]


# Display fields kept from a mart_team_fixtures row (GAP-15). Internal keys
# (team_sk, fixture_sk, opponent_team_sk, league_code, season_api_year, the ranks,
# has_result, is_upcoming) are dropped — the published row is display-only. The
# per-fixture deep-link (fixture URL identity) is GAP-19, deliberately absent here.
_TEAM_FIXTURE_FIELDS = (
    "opponent_name", "opponent_logo_url", "is_home", "kickoff_datetime", "kickoff_local",
    "kickoff_zone_label", "round_name", "goals_for", "goals_against", "result", "status_short",
    "shootout_for", "shootout_against", "result_after_shootout",
)


def _shape_team_fixture(row: dict) -> dict:
    return {k: row.get(k) for k in _TEAM_FIXTURE_FIELDS}


def _shape_schedule_fixture(row: dict) -> dict:
    """A schedule row: the display fields plus what the page needs to group, link and pick the
    next match per competition (the match id, the competition, the mart's upcoming_rank)."""
    return {
        "fixture_id": int(row["fixture_sk"]),
        "league_code": row.get("league_code"),
        "upcoming_rank": row.get("upcoming_rank"),
        **_shape_team_fixture(row),
    }


def _team_schedule(fixture_rows: list[dict], featured_year) -> dict:
    """The Matches tab's schedule: every scheduled match in the mart's upcoming_order, and every
    result of the featured season's year in its result_order. Selection on the mart's orders."""
    upcoming = sorted(
        (fr for fr in fixture_rows if fr.get("upcoming_order") is not None),
        key=lambda fr: fr["upcoming_order"],
    )
    results = sorted(
        (fr for fr in fixture_rows
         if fr.get("result_order") is not None and fr.get("season_api_year") == featured_year),
        key=lambda fr: fr["result_order"],
    )
    return {
        "upcoming": [_shape_schedule_fixture(fr) for fr in upcoming],
        "results": [_shape_schedule_fixture(fr) for fr in results],
    }


def _shape_squad_member(row: dict, career: dict | None = None) -> dict:
    """One mart_roster row -> a squad member. Identity from the roster row; the per-club
    season stats (appearances / mins-per-app / goals_player / assists_player) are JOINED from that
    player's mart_player_career row for the same (league_code, season) — selection, not
    derivation: minutes_per_appearance is the mart's precomputed column, never divided
    here. A member with no career row never appeared in a finished-match squad -> stats
    null (the page shows "–" appearances). player_position is
    carried RAW — the GK/DEF/MID/ATT grouping is frontend display. Internal keys
    (team_sk, season_sk, ...) are dropped; no slug (the frontend slugifies)."""
    return {
        "player_id": int(row["player_sk"]),
        "name": row.get("player_name"),
        "position": row.get("player_position"),
        "nationality": row.get("player_nationality"),
        "birth_date": row.get("player_birth_date"),
        "photo": row.get("player_photo_url"),
        "appearances": career.get("appearances") if career else None,
        "minutes_per_appearance": career.get("minutes_per_appearance") if career else None,
        "goals": career.get("goals_player") if career else None,
        "assists": career.get("assists_player") if career else None,
    }


def _venue_block(row: dict) -> dict | None:
    """The team's home venue -> {name, city, capacity}, or None when the team has no venue
    data (honest absence). Identity from dim_team (via the mart); the export does not derive it."""
    name = row.get("venue_name")
    city = row.get("venue_city")
    capacity = row.get("venue_capacity")
    if name is None and city is None and capacity is None:
        return None
    return {"name": name, "city": city, "capacity": capacity}


def deserved_scatter_index(all_profile_rows: list[dict]) -> dict:
    """Index the deserved-vs-actual scatter by (league_code, season_api_year).

    The team page's hero plots every team in the league-season: shots-on-target
    difference per match (x) against points won (y), with the model's
    `deserved_points` as the trend line. That is a LEAGUE-SEASON property, not a
    team one, so it is built once from the whole `mart_team_profile` and attached
    to each team's matching season. Selection only — every value is a column the
    model already computed (`deserved_points` is its least-squares fit); nothing
    is derived or re-fitted here (consumption-layer contract).

    Only rows with a non-null `deserved_points` are included, so non-domestic /
    non-single-ladder league-seasons yield no entry and the hero renders its
    absent state rather than a broken scatter.
    """
    idx: dict = {}
    for r in all_profile_rows:
        if r.get("deserved_points") is None:
            continue
        key = (r.get("league_code"), r.get("season_api_year"))
        idx.setdefault(key, []).append({
            "team_sk": int(r["team_sk"]),
            "name": r.get("team_name"),
            "sotd": r.get("shots_on_goal_difference_per_match"),
            "points": r.get("points"),
            "deserved": r.get("deserved_points"),
        })
    return idx


def league_strip_index(all_benchmark_rows: list[dict]) -> dict:
    """Index every club's value per metric by (league_code, season_api_year), for the Team page's
    strip plot. A league-season property like the deserved scatter, so it is built once from the
    whole `mart_team_competition_benchmarks` and attached to each team's matching season. Selection
    only: the clubs are the ones the mart ranks, in team_sk order."""
    idx: dict = {}
    for r in sorted(all_benchmark_rows, key=lambda r: (r.get("metric_key") or "", int(r["team_sk"]))):
        key = (r.get("league_code"), r.get("season_api_year"))
        metrics = idx.setdefault(key, {})
        metrics.setdefault(r.get("metric_key"), []).append({
            "team_sk": int(r["team_sk"]),
            "name": r.get("team_name"),
            "value": r.get("metric_value"),
        })
    return idx


# Display fields kept from a mart_team_competitions row: the Team page's Competitions block.
_TEAM_COMPETITION_FIELDS = (
    "league_code", "competition_type", "entity_type", "standing_group_name", "standing_rank",
    "played", "wins", "draws", "losses", "goals_for", "goals_against", "points",
    "latest_played_round_label_i18n_key", "latest_played_round_number", "latest_played_round_letter",
    "reached_round_label_i18n_key", "reached_round_number", "reached_round_letter",
    "reached_round_stage_kind", "cup_status",
)


def shape_team_payload(
    profile_rows: list[dict],
    fixture_rows: list[dict] | None = None,
    roster_rows: list[dict] | None = None,
    benchmark_rows: list[dict] | None = None,
    scatter_index: dict | None = None,
    career_rows: list[dict] | None = None,
    strip_index: dict | None = None,
    competition_rows: list[dict] | None = None,
    recent_rows: list[dict] | None = None,
    season_labels: dict | None = None,
    window_rows: list[dict] | None = None,
) -> dict:
    """One team's mart_team_profile rows (+ mart_team_fixtures + mart_roster +
    mart_team_competition_benchmarks rows) -> the team page payload.

    recent_rows: that team's team-window rows of mart_team_momentum_window (its last five matches).
    season_labels: (league_code, season_api_year) -> the season's label from dim_competition_season.

    profile_rows: every (team, competition-season) profile row for a single team_sk.
    fixture_rows: that team's ranked mart_team_fixtures rows, every scheduled match and every
        result (next + last-5 per season, and the schedule).
    roster_rows: that team's mart_roster rows (the roster identity, per season; GAP-20).
    career_rows: that team's mart_player_career rows — per-player season stats joined onto the
        roster below (GAP-22).
    benchmark_rows: that team's mart_team_competition_benchmarks rows (rank-vs-league per season; GAP-23).
    window_rows: that team's mart_team_page_window_metrics rows (This season and Compared with last
        season over all the club's competitions); none for a national team.
    """
    featured = _featured_season_row(profile_rows)
    team_id = int(featured["team_sk"])
    seasons = sorted(
        profile_rows,
        key=lambda r: (r.get("season_api_year") or 0, r.get("league_code") or ""),
        reverse=True,
    )
    fixtures_by_season: dict = {}
    for fr in fixture_rows or []:
        fixtures_by_season.setdefault(
            (fr.get("league_code"), fr.get("season_api_year")), []
        ).append(fr)
    roster_by_season: dict = {}
    for rr in roster_rows or []:
        roster_by_season.setdefault(
            (rr.get("league_code"), rr.get("season_api_year")), []
        ).append(rr)
    benchmark_by_season: dict = {}
    for br in benchmark_rows or []:
        benchmark_by_season.setdefault(
            (br.get("league_code"), br.get("season_api_year")), []
        ).append(br)
    # Squad tab: per-player season stats keyed by (league_code, season, player_sk), joined onto each
    # squad member below. mart_player_career is per-club, so this key uniquely picks the member's row.
    career_by_key: dict = {}
    for cr in career_rows or []:
        career_by_key[
            (cr.get("league_code"), cr.get("season_api_year"), cr.get("player_sk"))
        ] = cr

    seasons_out = []
    for r in seasons:
        s = _strip_identity(r)
        s.pop("season_label", None)
        s["season_label"] = (season_labels or {}).get((s.get("league_code"), s.get("season_api_year")))
        frs = fixtures_by_season.get((s.get("league_code"), s.get("season_api_year")), [])
        nxt = next((fr for fr in frs if fr.get("upcoming_rank") == 1), None)
        recent = sorted(
            (fr for fr in frs if 1 <= (fr.get("recency_rank") or 0) <= 5),
            key=lambda fr: fr["recency_rank"],
        )
        s["next_fixture"] = _shape_team_fixture(nxt) if nxt else None
        s["recent_results"] = [_shape_team_fixture(fr) for fr in recent]
        # GAP-20 + Squad tab: the roster for this (competition, season), each member joined to its
        # per-player career stats (career_by_key) below. Omit unresolved-player
        # rows (null player_name — guarded upstream by the player_sk->dim_player relationships
        # DQ test); byte-stable order by player_sk (the frontend groups by position + sorts).
        squad_rows = roster_by_season.get((s.get("league_code"), s.get("season_api_year")), [])
        s["squad"] = [
            _shape_squad_member(
                rr,
                career_by_key.get(
                    (rr.get("league_code"), rr.get("season_api_year"), rr.get("player_sk"))
                ),
            )
            for rr in sorted(squad_rows, key=lambda rr: rr["player_sk"])
            if rr.get("player_name") is not None
        ]
        # GAP-23: rank-vs-league benchmark for this (competition, season) — a flat metrics[] list
        # (no position dimension); the frontend renders the LOCKED 16 per metrics_display.md.
        s["benchmarks"] = _shape_team_benchmarks(
            benchmark_by_season.get((s.get("league_code"), s.get("season_api_year")), [])
        )
        # Deserved-vs-actual hero scatter: every team in this league-season (sotd, points, deserved),
        # with the self team flagged. Present only for fittable (domestic single-ladder) seasons; its
        # absence is what makes the hero render its absent state (§ deserved-vs-actual, points).
        entries = (scatter_index or {}).get((s.get("league_code"), s.get("season_api_year")))
        if entries:
            s["deserved_scatter"] = [
                {"name": e["name"], "sotd": e["sotd"], "points": e["points"], "deserved": e["deserved"],
                 "is_self": e["team_sk"] == team_id}
                for e in entries
            ]
        # The strip plot: every club's value per metric in this league-season, the self team flagged.
        # The page compares the featured season and each competition of its year that is
        # benchmarked over its table rounds, so only those seasons carry it.
        strips = (strip_index or {}).get((s.get("league_code"), s.get("season_api_year")))
        season_bench = benchmark_by_season.get((s.get("league_code"), s.get("season_api_year")), [])
        table_phase = s.get("season_api_year") == featured.get("season_api_year") and any(
            br.get("round_stage_kind") == "table" for br in season_bench)
        # The Competitions block: every competition of the featured season's year, in the served
        # order.
        if s.get("is_featured_season"):
            s["competitions"] = [
                {k: cr.get(k) for k in _TEAM_COMPETITION_FIELDS}
                for cr in sorted(
                    (cr for cr in competition_rows or []
                     if cr.get("season_api_year") == s.get("season_api_year")),
                    key=lambda cr: cr.get("competition_order") or 0,
                )
            ]
        if strips and (s.get("is_featured_season") or table_phase):
            s["league_strip"] = [
                {"metric_key": key, "clubs": [
                    {"name": c["name"], "value": c["value"], "is_self": c["team_sk"] == team_id}
                    for c in clubs
                ]}
                for key, clubs in sorted(strips.items())
            ]
        seasons_out.append(s)

    return {
        "type": "team",
        "team_id": team_id,
        # Served, not computed: mart_team_profile carries team_slug, derived in the warehouse
        # from the corrected name (#852). A slug built here would be identity generation in the
        # consumption layer, and would reintroduce the provider id that is ruled out.
        "slug": featured.get("team_slug"),
        "name": featured.get("team_name"),
        "country": featured.get("team_country"),
        "crest": featured.get("team_logo_url"),
        "founded_year": featured.get("team_founded_year"),
        "venue": _venue_block(featured),
        "recent_matches": [
            _drop(r, _FW_DROP | {"league_code", "is_home"})
            for r in sorted(recent_rows or [], key=lambda r: r["recency_rank"])
        ],
        "schedule": _team_schedule(fixture_rows or [], featured.get("season_api_year")),
        "this_season": _team_this_season(
            window_rows or [],
            [cr for cr in competition_rows or [] if cr.get("season_api_year") == featured.get("season_api_year")],
        ),
        "last_season": _team_last_season(window_rows or []),
        "seasons": seasons_out,
    }


def _shape_team_benchmark_member(row: dict) -> dict:
    """One mart_team_competition_benchmarks row -> a Team-Stats metric entry (GAP-23). Select/reshape
    only: the rank already follows the metric's catalogue direction in the mart. No num/den atoms — the
    team mart carries none; team ratios use the adjacent-count-row mechanism (metrics_display.md)."""
    return {
        "metric_key": row.get("metric_key"),
        "metric_value": row.get("metric_value"),
        "rank": row.get("rank"),
        "team_count": row.get("team_count"),
        "league_median": row.get("league_median"),
        "league_p25": row.get("league_p25"),
        "league_p75": row.get("league_p75"),
        "vs_median_delta": row.get("vs_median_delta"),
    }


def _shape_team_benchmarks(rows: list[dict]) -> list[dict]:
    """A season's mart_team_competition_benchmarks rows -> a flat metrics[] list (GAP-23). No position
    grouping (teams have no positional peers, unlike the player Stats screen); ordered byte-stable by
    metric_key (the frontend orders by the catalogue's metric_group_order and metric_order). No
    derivation."""
    return [
        _shape_team_benchmark_member(r)
        for r in sorted(rows, key=lambda r: r.get("metric_key") or "")
    ]


def _player_cards(window_rows: list[dict]) -> dict:
    """A tab's cards: metric key -> value, blank where the warehouse leaves it blank."""
    return {r["metric_key"]: r.get("metric_value") for r in window_rows if r.get("is_card")}


def _player_last_season(window_rows: list[dict]) -> dict | None:
    """Compared with last season: both sides' minutes and each metric's two values. None when the
    player has no club minutes last season."""
    rows = sorted((r for r in window_rows if r.get("is_comparison")), key=lambda r: r["metric_key"])
    if not rows or rows[0].get("minutes_prev_season") is None:
        return None
    return {
        "minutes": rows[0].get("minutes"),
        "minutes_prev": rows[0].get("minutes_prev_season"),
        "metrics": [
            {"metric_key": r["metric_key"], "value": r.get("metric_value"),
             "value_prev": r.get("metric_value_prev_season")}
            for r in rows
        ],
    }


def _team_this_season(window_rows: list[dict], competition_rows: list[dict]) -> dict | None:
    """This season over all the club's competitions: its matches, wins and card counts, and the
    competitions in their served order. None for a team with no club window (a national team)."""
    if not window_rows:
        return None
    first = window_rows[0]
    order = {cr.get("league_code"): cr.get("competition_order") or 0 for cr in competition_rows}
    codes = sorted(first.get("league_codes") or [], key=lambda c: (c not in order, order.get(c, 0), c))
    return {
        "matches": first.get("matches"),
        "wins": first.get("wins"),
        "league_codes": codes,
        "cards": {r["metric_key"]: r.get("metric_value") for r in window_rows if r.get("is_card")},
        "comparison_keys": sorted(r["metric_key"] for r in window_rows if r.get("is_comparison")),
    }


def _team_last_season(window_rows: list[dict]) -> dict | None:
    """Compared with last season: both seasons' matches and each metric's two values. None when the
    club played no match last season."""
    rows = sorted((r for r in window_rows if r.get("is_comparison")), key=lambda r: r["metric_key"])
    if not rows or rows[0].get("matches_prev_season") is None:
        return None
    return {
        "matches": rows[0].get("matches"),
        "matches_prev": rows[0].get("matches_prev_season"),
        "metrics": [
            {"metric_key": r["metric_key"], "value": r.get("metric_value"),
             "value_prev": r.get("metric_value_prev_season")}
            for r in rows
        ],
    }


def _player_competition_filters(benchmark_rows: list[dict]) -> list[dict]:
    """A tab's competition filters in the mart's competition_order, each with the player's value,
    rank and median per metric. The other players' values are in the competition's peer file."""
    by_order: dict = {}
    for r in benchmark_rows:
        by_order.setdefault(r["competition_order"], []).append(r)
    out = []
    for order in sorted(by_order):
        rows = sorted(by_order[order], key=lambda r: r["metric_key"])
        out.append({
            "league_code": rows[0].get("league_code"),
            "season": rows[0].get("season_api_year"),
            "season_label": rows[0].get("season_label"),
            "position_group": rows[0].get("position_group"),
            "player_count": rows[0].get("position_player_count"),
            "metrics": [
                {"metric_key": r["metric_key"], "value": r.get("metric_value"),
                 "rank": r.get("rank_best_first"), "median": r.get("peer_median")}
                for r in rows
            ],
        })
    return out


def _player_squad_filter(player_id: int, squad_rows: list[dict], teams: dict) -> dict | None:
    """The Squad filter: the player's rank and the squad's median per metric, with the teammates'
    values for the strip. None when the player's page shows no Squad."""
    own = sorted((r for r in squad_rows if r["player_sk"] == player_id), key=lambda r: r["metric_key"])
    if not own:
        return None
    others: dict = {}
    for r in squad_rows:
        if r["player_sk"] != player_id:
            others.setdefault(r["metric_key"], []).append(r.get("metric_value"))
    return {
        "team": teams.get(int(own[0]["team_sk"])),
        "player_count": own[0].get("squad_player_count"),
        "metrics": [
            {"metric_key": r["metric_key"], "value": r.get("metric_value"), "rank": r.get("rank"),
             "median": r.get("squad_median"), "others": sorted(others.get(r["metric_key"], []))}
            for r in own
        ],
    }


def _player_recent_row(row: dict) -> dict:
    """A Recent matches row: the Team page's result row plus the player's own numbers."""
    return {
        "played_fixture_sk": int(row["fixture_sk"]),
        "played_league_code": row.get("league_code"),
        "played_kickoff_datetime": row.get("kickoff_datetime"),
        "home_away": "home" if row.get("is_home") else "away",
        "goals_for": row.get("goals_for"),
        "goals_against": row.get("goals_against"),
        "result": row.get("result"),
        "shootout_for": row.get("shootout_for"),
        "shootout_against": row.get("shootout_against"),
        "result_after_shootout": row.get("result_after_shootout"),
        "opponent_name": row.get("opponent_name"),
        "opponent_logo_url": row.get("opponent_logo_url"),
        "minutes": row.get("minutes_played"),
        "goals": row.get("goals_total"),
        "assists": row.get("goals_assists"),
        "ball_actions": row.get("ball_actions_player"),
        "on_bench": row.get("match_involvement") == "on_bench",
    }


def _player_recent_matches(page_tab: str, match_rows: list[dict]) -> list[dict]:
    """A tab's played matches, latest first. A squad member with none on the National team tab
    lists the matches on the bench."""
    latest = sorted(match_rows, key=lambda r: (r["kickoff_datetime"], r["fixture_sk"]), reverse=True)
    played = [_player_recent_row(r) for r in latest if r.get("match_involvement") == "played"]
    if played or page_tab != "national_team":
        return played
    return [_player_recent_row(r) for r in latest if r.get("match_involvement") == "on_bench"]


def shape_player_payload(
    profile: dict,
    window_rows: list[dict],
    benchmark_rows: list[dict],
    squad_rows: list[dict],
    match_rows: list[dict],
    next_rows: list[dict],
    teams: dict,
) -> dict:
    """One player's rows from the page's marts -> the Player page payload. Every choice is the
    warehouse's: the tabs, the club, the nation, the windows and the ranks. squad_rows hold each of
    the player's squads whole; next_rows hold the next matches of the club and the nation."""
    player_id = int(profile["player_sk"])
    club_id, nation_id = profile.get("current_club_team_sk"), profile.get("national_team_sk")

    def rows_of(rows: list[dict], page_tab: str) -> list[dict]:
        return [r for r in rows if r.get("page_tab") == page_tab]

    def next_matches(team_id) -> list[dict]:
        rows = sorted((r for r in next_rows if r.get("team_sk") == team_id), key=lambda r: r["upcoming_order"])
        return [_shape_schedule_fixture(r) for r in rows]

    def tab(page_tab: str, team_id) -> dict:
        windows = rows_of(window_rows, page_tab)
        return {
            "tab": page_tab,
            "team": teams.get(int(team_id)) if team_id is not None else None,
            "cards": _player_cards(windows),
            "next_matches": next_matches(team_id),
            "competitions": _player_competition_filters(rows_of(benchmark_rows, page_tab)),
            "squad": _player_squad_filter(player_id, rows_of(squad_rows, page_tab), teams),
            "last_season": _player_last_season(windows) if page_tab == "club" else None,
            "recent_matches": _player_recent_matches(page_tab, rows_of(match_rows, page_tab)),
        }

    tabs = []
    if profile.get("has_club_tab"):
        tabs.append(tab("club", club_id))
    if profile.get("has_national_team_tab"):
        tabs.append(tab("national_team", nation_id))
    return {
        "type": "player",
        "player_id": player_id,
        "slug": player_slug_with_id(profile.get("player_name"), player_id),
        "name": profile.get("player_full_name"),
        "photo": profile.get("player_photo_url"),
        "nationality": profile.get("player_nationality"),
        "age": profile.get("player_age"),
        "height": profile.get("player_height"),
        "position_group": profile.get("position_group"),
        "position_role": profile.get("position_role"),
        "season_label": profile.get("season_label"),
        "club": teams.get(int(club_id)) if club_id is not None else None,
        "tabs": tabs,
        "shares_name_at_club": bool(profile.get("shares_name_at_club")),
    }


def shape_player_peers(rows: list[dict]) -> list[dict]:
    """One file per competition, season and position: every entered player's value per metric, the
    dots of the strip. Shared by all the position's players, so no player's file repeats them."""
    groups: dict = {}
    for r in rows:
        key = (r["league_code"], r["season_api_year"], r["position_group"])
        groups.setdefault(key, {}).setdefault(r["metric_key"], []).append(r["metric_value"])
    return [
        {"type": "player_peers", "league_code": league, "season": season, "position_group": position,
         "values": {k: sorted(v) for k, v in sorted(values.items())}}
        for (league, season, position), values in sorted(groups.items())
    ]


def form_block(w1: dict | None, w2: dict | None) -> dict | None:
    """The side's form block: the momentum row or the season-record row the warehouse flags with
    is_form_window, or None when neither is flagged."""
    if w1 and w1.get("is_form_window"):
        return _drop(w1, _W1_DROP | {"is_form_window"})
    if w2 and w2.get("is_form_window"):
        return _drop(w2, _W2_DROP | {"is_form_window"})
    return None


def _fixture_side(team_id: int, identity: dict | None, form: dict | None, ctx: dict | None,
                  form_window: list | None = None, players_to_watch: dict | None = None,
                  next_match: dict | None = None) -> dict:
    """One team's block on the fixture page: identity + its form block + standings context + the
    form-window list + Players to watch + its next match. Each sub-block is None/[] when no mart
    serves it for the side (honest absence — the UI renders the empty state)."""
    return {
        "team_id": team_id,
        "name": (identity or {}).get("team_name"),
        "slug": (identity or {}).get("team_slug"),
        "crest": (identity or {}).get("team_logo_url"),
        "country": (identity or {}).get("team_country"),
        "form": form,
        "standing": _drop(ctx, _CTX_DROP) if ctx else None,
        "form_window": form_window or [],
        "players_to_watch": players_to_watch,
        "next_match": next_match,
    }


def shape_next_match(row: dict | None, fixture_id: int) -> dict | None:
    """A team's next match, its mart_competition_fixtures row as the site's match row with its
    competition and its served place by kick-off; None when the team has none, or when it is the
    fixture whose page this is."""
    if not row or int(row["fixture_sk"]) == fixture_id:
        return None
    return {**_competition_fixture(row), "league_code": row.get("league_code"),
            "kickoff_order": int(row["kickoff_order"])}


def shape_players_to_watch(rows: list[dict], boards: dict[str, dict[str, str]],
                           limit: int = 3) -> dict | None:
    """One fixture side's Players to watch: its window and, per board, the top `limit` players
    SELECTED by the board's rank in mart_player_season_record (the export does not rank, A5). Each
    board carries its catalogue name key and format; each row the player and the board's value.
    None when the mart ranks none of the side's players on any board."""
    out = []
    for metric_key, meta in boards.items():
        rank = _PLAYERS_TO_WATCH_RANKS[metric_key]
        ranked = sorted((r for r in rows if r.get(rank) is not None and r[rank] <= limit),
                        key=lambda r: r[rank])
        out.append({
            "metric_key": metric_key,
            "label_i18n_key": meta["label_i18n_key"],
            "format": meta["format"],
            "rows": [{
                "player_sk": int(r["player_sk"]),
                "player_name": r.get("player_name"),
                "player_photo_url": r.get("player_photo_url"),
                "position_code": r.get("position_code"),
                "value": r.get(metric_key),
            } for r in ranked],
        })
    if not any(b["rows"] for b in out):
        return None
    return {"window_type": rows[0].get("window_type"), "boards": out}


def build_nav(competitions: list[dict]) -> dict:
    """Hybrid navigation from registry rows: a `groups` axis (leagues / cups /
    continental-club / national-teams) and a `countries` axis (domestic comps only).
    Pure — unit-tested without the registry file."""
    groups: dict[str, list] = {g: [] for g in _GROUP_ORDER}
    countries: dict[str, list] = {}
    for c in competitions:
        ctype = c.get("competition_type")
        group = c.get("display_group")
        if group:
            groups[group].append(c)
        if ctype in _DOMESTIC_TYPES and c.get("country"):
            countries.setdefault(c["country"], []).append(c)

    def _by_order(rows):
        return sorted(rows, key=lambda r: (r.get("sort_order") or 0, r.get("name") or ""))

    def _by_tier(rows):
        return sorted(rows, key=lambda r: (r.get("tier") or 99, r.get("sort_order") or 0))

    return {
        "groups": [
            {"key": g, "competitions": _by_order(groups[g])}
            for g in _GROUP_ORDER if groups[g]
        ],
        "countries": [
            {"country": ctry, "competitions": _by_tier(countries[ctry])}
            for ctry in sorted(countries)
        ],
    }


def _team_ref(team: dict | None) -> dict:
    """The identity a page needs to name and link a team: id, name, slug, crest."""
    return {
        "team_id": int(team["team_sk"]) if team and team.get("team_sk") is not None else None,
        "name": (team or {}).get("team_name"),
        "slug": (team or {}).get("team_slug"),
        "crest": (team or {}).get("team_logo_url"),
    }


def _fixture_ref(slug: str | None, kickoff, round_name, home: dict | None, away: dict | None,
                 fixture_id: int, goals_home=None, goals_away=None) -> dict:
    """A match the page names and links: the served slug, kickoff, round, both sides, the score
    if played. The slug is mart_competition_fixtures' fixture_slug, never built here."""
    ref = {
        "fixture_id": fixture_id,
        "slug": slug,
        "kickoff": kickoff,
        "round": round_name,
        "home": _team_ref(home),
        "away": _team_ref(away),
    }
    if goals_home is not None or goals_away is not None:
        ref["goals_home"] = goals_home
        ref["goals_away"] = goals_away
    return ref


def shape_season_summary(row: dict | None, teams: dict, slugs: dict) -> dict | None:
    """One competition-season's headline facts, each team and fixture resolved to what a page
    needs to name and link it. A null fact stays null: the page renders no row for it. No number
    is computed here — every value is a column of mart_competition_season_summary, and a match's
    slug is looked up by fixture_sk in `slugs`, the served fixture_slug column."""
    if not row:
        return None

    def _match(prefix: str) -> dict | None:
        if row.get(f"{prefix}_fixture_sk") is None:
            return None
        return _fixture_ref(
            slugs.get(int(row[f"{prefix}_fixture_sk"])),
            row.get(f"{prefix}_kickoff_datetime"), row.get(f"{prefix}_round_name"),
            teams.get(int(row[f"{prefix}_home_team_sk"])) if row.get(f"{prefix}_home_team_sk") is not None else None,
            teams.get(int(row[f"{prefix}_away_team_sk"])) if row.get(f"{prefix}_away_team_sk") is not None else None,
            int(row[f"{prefix}_fixture_sk"]),
            row.get(f"{prefix}_goals_home"), row.get(f"{prefix}_goals_away"),
        )

    def _holders(key: str) -> list[dict]:
        return [_team_ref(teams.get(int(sk))) for sk in (row.get(key) or [])]

    return {
        "matches_played": row.get("matches_played"),
        "total_goals": row.get("total_goals"),
        "goals_per_match": row.get("goals_per_match_played"),
        "home_wins": row.get("home_wins"),
        "away_wins": row.get("away_wins"),
        "drawn_matches": row.get("drawn_matches"),
        "biggest_margin": _match("biggest_margin"),
        "most_goals": _match("most_goals"),
        "longest_unbeaten_run": row.get("longest_unbeaten_run"),
        "longest_unbeaten_teams": _holders("longest_unbeaten_team_sks"),
        "longest_winless_run": row.get("longest_winless_run"),
        "longest_winless_teams": _holders("longest_winless_team_sks"),
    }


def shape_competition_payload(league_code: str, season: int, meta: dict,
                              standings: list[dict], deserved: list[dict], summary: dict | None,
                              fixtures: list[dict] | None = None,
                              team_boards: list[dict] | None = None,
                              player_boards: list[dict] | None = None,
                              season_label: str | None = None) -> dict:
    """A competition-season page: header facts, the standings sections, the deserved-points
    table, the season summary, every fixture of the season by round, and the Rankings tab's
    boards. Selection and ordering by served columns only: standings by section then rank,
    deserved rows by the served deserved rank, rounds by the served round sequence, the boards
    as the warehouse ordered them. The next matchday is not carried: the Matchdays tab opens on
    it from the fixtures' served flag, and Home reads mart_next_matchday itself."""
    meta = meta or {}
    return {
        "type": "competition",
        "league_code": league_code,
        "season": season,
        "season_label": season_label,
        "slug": meta.get("slug"),
        "name": meta.get("name"),
        "crest": meta.get("logo_url"),
        "region_label_en": meta.get("region_label_en"),
        "region_label_i18n_key": meta.get("region_label_i18n_key"),
        "competition_type": meta.get("competition_type"),
        "entity_type": meta.get("entity_type"),
        "current_round_label_i18n_key": meta.get("current_round_label_i18n_key"),
        "current_round_number": meta.get("current_round_number"),
        "current_round_letter": meta.get("current_round_letter"),
        "standings": sorted(
            standings, key=lambda r: (r.get("group_name") or "", r.get("standing_rank") or 999)
        ),
        "deserved": sorted(
            [r for r in deserved if r.get("deserved_rank") is not None],
            key=lambda r: r["deserved_rank"],
        ),
        "summary": summary,
        "fixtures": group_fixtures_by_round(fixtures or []),
        "team_boards": team_boards or [],
        "player_boards": player_boards or [],
    }


def shape_competition_boards(rows: list[dict], boards: tuple[str, ...], catalogue: dict[str, dict],
                             entity: str, limit: int = _COMPETITION_BOARD_ROWS) -> list[dict]:
    """The Rankings tab's boards for one competition-season, from the served leaderboard rows of
    one entity (team or player): grouped by board in the order given, each cut at `limit` rows in
    the order the warehouse served them (its tie-broken league_leader_order). A board with no
    rows is omitted; a group with no board is then absent on the page.

    Every fact a page needs to render a board travels with it, from the catalogue: the label key
    and the format (as the Home boards carry them), the metric group (so the page groups without
    classifying), whether the metric is a per-match rate (the catalogue's denominator is
    count(*) — the board's title then spells "per match" out), and the served rank_order, which is
    what says "fewest first". The value is the mart's sort_value in the metric's own unit; the
    rank is the mart's dense rank, shown as served."""
    by_board: dict[str, list[dict]] = {key: [] for key in boards}
    rank_order: dict[str, str] = {}
    for row in rows:
        key = row.get("metric_key")
        if key not in by_board:
            continue
        rank_order.setdefault(key, row.get("rank_order") or "desc")
        entry = {
            "rank": row.get("rank"),
            "value": row.get("sort_value"),
        }
        if entity == "team":
            entry.update({
                "team_id": row.get("team_sk"),
                "slug": row.get("team_slug"),
                "name": row.get("team_name"),
                "crest": row.get("team_logo_url"),
            })
        else:
            entry.update({
                "player_id": row.get("player_sk"),
                "slug": player_slug_with_id(row.get("player_name"), row.get("player_sk")),
                "name": row.get("player_name"),
                "club": row.get("team_name"),
                "club_slug": row.get("team_slug"),
                "crest": row.get("team_logo_url"),
            })
        by_board[key].append(entry)

    out = []
    for key in boards:
        entries = by_board[key]
        if not entries:
            continue
        out.append({
            "metric_key": key,
            "label_i18n_key": catalogue[key]["label_i18n_key"],
            "format": catalogue[key]["format"],
            "metric_group": catalogue[key]["metric_group"],
            "per_match": catalogue[key]["per_match"],
            "rank_order": rank_order[key],
            "rows": entries[:limit],
        })
    return out


_STRINGS_DICT = re.compile(r"^const\s+([A-Z]{2}):\s*Dict\s*=\s*\{(.*?)^\};", re.DOTALL | re.MULTILINE)
_STRINGS_ENTRY = re.compile(r'^\s*([A-Za-z0-9_-]+):\s*"((?:[^"\\]|\\.)*)"', re.MULTILINE)
_PLACEHOLDER = re.compile(r"\{(\w+)\}")
_templates: dict[str, dict[str, str]] = {}


def sentence_templates(path: str = STRINGS_PATH) -> dict[str, dict[str, str]]:
    """lang -> key -> template, read from the site's strings.ts, where every displayed string lives."""
    if path not in _templates:
        text = pathlib.Path(path).read_text(encoding="utf-8")
        _templates[path] = {m.group(1).lower(): {k: v.replace('\\"', '"') for k, v in _STRINGS_ENTRY.findall(m.group(2))}
                            for m in _STRINGS_DICT.finditer(text)}
    return _templates[path]


def sentence(key: str, lang: str, values: dict, path: str = STRINGS_PATH) -> str | None:
    """The template `key` in `lang` with its placeholders filled from `values`; None when any is missing."""
    template = sentence_templates(path)[lang][key]
    if any(values.get(name) is None for name in _PLACEHOLDER.findall(template)):
        return None
    return _PLACEHOLDER.sub(lambda m: str(values[m.group(1)]), template)


def head_to_head_intro(h2h: dict | None, home_name: str | None, away_name: str | None,
                       path: str = STRINGS_PATH) -> dict | None:
    """The head-to-head block's intro per language, worded from the served split of the last meetings
    (wins and losses from the home side); None when the row or any input is missing."""
    if not h2h:
        return None
    n, w, d, lost = (h2h.get(k) for k in ("meetings_last5", "wins_last5", "draws_last5", "losses_last5"))
    if None in (n, w, d, lost, home_name, away_name) or n < 1:
        return None
    club, won = (home_name, w) if w else (away_name, lost)
    if n == 1:
        key = "h2hLastDrawn" if d else "h2hLastWon"
    elif d == n:
        key = "h2hBothDrawn" if n == 2 else "h2hAllDrawn"
    elif n in (w, lost):
        key = "h2hWonBoth" if n == 2 else "h2hWonAll"
    elif w and lost:
        key = "h2hSplit" if d == 0 else "h2hSplitOneDrawn" if d == 1 else "h2hSplitDrawn"
    else:
        key = "h2hWonSomeOneDrawn" if d == 1 else "h2hWonSomeDrawn"
    values = {"n": n, "w": w, "l": lost, "d": d, "won": won, "club": club, "home": home_name, "away": away_name}
    intro = {lang: sentence(key, lang, values, path) for lang in SENTENCE_LANGS}
    return intro if all(intro.values()) else None


def shape_fixture_payload(fix: dict, home_side: dict, away_side: dict,
                          h2h: dict | None) -> dict:
    """The fixture page payload: header + both teams' form/standing blocks + the
    home-vs-away head-to-head record. Composed from the source marts (momentum,
    season-to-date, standing context, head-to-head) — NOT mart_matchday_insights,
    which is the MVP's presentation pivot. The slug is the served fixture_slug."""
    fid = int(fix["fixture_sk"])
    return {
        "type": "fixture",
        "fixture_id": fid,
        "slug": fix.get("fixture_slug"),
        "kickoff": fix.get("kickoff_datetime"),
        "kickoff_local": fix.get("kickoff_local"),
        "kickoff_zone_label": fix.get("kickoff_zone_label"),
        "status": fix.get("status_short"),
        "unplayed_state": fix.get("unplayed_state"),
        "league_code": fix.get("league_code"),
        "league_name": fix.get("league_name"),
        "season": fix.get("season_api_year"),
        "round": fix.get("round_name"),
        "round_order": fix.get("round_order"),
        "is_next_round": bool(fix.get("is_next_round")),
        "venue": fix.get("venue_name_snapshot"),
        "home": home_side,
        "away": away_side,
        "head_to_head": h2h,
    }


def _strip_identity(row: dict) -> dict:
    """Drop the repeated identity columns from a per-season row (they live once
    at the top of the payload, not on every season)."""
    drop = {
        "team_name", "team_slug", "team_country", "team_logo_url",
        "team_founded_year", "venue_name", "venue_city", "venue_capacity",
        "player_name", "player_first_name", "player_last_name",
        "player_nationality", "player_birth_date", "player_photo_url",
    }
    return {k: v for k, v in row.items() if k not in drop}


def build_manifest(entries: list[dict], source_counts: dict | None = None) -> dict:
    """Export manifest: per-entity type counts + the file index (for incremental
    Astro builds — each entry carries a content checksum). `source_counts` records what the
    warehouse held when the export ran — today the number of unplayed fixtures — so the site
    build can prove it carries every one of them, not only every file written."""
    counts: dict[str, int] = {}
    for e in entries:
        counts[e["type"]] = counts.get(e["type"], 0) + 1
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": counts,
        "source_counts": dict(source_counts or {}),
        "entries": entries,
    }


def _payload_bytes(payload: dict) -> bytes:
    return json.dumps(payload, indent=2, default=str, ensure_ascii=False).encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- #
# BigQuery fetch (lazy import so the pure helpers stay test-friendly)
# --------------------------------------------------------------------------- #
def _client():
    from google.cloud import bigquery

    return bigquery.Client(project=GCP_PROJECT)


def _query(client, sql: str) -> list[dict]:
    return _bigquery_rows_to_dicts(list(client.query(sql).result()))


def _group_by(rows: list[dict], key: str) -> dict:
    grouped: dict = {}
    for r in rows:
        grouped.setdefault(r[key], []).append(r)
    return grouped


def fetch_team_payloads(client, sample: int = 0) -> list[dict]:
    rows = _query(client, f"select * from `{GCP_PROJECT}.{MARTS_DATASET}.mart_team_profile`")
    grouped = _group_by(rows, "team_sk")
    # Hero scatter index — built from the WHOLE table (a league-season property), then attached to
    # each team's matching season. Built before sampling so a sampled team still gets its full league.
    scatter_idx = deserved_scatter_index(rows)
    team_ids = list(grouped.keys())[:sample] if sample else list(grouped.keys())
    # Every ranked row of mart_team_fixtures: each scheduled match and each result. Filter on the
    # precomputed ranks (selection, not derivation); scope to sampled teams on a sample run.
    fx_table = f"`{GCP_PROJECT}.{MARTS_DATASET}.mart_team_fixtures`"
    fx_where = "(upcoming_rank is not null or recency_rank is not null)"
    if sample:
        id_list = ", ".join(str(int(t)) for t in team_ids)
        fx_sql = f"select * from {fx_table} where {fx_where} and team_sk in ({id_list})"
    else:
        fx_sql = f"select * from {fx_table} where {fx_where}"
    fixtures_by_team = _group_by(_query(client, fx_sql), "team_sk")
    # GAP-20: the roster (identity) per (team, competition-season) from mart_roster. Scope to the
    # sampled teams on a sample run; whole-table otherwise (selection, not derivation).
    roster_table = f"`{GCP_PROJECT}.{MARTS_DATASET}.mart_roster`"
    if sample:
        id_list = ", ".join(str(int(t)) for t in team_ids)
        roster_sql = f"select * from {roster_table} where team_sk in ({id_list})"
    else:
        roster_sql = f"select * from {roster_table}"
    roster_by_team = _group_by(_query(client, roster_sql), "team_sk")
    # GAP-23: rank-vs-league benchmark per (team, competition-season) from
    # mart_team_competition_benchmarks. Scope to the sampled teams on a sample run; whole-table
    # otherwise (selection, not derivation), exactly like the roster block above.
    # The whole table is read on a sample run too: the strip plot shows every club of a sampled
    # team's league.
    bench_table = f"`{GCP_PROJECT}.{MARTS_DATASET}.mart_team_competition_benchmarks`"
    bench_rows = _query(client, f"select * from {bench_table}")
    strip_idx = league_strip_index(bench_rows)
    bench_by_team = _group_by(bench_rows, "team_sk")
    # Squad tab: per-player season stats from mart_player_career, scoped by team_sk on a sample run
    # (like the roster/benchmark blocks); shape_team_payload joins them onto squad members. Selection.
    career_table = f"`{GCP_PROJECT}.{MARTS_DATASET}.mart_player_career`"
    if sample:
        id_list = ", ".join(str(int(t)) for t in team_ids)
        career_sql = f"select * from {career_table} where team_sk in ({id_list})"
    else:
        career_sql = f"select * from {career_table}"
    career_by_team = _group_by(_query(client, career_sql), "team_sk")
    # The Competitions block: one row per team, competition and season, scoped like the roster.
    comp_table = f"`{GCP_PROJECT}.{MARTS_DATASET}.mart_team_competitions`"
    if sample:
        id_list = ", ".join(str(int(t)) for t in team_ids)
        comp_sql = f"select * from {comp_table} where team_sk in ({id_list})"
    else:
        comp_sql = f"select * from {comp_table}"
    comp_by_team = _group_by(_query(client, comp_sql), "team_sk")
    # Recent matches: the team window of mart_team_momentum_window, scoped like the roster.
    recent_sql = (f"select * from `{GCP_PROJECT}.{MARTS_DATASET}.mart_team_momentum_window` "
                  f"where upcoming_fixture_sk is null")
    if sample:
        id_list = ", ".join(str(int(t)) for t in team_ids)
        recent_sql += f" and team_sk in ({id_list})"
    recent_by_team = _group_by(_query(client, recent_sql), "team_sk")
    # This season and Compared with last season: a club's window rows, scoped like the roster.
    window_sql = f"select * from `{GCP_PROJECT}.{MARTS_DATASET}.mart_team_page_window_metrics`"
    if sample:
        id_list = ", ".join(str(int(t)) for t in team_ids)
        window_sql += f" where team_sk in ({id_list})"
    window_by_team = _group_by(_query(client, window_sql), "team_sk")
    # The season as each competition names it (split-year or calendar-year), served on the profile.
    season_labels = {
        (r["league_code"], int(r["season_api_year"])): r.get("season_label") for r in rows
    }
    return [
        shape_team_payload(
            grouped[t], fixtures_by_team.get(t, []), roster_by_team.get(t, []),
            bench_by_team.get(t, []), scatter_idx, career_by_team.get(t, []), strip_idx,
            comp_by_team.get(t, []), recent_by_team.get(t, []), season_labels,
            window_by_team.get(t, []),
        )
        for t in team_ids
    ]


_PLAYER_PROFILE_COLUMNS = (
    "player_sk, player_name, player_full_name, player_age, player_nationality, player_height, "
    "player_photo_url, position_group, position_role, has_club_tab, has_national_team_tab, national_team_sk, "
    "current_club_team_sk, season_label, shares_name_at_club"
)
_PLAYER_MATCH_COLUMNS = (
    "player_sk, fixture_sk, page_tab, league_code, kickoff_datetime, is_home, "
    "team_goals_for as goals_for, team_goals_against as goals_against, result, opponent_name, "
    "shootout_for, shootout_against, result_after_shootout, "
    "opponent_logo_url, minutes_played, goals_total, goals_assists, ball_actions_player, "
    "match_involvement"
)
_PLAYER_BENCHMARK_COLUMNS = (
    "player_sk, page_tab, competition_order, league_code, season_api_year, season_label, "
    "position_group, position_player_count, metric_key, metric_value, rank_best_first, peer_median"
)
_PLAYER_SQUAD_COLUMNS = (
    "squad_sk, page_tab, team_sk, player_sk, metric_key, metric_value, squad_player_count, "
    "squad_median, rank"
)
_PLAYER_WINDOW_COLUMNS = (
    "player_sk, page_tab, metric_key, is_card, is_comparison, minutes, metric_value, "
    "minutes_prev_season, metric_value_prev_season"
)


def page_player_ids(client) -> list[int]:
    """The players with a page, by the warehouse's flag."""
    rows = _query(client, f"""
        select distinct player_sk
        from `{GCP_PROJECT}.{MARTS_DATASET}.mart_player_profile`
        where has_player_page
    """)
    return sorted(int(r["player_sk"]) for r in rows)


def linked_player_ids(out_root: pathlib.Path) -> list[int]:
    """The players on the Home and competition boards of this export: a sample takes these first,
    so its pages are the ones its boards link to."""
    ids: set[int] = set()
    landing = out_root / "landing.json"
    boards = json.loads(landing.read_text(encoding="utf-8")).get("top_players", []) if landing.exists() else []
    for path in (out_root / "competitions").glob("*/*.json"):
        boards += json.loads(path.read_text(encoding="utf-8")).get("player_boards") or []
    for board in boards:
        ids.update(int(row["player_id"]) for row in board["rows"] if row.get("player_id") is not None)
    return sorted(ids)


def fetch_player_payloads(client, player_ids: list[int], sample: int = 0) -> tuple[list[dict], list[dict]]:
    """The named players' page payloads, and the peer files their competition filters read."""
    ids = player_ids[:sample] if sample else player_ids
    if not ids:
        return [], []
    id_list = ", ".join(str(int(pid)) for pid in ids)

    def marts(columns: str, table: str, where: str) -> list[dict]:
        return _query(client, f"select {columns} from `{GCP_PROJECT}.{MARTS_DATASET}.{table}` where {where}")

    profiles = marts(_PLAYER_PROFILE_COLUMNS, "mart_player_profile",
                     f"is_featured_season and player_sk in ({id_list})")
    windows = _group_by(marts(_PLAYER_WINDOW_COLUMNS, "mart_player_window_metrics",
                              f"player_sk in ({id_list})"), "player_sk")
    matches = _group_by(marts(_PLAYER_MATCH_COLUMNS, "mart_player_fixture_stats",
                              f"is_in_page_window and player_sk in ({id_list})"), "player_sk")
    bench_rows = marts(_PLAYER_BENCHMARK_COLUMNS, "mart_player_competition_benchmarks",
                       f"page_tab is not null and player_sk in ({id_list})")
    benchmarks = _group_by(bench_rows, "player_sk")
    squad_of: dict = {}
    for r in marts("distinct player_sk, squad_sk", "mart_player_squad_benchmarks",
                   f"has_squad_filter and player_sk in ({id_list})"):
        squad_of.setdefault(r["player_sk"], []).append(r["squad_sk"])
    squad_keys = sorted({s for keys in squad_of.values() for s in keys})
    squads: dict = {}
    if squad_keys:
        wanted = ", ".join(f"'{s}'" for s in squad_keys)
        squads = _group_by(marts(_PLAYER_SQUAD_COLUMNS, "mart_player_squad_benchmarks",
                                 f"squad_sk in ({wanted})"), "squad_sk")

    team_ids = sorted({int(p[k]) for p in profiles for k in ("current_club_team_sk", "national_team_sk")
                       if p.get(k) is not None}
                      | {int(r["team_sk"]) for rows in squads.values() for r in rows})
    teams: dict = {}
    next_rows: dict = {}
    if team_ids:
        team_list = ", ".join(str(t) for t in team_ids)
        for r in marts("distinct team_sk, team_name, team_logo_url, team_slug", "mart_team_profile",
                       f"team_sk in ({team_list})"):
            teams[int(r["team_sk"])] = {"team_id": int(r["team_sk"]), "name": r.get("team_name"),
                                        "crest": r.get("team_logo_url"), "slug": r.get("team_slug")}
        next_rows = _group_by(marts("*", "mart_team_fixtures",
                                    f"upcoming_rank = 1 and team_sk in ({team_list})"), "team_sk")

    payloads = [
        shape_player_payload(
            p,
            windows.get(p["player_sk"], []),
            benchmarks.get(p["player_sk"], []),
            [r for key in squad_of.get(p["player_sk"], []) for r in squads[key]],
            matches.get(p["player_sk"], []),
            [r for k in ("current_club_team_sk", "national_team_sk") for r in next_rows.get(p.get(k), [])],
            teams,
        )
        for p in profiles
    ]
    peers: list[dict] = []
    groups = sorted({f"{r['league_code']}|{r['season_api_year']}|{r['position_group']}" for r in bench_rows})
    if groups:
        wanted = ", ".join(f"'{g}'" for g in groups)
        peers = shape_player_peers(marts(
            "league_code, season_api_year, position_group, metric_key, metric_value",
            "mart_player_competition_benchmarks",
            f"concat(league_code, '|', cast(season_api_year as string), '|', position_group) in ({wanted})",
        ))
    return payloads, peers


def fetch_fixture_payloads(client, sample: int = 0, source_counts: dict | None = None) -> list[dict]:
    """One payload per fixture not played, every competition and season, whatever its status and
    date: with the played fixtures, every row a Matchdays tab lists. The match, the matches of each
    team's form window and each team's next match are rows of mart_competition_fixtures, the one
    source of every list of matches. When `source_counts` is given it receives the number of
    unplayed fixtures the warehouse held before any sampling, for the manifest."""
    marts = f"{GCP_PROJECT}.{MARTS_DATASET}"
    fixtures = _query(client, f"""
        select fixture_sk, league_code, season_api_year, kickoff_datetime, kickoff_local,
               kickoff_zone_label, round_name, round_order,
               is_next_round,
               status_short, unplayed_state, venue_name as venue_name_snapshot, home_team_sk, away_team_sk,
               fixture_slug,
               home_team_name, home_team_slug, home_team_logo_url, home_team_country,
               away_team_name, away_team_slug, away_team_logo_url, away_team_country
        from `{marts}.mart_competition_fixtures`
        where not is_played
    """)
    fixtures.sort(key=lambda r: r.get("kickoff_datetime") or datetime.max)
    if source_counts is not None:
        source_counts["fixtures_unplayed"] = len(fixtures)
    if sample:
        fixtures = fixtures[:sample]
    if not fixtures:
        return []
    fid_in = ", ".join(str(int(f["fixture_sk"])) for f in fixtures)

    leagues = {c["league_code"]: c.get("name") for c in _warehouse_competitions(client)}
    w1 = {
        (int(r["fixture_sk"]), int(r["team_sk"])): r
        for r in _query(client, f"select * from `{marts}.mart_team_window_metrics` "
                                f"where fixture_sk in ({fid_in})")
    }
    w2 = {
        (int(r["upcoming_fixture_sk"]), int(r["team_sk"])): r
        for r in _query(client, f"select * from `{marts}.mart_team_season_record` "
                                f"where upcoming_fixture_sk in ({fid_in})")
    }
    ctx = {
        (int(r["fixture_sk"]), int(r["team_sk"])): r
        for r in _query(client, f"select * from `{marts}.mart_fixture_standing_context` "
                                f"where fixture_sk in ({fid_in})")
    }
    # Pure selection of exactly the directed (home, away) H2H rows — one per fixture —
    # filtered by the natural (team_sk, opponent_team_sk) key the fixtures already carry.
    # No pair identity is derived here (the canonical pair_key lives in mart_head_to_head,
    # GAP-19.4) and the directed filter does not over-fetch (no team-id cross product).
    pairs = [
        (int(f["home_team_sk"]), int(f["away_team_sk"]))
        for f in fixtures
        if f.get("home_team_sk") is not None and f.get("away_team_sk") is not None
    ]
    h2h: dict = {}
    if pairs:
        conds = " or ".join(
            f"(team_sk = {h} and opponent_team_sk = {a})" for h, a in pairs
        )
        for r in _query(client, f"select * from `{marts}.mart_head_to_head` where {conds}"):
            h2h[(int(r["team_sk"]), int(r["opponent_team_sk"]))] = r

    # Drill-down: the last-5 form-window list and Players to watch per side.
    form_window: dict = {}
    for r in _query(client, f"select * from `{marts}.mart_team_momentum_window` "
                            f"where upcoming_fixture_sk in ({fid_in})"):
        form_window.setdefault((int(r["upcoming_fixture_sk"]), int(r["team_sk"])), []).append(
            _drop(r, _FW_DROP)
        )
    season_players: dict = {}
    watch_boards = _board_catalogue(_in_catalogue_order(_MATCH_WATCH_BOARDS, "player"))
    for r in _query(client, f"""
        select upcoming_fixture_sk, team_sk, player_sk, player_name, player_photo_url, position_code,
               window_type, {", ".join(_PLAYERS_TO_WATCH_RANKS)}, {", ".join(_PLAYERS_TO_WATCH_RANKS.values())}
        from `{marts}.mart_player_season_record`
        where upcoming_fixture_sk in ({fid_in})
          and (scorer_points_rank <= 3 or ball_actions_per90_rank <= 3)
    """):
        season_players.setdefault((int(r["upcoming_fixture_sk"]), int(r["team_sk"])), []).append(r)

    team_in = ", ".join(sorted({str(int(f[k])) for f in fixtures for k in ("home_team_sk", "away_team_sk")}))
    next_matches: dict = {}
    for r in _query(client, f"""
        select {_COMPETITION_FIXTURE_COLUMNS}, kickoff_order, is_home_team_next_match, is_away_team_next_match
        from `{marts}.mart_competition_fixtures`
        where (is_home_team_next_match and home_team_sk in ({team_in}))
           or (is_away_team_next_match and away_team_sk in ({team_in}))
    """):
        if r["is_home_team_next_match"]:
            next_matches[int(r["home_team_sk"])] = r
        if r["is_away_team_next_match"]:
            next_matches[int(r["away_team_sk"])] = r

    def _side(f, side):
        fid, team_id = int(f["fixture_sk"]), int(f[f"{side}_team_sk"])
        identity = {"team_name": f.get(f"{side}_team_name"), "team_logo_url": f.get(f"{side}_team_logo_url"),
                    "team_slug": f.get(f"{side}_team_slug"),
                    "team_country": f.get(f"{side}_team_country")}
        return _fixture_side(
            team_id, identity, form_block(w1.get((fid, team_id)), w2.get((fid, team_id))),
            ctx.get((fid, team_id)),
            form_window=sorted(form_window.get((fid, team_id), []),
                               key=lambda r: r.get("recency_rank") or 99),
            players_to_watch=shape_players_to_watch(season_players.get((fid, team_id), []), watch_boards),
            next_match=shape_next_match(next_matches.get(team_id), fid),
        )

    payloads = []
    for f in fixtures:
        h, a = int(f["home_team_sk"]), int(f["away_team_sk"])
        f["league_name"] = leagues.get(f.get("league_code"))
        h2h_row = h2h.get((h, a))
        h2h_block = _drop(h2h_row, _H2H_DROP) if h2h_row else None
        if h2h_block is not None:
            h2h_block["intro"] = head_to_head_intro(h2h_block, f.get("home_team_name"), f.get("away_team_name"))
        payloads.append(shape_fixture_payload(f, _side(f, "home"), _side(f, "away"), h2h_block))
    return payloads


_PLAYED_FIXTURE_COLUMNS = (
    "fixture_sk, league_code, season_api_year, kickoff_datetime, round_name, round_order, "
    "status_short, venue_name, fixture_slug, goals_home, goals_away, shootout_home, shootout_away, "
    "winner_team_sk, award_kind, awarded_to_team_sk, on_pitch_home, on_pitch_away, goals, goal_data_state, "
    "lineup_state, "
    "home_team_sk, home_team_name, home_team_slug, home_team_logo_url, home_team_formation, "
    "away_team_sk, away_team_name, away_team_slug, away_team_logo_url, away_team_formation"
)
_MATCH_LEADER_COLUMNS = (
    "fixture_sk, metric_key, rank, match_leader_order, sort_value, player_sk, player_name, "
    "team_sk, team_name, team_slug, team_logo_url"
)
_LINEUP_COLUMNS = (
    "fixture_sk, team_sk, player_sk, player_name, player_photo_url, position_code, is_starter, "
    "minute_on, minute_on_extra, minute_off, minute_off_extra, replaced_player_sk, minutes_played, "
    "lineup_order"
)
_MATCH_STATS_DROP = _W1_DROP | {"is_form_window"}


def _played_goals(fix: dict) -> list[dict]:
    """The served goals list, each scorer and assister by provider id and name."""
    out = []
    for g in fix.get("goals") or []:
        out.append({
            "side": g.get("side"),
            "player_id": g.get("player_api_id"),
            "player_name": g.get("player_name"),
            "minute": g.get("minute_elapsed"),
            "minute_extra": g.get("minute_extra"),
            "goals": g.get("goals"),
            "penalties": g.get("penalties"),
            "is_own_goal": bool(g.get("is_own_goal")),
            "assist_player_id": g.get("assist_player_api_id"),
            "assist_player_name": g.get("assist_player_name"),
            "score_home_after": g.get("score_home_after"),
            "score_away_after": g.get("score_away_after"),
        })
    return out


def shape_match_leaders(rows: list[dict], catalogue: dict[str, dict],
                        boards: tuple[str, ...]) -> list[dict]:
    """The Match leaders boards of one played match: the served match rows grouped by board, in the
    order given (the catalogue's), each in the warehouse's match_leader_order with its served rank.
    A board with no row is omitted."""
    by_board: dict[str, list[dict]] = {key: [] for key in boards}
    for r in sorted(rows, key=lambda r: int(r["match_leader_order"])):
        key = r.get("metric_key")
        if key not in by_board:
            raise KeyError(f"mart_leaderboards serves a match board the export does not list: {key}")
        by_board[key].append({
            "rank": r.get("rank"),
            "value": r.get("sort_value"),
            "player_id": r.get("player_sk"),
            "name": r.get("player_name"),
            "club": r.get("team_name"),
            "club_slug": r.get("team_slug"),
            "crest": r.get("team_logo_url"),
        })
    return [
        {"metric_key": key, "label_i18n_key": catalogue[key]["label_i18n_key"],
         "format": catalogue[key]["format"], "rows": by_board[key]}
        for key in boards if by_board[key]
    ]


def shape_lineup(rows: list[dict]) -> list[dict]:
    """One team's sheet as the page lists it: the starters and the substitutes who came on, in the
    served lineup_order; a substitute names the player he replaced from the same sheet."""
    names = {r["player_sk"]: r.get("player_name") for r in rows}
    out = []
    for r in sorted(rows, key=lambda r: int(r["lineup_order"])):
        if not r.get("is_starter") and r.get("minute_on") is None:
            continue
        replaced = r.get("replaced_player_sk")
        out.append({
            "player_id": r.get("player_sk"),
            "name": r.get("player_name"),
            "photo": r.get("player_photo_url"),
            "position_code": r.get("position_code"),
            "is_starter": bool(r.get("is_starter")),
            "minute_on": r.get("minute_on"),
            "minute_on_extra": r.get("minute_on_extra"),
            "minute_off": r.get("minute_off"),
            "minute_off_extra": r.get("minute_off_extra"),
            "replaced_player_name": names.get(replaced) if replaced is not None else None,
            "minutes": r.get("minutes_played"),
        })
    return out


def shape_played_fixture_payload(fix: dict, league_name: str | None, stats: list[dict],
                                 leaders: list[dict], lineups: list[dict], next_matches: dict,
                                 catalogue: dict[str, dict], boards: tuple[str, ...]) -> dict:
    """A played match's page payload: the result, its goals, the Match leaders boards, each side's
    numbers in the match and its team sheet, and each team's next match. Every value is a served
    column of mart_competition_fixtures, mart_leaderboards (window_type match),
    mart_team_window_metrics (window_type match) or mart_player_fixture_stats; nothing is computed."""
    fid = int(fix["fixture_sk"])
    stats_by_team = {int(r["team_sk"]): r for r in stats}

    def _side(side: str) -> dict:
        team_id = int(fix[f"{side}_team_sk"])
        row = stats_by_team.get(team_id)
        return {
            "team_id": team_id,
            "name": fix.get(f"{side}_team_name"),
            "slug": fix.get(f"{side}_team_slug"),
            "crest": fix.get(f"{side}_team_logo_url"),
            "formation": fix.get(f"{side}_team_formation"),
            "has_team_stats": bool(row and row.get("games_with_team_stats")),
            "has_player_stats": bool(row and row.get("games_with_player_stats")),
            "match_stats": _drop(row, _MATCH_STATS_DROP) if row else None,
            "lineup": shape_lineup([r for r in lineups if int(r["team_sk"]) == team_id]),
            "next_match": shape_next_match(next_matches.get(team_id), fid),
        }

    winner, awarded_to = fix.get("winner_team_sk"), fix.get("awarded_to_team_sk")
    return {
        "type": "fixture",
        "fixture_id": fid,
        "slug": fix.get("fixture_slug"),
        "kickoff": fix.get("kickoff_datetime"),
        "status": fix.get("status_short"),
        "league_code": fix.get("league_code"),
        "league_name": league_name,
        "season": fix.get("season_api_year"),
        "round": fix.get("round_name"),
        "round_order": fix.get("round_order"),
        "is_next_round": False,
        "is_played": True,
        "venue": fix.get("venue_name"),
        "result": {
            "goals_home": fix.get("goals_home"),
            "goals_away": fix.get("goals_away"),
            "shootout_home": fix.get("shootout_home"),
            "shootout_away": fix.get("shootout_away"),
            "winner_team_id": int(winner) if winner is not None else None,
            "award_kind": fix.get("award_kind"),
            "awarded_to_team_id": int(awarded_to) if awarded_to is not None else None,
            "on_pitch_home": fix.get("on_pitch_home"),
            "on_pitch_away": fix.get("on_pitch_away"),
        },
        "goal_data_state": fix.get("goal_data_state"),
        "goals": _played_goals(fix),
        "lineup_state": fix.get("lineup_state"),
        "leaders": shape_match_leaders(leaders, catalogue, boards),
        "home": _side("home"),
        "away": _side("away"),
    }


def _stream(client, sql: str):
    """The query's rows one at a time, so a result too large to hold is never held."""
    for row in client.query(sql).result():
        yield dict(row.items())


class _ByFixture:
    """A query's rows, ordered by fixture_sk, handed out one fixture at a time as the fixtures
    stream reaches it."""

    def __init__(self, rows):
        self._rows = iter(rows)
        self._next = next(self._rows, None)

    def take(self, fixture_sk: int) -> list[dict]:
        while self._next is not None and int(self._next["fixture_sk"]) < fixture_sk:
            self._next = next(self._rows, None)
        out = []
        while self._next is not None and int(self._next["fixture_sk"]) == fixture_sk:
            out.append(self._next)
            self._next = next(self._rows, None)
        return out


def fetch_played_fixture_payloads(client, sample: int = 0, source_counts: dict | None = None,
                                  fixture_ids: tuple[int, ...] = ()):
    """One payload per played match, every competition, yielded as each is shaped. Each mart is read
    once, ordered by fixture_sk, and walked in step with the matches. `fixture_ids` limits the
    export to those matches (the committed samples); `sample` to the first N by fixture_sk. When
    `source_counts` is given it receives the number of played matches the warehouse holds."""
    marts = f"{GCP_PROJECT}.{MARTS_DATASET}"
    played = f"select fixture_sk from `{marts}.mart_competition_fixtures` where is_played"
    if source_counts is not None:
        source_counts["fixtures_played"] = int(
            _query(client, f"select count(*) as n from ({played})")[0]["n"])
    if fixture_ids:
        played += " and fixture_sk in (" + ", ".join(str(int(i)) for i in fixture_ids) + ")"
    if sample:
        played += f" order by fixture_sk limit {int(sample)}"

    leagues = {c["league_code"]: c.get("name") for c in _warehouse_competitions(client)}
    next_matches: dict = {}
    for r in _query(client, f"""
        select {_COMPETITION_FIXTURE_COLUMNS}, kickoff_order, is_home_team_next_match, is_away_team_next_match
        from `{marts}.mart_competition_fixtures`
        where is_home_team_next_match or is_away_team_next_match
    """):
        if r["is_home_team_next_match"]:
            next_matches[int(r["home_team_sk"])] = r
        if r["is_away_team_next_match"]:
            next_matches[int(r["away_team_sk"])] = r
    catalogue = _board_catalogue(_MATCH_PLAYER_BOARDS, "player")
    boards = _in_catalogue_order(_MATCH_PLAYER_BOARDS, "player")

    stats = _ByFixture(_stream(client, f"""
        select * from `{marts}.mart_team_window_metrics`
        where window_type = 'match' and fixture_sk in ({played})
        order by fixture_sk, team_sk
    """))
    leaders = _ByFixture(_stream(client, f"""
        select {_MATCH_LEADER_COLUMNS} from `{marts}.mart_leaderboards`
        where window_type = 'match' and fixture_sk in ({played})
        order by fixture_sk, metric_key, match_leader_order
    """))
    lineups = _ByFixture(_stream(client, f"""
        select {_LINEUP_COLUMNS} from `{marts}.mart_player_fixture_stats`
        where lineup_order is not null and fixture_sk in ({played})
        order by fixture_sk, team_sk, lineup_order
    """))
    for fix in _stream(client, f"""
        select {_PLAYED_FIXTURE_COLUMNS} from `{marts}.mart_competition_fixtures`
        where fixture_sk in ({played})
        order by fixture_sk
    """):
        fid = int(fix["fixture_sk"])
        yield shape_played_fixture_payload(
            fix, leagues.get(fix.get("league_code")), stats.take(fid), leaders.take(fid),
            lineups.take(fid), next_matches, catalogue, boards)


def _display_group_of_type(seed_path: str = COMPETITION_TYPES_SEED_PATH) -> dict:
    """competition_type -> nav display_group, from the competition_types seed
    (GAP-19.3). Empty cell -> None (the type does not appear in the nav). Reading
    the seed is the sanctioned taxonomy lookup; the mapping is not hardcoded here."""
    import csv

    with open(seed_path, encoding="utf-8", newline="") as fh:
        return {
            row["competition_type"]: (row.get("display_group") or None)
            for row in csv.DictReader(fh)
        }


def _registry_competitions(registry_path: str = REGISTRY_PATH) -> list[dict]:
    import yaml

    data = yaml.safe_load(open(registry_path, encoding="utf-8"))
    fields = ("league_code", "name", "slug", "country", "confederation",
              "tier", "sort_order", "competition_type")
    group_of_type = _display_group_of_type()
    return [
        {**{k: o.get(k) for k in fields},
         "display_group": group_of_type.get(o.get("competition_type"))}
        for o in (data.get("competitions") or [])
        if isinstance(o, dict) and "competition_type" in o
    ]


def fetch_nav(client, registry_path: str = REGISTRY_PATH) -> dict:
    """nav.json — registry-driven hybrid navigation; each league's tier is mart_competition_index's."""
    tiers = {c["league_code"]: c.get("tier") for c in _warehouse_competitions(client)}
    competitions = _registry_competitions(registry_path)
    for c in competitions:
        c["tier"] = tiers.get(c["league_code"])
    return build_nav(competitions)


def _warehouse_competitions(client) -> list[dict]:
    """Every competition's league_code, name, slug, confederation and tier, from
    `mart_competition_index`: the site reads competition facts from the warehouse."""
    return [
        {"league_code": row["league_code"], "name": row.get("competition_name"),
         "slug": row.get("slug"), "confederation": row.get("confederation"),
         "tier": row.get("tier")}
        for row in _query(client, f"select league_code, competition_name, slug, confederation, tier "
                                  f"from `{GCP_PROJECT}.{MARTS_DATASET}.mart_competition_index` "
                                  f"order by league_code")
    ]


def _warehouse_competition_meta(client) -> dict[str, dict]:
    """league_code -> the competition facts the SITE displays, from `mart_competition_index`.

    ⛔ THE REGISTRY IS INPUT; THE WAREHOUSE IS WHAT THE SITE DISPLAYS. Both carry a competition
    name and they are NOT the same string: `docs/competition_registry.yml` carries the formal name,
    the mart carries the standardised one. Swept across the whole registry — 37 identical,
    11 DIFFERENT:

        BL1   `1. Fußball-Bundesliga`          -> `Bundesliga`
        BL2   `2. Fußball-Bundesliga`          -> `2. Bundesliga`
        UECL  `UEFA Europa Conference League`  -> `UEFA Conference League`
        WCQ*  `WC Qualification <x>`           -> `World Cup Qualification <x>`  (all seven)
        WC    `FIFA World Cup 2026`            -> `FIFA World Cup`

    The last one is the reason this is a rule and not a preference: a YEAR INSIDE A NAME is a
    defect, not a naming choice — a season-scoped label is COMPOSED in the warehouse, an entity row
    carries its name only. Reading the registry would have shown `FIFA World Cup 2026` for all of
    2027. And 37 of 48 being identical is exactly why it hid: the wrong source looks right until it
    meets a competition that standardisation actually changed.

    ⚠ `region_rank` comes from the same read for the related reason: the registry carries
    `confederation`, and turning that into a rank is a taxonomy mapping the consumption-layer
    contract forbids here. Same mart `fetch_competition_index` reads.

    ONE helper, both consumers — `fetch_landing_payload`'s `meta` (the fixtures hero's group
    headings and both board blocks' league names) and `_competitions_index`
    (`competitions.json`, which TeamHeader renders on every team page). Splitting the rule across
    the two call sites is what let one of them drift."""
    served = {}
    for row in _query(client, f"select league_code, competition_name, region_rank "
                              f"from `{GCP_PROJECT}.{MARTS_DATASET}.mart_competition_index`"):
        # Nothing is renamed here and no name is composed — the served string is carried across
        # as-is.
        entry = {"region_rank": row.get("region_rank")}
        if row.get("competition_name"):
            entry["name"] = row["competition_name"]
        served[row["league_code"]] = entry
    return served


def _competitions_index(client) -> dict:
    """league_code -> {name, slug} for every competition.

    The frontend's competition slug/name lookup for ALL active leagues
    (site_v2/src/data/competitions.json): the fixture page resolves its URL competition segment from
    it and TeamHeader reads the display name. Same shape already built inline for leaderboards.

    Both come from `mart_competition_index`: the slug is dim_league's assigned identifier, the name
    the standardised one (see `_warehouse_competition_meta` for why it is not the registry's)."""
    return {
        c["league_code"]: {"name": c.get("name"), "slug": c.get("slug")}
        for c in _warehouse_competitions(client)
    }


_COMPETITION_INDEX_KEEP = (
    "league_code", "competition_type", "entity_type", "slug",
    "category_label_en", "category_label_i18n_key", "confederation", "region_rank",
    "competition_name", "logo_url", "next_kickoff_datetime", "last_kickoff_datetime",
    "region_label_en", "region_label_i18n_key",
)


def shape_competition_index(rows: list[dict]) -> list[dict]:
    """mart_competition_index rows, projected to the columns the competitions index page (#54)
    renders. Pure passthrough otherwise -- the mart already resolves the category label, the
    region label and the ordering FACTS (region_rank, next/last kickoff); this function adds no
    logic. It does not sort or filter: the mart carries facts, the page spec declares the ORDER BY
    (#62 step 4)."""
    return [{k: r.get(k) for k in _COMPETITION_INDEX_KEEP} for r in rows]


def fetch_competition_index(client) -> dict:
    """competition_index.json -- mart_competition_index, one row per competition: the single
    source for the competitions index page (#54, #62 step 4). Ordered by league_code only, for a
    deterministic export diff -- NOT the page's display order, which the page spec applies at
    render time from the ordering facts this mart carries (region_rank, next/last kickoff)."""
    rows = _query(
        client,
        f"select * from `{GCP_PROJECT}.{MARTS_DATASET}.mart_competition_index` "
        f"order by league_code",
    )
    return {"type": "competition_index", "competitions": shape_competition_index(rows)}


_TEAM_INDEX_KEEP = (
    "team_name", "team_slug", "team_country", "entity_type", "region_key", "region_rank",
    "region_label_i18n_key",
    "country_region_key", "country_order", "league_code", "team_order_in_country",
    "top_club_rank", "national_team_rank", "national_team_region_rank",
)


def shape_team_index(rows: list[dict]) -> dict:
    """mart_team_index rows, projected to the columns the Teams page renders, in input order.
    `national_teams_first` is one value for the whole page, so it is lifted out of the rows."""
    flags = {r.get("national_teams_first") for r in rows}
    if len(flags) > 1:
        raise ValueError(f"mart_team_index rows disagree on national_teams_first: {flags}")
    return {
        "type": "teams_index",
        "national_teams_first": flags.pop() if flags else False,
        "teams": [{**{k: r.get(k) for k in _TEAM_INDEX_KEEP}, "crest": r.get("team_logo_url")}
                  for r in rows],
    }


def fetch_team_index(client) -> dict:
    """teams_index.json -- mart_team_index, one row per team with a page, with its region's
    region_rank and label key. Ordered by team name: the page lists teams that share a place in
    this order."""
    rows = _query(
        client,
        f"select * from `{GCP_PROJECT}.{MARTS_DATASET}.mart_team_index` "
        f"order by team_name, team_slug",
    )
    return shape_team_index(rows)


_PLAYER_INDEX_COLUMNS = (
    "player_sk, player_name, player_photo_url, position_group, position_role, player_nationality, region_key, "
    "nation_order, order_in_nation, current_club_name, award, award_edition_year, "
    "worlds_best_list, worlds_best_order, nation_slug, is_hub_shown, is_hub_shown_in_position, "
    "has_nation_page"
)


def shape_player_index(rows: list[dict]) -> dict:
    """mart_player_index rows as the Players page reads them: every player in the served nation
    order, and the World's best nominees by list and served place."""
    nominees = sorted((r for r in rows if r.get("worlds_best_list") is not None),
                      key=lambda r: (r["worlds_best_list"], r["worlds_best_order"]))
    return {
        "type": "players_index",
        "worlds_best": [{"player_id": r["player_sk"], "list": r["worlds_best_list"],
                         "award": r.get("award"), "edition_year": r.get("award_edition_year"),
                         "order": r["worlds_best_order"]} for r in nominees],
        "players": [{"player_id": r["player_sk"],
                     "slug": player_slug_with_id(r.get("player_name"), r["player_sk"]),
                     "name": r.get("player_name"), "photo": r.get("player_photo_url"),
                     "position_group": r.get("position_group"), "position_role": r.get("position_role"),
                     "nation": r.get("player_nationality"),
                     "region_key": r.get("region_key"), "nation_order": r.get("nation_order"),
                     "order_in_nation": r.get("order_in_nation"), "club": r.get("current_club_name"),
                     "nation_slug": r.get("nation_slug"), "hub": bool(r.get("is_hub_shown")),
                     "hub_in_position": bool(r.get("is_hub_shown_in_position")),
                     "nation_page": bool(r.get("has_nation_page"))}
                    for r in rows],
    }


def fetch_player_index(client) -> dict:
    """players_index.json -- mart_player_index, one row per player with a page, in the served
    nation order."""
    rows = _query(
        client,
        f"select {_PLAYER_INDEX_COLUMNS} from `{GCP_PROJECT}.{MARTS_DATASET}.mart_player_index` "
        f"order by nation_order, order_in_nation",
    )
    return shape_player_index(rows)


_COMPETITION_FIXTURE_COLUMNS = (
    "fixture_sk, league_code, season_api_year, round_name, round_label_i18n_key, round_number, round_letter, round_order, round_sequence, "
    "fixture_order, kickoff_datetime, kickoff_local, kickoff_zone_label, status_short, unplayed_state, "
    "is_played, goals_home, goals_away, shootout_home, shootout_away, winner_team_sk, "
    "halftime_home, halftime_away, fulltime_home, fulltime_away, "
    "home_team_sk, home_team_name, home_team_slug, home_team_logo_url, "
    "away_team_sk, away_team_name, away_team_slug, away_team_logo_url, "
    "fixture_slug, is_next_round, is_match_that_matters"
)


def _competition_fixture(r: dict) -> dict:
    """One mart_competition_fixtures row as a match row: the shape the competition payload's
    rounds and the match-day payload's competitions both carry, so the site's one match row
    renders either."""
    return {
        "fixture_id": int(r["fixture_sk"]),
        "slug": r.get("fixture_slug"),
        "kickoff": r.get("kickoff_datetime"),
        "kickoff_local": r.get("kickoff_local"),
        "kickoff_zone_label": r.get("kickoff_zone_label"),
        "round": r.get("round_name"),
        "round_label_i18n_key": r.get("round_label_i18n_key"),
        "round_number": r.get("round_number"),
        "round_letter": r.get("round_letter"),
        "round_order": r.get("round_order"),
        "round_sequence": r.get("round_sequence"),
        "fixture_order": int(r["fixture_order"]),
        "status": r.get("status_short"),
        "unplayed_state": r.get("unplayed_state"),
        "is_played": bool(r.get("is_played")),
        "goals_home": r.get("goals_home"),
        "goals_away": r.get("goals_away"),
        "shootout_home": r.get("shootout_home"),
        "shootout_away": r.get("shootout_away"),
        "winner_team_id": int(r["winner_team_sk"]) if r.get("winner_team_sk") is not None else None,
        "halftime_home": r.get("halftime_home"),
        "halftime_away": r.get("halftime_away"),
        "fulltime_home": r.get("fulltime_home"),
        "fulltime_away": r.get("fulltime_away"),
        "home": {"team_id": int(r["home_team_sk"]), "name": r.get("home_team_name"),
                 "slug": r.get("home_team_slug"), "crest": r.get("home_team_logo_url")},
        "away": {"team_id": int(r["away_team_sk"]), "name": r.get("away_team_name"),
                 "slug": r.get("away_team_slug"), "crest": r.get("away_team_logo_url")},
        "is_next_round": bool(r.get("is_next_round")),
        "is_match_that_matters": bool(r.get("is_match_that_matters")),
    }


def shape_match_day_payloads(rows: list[dict], competitions: dict[str, dict]) -> list[dict]:
    """One payload per day of the Matches page, from mart_match_days rows joined to their
    mart_competition_fixtures row. Grouped by day, then by competition; a competition's rows in
    the served day_row_order, each flagged is_utc_day when the day is its UTC date and not a
    neighbouring day some time zone puts it on. The day, its neighbours and the opening flag are
    the mart's; the competition facts are `competitions[league_code]`. Nothing is selected or
    ranked here: the competitions of a day are written by league_code for a stable diff, and the
    page orders them."""
    days: dict = {}
    for r in rows:
        day = str(r["match_day"])
        payload = days.setdefault(day, {
            "type": "match_day",
            "slug": day,
            "day": day,
            "is_opening_day": bool(r.get("is_opening_day")),
            "previous_day": str(r["previous_day"]) if r.get("previous_day") else None,
            "next_day": str(r["next_day"]) if r.get("next_day") else None,
            "competitions": {},
        })
        lc = r["league_code"]
        group = payload["competitions"].setdefault(lc, {
            "league_code": lc, **(competitions.get(lc) or {}), "fixtures": [],
        })
        fixture = {**_competition_fixture(r), "is_utc_day": bool(r["is_utc_day"])}
        group["fixtures"].append((int(r["day_row_order"]), fixture))
    out = []
    for day in sorted(days):
        payload = days[day]
        groups = []
        for lc in sorted(payload["competitions"]):
            group = payload["competitions"][lc]
            group["fixtures"] = [f for _, f in sorted(group["fixtures"], key=lambda p: p[0])]
            groups.append(group)
        payload["competitions"] = groups
        out.append(payload)
    return out


def fetch_match_day_payloads(client) -> list[dict]:
    """matches/{yyyy-mm-dd}.json -- the Matches page's days, from `mart_match_days` (which decides
    the reach, each day's neighbours and the opening day) joined to the match rows. A competition
    carries the name and region rank the site displays (`_warehouse_competition_meta`), its crest
    and kind (`_competition_page_meta`), and its slug and confederation
    (`_warehouse_competitions`), the same sources every other page reads them from."""
    marts = f"{GCP_PROJECT}.{MARTS_DATASET}"
    rows = _query(client, f"""
        select d.match_day, d.is_utc_day, d.day_row_order, d.is_opening_day, d.previous_day, d.next_day,
               {", ".join("c." + col.strip() for col in _COMPETITION_FIXTURE_COLUMNS.split(","))}
        from `{marts}.mart_match_days` as d
        inner join `{marts}.mart_competition_fixtures` as c on d.fixture_sk = c.fixture_sk
    """)
    identity = {c["league_code"]: c for c in _warehouse_competitions(client)}
    served = _warehouse_competition_meta(client)
    page_meta = _competition_page_meta(client)
    competitions = {
        lc: {
            "name": (served.get(lc) or {}).get("name") or (identity.get(lc) or {}).get("name"),
            "slug": (identity.get(lc) or {}).get("slug"),
            "crest": (page_meta.get(lc) or {}).get("logo_url"),
            "entity_type": (page_meta.get(lc) or {}).get("entity_type"),
            "confederation": (identity.get(lc) or {}).get("confederation"),
            "region_rank": (served.get(lc) or {}).get("region_rank"),
        }
        for lc in {r["league_code"] for r in rows}
    }
    return shape_match_day_payloads(rows, competitions)


def _group2(rows: list[dict], k1: str, k2: str) -> dict:
    g: dict = {}
    for r in rows:
        g.setdefault((r[k1], int(r[k2])), []).append(r)
    return g


_STANDING_DROP = {"standing_sk", "season_sk", "league_sk", "competition_type",
                  "entity_type", "team_api_id", "season_api_year", "league_code",
                  "group_description", "team_slug"}


_COMPETITION_PAGE_META = ("logo_url", "region_label_en", "region_label_i18n_key",
                          "competition_type", "entity_type",
                          "current_round_label_i18n_key", "current_round_number",
                          "current_round_letter")


def _competition_page_meta(client) -> dict[str, dict]:
    """league_code -> the header facts the competition page shows, from `mart_competition_index`:
    the crest, the region label and its copy key, the competition and entity kind. The name and
    the slug come through `_warehouse_competition_meta` and the registry as everywhere else."""
    return {
        row["league_code"]: {k: row.get(k) for k in _COMPETITION_PAGE_META}
        for row in _query(client, f"select league_code, {', '.join(_COMPETITION_PAGE_META)} "
                                  f"from `{GCP_PROJECT}.{MARTS_DATASET}.mart_competition_index`")
    }


def fetch_competition_payloads(client, sample: int = 0) -> list[dict]:
    """competitions/{league_code}/{season}.json — one per competition-season with standings.

    Every block is a mart read whole or filtered by served columns: the standings row as
    published (with its section kind), the team profile's deserved-points columns, the season
    summary, every fixture of the season, and the Rankings tab's boards (the two leaderboard
    marts, the ruled board sets, the warehouse's top five per league-board). Team identity is
    joined from dim_team so a row can be named and linked, and the season label from
    dim_competition_season; nothing is computed."""
    marts = f"{GCP_PROJECT}.{MARTS_DATASET}"
    meta = {
        c["league_code"]: {"name": c.get("name"), "slug": c.get("slug")}
        for c in _warehouse_competitions(client)
    }
    for league_code, served in _warehouse_competition_meta(client).items():
        if league_code in meta:
            meta[league_code].update(served)
    for league_code, served in _competition_page_meta(client).items():
        if league_code in meta:
            meta[league_code].update(served)
    for m in meta.values():
        m.pop("region_rank", None)

    season_labels = {
        (r["league_code"], int(r["season_api_year"])): r.get("season_label")
        for r in _query(client, f"select distinct league_code, season_api_year, season_label "
                                f"from `{marts}.mart_competition_fixtures`")
    }
    standings = _group2(
        _query(client, f"select * from `{marts}.mart_standings`"),
        "league_code", "season_api_year",
    )
    deserved = _group2(
        _query(client, f"""
            select league_code, season_api_year, team_sk, team_name, team_slug, team_logo_url,
                   points, deserved_points,
                   deserved_points_gap, deserved_rank, shots_on_goal_difference_per_match
            from `{marts}.mart_team_profile`
        """),
        "league_code", "season_api_year",
    )
    # The Rankings tab's boards: the warehouse's top five per league-board-season by its
    # tie-broken order (#129: five rows, the dense rank shown as it is). The zero rule and the
    # direction are the marts' (`rank_order`); this selects the ruled boards and the cut.
    team_board_rows = _group2(
        _query(client, f"""
            select league_code, season_api_year, metric_key, rank_order, rank, sort_value,
                   team_sk, team_name, team_slug, team_logo_url
            from `{marts}.mart_team_leaderboards`
            where metric_key in ({", ".join(f"'{k}'" for k in _COMPETITION_TEAM_BOARDS)})
              and league_leader_order <= {_COMPETITION_BOARD_ROWS}
            order by league_code, season_api_year, metric_key, league_leader_order
        """),
        "league_code", "season_api_year",
    )
    player_board_rows = _group2(
        _query(client, f"""
            select league_code, season_api_year, metric_key, rank, sort_value,
                   player_sk, player_name, team_name, team_slug, team_logo_url
            from `{marts}.mart_leaderboards`
            where window_type = 'season_to_date'
              and metric_key in ({", ".join(f"'{k}'" for k in _COMPETITION_PLAYER_BOARDS)})
              and league_leader_order <= {_COMPETITION_BOARD_ROWS}
            order by league_code, season_api_year, metric_key, league_leader_order
        """),
        "league_code", "season_api_year",
    )
    team_catalogue = _board_catalogue(_COMPETITION_TEAM_BOARDS, "team")
    player_catalogue = _board_catalogue(_COMPETITION_PLAYER_BOARDS, "player")
    team_order = _in_catalogue_order(_COMPETITION_TEAM_BOARDS, "team")
    player_order = _in_catalogue_order(_COMPETITION_PLAYER_BOARDS, "player")
    summaries = {
        (r["league_code"], int(r["season_api_year"])): r
        for r in _query(client, f"select * from `{marts}.mart_competition_season_summary`")
    }
    # Every fixture of every competition-season, whole: the Matchdays tab's rows, and the one
    # source of a match's slug for every other block that links a match.
    fixture_rows = _query(client, f"""
        select {_COMPETITION_FIXTURE_COLUMNS}
        from `{marts}.mart_competition_fixtures`
    """)
    fixtures = _group2(fixture_rows, "league_code", "season_api_year")
    slugs = {int(r["fixture_sk"]): r.get("fixture_slug") for r in fixture_rows}
    # Team identity for the season summary, from the match rows that name every team it lists.
    teams = {
        int(r[f"{side}_team_sk"]): {
            "team_sk": r[f"{side}_team_sk"], "team_name": r.get(f"{side}_team_name"),
            "team_slug": r.get(f"{side}_team_slug"), "team_logo_url": r.get(f"{side}_team_logo_url"),
        }
        for r in fixture_rows for side in ("home", "away") if r.get(f"{side}_team_sk") is not None
    }

    # A competition-season has a page when any block has something to show: a cup has no
    # standings but a next round, a season summary and its rounds.
    combos = sorted(set(standings) | set(summaries) | set(fixtures))
    if sample:
        combos = combos[:sample]
    if not combos:
        return []

    def _standing(r: dict) -> dict:
        row = _drop(r, _STANDING_DROP)
        row["team_slug"] = r.get("team_slug")
        return row

    _fixture = _competition_fixture

    def _deserved(r: dict) -> dict:
        return {
            **_team_ref(r),
            "points": r.get("points"),
            "deserved_points": r.get("deserved_points"),
            "deserved_points_gap": r.get("deserved_points_gap"),
            "deserved_rank": r.get("deserved_rank"),
            "shots_on_goal_difference_per_match": r.get("shots_on_goal_difference_per_match"),
        }

    payloads = []
    for (lc, season) in combos:
        payloads.append(shape_competition_payload(
            lc, season, meta.get(lc),
            [_standing(r) for r in standings.get((lc, season), [])],
            [_deserved(r) for r in deserved.get((lc, season), [])],
            shape_season_summary(summaries.get((lc, season)), teams, slugs),
            [_fixture(r) for r in fixtures.get((lc, season), [])],
            shape_competition_boards(team_board_rows.get((lc, season), []),
                                     team_order, team_catalogue, "team"),
            shape_competition_boards(player_board_rows.get((lc, season), []),
                                     player_order, player_catalogue, "player"),
            season_label=season_labels.get((lc, season)),
        ))
    return payloads


def shape_statistics_boards(rows: list[dict], boards: tuple[str, ...], catalogue: dict[str, dict],
                            entity: str) -> tuple[list[dict], list[dict]]:
    """One competition-season's Statistics boards of one entity (team or player), from the served
    rows of its leaderboard mart: (boards in the order given, the entities they rank).

    Every ranked row of a board is kept, in the order the warehouse served it (its tie-broken
    league_leader_order). A board lists each row as [rank, shown value, index into the entities],
    because one player or team stands on many boards and its name, crest and slug are said once.
    The rank and the shown value are the mart's rank and display_value; nothing is ranked or
    rounded here. A board with no rows is omitted."""
    by_board: dict[str, list[list]] = {key: [] for key in boards}
    rank_order: dict[str, str] = {}
    entities: list[dict] = []
    index: dict[tuple, int] = {}
    for row in rows:
        key = row.get("metric_key")
        if key not in by_board:
            continue
        rank_order.setdefault(key, row.get("rank_order") or "desc")
        if entity == "team":
            identity = (row.get("team_sk"),)
            ref = {"slug": row.get("team_slug"), "name": row.get("team_name"), "crest": row.get("team_logo_url")}
        else:
            identity = (row.get("player_sk"), row.get("team_slug"))
            ref = {
                "slug": player_slug_with_id(row.get("player_name"), row.get("player_sk")),
                "name": row.get("player_name"),
                "club": row.get("team_name"),
                "club_slug": row.get("team_slug"),
                "crest": row.get("team_logo_url"),
            }
        if identity not in index:
            index[identity] = len(entities)
            entities.append(ref)
        by_board[key].append([row.get("rank"), row.get("display_value"), index[identity]])
    out = []
    for key in boards:
        if not by_board[key]:
            continue
        out.append({
            "metric_key": key,
            "label_i18n_key": catalogue[key]["label_i18n_key"],
            "format": catalogue[key]["format"],
            "metric_group": catalogue[key]["metric_group"],
            "per_match": catalogue[key]["per_match"],
            "rank_order": rank_order[key],
            "rows": by_board[key],
        })
    return out, entities


def _statistics_competitions(seed_path: str = STATISTICS_COMPETITIONS_SEED_PATH) -> dict[str, int]:
    """league_code -> its place in the Statistics competition dropdown, from the seed that holds it."""
    import csv

    with open(seed_path, encoding="utf-8") as f:
        return {r["league_code"]: int(r["statistics_order"]) for r in csv.DictReader(f)}


def fetch_statistics_payloads(client, sample: int = 0) -> list[dict]:
    """leaderboards/{league_code}/{season}.json — one per competition of the Statistics dropdown
    whose current season serves a board: the full ranked field of every board of the Players tab
    and of the Teams tab, in the catalogue's order, from the two leaderboard marts' current-season
    rows (their is_current_season). The dropdown's order is the seed's; its Clubs and National
    teams groups are the competition's entity_type."""
    marts = f"{GCP_PROJECT}.{MARTS_DATASET}"
    places = _statistics_competitions()
    codes = ", ".join(f"'{lc}'" for lc in sorted(places))
    identity = {c["league_code"]: c for c in _warehouse_competitions(client)}
    served = _warehouse_competition_meta(client)
    page_meta = _competition_page_meta(client)
    season_labels = {
        (r["league_code"], int(r["season_api_year"])): r.get("season_label")
        for r in _query(client, f"select distinct league_code, season_api_year, season_label "
                                f"from `{marts}.mart_competition_fixtures` where league_code in ({codes})")
    }
    player_keys = ", ".join(f"'{k}'" for k in _STATISTICS_PLAYER_BOARDS)
    team_keys = ", ".join(f"'{k}'" for k in _STATISTICS_TEAM_BOARDS)
    player_rows = _group2(
        _query(client, f"""
            select league_code, season_api_year, metric_key, rank_order, rank, display_value,
                   player_sk, player_name, team_name, team_slug, team_logo_url
            from `{marts}.mart_leaderboards`
            where window_type = 'season_to_date' and is_current_season
              and league_code in ({codes}) and metric_key in ({player_keys})
            order by league_code, season_api_year, metric_key, league_leader_order
        """),
        "league_code", "season_api_year",
    )
    team_rows = _group2(
        _query(client, f"""
            select league_code, season_api_year, metric_key, rank_order, rank, display_value,
                   team_sk, team_name, team_slug, team_logo_url
            from `{marts}.mart_team_leaderboards`
            where is_current_season
              and league_code in ({codes}) and metric_key in ({team_keys})
            order by league_code, season_api_year, metric_key, league_leader_order
        """),
        "league_code", "season_api_year",
    )
    player_catalogue = _board_catalogue(_STATISTICS_PLAYER_BOARDS, "player")
    team_catalogue = _board_catalogue(_STATISTICS_TEAM_BOARDS, "team")
    player_order = _in_catalogue_order(_STATISTICS_PLAYER_BOARDS, "player")
    team_order = _in_catalogue_order(_STATISTICS_TEAM_BOARDS, "team")
    keys = sorted(set(player_rows) | set(team_rows), key=lambda k: places[k[0]])
    seasons: dict[str, int] = {}
    for lc, season in keys:
        if seasons.setdefault(lc, season) != season:
            raise ValueError(f"the leaderboard marts name two current seasons for {lc}: "
                             f"{seasons[lc]} and {season}")
    out = []
    for (lc, season) in keys:
        player_boards, players = shape_statistics_boards(
            player_rows.get((lc, season), []), player_order, player_catalogue, "player")
        team_boards, teams = shape_statistics_boards(
            team_rows.get((lc, season), []), team_order, team_catalogue, "team")
        if not player_boards and not team_boards:
            continue
        out.append({
            "type": "leaderboards", "league_code": lc, "season": season,
            "season_label": season_labels.get((lc, season)),
            "slug": (identity.get(lc) or {}).get("slug"),
            "name": (served.get(lc) or {}).get("name") or (identity.get(lc) or {}).get("name"),
            "entity_type": (page_meta.get(lc) or {}).get("entity_type"),
            "statistics_order": places[lc],
            "player_boards": player_boards, "players": players,
            "team_boards": team_boards, "teams": teams,
        })
    return out[:sample] if sample else out


def group_upcoming_fixtures(rows: list[dict], meta: dict) -> list[dict]:
    """The landing hero: every competition's next matchday, grouped by competition, each fixture
    in the shape the site's one match row renders (`_competition_fixture`).

    Grouping only: `rows` arrive in the served order (`competition_order`, then `fixture_order`),
    so the groups and their rows keep it. Nothing is selected, cut or reordered here."""
    groups: dict = {}
    for r in rows:
        league_code = r.get("league_code")
        comp = meta.get(league_code) or {}
        group = groups.setdefault(league_code, {
            "league_code": league_code,
            "league_name": comp.get("name"),
            "competition_slug": comp.get("slug"),
            "crest": comp.get("crest"),
            "season": r.get("season_api_year"),
            "fixtures": [],
        })
        group["fixtures"].append(_competition_fixture(r))
    return list(groups.values())


def _per_match(row: dict[str, str]) -> bool:
    """A catalogue row is an average per match: its denominator is the matches and it is not a share."""
    return (row.get("denominator_expr") or "").strip() == "count(*)" and row.get("format") != "percent"


def _in_catalogue_order(boards: tuple[str, ...], entity: str,
                        seed_path: str = CATALOGUE_SEED_PATH) -> tuple[str, ...]:
    """A board list in the catalogue's order: group order, then the metric's order inside its group.
    The list only says which boards a surface shows; a board without a catalogue order fails."""
    import csv

    with open(seed_path, encoding="utf-8") as f:
        by_id = {r["metric_id"]: r for r in csv.DictReader(f) if r.get("entity") == entity}
    unordered = [k for k in boards if not (by_id.get(k) or {}).get("metric_order")]
    if unordered:
        raise KeyError(f"no {entity} metric_order in {seed_path} for: {', '.join(unordered)}.")
    return tuple(sorted(boards, key=lambda k: (int(by_id[k]["metric_group_order"]),
                                               int(by_id[k]["metric_order"]))))


def _board_catalogue(
    boards: tuple[str, ...] = _HOME_PLAYER_BOARDS,
    entity: str = "player",
    seed_path: str = CATALOGUE_SEED_PATH,
) -> dict[str, dict[str, str]]:
    """metric_id -> {label_i18n_key, format} for a set of home boards, from the catalogue seed.

    The board's NAME and its NUMBER FORMAT are both the metric's, and the catalogue is the only
    source of either (#327). Carrying the KEY rather than the words keeps the name governed: the
    export ships an identifier, the frontend resolves it per locale through `metricLabel()`, and
    nothing hand-types a board name in either place. The format travels for the same reason and a
    sharper one — the TEAM boards do not share a single format (goals and shots on goal are
    `decimal_1`, passes and duels are `decimal_0`), so a frontend that picked one would render half
    of them wrong.

    ⚠ KEYED ON (metric_id, entity), and the entity leg is load-bearing now that both a player and a
    team board set read this. export_metric_definitions_json.py had exactly this bug from keying
    on metric_id alone.
    ⚠ An earlier version of this docstring claimed "two of the ids here also carry a TEAM row".
    That was false and is corrected rather than softened: measured over the seed, 0 of 86 metric_ids
    are defined for more than one entity. The filter guards a collision the catalogue PERMITS —
    `assert_metric_catalogue_unique_by_entity` enforces uniqueness per (metric_id, entity), not
    globally — rather than one it currently contains.
    """
    import csv

    with open(seed_path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("entity") == entity]
    by_id = {r["metric_id"]: r for r in rows}
    missing = [k for k in boards if not (by_id.get(k) or {}).get("label_i18n_key")]
    if missing:
        raise KeyError(
            f"no {entity} label_i18n_key in {seed_path} for: {', '.join(missing)}. "
            "A board name is a governed value; it is never defaulted to the metric id."
        )
    no_format = [k for k in boards if not by_id[k].get("format")]
    if no_format:
        raise KeyError(
            f"no {entity} format in {seed_path} for: {', '.join(no_format)}. "
            "A board's number format is the catalogue's, never the component's."
        )
    # `metric_group` and `per_match` ride along for the competition boards: the group the page
    # files a board under, and whether the catalogue defines the metric per match (its
    # denominator is `count(*)`) — the fact a board TITLE turns into the words "per match". Both
    # are read here rather than judged from the id's spelling: an id's spelling is not a fact
    # about the metric.
    return {
        k: {
            "label_i18n_key": by_id[k]["label_i18n_key"],
            "format": by_id[k]["format"],
            "metric_group": by_id[k].get("metric_group") or "",
            "per_match": _per_match(by_id[k]),
        }
        for k in boards
    }


def shape_home_top_players(rows: list[dict], meta: dict, label_keys: dict[str, str]) -> list[dict]:
    """The home page's Top players block: four boards, one metric each, one player per league.

    ⚠ NOT `shape_players_to_watch` above — that is the FIXTURE page's Players to watch. Different
    block, different mart, different shape.

    Design: GitLab #40, which `design-mocks/README.md` names as the authority. Four boards in a
    fixed order, ranked descending, top 7. The board is a `metric_key` in `mart_leaderboards`; the
    board's NAME is its `label_i18n_key`'s entry in strings.ts, resolved by the frontend, not here.

    ONE PLAYER PER LEAGUE, not a pooled ranking (GAP-31 withdrawn). The warehouse decides which
    player that is, via `league_leader_order`; this function only groups the rows it
    is handed into boards, keeps their order, and cuts each at 7. It sorts nothing.
    ⚠ #40's text still says "a pooled board ranks across seven leagues"; that sentence is
    superseded, though the rule it justified (every row shows club AND league) stands.
    ⚠ `rank == 1` is NOT one per league and was the defect here: the mart ranks with DENSE_RANK, so
    ties share rank 1. Fixing it in Python was ALSO wrong — the ruling is "All ranking and
    ordering lives in the warehouse. The page renders the order it is served."

    A BOARD WITH NO ROWS IS OMITTED ENTIRELY (the ruling: a missing board goes unnoticed, so it is
    not shown) — no placeholder, no empty state — and the survivors keep
    their order. An empty result here means the block does not render at all.
    ⚠ That is invisible to the reader BY DESIGN, so it is invisible to us too:
    `assert_mart_leaderboards_every_home_board_has_a_leader` is what notices, not the page.

    Selection only: the leagues and seasons `mart_home_rotation` shows this build, rank 1. The
    season is a SERVED column — picking it here would be the window selection #846 moved out of
    this file.
    """
    by_board: dict[str, list[dict]] = {key: [] for key in _HOME_PLAYER_BOARDS}
    for row in rows:
        key = row.get("metric_key")
        if key not in by_board:
            continue
        league_code = row.get("league_code")
        by_board[key].append({
            "player_id": row.get("player_sk"),
            "slug": player_slug_with_id(row.get("player_name"), row.get("player_sk")),
            "name": row.get("player_name"),
            "club": row.get("team_name"),
            "club_slug": row.get("team_slug"),
            "crest": row.get("team_logo_url"),
            "league_code": league_code,
            "league_name": (meta.get(league_code) or {}).get("name"),
            "value": row.get("sort_value"),
        })

    boards = []
    for key in _in_catalogue_order(_HOME_PLAYER_BOARDS, "player"):
        # NO SORTING HERE, DELIBERATELY. The rows arrive in the order the query asked the warehouse
        # for, and this preserves it — "the page renders the order it is served". An earlier
        # version of this file deduped and sorted in Python; that was ranking in the consumption
        # layer.
        # One row per league is now a WAREHOUSE fact too: `league_leader_order = 1` in the query
        # below, a column whose tie rule (fewer minutes, then player_sk) lives in
        # `mart_leaderboards` and is asserted by `assert_mart_leaderboards_one_leader_per_league`.
        entries = by_board[key]
        if not entries:
            continue
        boards.append({
            "metric_key": key,
            "label_i18n_key": label_keys[key]["label_i18n_key"],
            "format": label_keys[key]["format"],
            "per_match": label_keys[key]["per_match"],
            "rows": entries[:_HOME_BOARD_ROWS],
        })
    return boards


def shape_home_top_teams(rows: list[dict], meta: dict, catalogue: dict[str, dict]) -> list[dict]:
    """The home page's Top teams block (#41): four boards, one metric each, one team per league.

    The team mirror of `shape_home_top_players`, and deliberately the same shape — group the served
    rows into boards, keep their order, cut each at 7. It sorts nothing and picks nothing: the
    warehouse decides which team represents a league (`league_leader_order`) and in what order the
    representatives appear (`board_leader_order`), per the ruling that all ranking and ordering
    lives there. Reaching that state took #40 several failed reviews; this starts in it.

    ⚠ THE FORMAT IS CARRIED PER BOARD, unlike the player block where all four are integers. Goals
    and shots on goal are `decimal_1`, passes and duels are `decimal_0`, and the catalogue is what
    says so — a component that chose a formatter would render one pair of boards wrong.

    ⚠ EVERY ROW CARRIES A SLUG AND EVERY ROW LINKS OUT, exactly like the player rows. #41: "Every
    row links out. That is why the block exists." The payloads those links resolve to are committed
    — 20 of them, allowlisted in `.gitignore` — which is the procedure `site_v2/src/data/README.md`
    already sets out for a committed sample that is a SET, and the same reason the linked fixtures
    are committed.
    ⛔ THIS PARAGRAPH ONCE SAID THE OPPOSITE. It claimed "NO SLUG AND NO LINK", justified by only
    one team payload being committed — while the code seven lines below
    set a slug and `TopTeams.astro` wrapped every row in an anchor. The correction was swept through
    the component, the tests and the contract and missed HERE, in the docstring of the very function
    that emits the slug. Replaced, not softened.

    A BOARD WITH NO ROWS IS OMITTED ENTIRELY, and if none survives the block does not render at all
    — the same rule as the player block.
    """
    by_board: dict[str, list[dict]] = {key: [] for key in _HOME_TEAM_BOARDS}
    for row in rows:
        key = row.get("metric_key")
        if key not in by_board:
            continue
        league_code = row.get("league_code")
        by_board[key].append({
            "team_id": row.get("team_sk"),
            # SERVED, never derived: `dim_team.team_slug` is the assigned slug (#852), so this file
            # generates no identity — the same rule the fixture and player slugs follow.
            "slug": row.get("team_slug"),
            "name": row.get("team_name"),
            "crest": row.get("team_logo_url"),
            "league_code": league_code,
            "league_name": (meta.get(league_code) or {}).get("name"),
            "value": row.get("sort_value"),
        })

    boards = []
    for key in _in_catalogue_order(_HOME_TEAM_BOARDS, "team"):
        entries = by_board[key]
        if not entries:
            continue
        boards.append({
            "metric_key": key,
            "label_i18n_key": catalogue[key]["label_i18n_key"],
            "format": catalogue[key]["format"],
            "per_match": catalogue[key]["per_match"],
            "rows": entries[:_HOME_BOARD_ROWS],
        })
    return boards


def shape_landing_payload(
    upcoming: list[dict],
    top_players: list[dict] | None = None,
    top_teams: list[dict] | None = None,
    fallback_season: str | None = None,
) -> dict:
    """landing.json — the home modules, in the order the spec composes them.

    Pure assembly of already-shaped parts, so the whole payload is unit-testable without
    BigQuery. Spec: docs/wireframes/10_home.md §0, which is that spec's stated authority.

    ALL THREE modules: next matches -> Top players -> Top teams (10_home.md §0). Top players
    landed with #40 and Top teams with #41; the composition is complete.

    Three blocks were removed rather than carried, and all three removals deleted
    consumption-layer violations as a side effect:

    - The stats teasers (top scorers + a league-table snippet), ruled useless. Their helpers
      `eligible_stats_competitions` and `pick_stats_competition` judged season eligibility and
      then ranked competitions by registry sort_order — result judgement and business ranking in
      the export, which `layering.md` forbids outright.
    - Trending, which is not in the composition above. It was also stale against the last ruling
      that touched it (three team streak types, winning/unbeaten/clean-sheet, with winless and
      losing both dropped), while the built mart still served five signals including
      `winless`, no player streaks and no start dates.
    - Browse, DROPPED (not deferred). Its only real
      value was reachability into the long-tail team/player pages, and both are already blocked
      on the team/player-name data-quality work, so a competitions-only version had nothing left
      to solve — the competitions index page already covers that pool. `build_nav`/`fetch_nav`
      are NOT removed with it: `nav.json` is an independently-selectable export target
      (`--entities nav`), untouched by this change.
    """
    payload = {
        "type": "landing",
        "upcoming": upcoming,
    }
    # Present only when a board survived. #40: a board with no data is not rendered, and if no
    # board has data the block itself does not render — so an EMPTY list must not reach the page as
    # a key it then has to guard against. Absent means absent.
    if top_players:
        payload["top_players"] = top_players
    if top_teams:
        payload["top_teams"] = top_teams
    if fallback_season and (top_players or top_teams):
        payload["fallback_season"] = fallback_season
    return payload


def fetch_landing_payload(client) -> dict:
    """landing.json: Next matches, Top players and Top teams.

    Next matches reads `mart_next_matchday` joined to `mart_competition_fixtures`, with the
    competitions' names and crests from `mart_competition_index`; the boards read
    `mart_leaderboards` and `mart_team_leaderboards` at the leagues and seasons
    `mart_home_rotation` shows this build.
    """
    meta = {
        c["league_code"]: {
            "name": c.get("name"), "slug": c.get("slug"),
        }
        for c in _warehouse_competitions(client)
    }

    # ⚠ THE DISPLAY NAME IS OVERWRITTEN FROM THE MART — see `_warehouse_competition_meta`, which
    # holds the rule and the evidence for it. `group_upcoming_fixtures` reads `comp["name"]` from
    # this dict, so the fixtures hero's group headings are fixed by the same overlay as the boards.
    #
    # ⚠ `sort_order` is deliberately NOT carried any more: it is retired as an ordering basis and
    # nothing in this payload consumed it.
    for league_code, served in _warehouse_competition_meta(client).items():
        if league_code in meta:
            meta[league_code].update(served)

    for league_code, page in _competition_page_meta(client).items():
        if league_code in meta:
            meta[league_code]["crest"] = page.get("logo_url")

    # THE MATCHDAY AND ITS ORDER ARE SERVED. `mart_next_matchday` is every competition's next
    # round, read whole, with the competitions' order; the rows are the match rows every other
    # page reads from `mart_competition_fixtures`.
    fixtures = _query(client, f"""
        select {", ".join("c." + col.strip() for col in _COMPETITION_FIXTURE_COLUMNS.split(","))}
        from `{GCP_PROJECT}.{MARTS_DATASET}.mart_next_matchday` as n
        inner join `{GCP_PROJECT}.{MARTS_DATASET}.mart_competition_fixtures` as c
            on n.fixture_sk = c.fixture_sk
        order by n.competition_order, c.fixture_order
    """)
    upcoming = group_upcoming_fixtures(fixtures, meta)

    # Top players (#40). One player per league across the leagues and seasons the build's drawn slot
    # shows. ⚠ Every part of the selection AND the order is a SERVED column: `is_shown_on_home` from
    # `mart_home_rotation` and `league_leader_order` from the board mart. The WHERE filters
    # facts and the ORDER BY reads them back in the ruled order; neither computes anything. Picking
    # the season in Python is what #846 moved out of this file, and picking the league's
    # representative is what the ranking ruling moved out of it.
    # ⚠ `league_leader_order = 1`, NOT `rank = 1`. `rank` is a DENSE_RANK, so joint leaders share it
    # and a league returns several rows — measured, 12 of the 28 league-boards this renders are tied.
    # ⚠ THE ORDER BY IS ONE SERVED COLUMN AND NOTHING ELSE. `board_leader_order` is the position of
    # a league's leader among ALL league leaders on that board, computed in `mart_leaderboards` from
    # the ruled keys. This file compares nothing — "the page renders the order it is served".
    # ⚠ An earlier version restated the three ruled keys here instead, and it was FAILed: it was the
    # same ranking rule, relocated from Python into SQL that still lives in the frontend. The claim
    # that it HAD to live here — because the row order is scoped to a POOL of leagues and the mart
    # knows nothing about pools — was simply wrong. The ruled order is TOTAL, and a total order
    # restricted to a subset keeps its sequence, so ranking every leader globally lets this pool
    # filter inherit the right order for free.
    # ⚠ No `metric_key` leg is needed: the rows arrive interleaved across boards and the shaper
    # buckets them, so each board still receives its own rows in the served order.
    # ⚠ The slot is DRAWN IN THE MART, once per build (#101): both blocks join the same rows, so
    # they show the same slot, and this file draws nothing.
    top_player_rows = _query(client, f"""
        select l.metric_key, l.league_code, l.sort_value,
               l.player_sk, l.player_name,
               l.team_name, l.team_slug, l.team_logo_url
        from `{GCP_PROJECT}.{MARTS_DATASET}.mart_leaderboards` as l
        inner join `{GCP_PROJECT}.{MARTS_DATASET}.mart_home_rotation` as r
            on l.league_code = r.league_code and l.season_api_year = r.season_api_year
        where r.is_shown_on_home
          and l.window_type = 'season_to_date'
          and l.league_leader_order = 1
          and l.metric_key in ({", ".join(f"'{k}'" for k in _HOME_PLAYER_BOARDS)})
        order by l.board_leader_order
    """)

    # Top teams (#41). The same selection as the players block above, against the team mart, and
    # every clause is the same KIND of served column — see that comment, which is not repeated here.
    # ⚠ The tie inside `league_leader_order` is broken by `team_sk` and MEANS NOTHING: teams have no
    # minutes, and for a per-match RATE fewer games is less evidence rather than better performance,
    # so there is no criterion by ruling (GitLab #114 to improve).
    top_team_rows = _query(client, f"""
        select t.metric_key, t.league_code, t.sort_value,
               t.team_sk, t.team_name, t.team_slug, t.team_logo_url
        from `{GCP_PROJECT}.{MARTS_DATASET}.mart_team_leaderboards` as t
        inner join `{GCP_PROJECT}.{MARTS_DATASET}.mart_home_rotation` as r
            on t.league_code = r.league_code and t.season_api_year = r.season_api_year
        where r.is_shown_on_home
          and t.league_leader_order = 1
          and t.metric_key in ({", ".join(f"'{k}'" for k in _HOME_TEAM_BOARDS)})
        order by t.board_leader_order
    """)

    # The season the boards show when no slot is in season, which the intros then name.
    fallback_labels = [row["season_label"] for row in _query(client, f"""
        select distinct season_label
        from `{GCP_PROJECT}.{MARTS_DATASET}.mart_home_rotation`
        where is_shown_on_home and board_role = 'fallback'
        order by season_label
    """)]

    return shape_landing_payload(
        upcoming,
        shape_home_top_players(top_player_rows, meta, _board_catalogue()),
        shape_home_top_teams(
            top_team_rows, meta, _board_catalogue(_HOME_TEAM_BOARDS, "team")
        ),
        ", ".join(fallback_labels) or None,
    )


def fetch_glossary(seed_path: str = CATALOGUE_SEED_PATH) -> dict:
    """metrics.json — the metric catalogue (definitions + i18n keys + format).
    No BigQuery; the seed is the single source of metric definitions (#327)."""
    import csv

    with open(seed_path, encoding="utf-8") as f:
        return {"type": "glossary", "metrics": list(csv.DictReader(f))}


def fetch_metric_groups(seed_path: str = CATALOGUE_SEED_PATH) -> dict:
    """metric_groups.json — the metric groups as the catalogue defines them: key and order, one
    row per group, in order. The names per language are site copy keyed by the group key. A
    selection from the seed, no BigQuery: the groups are the distinct `metric_group` values and
    the order is the `metric_group_order` column, the same on every row of a group (the singular
    test `assert_metric_group_order_is_one_per_group` holds that)."""
    import csv

    with open(seed_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    groups = sorted({(int(r["metric_group_order"]), r["metric_group"]) for r in rows})
    return {"type": "metric_groups",
            "groups": [{"key": key, "order": order} for order, key in groups]}


def fetch_metric_rows(seed_path: str = CATALOGUE_SEED_PATH, map_path: str = METRIC_MAP_PATH) -> dict:
    """metric_rows.json — the rows of the match page's Form comparison: the approved set
    (`_FORM_COMPARISON_METRICS`) of the team metrics mart_team_window_metrics serves, in group order
    and then the catalogue's place (`metric_order`), each with its key flag. A selection from the
    seeds, no BigQuery."""
    import csv

    with open(map_path, encoding="utf-8") as f:
        served = {r["metric_id"] for r in csv.DictReader(f) if r["table_name"] == "mart_team_window_metrics"}
    with open(seed_path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f)
                if r["entity"] == "team" and r["metric_id"] in served and r["metric_group"] != "outcomes"
                and r["metric_id"] in _FORM_COMPARISON_METRICS and r["metric_order"]]
    rows.sort(key=lambda r: (int(r["metric_group_order"]), int(r["metric_order"])))
    return {"type": "metric_rows", "rows": [
        {"metric_id": r["metric_id"],
         "label_i18n_key": r["label_i18n_key"],
         "metric_group": r["metric_group"],
         "metric_order": int(r["metric_order"]),
         "direction": r["direction"],
         "format": r["format"],
         "per_match": _per_match(r),
         "is_key_metric": r["is_key_metric"] == "true"}
        for r in rows]}


def fetch_player_metric_rows(seed_path: str = CATALOGUE_SEED_PATH, map_path: str = METRIC_MAP_PATH) -> dict:
    """player_metric_rows.json — the rows of the Player page's comparisons: the approved set
    (`_PLAYER_COMPARISON_METRICS`) of the metrics mart_player_competition_benchmarks serves, in group
    order and then the catalogue's place, each with its key flag. A selection from the seeds, no
    BigQuery."""
    import csv

    with open(map_path, encoding="utf-8") as f:
        served = {r["metric_id"] for r in csv.DictReader(f)
                  if r["table_name"] == "mart_player_competition_benchmarks"}
    with open(seed_path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f)
                if r["entity"] == "player" and r["metric_id"] in served
                and r["metric_id"] in _PLAYER_COMPARISON_METRICS and r["metric_order"]]
    rows.sort(key=lambda r: (int(r["metric_group_order"]), int(r["metric_order"])))
    return {"type": "player_metric_rows", "rows": [
        {"metric_id": r["metric_id"],
         "label_i18n_key": r["label_i18n_key"],
         "metric_group": r["metric_group"],
         "metric_order": int(r["metric_order"]),
         "direction": r["direction"],
         "format": r["format"],
         "is_key_metric": r["is_key_metric"] == "true"}
        for r in rows]}


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #
def write_file(out_root: pathlib.Path, relpath: str, payload: dict) -> str:
    path = out_root / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _payload_bytes(payload)
    path.write_bytes(data)
    return _sha256(data)


def write_entity(out_root: pathlib.Path, subdir: str, entity_id: int, payload: dict) -> dict:
    path = out_root / subdir / f"{entity_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _payload_bytes(payload)
    path.write_bytes(data)
    return {
        "type": payload["type"],
        "id": entity_id,
        "slug": payload["slug"],
        "path": f"{subdir}/{entity_id}.json",
        "sha256": _sha256(data),
    }


def export_all(out_root: pathlib.Path, entities: tuple[str, ...], sample: int, client=None,
               played_ids: tuple[int, ...] = ()) -> dict:
    client = client or _client()
    entries: list[dict] = []
    slug_map: dict[str, dict] = {}
    source_counts: dict[str, int] = {}

    if "teams" in entities:
        for p in fetch_team_payloads(client, sample):
            e = write_entity(out_root, "teams", p["team_id"], p)
            entries.append(e)
            slug_map[p["slug"]] = {"type": "team", "id": p["team_id"]}
    if "fixtures" in entities:
        for p in fetch_fixture_payloads(client, sample, source_counts):
            e = write_entity(out_root, "fixtures", p["fixture_id"], p)
            entries.append(e)
            slug_map[p["slug"]] = {"type": "fixture", "id": p["fixture_id"]}
        for p in fetch_played_fixture_payloads(client, sample, source_counts, played_ids):
            e = write_entity(out_root, "fixtures", p["fixture_id"], p)
            entries.append(e)
            slug_map[p["slug"]] = {"type": "fixture", "id": p["fixture_id"]}
    if "competitions" in entities:
        for p in fetch_competition_payloads(client, sample):
            relpath = f"competitions/{p['league_code']}/{p['season']}.json"
            sha = write_file(out_root, relpath, p)
            entries.append({"type": "competition",
                            "id": f"{p['league_code']}-{p['season']}",
                            "slug": p.get("slug"), "path": relpath, "sha256": sha})
            if p.get("slug"):
                slug_map[f"{p['slug']}-{p['season']}"] = {
                    "type": "competition", "league_code": p["league_code"], "season": p["season"]}
    if "nav" in entities:
        nav = fetch_nav(client)
        sha = write_file(out_root, "nav.json", nav)
        entries.append({"type": "nav", "id": "nav", "slug": None,
                        "path": "nav.json", "sha256": sha})
    if "leaderboards" in entities:
        for p in fetch_statistics_payloads(client, sample):
            relpath = f"leaderboards/{p['league_code']}/{p['season']}.json"
            sha = write_file(out_root, relpath, p)
            entries.append({"type": "leaderboards",
                            "id": f"{p['league_code']}-{p['season']}",
                            "slug": p.get("slug"), "path": relpath, "sha256": sha})
    if "glossary" in entities:
        sha = write_file(out_root, "metrics.json", fetch_glossary())
        entries.append({"type": "glossary", "id": "metrics", "slug": None,
                        "path": "metrics.json", "sha256": sha})
    if "metric_groups" in entities:
        sha = write_file(out_root, "metric_groups.json", fetch_metric_groups())
        entries.append({"type": "metric_groups", "id": "metric_groups", "slug": None,
                        "path": "metric_groups.json", "sha256": sha})
    if "metric_rows" in entities:
        sha = write_file(out_root, "metric_rows.json", fetch_metric_rows())
        entries.append({"type": "metric_rows", "id": "metric_rows", "slug": None,
                        "path": "metric_rows.json", "sha256": sha})
        sha = write_file(out_root, "player_metric_rows.json", fetch_player_metric_rows())
        entries.append({"type": "player_metric_rows", "id": "player_metric_rows", "slug": None,
                        "path": "player_metric_rows.json", "sha256": sha})
    if "landing" in entities:
        sha = write_file(out_root, "landing.json", fetch_landing_payload(client))
        entries.append({"type": "landing", "id": "landing", "slug": None,
                        "path": "landing.json", "sha256": sha})
    if "competition_index" in entities:
        sha = write_file(out_root, "competition_index.json", fetch_competition_index(client))
        entries.append({"type": "competition_index", "id": "competition_index", "slug": None,
                        "path": "competition_index.json", "sha256": sha})
    if "teams_index" in entities:
        sha = write_file(out_root, "teams_index.json", fetch_team_index(client))
        entries.append({"type": "teams_index", "id": "teams_index", "slug": None,
                        "path": "teams_index.json", "sha256": sha})
    if "players_index" in entities:
        sha = write_file(out_root, "players_index.json", fetch_player_index(client))
        entries.append({"type": "players_index", "id": "players_index", "slug": None,
                        "path": "players_index.json", "sha256": sha})
    if "matches" in entities:
        for p in fetch_match_day_payloads(client):
            entries.append(write_entity(out_root, "matches", p["day"], p))
    # After landing and competitions: their boards name the players who get a page.
    if "players" in entities:
        ids = page_player_ids(client)
        if not ids:
            raise ValueError("no player has a page: mart_player_profile.has_player_page is false on every row")
        on_boards = set(linked_player_ids(out_root))
        ids.sort(key=lambda i: (i not in on_boards, i))
        payloads, peers = fetch_player_payloads(client, ids, sample)
        payloads = sorted(payloads, key=lambda p: p["player_id"])
        peers = sorted(peers, key=lambda p: (p["league_code"], p["season"], p["position_group"]))
        for p in payloads:
            e = write_entity(out_root, "players", p["player_id"], p)
            entries.append(e)
            slug_map[p["slug"]] = {"type": "player", "id": p["player_id"]}
        pages = {str(p["player_id"]): p["slug"] for p in payloads}
        sha = write_file(out_root, "player_pages.json", {"type": "player_pages", "pages": pages})
        entries.append({"type": "player_pages", "id": "player_pages", "slug": None,
                        "path": "player_pages.json", "sha256": sha})
        for p in peers:
            relpath = f"player_peers/{p['league_code']}/{p['season']}/{p['position_group']}.json"
            sha = write_file(out_root, relpath, p)
            entries.append({"type": "player_peers", "id": relpath, "slug": None,
                            "path": relpath, "sha256": sha})

    # Full league_code -> {name, slug} map — the frontend's competition lookup for
    # every active league. Always emitted (site_v2/src/data/competitions.json consumes it, even on a
    # teams-only run: the team page reads the competition display name from it).
    sha = write_file(out_root, "competitions.json", _competitions_index(client))
    entries.append({"type": "competitions_index", "id": "competitions", "slug": None,
                    "path": "competitions.json", "sha256": sha})

    (out_root / "slug_map.json").write_text(
        json.dumps(slug_map, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    manifest = build_manifest(entries, source_counts)
    (out_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def parse_entities(text: str) -> tuple[str, ...]:
    """The entity list of `--entities`: names split on commas, `deploy` expanding to DEPLOY_ENTITIES."""
    names: list[str] = []
    for name in (n.strip() for n in text.split(",")):
        if not name:
            continue
        for entity in (DEPLOY_ENTITIES if name == "deploy" else (name,)):
            if entity not in names:
                names.append(entity)
    return tuple(names)


def main() -> int:
    ap = argparse.ArgumentParser(description="Per-entity site export (#365)")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--entities", default=",".join(ENTITY_TYPES),
                    help="comma-separated: teams,players; `deploy` is every entity the built pages read")
    ap.add_argument("--sample", type=int, default=0,
                    help="cap entities per type (0 = all; for quick checks)")
    ap.add_argument("--played-ids", default="",
                    help="comma-separated fixture ids: the played matches to export (the unplayed ones are exported in full)")
    args = ap.parse_args()
    entities = parse_entities(args.entities)
    played_ids = tuple(int(i) for i in args.played_ids.split(",") if i.strip())
    out_root = pathlib.Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    manifest = export_all(out_root, entities, args.sample, played_ids=played_ids)
    print(f"[export_site_data] wrote {manifest['counts']} to {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
