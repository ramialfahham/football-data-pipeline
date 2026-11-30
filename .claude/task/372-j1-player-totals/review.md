# Review — claude/372-j1-player-totals — 2026-11-30

diff_sha256: e11c4f9119b1aa7d76470d0760088c08d77d4928ae187923cdef04f1372d00d0

rounds: 2

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] test-coverage: dbt_project/tests/assert_team_goals_equal_players_goals.sql:55-60 — the club side stays NULL, and the club is skipped, when any player at the club has a NULL-goals counting leg, a Final or placement leg included; conservative, it cannot fail falsely, as the test already treats incomplete windows.
- [nit] contract-sweep: .claude/task/372-j1-player-totals/contract.md impact_map — the reader sweep for counts_in_player_season leaves out assert_player_page_windows, assert_player_page_position_follows_the_rule, assert_player_position_follows_the_rule and assert_player_season_midfield_role_*; each filters on the column and does not recompute the rule, so none needs a change.
risks_checked:
- Round 1 blocking finding, J1 2026 placement-round scorer (Tanimura): the "13th place" leg counts for him and not for the team; it is in goals_player (10) and in player_only_goals, so the club side holds 9, the team's counting matches. Correct.
- Round 1 blocking finding, kept-whole player-season: its legs with counts_in_team_season false are subtracted in player_only_goals, so both sides hold only team-counting matches. Correct.
- NULL handling: goals_player is NULL when any counting leg's goals is NULL or the window is incomplete; when it is not NULL the subtracted sum is not NULL; coalesce only fills the no-player-only-legs case. No false failure.
- Invariant: counts_in_player_season = counts_in_team_season or counts_in_player_totals or kept-whole, so every team-counting leg is a player-counting leg; the join on (player, team, season) matches int_player_club_season__metrics' grain. Correct.
- Seed: all 124 rows carry both booleans; every row except 166-168 is table true/true or non-table false/false; 166-168 are J1 2026 false/true; season-specific rows win in base_apif__fixture_rounds, and 167 sorts before 168. Zero-diff by construction holds.
- seeds/schema.yml: column_types boolean, not_null on both columns, descriptions; base.yml, core.yml and int_legs.yml document the columns; no kind or label changes.
- Layer placement: seed columns, pass-through in base and core, counting in two intermediate models; no competition named in SQL. No defect.
- int_legs__team_match: f.counts_in_team_totals (coalesced to false in fct_fixture) replaces coalesce(round_stage_kind = 'table', false); cup term kept; equal to the old expression on every row.
- Tests recomputing the rule: assert_season_totals_count_only_counting_legs follows the column; assert_player_metrics_follow_catalogue_formula keeps the ruled team-counting coverage; the remaining stage_kind = 'table' readers are untouched title, reached-round and table models.
- Same-window (squad floor, no-player-data coverage) and counts_in_team_totals vs stage kind: ruled by the coordinating session and stated in the contract. Not raised again.
- Impact map: writers, dbt ls lineage, reader sweep, measured who-gains/who-loses, layer rules, blast radius present.
- Catalogue: no metric created, renamed or redefined.

## fixes
- reader-sweep gap, round 1 blocking: the team-goals test now takes the goals of legs that count for the player but not for the team off the player side | sweep: grep of counts_in_player_season and counts_in_team_season over dbt_project/models, macros, dbt_project/tests and tests | test: dbt_project/tests/assert_team_goals_equal_players_goals.sql

## escalations
(none)
