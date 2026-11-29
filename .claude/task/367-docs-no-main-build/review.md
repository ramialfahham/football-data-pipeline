# Review — claude/367-docs-no-main-build-9dbb63

diff_sha256: a12407a8143125f8be463897bc704603fc46f613c69f7d460365f1727a14cd3d

rounds: 2

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] stale main-build wording: scripts/wait_for_nightly.py:1 and tests/test_wait_for_nightly.py:1 — both describe a main prod build; .gitlab-ci.yml:47 is the same class on a protected path
risks_checked:
- engineering_standards.md section 7 against validate:governance, data:build:mr and deploy/nightly/entrypoint.sh: no defect
- the stale-model sentence in layering.md against stale_models() in scripts/stale_prod_nodes.py: no defect
- the test SQL comment and the selectors.yml header against entrypoint.sh, .gitlab-ci.yml and a search for --selector: no defect
- the two new tests, by reading them and searching the tree: no defect
- round 1: the target table, the scratch dataset sentences, the merge request build paragraph, the catalogue text and research skill step 17 against the code: no defect

## cto-reviewer
VERDICT: PASS
findings:
- [nit] unclear selector justification: dbt_project/selectors.yml:37-38 — the downstream description justifies excluding freshness_check by PR CI, while line 1 says no CI job names a selector
risks_checked:
- the round-1 blocking finding in all three places (selectors.yml header, engineering_standards.md section 7, assert_fct_fixture_no_stale_ns.sql): fixed
- a search of dbt_project for retired job names, dq selector and full-build wording: no remaining claim
- new mechanism, guard, protected path, recurring cost and secrets: two pin tests only; no CI job, hook or dependency added and no guard weakened

## fixes
- stale or incomplete statement about what runs the dbt selectors and what builds | sweep: git grep over tracked files for --selector, dq selector, dbt-scheduled and ci-data-build; the dbt_project hits are fixed, the others are the manual runs in the operations guide, its GitHub Actions table, CI comments and a skill | test: tests/test_ci_data_job_invariants.py::test_the_selectors_header_names_every_document_that_says_to_run_a_selector

## escalations
(none)
