# Review — claude/367-drop-main-build-186c45 — 2026-11-28

diff_sha256: b6115457b71b3800c22d0e4ef3ef391de62658d5456e9ea628360ff5e6cedb5e

rounds: 4
rounds_cap_override: approved in chat, 28 Nov 2026

## cto-reviewer
VERDICT: PASS
findings:
- [nit] cost declaration: .gitlab-ci.yml data:build:mr behind-main steps, commit message cost table — the per-MR rebuild figure is one replay; a merge that changes a macro or a staging model makes its whole lineage behind main for every MR reading it until a building nightly, with no ceiling stated.
- [nit] cost declaration: .gitlab-ci.yml data:build:mr — runner minutes of the extra dbt deps, parse, three dbt ls and two docs generate are not stated next to the BigQuery bytes.
- [nit] new mechanism authority: contract.md decisions_taken — the Cloud Run and Artifact Registry read is an engineering ruling noted for the CPO to ratify on #367, not yet a CPO approval.
- [nit] fail-closed deadlock: .gitlab-ci.yml data:build:mr settings guard — a dbt_project.yml or packages.yml change that breaks the nightly before any table is written keeps every MR, the repair included, failing; the way out is not in docs/operations_guide.md.
risks_checked:
- Round 4: protected-path authority on .gitlab-ci.yml (protected_override, concrete impact_map); no other guard path touched; the routing row for the deleted script routes nothing.
- Round 4: no job but data:nightly writes prod, pinned by the PROD_WRITE test with every --target spelling; new prod-target steps are parse, ls and docs generate only.
- Round 4: the full projection check runs in fdp-nightly and data:nightly after the build, in step; the MR check judges its selection and aborts on every missing-catalogue case.
- Round 4: an MR is never tested against a prod model it cannot place: commit/reads exit 1 on every unresolved case, the settings guard fails closed, GIT_DEPTH 0 gives the ancestry.
- Round 4: scratch deletion fullmatch pattern, strict 14-day age, no creation-time lookup outside the pattern; no prod name can match.
- Round 4: no new IAM, dependency, secret or schedule; cost table recomputed and consistent with decisions_taken; the total over budget is stated.

## platform-reviewer
VERDICT: PASS
findings:
- [nit] test gap: scripts/stale_prod_nodes.py reads — the `if parent in names` guard for source parents is not exercised; removing it fails every MR build closed.
- [nit] test gap: scripts/stale_prod_nodes.py _commit — the newest time is taken over table models only; no test holds a newer unrelated table.
- [nit] test gap: scripts/stale_prod_nodes.py _executions and building_execution — the MAX_PAGES truncation and the overlapping-window branch have no test; both fail closed.
- [nit] edge: scripts/stale_prod_nodes.py ancestor_commit — one digest built by two commits fails with "name 2 commits"; a prod commit newer than the target gets the rebuild message.
- [nit] edge: scripts/stale_prod_nodes.py not_built and last_modified — a table not rewritten by its build counts as behind (cost, not wrong); a dataset main added fails the __TABLES__ query until a nightly builds it.
- [nit] seeds: .gitlab-ci.yml data:build:mr behind list — a main change to a seed over 1 MB since prod's build is invisible to state:modified.
- [nit] contract: done_when — this MR's own data:build:mr passes only if prod's newest table came from an fdp-nightly execution.
risks_checked:
- Round 4: re-run safety (fresh /tmp, worktree prune before both adds, idempotent drop, nightly without retries).
- Round 4: the set -- split, the settings guard and the step order are run from the real CI lines in tests.
- Round 4: the projection-check selection equals the dbt build selection; state and target flags pinned.
- Round 4: prod-commit lookup windows, stamps, both image forms, pagination and git ancestry exit codes tested through main().
- Round 4: every new CI path fails closed; the nightly runs the check from the repo root, pinned by running the entrypoint.
- Round 4: drop_merged_mr_datasets pattern, age rule and main() wiring; no stale data:build:main reference outside the declared follow-up files.

## closed

## fixes
- stale CI-shape tests (round 2) | sweep: every test reading data:build:mr or data:nightly docs/check lines, grep for "docs generate" and "check_yml_vs_projection" in tests/ | test: tests/test_persist_docs_policy.py::test_the_projection_check_runs_after_the_docs_lines_in_both_places
- commit glue untested (round 2) | sweep: every Unresolved and print path of stale_prod_nodes.main | test: tests/test_stale_prod_nodes.py::test_the_commit_command_prints_the_commit_and_every_table_model_the_run_did_not_build
- dbt settings change invisible to the behind list (round 3) | sweep: files dbt's state comparison does not see (dbt_project.yml vars, packages.yml) | test: tests/test_ci_data_job_invariants.py::test_a_dbt_settings_change_since_prod_stops_the_merge_request_build
- nightly working directory untested (round 3) | sweep: every script the entrypoint and data:nightly run by relative path | test: tests/test_nightly_entrypoint_parity.py::test_every_script_the_nightly_runs_is_found_from_its_working_directory
- tagged image path untested (round 3) | sweep: both image reference forms deploy:nightly-image and build:nightly-image write | test: tests/test_stale_prod_nodes.py::test_a_tagged_execution_image_names_its_commit_without_a_registry_call
- split of the commit output untested (round 3) | sweep: every shell line in data:build:mr that parses a script's stdout | test: tests/test_ci_data_job_invariants.py::test_the_commit_output_splits_into_the_sha_and_the_models_prod_did_not_build

## escalations
(none)
