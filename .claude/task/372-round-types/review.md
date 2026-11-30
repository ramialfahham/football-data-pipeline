# Review — claude/372-round-types — 2026-11-30

diff_sha256: 770e80aa1e5f7896422103dc55c779928866842f2e3e71b1d9c5d60138020d47

rounds: 1

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] doc-drift: dbt_project/models/5_marts/shared/shared.yml:3827, dbt_project/models/5_marts/shared/shared.yml:3899, dbt_project/models/5_marts/shared/mart_team_competitions.sql:5, dbt_project/tests/assert_team_competitions_knocked_out_has_no_later_fixture.sql:1-3 — say the reached round leaves out a third-place match; it now also leaves out playoff_unsplit.
- [nit] season-scope: dbt_project/seeds/round_names.csv:117 — the ED playoff_unsplit row holds for every season, while the contract objective names 2022-24; a later ED season filing its play-off as "Relegation Round" would be unsplit too.
- [nit] implicit-declaration: dbt_project/models/2_base/api_football/base_apif__fixture_rounds.sql:38, dbt_project/models/5_marts/shared/mart_team_competitions.sql:267 — any league-specific row of kind final declares a title; none exists today besides the declarations.
- [nit] null-type: dbt_project/models/5_marts/shared/mart_team_competitions.sql:267 — a league missing from dim_league skips the title rule, as it skips the qualifying exclusion; latent only.
- [nit] page-display: site_v2/src/components/team/TeamCompetitions.astro:27-35 — rounds named by rows 152-160 carry no copy key, so a league row newly showing Through or Knocked out shows no round name beside it (it showed neither before).
- [nit] gains-table: dbt_project/seeds/round_names.csv:122 — APD 2025 "1st Phase - Final" is not in the gains table; the simulation found no row whose reached round it is, since the Clausura follows it.
risks_checked:
- Seed precedence: new general rows take priorities above every existing general row and match only texts no existing row matched; league rows 161, 163, 164, 166 take over general row 60's texts with the same label and kind. No label changes.
- Accidental titles: the only league-specific rows of kind final are the declarations; VL 66 is knockout and WCQ* are qualifying, which the mart excludes.
- is_named_by_competition is false, not NULL, for an unmatched round; the matched CTE keeps one row per grain key; grain, not_null and unique tests untouched.
- Mart winners case: an undeclared domestic final falls through to through; playoff_unsplit never reaches the mart; int_knockout_ties builds no unsplit ties.
- Tests: assert_cup_status_follows_the_reached_tie accepts winners or through for a won tie; mirror filters match the mart; accepted_values on reached_round_stage_kind hold.
- Readers: grep of dbt_project, scripts and site_v2 finds no reader the contract's table misses.
- No competition hardcoded in business logic; no new check.

## escalations
(none)
