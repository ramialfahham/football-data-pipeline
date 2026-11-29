# Task contract — docs: the nightly is the only prod build

objective: >
  Make the docs say what main's code does. A merge to main builds nothing into prod. The nightly
  (Cloud Run job fdp-nightly) is the only full prod build and runs the full test suite.
  data:build:mr builds a merge request's changes against prod.

refs: >
  #367, step 2, the docs merge request. The code is on main at 4ef54676.

scope_paths:
  - .claude/task/367-docs-no-main-build/
  - dbt_project/docs/layering.md
  - dbt_project/docs/engineering_standards.md
  - .claude/skills/research-provider-errors/SKILL.md
  - dbt_project/tests/assert_fct_fixture_no_stale_live.sql
  - dbt_project/selectors.yml
  - dbt_project/tests/assert_fct_fixture_no_stale_ns.sql
  - tests/test_ci_data_job_invariants.py
  - tests/test_no_decision_history_in_docs.py
  - tests/test_sentence_length_in_docs.py

approved_design:
  - none: no page output changes

depends_on:
  - none: no merge request is open

shared_files:
  - none: no design baseline changes

decisions_taken: >
  The docs change is part of the #367 cost work (approved in chat, 28 Nov 2026; recorded on #367).
  It is a separate merge request because of the review round cap. The authority for what the text
  says is main's code: .gitlab-ci.yml (data:wait-prod-build, data:build:mr,
  data:drop-merged-mr-datasets, data:nightly), deploy/nightly/entrypoint.sh,
  scripts/check_yml_vs_projection.py, scripts/stale_prod_nodes.py and
  scripts/drop_merged_mr_datasets.py.
  layering.md: the target table names who writes prod; the paragraphs on the merge request build
  and its scratch datasets match those files. The cases that stop data:build:mr stay in
  docs/operations_guide.md, their one home.
  engineering_standards.md: the dbt docs page is removed with the job that published it; the
  catalogue and the projection check name data:build:mr and the nightly.
  research-provider-errors SKILL step 17: a seed-only research-fix merge request changes a data
  path, so its pipeline stops at the manual job data:wait-prod-build. The step says to start it
  once. NOT A NEW RECURRING COST: that merge request already cannot merge until data:build:mr is
  green (.gitlab-ci.yml, allow_failure false), and its run is a merge request data build like any
  other. No new mechanism.
  assert_fct_fixture_no_stale_live.sql: one comment line; the SQL does not change.
  selectors.yml: a comment names the files that tell a reader to run its selectors by hand, and
  the clause that says the scheduled run uses the dq selector goes, because the nightly's dbt build
  names no selector. No selector definition changes.
  The two pin tests are in scope only to lower a count this change reduces.
  No CLAUDE.md or AGENTS.md edit. No protected path.

decisions_reserved:
  - >
    none: no product, metric, naming or cost question is open. Stale text on protected paths and
    in the ops guide's GitHub Actions table is reported, not edited.

done_when:
  - >
    git grep finds no "data:build:main" outside .claude/task/, .github/ and
    tests/test_ci_data_job_invariants.py, which asserts the job is absent.
  - full pytest passes, the description, docs and decision-history pin tests included
  - python scripts/ci_local.py --mr passes
  - the merge request pipeline is green

amendments:
  - 29 Nov 2026: + dbt_project/tests/assert_fct_fixture_no_stale_ns.sql and
    tests/test_ci_data_job_invariants.py — authority: standing rule, working_agreement.md section 2
    (fix the whole class of a blocking finding, each fix with a test). Content: round 1's finding on
    what runs the selectors and what builds. One comment line in the test SQL; section 7 of
    engineering_standards.md (the minimum gate) states what validate:governance, data:build:mr and
    the nightly run, in place of selector builds and a full build by hand that no job runs; two
    tests pin it. layering.md's stale-model sentence also names a model that is missing from prod
    (scripts/stale_prod_nodes.py).
