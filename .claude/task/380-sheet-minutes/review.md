# Review — claude/380-sheet-minutes — 2026-12-05

rounds: 1

## analytics-engineer-reviewer
VERDICT: FAIL
findings:
- [gap] null-length: base_apif__fixture_players_checked.sql:68-73 and base_apif__lineups.sql:790-795 take `least(..., match_length_minutes)`; a NULL length blanks the minutes.
- [gap] bench-scorer: base_apif__lineups gives 0 to a substitute with no minute on who scored or assisted; the line-up model then read him as unused and zeroed his goals, where his minutes used to stay blank.
- [gap] no-test: no test recomputes the sheet minutes against the match length.
- [gap] keeper-minutes: base_apif__fixture_players.sql:549 and :726 decide a sole keeper's goals conceded on the provider's minutes, not the sheet's.
risks_checked:
- Fan-out: sendings_off is one row per (fixture_id, player_id); sheet minutes join on the full grain.
- No dependency cycle; base reads only staging and base.
- The window partition matches the old one; fct_fixture_player_stats passes minutes through.
- Descriptions match the SQL and stay under the BigQuery limit.

## closed
- null-length: the not-null test on base_apif__fixtures_checked.match_length_minutes fails the build first; measured on prod, no match lacks a length.
- bench-scorer: the line-up model blanks the minutes of an unused substitute who scored or assisted, as before; measured on prod, 3 such players, 2 with a stat line whose minutes stand, 1 from a line-up.
- no-test: the issue's done-when is measured on prod and posted on the issue; a new test waits for the freeze to lift.
- keeper-minutes: outside the issue, which moves the keeper rule to the match's length; the keeper rule sits upstream of the sheet minutes. Measured on prod: 700 keeper lines would change their full-match status. Raised as a follow-up.

## escalations
(none)

# Review — half-time changes and answer keys — 2026-12-06

rounds: 1

## analytics-engineer-reviewer
VERDICT: FAIL
findings:
- [gap] stale-working: seeds/player_page_answer_key.csv:64 still named the leader's goals per 90 as 0.3595.
risks_checked:
- A change in the first minute of a half (46, 91, 106) moves only the substitution minutes; the sending-off minute and NULL handling are unchanged.
- No other model or test computes minutes from the sheet's substitution minutes; the keeper spells compare raw minutes with raw event minutes.
- Each changed seed value agrees with its working; medians and ranks follow from the listed values.

## closed
- stale-working: the working names 0.3593.

## escalations
(none)
