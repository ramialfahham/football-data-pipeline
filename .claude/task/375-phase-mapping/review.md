# Review — claude/375-phase-mapping — 2026-12-01

rounds: 1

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

## closed
(none)

## fixes
(none)

## escalations
(none)
