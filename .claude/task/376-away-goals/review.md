# Review — claude/ties-away-goals-shootouts-f3531d — 2026-12-01

rounds: 1

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] unverified-research: the away_goals_rule_source URLs could not be fetched by the reviewer; CCCU Knockout rounds true and Final false, LMX play-offs false and CNL Knockout rounds true rest on the cited pages.
- [nit] coverage-unverified: a two-legged phase in a season without a season row falls back to the every-season row (false for most); whether earlier loaded seasons hold two-legged ties needs a warehouse read.
risks_checked:
- Layer placement: the rule is declared in the seed, resolved in dim_round, passed through int_round_names and applied in int_knockout_ties; no staging or mart ref added.
- No competition literal in SQL; the rule is away_goals_rule and legs = 2 and home_legs = 1.
- Away-goals arithmetic per side over two legs, one at each ground; the branch sits after the unplayed-leg guard, the goals test (extra time included) and the shoot-out/award branch; decided_by and won use identical conditions; a NULL rule falls through to NULL.
- Seed: 16 columns on every row, 48 true rows each with a source, no duplicate key; old rows keep their values; each new season row copies its phase's every-season row.
- Freeze: only existing tests extended (not_null column list, decided_by accepted values); no new test or gate.
- Descriptions consistent with the SQL and under the BigQuery limit; no catalogue metric, export or frontend reader touched.

## closed
- unverified-research: each source was opened by the research pass (per-row source and per-tie outcome); every one of the 130 ties the change decides was checked against its source and went through on away goals.
- coverage-unverified: measured on prod int_knockout_ties: the earliest seasons with two-legged ties are UCL and UEL 2017, BL1 2018, L1 2020, AFCCL 2016, LIBER 2019, CAFCL 2019, CCCU 2017; the seed's season rows start there.
