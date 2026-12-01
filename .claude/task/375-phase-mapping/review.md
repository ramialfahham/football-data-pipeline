# Review — claude/375-phase-mapping — 2026-12-01

rounds: 2

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] stale-rule-in-test: `dbt_project/tests/assert_competition_season_summary_is_consistent.sql:29-35` - recomputes counts_in_season from competition type, not from the declared phase; agrees on every seed row today, would fail on a legitimate non-domestic phase declared counts false.
- [nit] untested-new-semantics: `dbt_project/models/4_intermediate/shared/int_knockout_ties.sql:96-98,121,130-131` - no test pins that a series winner has two game wins.
- [nit] seed-constraints: `dbt_project/seeds/schema.yml` - round_names league_code not in not_null_columns; competition_phases has no unique (league_code, phase) and no relationships to dim_league; no check that every round_names (league_code, phase) exists in competition_phases.
- [nit] conventions: `dbt_project/models/3_core/core.yml` dim_round - no relationships on league_code, no meta block; `dbt_project/docs/layering.md` still lists round name as a degenerate dimension.
risks_checked:
- Layer placement: dim_round (core) reads base and the seed only; no cycle; fct_fixture and int_round_names read it.
- No reader of a dropped or renamed column or of the three deleted macros remains; the site reads reached_round_stage_kind as a plain string, so 'series' is safe.
- Season-total equivalence: every domestic phase maps table to counts true and other rounds to false; J1 play-offs team false / player true; every non-domestic phase true/true.
- Title equivalence: the phases that decide the title match the old winner set (every cup, tournament and super-cup final; MLS, LMX, APD play-offs; J1 2026 play-offs).
- Every registry competition (48) has round_names and competition_phases rows; every (league, phase) in round_names exists in competition_phases.
- No competition identifier in any model, test or macro; assert_every_round_is_declared is severity error over all rounds.
- Series logic: winner_team_sk is NULL on a draw, an unplayed game 3 does not hold a decided series open; mart cup_status handles 'series'.

## analytics-engineer-reviewer (round 2, fix diff)
VERDICT: PASS
findings:
- [nit] unverified-evidence: `dbt_project/seeds/fixture_team_id_overrides.csv:32-33` - the reviewer could not open the cited pages; the builder's fetch of both maxifoot pages confirmed the two scores.
risks_checked:
- `reattribute_in_fixture` is the right mode: 10684 and 10167 are real clubs with another match that day; only fixtures 811682 and 969963 change.
- The override reaches fixtures, events, statistics, player lines, line-up fetches and dim_team keys.
- Seed tests hold: unique (wrong id, fixture), fixture_id only in fixture mode, not_null, correct ids in dim_team.

## closed
(none)

## fixes
- the MR build failed int_knockout_ties_one_tie_per_team_per_round: Coupe de France 2021 7th Round and 2022 8th Round, now declared knockout, held one team in two matches on one day, because the provider filed La Roche VF under ESO La Roche-sur-Yon (fixture 811682) and Etoile de Morne-à-l'Eau under Évreux 27 (fixture 969963) | sweep: the same test over every round of every competition on the MR build; these were its only 2 rows | test: int_knockout_ties_one_tie_per_team_per_round (failed on the MR build before the fix)

## escalations
(none)
