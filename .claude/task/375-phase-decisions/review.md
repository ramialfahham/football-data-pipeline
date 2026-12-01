# Review — claude/375-phase-decisions — 2026-12-01

rounds: 2

## analytics-engineer-reviewer
VERDICT: FAIL
findings:
- [blocking] seed-grain-untested: `dbt_project/models/3_core/dim_round.sql` - the season fallback used `qualify row_number()`, which kept one of two duplicate competition_phases rows silently, so dim_round's unique grain test could no longer catch a duplicate.
- [nit] invariant-unguarded: `dbt_project/seeds/competition_phases.csv` - no test holds that a season row's counts and title flags equal its phase's every-season row; checked by hand on all season rows.
- [nit] source-mismatch: `dbt_project/seeds/competition_phases.csv` UEL Final - the source is the UCL access page that states the UEL winner's place.
risks_checked:
- Left join from base_apif__fixture_rounds: no round dropped; the season row wins over the every-season row.
- Column types: season_api_year int64, ten flags boolean; empty season loads as NULL, as in round_names.
- Descriptions far under the BigQuery column limit; seed, dim_round and base descriptions agree.
- No row contradicts its column definition: every Placement matches phase is placement, no Final is elimination, every promotion/relegation play-off is relegation and promotion, no super cup or Club World Cup final is a continental place.
- Layer contract: dim_round reads a base model and a seed only; no competition identifier in SQL.

## analytics-engineer-reviewer (round 2, fix diff)
VERDICT: PASS
findings:
- [nit] seed-duplication: `dbt_project/seeds/competition_phases.csv` LMX 2026 Apertura and Apertura play-offs repeat their every-season row's flags with a different source; a later change to the every-season row does not reach 2026.
risks_checked:
- dim_round joins the season row and the every-season row separately and coalesces each flag; a duplicate seed row at either level fans out and fails the existing unique_combination_of_columns test on dim_round.
- Every seed flag is not_null, so a NULL season value means no season row; a false season value is not overridden.
- All 174 (league_code, season_api_year, phase) keys distinct.
- UNL Final, Placement matches and the round_names rows for semi-finals, third place and final: phases exist, priorities unique, copy keys exist in EN, DE and FI.

## closed
- UNL quarter-finals and play-offs C/D rows (added after round 2) mirror the 2026 quarter-final and A/B, B/C play-off rows; priorities unique; roundQuarterFinals exists; copy gate PASS.
