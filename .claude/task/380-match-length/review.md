# Review — claude/380-minutes-length-d8a7f5 — 2026-12-05

rounds: 1

## analytics-engineer-reviewer
VERDICT: FAIL
findings:
- [gap] stale-recompute: tests/assert_base_player_stats_cleaned.sql:287 recomputed the keeper rule with `minutes >= 90` while base_apif__fixture_players now compares with match_length_minutes; a sole keeper with 90 to 119 minutes in a 120-minute match would fail the test.
- [nit] unflagged-rounds: FAC qualifying first-match rounds, CNL 2023 play-offs, LMX liguilla quarter- and semi-finals and four VL rounds carry no flag; a shoot-out there has no match length and fails the not-null test.
- [nit] stale-descriptions: int_player_page.yml:43 and :80, shared.yml:4164 still said "90 a match, 120 after extra time".
risks_checked:
- NULL handling: only a shoot-out in a round with no flag has no length; the not-null test on base_apif__fixtures_checked guards it.
- Fan-out: base_apif__fixture_rounds keeps one row per (league_code, season_api_year, round_name); equal_rowcount and unique tests cover the join.
- Every writer of the old AET/PEN 90/120 rule reads the one length; no `'AET', 'PEN'` length rule remains.
- Layers: base reads base models and the seed only; no competition named in SQL.
- Seed: season rows carry their own flag and source; unique keys and boolean column type kept.
- Descriptions under the BigQuery limit.

## closed
- stale-recompute: the test reads match_length_minutes from base_apif__fixtures_checked and compares with it.
- unflagged-rounds: those rounds cannot end in a shoot-out under their regulations (replay, better-placed club advances) or have no researched rule; measured on prod, no shoot-out of any loaded season falls in a round without a flag.
- stale-descriptions: the three descriptions name the regular length.
- stale-recompute (same class, found after the round): the blank-rule exception for a keeper's goals conceded in assert_base_player_stats_cleaned took 1 to 89 minutes as a part of the match; it now takes 1 to the match's length less one.

## escalations
(none)
