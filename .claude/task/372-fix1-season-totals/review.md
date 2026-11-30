# Review — claude/372-fix1-season-totals-2b9cc0 — 2026-11-30

diff_sha256: bf437278d4cd812db26ffdd2e94067e31b5d56a91414c24a138486a811037684

rounds: 2

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] test-floor: dbt_project/tests/assert_team_season_equals_final_table.sql — no floor guard, so it would pass over an empty set of seasons.
- [nit] flag-fallback: dbt_project/models/4_intermediate/shared/int_legs__player_match.sql:126-127 — a player leg with no matching team leg counts as true.
risks_checked:
- assert_team_goals_equal_players_goals leaves out exactly the kept-whole player-seasons (any leg counts_in_player_season and not counts_in_team_season); their counting legs are 0-minute legs, so no team goal is hidden; a player with unknown minutes counts as played. No defect.
- assert_season_totals_count_only_counting_legs's biggest-results branch reads both fixture keys, joins the team leg and returns non-counting keys; null keys do not match; union columns line up. No defect.
- The contract's objective and impact_map state the real coverage of the test; streaks, longest runs, featured season, standings section and page windows are filtered in the model and measured against prod before review.
- Flags: counts_in_season, counts_in_team_season and counts_in_player_season (played legs only, unknown minutes as played) are correct for the fallback and bench rules; flags live in the leg models, readers only read them.
- Reader table against every int_legs__ reader: each changed or documented unchanged; round_names rows 150 and 151 are general patterns; no hardcoded competition identifier, no partition_by or cluster_by, descriptions under 1,024 characters.

## fixes
- test-exemption | sweep: every test that compares team-season goals or counts with player-season or club-season values, found by grep of dbt_project/tests/ for int_player_club_season__metrics and counts_in_ | test: dbt_project/tests/assert_team_goals_equal_players_goals.sql
- test-coverage | sweep: every reader in the contract's reader table checked against grep of dbt_project/tests/ for a recompute; the one with fixture keys (int_team_season__biggest_results) added, the rest stated in the contract | test: dbt_project/tests/assert_season_totals_count_only_counting_legs.sql

## escalations
(none)
