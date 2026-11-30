# Review — claude/372-round-types — 2026-11-30

diff_sha256: 807bda6ebbe6208eed4bebfa1b1775934deb0ed1c72b6b245fc2c5cfc7f38db3

rounds: 2

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] test-coverage: dbt_project/models/5_marts/shared/mart_team_competitions.sql:136-140 — the exception that keeps an unsplit play-off as the reached round when it is the team's only round has no dedicated test; assert_team_index_covers_every_team_page guards it indirectly.
- [nit] doc-accuracy: dbt_project/models/5_marts/shared/shared.yml:3908 — reached_round_stage_kind names only the unsplit play-off as a cause of NULL; a round no round_names row covers is NULL too, as before this MR.
- [nit] doc-accuracy: dbt_project/models/5_marts/shared/mart_team_competitions.sql:5-7, dbt_project/models/5_marts/shared/shared.yml:3828, dbt_project/models/5_marts/shared/shared.yml:3900 — "unless the team played nothing else" counts a third-place match as nothing, since the count runs after the placement filter.
risks_checked:
- BigQuery evaluation order of select distinct with where, qualify and countif() over: the window runs over the post-WHERE, pre-DISTINCT rows; comparing the count to 0 does not depend on duplicates. No defect.
- lag() in team_rounds' outer select: for a team with other rounds the unsplit rows are dropped first, so previous_round_name and previous_stage_kind are as before; a play-off-only team's single round has lag NULL and cup_status NULL. No defect.
- Mirror tests assert_cup_status_follows_the_reached_tie and assert_team_competitions_knocked_out_has_no_later_fixture: they read only knockout or final reached rounds and knocked_out or winners rows, which always have a non-unsplit round, so they still mirror the mart. No drift.
- accepted_values on reached_round_stage_kind: nullif keeps playoff_unsplit out; NULL is ignored, as already held for rounds without a row. No defect.
- mart_team_index: the play-off-only ED clubs' rows are back, which removes the FAIL 7 cause; it never reads reached_round_stage_kind. No defect.
- Readers of reached_round_stage_kind (scripts/export_site_data.py:423, site_v2 TeamCompetitions.astro:27): NULL is treated as non-table, as on prod for these rows. No change.
- No competition literal in the exception; grain stays (team_sk, league_code, season_api_year); contract's 18 rows moved from removed to unchanged and 168 to 150, matching the measurement.

## fixes
- none: round 1 passed; this round reviews the fix for the merge request build's failing assert_team_index_covers_every_team_page (FAIL 7), with the round-1 doc-drift nit folded in.

## escalations
(none)
