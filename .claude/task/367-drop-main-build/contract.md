# Task contract — no prod build after a merge; old scratch datasets deleted

objective: >
  Cut CI's BigQuery spend further. data:build:main is removed, so a merge to main builds nothing
  into prod and the 04:00 nightly (the Cloud Run job fdp-nightly) is the only prod build.
  data:build:mr also builds the models main changed since prod was built that its own build reads,
  so a merge request is never tested against a prod model older than main's code. The projection
  check judges what data:build:mr built; the full check, every model against prod, runs in the
  nightly after its build. data:drop-merged-mr-datasets also deletes ci_mr<IID> and ci_mr<IID>_*
  datasets created more than 14 days ago, so a closed merge request's sets go without a GitLab
  token.

refs: >
  #367, step 2. MR !547 (merged) narrowed data:build:main and made the MR data build run once per
  merge request; this removes the main build entirely.

scope_paths:
  - .claude/task/367-drop-main-build/
  - .gitlab-ci.yml
  - scripts/drop_merged_mr_datasets.py
  - tests/test_drop_merged_mr_datasets.py
  - scripts/get_new_league_codes.py
  - scripts/check_yml_vs_projection.py
  - scripts/declare_missing_columns.py
  - scripts/stale_prod_nodes.py
  - tests/test_stale_prod_nodes.py
  - tests/test_no_decision_history_in_code.py
  - tests/test_no_decision_history_in_docs.py
  - deploy/nightly/entrypoint.sh
  - tests/test_nightly_entrypoint_parity.py
  - tests/test_ci_data_job_invariants.py
  - tests/test_persist_docs_policy.py
  - tests/test_governance_hooks.py
  - tests/test_merged_result_ci.py
  - tests/test_research_fix_merge_hook.py
  - tests/test_review_tiers.py
  - tests/test_wait_for_nightly.py
  - tests/test_ci_local.py
  - tests/test_check_yml_vs_projection.py
  - docs/operations_guide.md
  - CLAUDE.md
  - .claude/skills/validate-local/SKILL.md

