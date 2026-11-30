# Review — claude/372-fix1-season-totals-2b9cc0 — 2026-11-30

diff_sha256: 1f2987217d9eb0dad3be5ec59c026a5adc4839e791f702e89ec308251ce3087e

rounds: 3
rounds_cap_override: approved in chat, 30 Nov 2026

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] same-window: dbt_project/models/4_intermediate/shared/int_player_profile__contribution.sql:8-12, 93-99 — for a kept-whole player the numerator holds play-off goals while team_goals_season counts only counting matches; the header does not say so. Accepted as recorded in decisions_taken.
- [nit] test-floor: dbt_project/tests/assert_team_season_equals_final_table.sql — no floor guard.
- [nit] flag-fallback: dbt_project/models/4_intermediate/shared/int_legs__player_match.sql:126-127 — a missing team leg counts as true.
risks_checked:
- int_player_profile__contribution window_rows joins unfiltered int_legs__team_match on a unique grain (no fan-out), supplying season_sk, league_code, season_api_year only; kept-whole play-off legs reach the numerator; matches the catalogue test's contribution_rows. No defect.
- team_seasons_without_player_data and team_goals still read counting team legs; blanking and denominator unchanged. No defect.
- assert_player_page_windows counts played rows whose leg counts_in_player_season, matching the Appearances card; a row without a leg can only under-count and fail loudly. Not vacuous. No defect.
- Contract scope path, reader-table line and amendments entry name the test and both fixes; no hardcoded competition id, no partition_by/cluster_by, no layer change.
- mart_leaderboards tests not run in the pre-check; nothing since round 2 touches int_player_season__metrics, which it reads.

## fixes
- test-exemption | sweep: every test that compares team-season goals or counts with player-season or club-season values, found by grep of dbt_project/tests/ for int_player_club_season__metrics and counts_in_ | test: dbt_project/tests/assert_team_goals_equal_players_goals.sql
- test-coverage | sweep: every reader in the contract's reader table checked against grep of dbt_project/tests/ for a recompute; the one with fixture keys (int_team_season__biggest_results) added, the rest stated in the contract | test: dbt_project/tests/assert_season_totals_count_only_counting_legs.sql
- page-windows-test | sweep: every test over the player page windows found by dbt ls --select int_player_profile__contribution+ plus grep of dbt_project/tests/ for player_page; all 94 run in the pre-check at 0 rows | test: dbt_project/tests/assert_player_page_windows.sql
- contribution-join | sweep: every int_legs__team_match join in int_player_profile__contribution checked against the catalogue test's contribution_rows; all 94 closure tests run in the pre-check at 0 rows | test: dbt_project/tests/assert_player_metrics_follow_catalogue_formula.sql

## escalations
(none)
