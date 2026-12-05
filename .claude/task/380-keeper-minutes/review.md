# Review — claude/380-keeper-minutes — 2026-12-05

rounds: 1

## analytics-engineer-reviewer
VERDICT: FAIL
findings:
- [gap] stale-recompute: tests/assert_fixture_players_results_follow_events.sql:161 recomputed the fetch rule with 90, and :183 compared it with base_apif__fixture_players' minutes, which now come from the team sheet.
- [gap] blank-rule-input: base_apif__fixture_players.sql:503 counted the sheet minutes for minutes_counted; in a match where the provider gave no minutes and one team has a usable sheet, the other team's players would get 0 and their keeper 0 goals conceded.
risks_checked:
- No dependency cycle: the line-up chain reads base_apif__fixture_player_lines, never base_apif__fixture_players.
- Fan-out: sheet minutes join on the line-up grain; the match length joins on fixture_id.
- Keeper rules read the decided minutes with match_length_minutes; assert_base_player_stats_cleaned recomputes them from the output minutes.
- No pytest pins the changed SQL; descriptions match the SQL.

## closed
- stale-recompute: the test takes the match's length and compares the minutes with base_apif__fixture_player_lines, where the fetch rule lives.
- blank-rule-input: minutes_counted counts the line's own minutes, kept as line_minutes before the sheet's replace them.

## escalations
(none)