protected_override: >
  .gitlab-ci.yml: the CPO decided to remove data:build:main entirely, leave fdp-nightly as the only
  full prod build, and delete scratch datasets older than 14 days by pattern (approved in chat,
  28 Nov 2026; recorded on #367).

impact_map: >
  What fired data:build:main: a push to main touching .data_paths_prod, and a web pipeline as a
  button. Both now start no prod build. What it did, and where each part goes:
  (1) the prod build of what the merge changed: gone; prod takes the merge at the next 04:00
  fdp-nightly (deploy/nightly/entrypoint.sh), which ingests and, on a night that ingested new
  data, runs an unselected dbt build; a night with no new data builds nothing. Until then prod
  holds the previous model versions and the site export (deploy:export, manual) reads those.
  Every merge request defers to prod, so data:build:mr now finds what prod holds: the newest prod
  table model's last-modified time names the fdp-nightly execution that built it (Cloud Run
  executions list), its image digest names the main commit (Artifact Registry image tags, written
  by build:nightly-image as the commit SHA), and the table models older than that execution's
  start were not built by it. scripts/stale_prod_nodes.py does both reads, as its `commit` and
  `reads` subcommands (API metadata, no bytes billed, plus the __TABLES__ query it already runs).
  A re-run of build:nightly-image retags the commit SHA to a new digest, so the running digest has
  no commit tag and every data:build:mr fails until the next building night; the error and
  docs/operations_guide.md say so and how to clear it. A manual GitLab data:nightly run writes
  prod outside any fdp-nightly execution, so data:build:mr fails the same way until the next
  building fdp-nightly. The same holds once after this merges: prod's last write was a
  data:build:main run, so the first merge requests fail until the first building fdp-nightly; the
  operations guide says so. dbt's state comparison does not see a vars change in
  dbt_project/dbt_project.yml or a packages.yml change, so when either file differs between prod's
  commit and the merge request's target commit, data:build:mr stops with "dbt settings changed
  since prod's last build; re-run after the next building nightly" (also in the operations guide);
  it never widens its selection for that case. A merge request's own change to those files is
  outside this rule: its build compares against main's state, as before. The job parses that commit
  into a second state; `dbt ls state:modified+` against it, plus the models that run did not
  build, gives the models behind main's code. Of those, the ones its own build reads (ancestors
  of its selection, from the merge request's own manifest) are built into its datasets, by name,
  in the same dbt build. A merge request that reads none builds nothing extra. Anything
  that cannot be resolved (no execution whose window holds the newest table, a digest with no
  commit tag in main's history) fails the job.
  (2) the bootstrap ingest of a newly onboarded league (scripts/get_new_league_codes.py, run only
  there): gone with the script; the nightly ingests every active league in the registry, the new
  one included, with the same API_FOOTBALL_INCLUDE_IN_PROGRESS=1. The RUN_INGEST web button (full
  re-ingest) goes too. .claude/review_routing.json keeps a row for the deleted script; it is a
  protected file outside this approval and a row for an absent path routes nothing.
  (3) dbt docs generate --static and its artifacts (static_index.html, manifest.json,
  catalog.json): the catalogues move to data:build:mr; the static page is dropped. Their readers:
  scripts/declare_missing_columns.py (a hand-run tool that needs a whole-warehouse catalogue; it
  now fetches data:build:mr's prod catalogue) and people opening the artifact. Descriptions still
  reach BigQuery through persist_docs at every build.
  (4) scripts/check_yml_vs_projection.py, two places. In data:build:mr it judges only the models
  this run built (`dbt ls` with the build's own selection, models only), from the catalogue of the
  merge request's datasets; prod's catalogue serves only the guard that every model on disk is
  catalogued, and a model main added since prod's build counts as present. So a model whose prod
  version lags main, or a table an earlier push left in the merge request's datasets, is never
  judged. In the nightly, after the build, dbt docs generate --no-compile catalogues prod and the
  check judges every model against it; a finding fails the run like a failed test. data:nightly
  (GitLab, disabled schedule, manual web run) runs the same two steps;
  tests/test_nightly_entrypoint_parity.py keeps the two in step. The image rebuilds on the
  entrypoint change (data_paths_image). The check moves from after a merge to the nightly. A night
  with no new data runs neither the build nor the check, so a yml-only change merged before a
  quiet night is judged at the next building night; its merge request's own check already judged
  every model it changed. In data:build:mr a model the merge request selects counts as present
  for the guard even when prod lacks it; in CI the behind list holds it too, and a unit test pins
  the selected case on its own.
  What stays and why: data:wait-prod-build (the manual start of the MR data build; it still waits
  for the GitLab data:nightly in prod-warehouse-write), the prod-warehouse-write group (data:nightly
  and the gate), scripts/wait_for_nightly.py (data:build:mr waits for a running fdp-nightly before
  its first read), dbt_project/selectors.yml (its reader is the manual staged run in
  docs/operations_guide.md).
  Cleanup: the age rule matches the same strict names (ci_mr<digits> or ci_mr<digits>_<suffix>)
  and reads each candidate's creation time from the dataset's metadata (no query, no bytes). A
  merge request open for more than 14 days on the same main commit loses its scratch sets; its
  next data:build:mr recreates them (dbt creates the datasets it writes). A build running at that
  moment fails and a re-run passes. The service account can delete prod, so tests pin that no
  other name matches.
  Until the follow-up merge request merges, dbt_project/docs/engineering_standards.md,
  dbt_project/docs/layering.md and dbt_project/tests/assert_fct_fixture_no_stale_live.sql still
  name data:build:main (the split below). The decision-history pins are exact two-way counts, run
  by the full test suite.
  CI layer rules: no model, macro, seed or test changes; no dbt node changes.

approved_design:
  - none: no page output changes

depends_on:
  - none: no merge request is open

shared_files:
  - none: no design baseline changes

decisions_taken: >
  The CPO decided to remove data:build:main, keep fdp-nightly as the only full prod build, keep the
  MR build's rebuild of stale prod parents, and delete scratch datasets older than 14 days by
  pattern (approved in chat, 28 Nov 2026; recorded on #367).
  RECURRING COST, declared: lower; the MR head gives the measured monthly estimate (nightly, MR
  builds, other). data:build:mr gains two catalogue reads per run (billed INFORMATION_SCHEMA
  queries) and a second `__TABLES__` metadata query (the `commit` read), all counted in the
  estimate, and builds the models behind main that it reads; the nightly gains one catalogue read
  per building night.
  NEW MECHANISM, declared: data:build:mr reads which commit prod was built from (Cloud Run
  executions, Artifact Registry tags) and builds what it reads that main changed since; the
  projection check judges a merge request's own build, and the full check runs in the nightly.
  Both are under the same approval: they keep the merge request's test result and the projection
  check correct once data:build:mr is the only build before a merge. The means (the Cloud Run and
  Artifact Registry read) are an engineering ruling of the coordinating session, noted on #367 for
  the CPO to ratify.
  The static dbt docs page is not published any more; the catalogue is.
  Split, working_agreement §2: the two doc files under dbt_project/docs/, the
  research-provider-errors skill and dbt_project/tests/assert_fct_fixture_no_stale_live.sql route
  to analytics-engineer-reviewer, a third reviewer; they go in the follow-up merge request on this
  branch.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python -m pytest tests/ -q is green.
  - python scripts/ci_local.py --mr is green.
  - The merge request pipeline's data:build:mr is green, including the prod-behind step, the
    catalogues and the projection check.

amendments: >
  After review round 1, three engineering rulings of the coordinating session (28 Nov 2026): build
  the models main changed since prod's build that the merge request reads; judge only this run's
  selection in the projection check, prod's catalogue for the presence guard only; run the full
  projection check in fdp-nightly after its build, data:nightly kept in step. After review round
  2: the prod-commit and behind-main reads move into scripts/stale_prod_nodes.py (already a
  risk-tier path); the decision-history pins in tests/test_no_decision_history_in_code.py and
  tests/test_no_decision_history_in_docs.py fall with the deleted script and the rewritten
  docs/operations_guide.md lines. After review round 3 (round 4 approved in chat, 28 Nov 2026):
  data:build:mr fails closed on a dbt settings change since prod's build; the cut-over is
  documented; the shell glue, the nightly's working directory, the tagged-image path and every
  guard named in that round get a test.
