# Review — claude/372-bpl-halving-rows — #372 fix 1, Pro League halving rows

diff_sha256: e44f3a2ded738f79519ecc752297dd8863bedd48e3242a94e59bad6e9cca003b

rounds: 1

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] contract accuracy: .claude/task/372-bpl-halving-rows/contract.md approved_design - it says no page output changes, but the four rows move four team-seasons from withheld (blank season values) to shown through int_team_season__metrics and its readers; no page file changes and the effect is the intended one, named in the MR.
- [nit] unevidenced claim: .claude/skills/research-provider-errors/SKILL.md site table - the sentence that each site's terms and robots.txt were read is not evidenced in the contract for the new host; the author read them (robots.txt disallows only /api/, /preview/ and /_next/, no terms page exists) and the MR records it.
risks_checked:
- group_name exactness against team_seasons_off_standings.sql (trim join on league, season, team_id, group_name): byte-identical to the season's existing rows; comma names CSV-quoted.
- Arithmetic against points_won = table points + taken: 2024 Antwerp 55-32=23, 2024 Charleroi 58-40=18, 2025 Gent 51-29=22, 2025 Genk 59-38=21; notes agree.
- Uniqueness on (league_code, season, team_id, group_name, effective_date): four new keys.
- not_null_columns and standings_points_adjustments_dated_steps: satisfied; rule and source_kind inside accepted values.
- Column style matches the existing BPL rows; sources are the season's already-cited proleague.be pages.
- Other readers: table_state and assert_team_table_equals_published_tables use deduction rows only.
- No schema, model or layer change; the 2023-24 omission matches the contract.

## cto-reviewer
VERDICT: PASS
findings:
- [nit] host-level widening: scripts/check_research_fix_mr.py source_problems - the checker matches hosts, not leagues, so the new host could be cited for any league in the three correction seeds and the BPL column is documentation only; existing design of the checker, not introduced here.
risks_checked:
- Authority: a site-table change is a skill change; the contract names the approval (approved in chat, 2026-11-29); SKILL.md is not a guard path.
- The row meets the table's standard (no ban on automated reading, match page not disallowed).
- Agent-merge widening: limited to the three correction seeds by agent_merge_paths; this MR's seed is outside it, so the CPO merges.
- New mechanism: none. Recurring cost: none. No hook or CI check touched; the checker still fails closed.
- No credentials; decisions_taken matches the diff, including the 2023-24 omission.

## fixes
(none)

## escalations
(none)
