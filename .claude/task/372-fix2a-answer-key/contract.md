# Task contract — fix 2 of the architecture audit: the Teams page answer-key test stops going stale

objective: >
  assert_team_index_stage_answer_key compares mart_team_index.cup_points with sums of fixed
  answer-key rows over the last five finished seasons, so every newly finished season of a top
  club competition breaks it until the key is patched. The test is rewritten as two checks. The
  key check compares each answer-key row with the per-season round value the mart sums
  (mart_team_competitions' reached round and cup status, valued by int_team_index__round_values),
  for every key row, whatever the window. The window check, which reads no key, recomputes
  cup_points, world_cup_stage and championship_stage from those per-season values over the
  finished seasons the mart counts and compares them with what mart_team_index serves.

refs: >
  #372 fix 2 (blast radius), approved in chat, 2026-11-29. The design (a key check per season
  plus a window check without the key) was set by the coordinating session under that approval.

scope_paths:
  - .claude/task/372-fix2a-answer-key/
  - dbt_project/tests/assert_team_index_stage_answer_key.sql
  - dbt_project/seeds/schema.yml

approved_design:
  - none: no page output changes

depends_on:
  - none: no code of an open merge request is used

shared_files:
  - none: no design baseline, pin or font-coverage file changes

reader_sweep: >
  `grep -rnI "team_index_answer_key|assert_team_index_stage_answer_key|answer.key"` over the
  whole repo, scripts/, .gitlab-ci.yml, deploy/, docs/, tests/ and site_v2/ included.
  Readers of the seed team_index_answer_key: dbt_project/tests/assert_team_index_stage_answer_key.sql
  (the only ref) and its own entry in dbt_project/seeds/schema.yml (description, column_types,
  not_null_columns and unique_combination_of_columns tests). Names of the test:
  dbt_project/seeds/schema.yml (the seed description, updated here) and the frozen task folders
  .claude/task/83-competition-dim/, .claude/task/367-not-null-per-model/ and
  .claude/task/371-team-index-answer-key/ (history, not edited). No script, CI job, deploy file,
  doc, pytest pin or site file names either. The sibling test assert_team_index_cup_rounds_scored.sql
  reads the same finished-season rule and is unchanged.

decisions_taken: >
  The mart, the seed rows and the test's severity are unchanged; the test keeps its name. Both
  checks live in the one test file and read one per-season value, so the key check and the
  window check judge the same number and together prove the served value against the key: every
  key row is compared, inside the window or not, and every served cup_points, world_cup_stage and
  championship_stage is compared with its recomputation. A key row whose team-season the
  warehouse no longer holds still fails. The finished-season rule is the one the mart and
  assert_team_index_cup_rounds_scored.sql use. No new mechanism, no new dependency, no recurring
  cost.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - The test, compiled and run read-only against prod, returns zero rows.
  - The same SQL with one key value changed in a CTE, and with one served value changed in a CTE, returns rows.
  - The full pytest suite passes; python scripts/ci_local.py --mr is green.
  - The MR pipeline is green, data:build:mr included.

amendments: (none)
