# Task contract — the Teams page answer-key test compares only the counted seasons

objective: >
  The prod nightly fails on assert_team_index_stage_answer_key because the test sums every
  answer-key row of a club, while mart_team_index counts only each top club competition's last
  five finished seasons; the Copa Libertadores 2026 final moved that window. The test compares the
  key rows inside the counted seasons, and the key gets the two Libertadores 2026 rows from
  CONMEBOL's own pages.

refs: >
  #371 (root cause and evidence). The fix was approved in chat, 29 Nov 2026.

scope_paths:
  - .claude/task/371-team-index-answer-key/
  - dbt_project/tests/assert_team_index_stage_answer_key.sql
  - dbt_project/seeds/team_index_answer_key.csv

approved_design:
  - none: no page output changes

depends_on:
  - none: no code of an open merge request is used

shared_files:
  - none: no design baseline, pin or font-coverage file changes

decisions_taken: >
  The mart is unchanged: its served values match the verified sources. The test's severity is
  unchanged and no key row is deleted; key rows outside the counted seasons stay as true records
  and are not compared. The counted seasons are read with the finished-season rule that
  assert_team_index_cup_rounds_scored.sql already uses. The two added key rows cite CONMEBOL's
  own pages. No new mechanism, no new dependency, no recurring cost.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - The test, compiled and run read-only against prod data, returns zero rows.
  - The full pytest suite and the pin tests pass; python scripts/ci_local.py --mr is green.
  - The MR pipeline is green, data:build:mr included.

amendments: (none)
