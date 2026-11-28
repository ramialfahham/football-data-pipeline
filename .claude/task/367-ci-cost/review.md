# Review — claude/ci-cost-fix-fd69cb — 2026-11-28

diff_sha256: 823de138465269c9da3edd13fc3b461e87b9994d6c1e1abe0fc2bb2a27793dc3

rounds: 2

## cto-reviewer
VERDICT: PASS
findings:
- [nit] recurring-cost declaration: contract.md decisions_taken, .gitlab-ci.yml data:drop-merged-mr-datasets and data:build:main — the runner-minute side of the new per-push job and the extra dbt parse is not named next to the BigQuery numbers in the MR head.
risks_checked:
- Round 1: guard authority on .gitlab-ci.yml and scripts/ci_local.py, protected_override and impact_map present; no defect.
- Round 1: both new mechanisms (dataset-deletion job, manual MR data gate) are declared with their approval; the narrow main build reuses the data:build:mr state pattern; no undeclared crossing.
- Round 1: deletion bounded by a fullmatch pattern, merged IIDs from the last line of first-parent commits, exit on an empty merge set, and a test that no other job deletes; no prod name can match.
- Round 1: the manual gate with allow_failure false leaves the pipeline blocked, so the merge check, merge_ready.py and the merge hook keep refusing; every scope error path falls to the full build.
- Round 1: no dependency change, no credential, no new schedule; BigQuery bytes and storage go down.
- Round 2: the f prefix removal keeps the string value; the rewritten On failure sentence matches the diff and needs no new approval.

## platform-reviewer
VERDICT: PASS
findings:
- [nit] contract accuracy: contract.md impact_map On failure — "as today" understated how long a red main build leaves nodes stale.
- [nit] build-order exposure: .gitlab-ci.yml data:build:main resource_group prod-warehouse-write — no process mode, so queued pipelines can land out of order; not new.
risks_checked:
- Round 1: a retry keeps CI_COMMIT_BEFORE_SHA and rebuilds the same selection; worktree prune covers a reused project directory; failures inside the changed branch stop the job.
- Round 1: dbt seed after the ingest changes nothing the ingest reads; INGESTED is set before BUILD_SCOPE, pinned by a test.
- Round 1: state:modified+ cannot reach a node outside the staging and downstream selectors; dbt parse manifests with --target prod match; docs generate still sees the whole prod catalogue.
- Round 1: each rule has a test that fails on revert, including the executed scope block, the manual gate rule, the needs admission and the ci_local skip.
- Round 1: cleanup pattern rejects every prod, dev and near-miss name; a shallow clone deletes less, never more; idempotent and serialised.
- Round 2: the f prefix removal is value-identical; the rewritten On failure sentence resolves both round-1 nits and matches the code.

## closed

## fixes
- lint F541 in a new test | sweep: ruff check --config .ruff-ci.toml over every changed Python file | test: tests/test_drop_merged_mr_datasets.py::test_a_merge_line_anywhere_else_names_nothing

## escalations
(none)
