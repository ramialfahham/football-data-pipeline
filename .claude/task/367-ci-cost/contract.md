# Task contract — CI's BigQuery spend: narrow main build, one MR data build per MR, scratch datasets deleted

objective: >
  Cut CI's BigQuery spend. data:build:main builds only what the merge changed instead of the whole
  prod warehouse; data:build:mr runs once per merge request instead of on every push and still
  gates the merge; a job on main deletes the scratch datasets of merge requests that are merged.

refs: >
  #367. Measured 16 to 28 Nov 2026 from the BigQuery job list: 6.4 TiB billed, 52% data:build:main,
  32% data:build:mr; 1,022 ci_mr* datasets never deleted.

scope_paths:
  - .claude/task/367-ci-cost/
  - .gitlab-ci.yml
  - scripts/drop_merged_mr_datasets.py
  - tests/test_drop_merged_mr_datasets.py
  - tests/test_ci_data_job_invariants.py
  - scripts/ci_local.py
  - tests/test_ci_local.py
  - tests/test_merged_result_ci.py
  - tests/test_review_tiers.py
  - docs/operations_guide.md
  - .claude/skills/validate-local/SKILL.md

protected_override: >
  .gitlab-ci.yml: the CPO approved this change to the data jobs and the deletion of leftover CI
  datasets (approved in chat, 28 Nov 2026).

impact_map: >
  What fires the changed jobs: data:wait-prod-build and data:build:mr on every merge request
  pipeline whose diff touches .data_paths_mr; data:build:main on a push to main touching
  .data_paths_prod, or as a button on a web pipeline; the new data:drop-merged-mr-datasets on every
  push to main. No job is added to a schedule; the not_on_schedule rule stays first on each, and
  data:nightly and the Cloud Run job fdp-nightly (deploy/nightly/entrypoint.sh, the one full build a
  day) are untouched.
  What reads their outcome: GitLab's "pipelines must succeed" merge check (on, skipped pipelines not
  allowed), which a blocking manual job holds until it runs green; scripts/merge_ready.py and the
  merge hook in .claude/hooks/git_discipline.py, which accept only a green pipeline and so wait for
  the data gate; the research-provider-errors skill, which waits for the pipeline and learns to
  start the data gate in the follow-up merge request with dbt_project/docs/layering.md (the two
  route to analytics-engineer-reviewer, a third reviewer here); scripts/ci_local.py, which plans a merge request's jobs and now names the
  manual gate as skipped because it starts by hand; deploy:export and the site, which read the
  prod tables data:build:main writes.
  What stops being enforced if it is wrong: a narrow main build that misses a changed node leaves
  prod stale until the next 04:00 nightly rebuilds every node; every merge request defers to prod,
  so it would test against that stale table, and scripts/stale_prod_nodes.py in data:build:mr
  already rebuilds a prod model older than a parent. dbt 1.7's state comparison does not see a var
  change, so a change to dbt_project.yml or packages.yml takes the full build. A cleanup pattern
  that matched more than ci_mr<IID> and ci_mr<IID>_* would delete prod: the service account owns
  the datasets it created and holds bigquery.dataEditor on the project, so only the script's
  pattern and the merged IIDs stand between it and dbt_analytics, marts, core, intermediate,
  staging and raw; tests pin both. A merged IID comes only from a "See merge request
  <project>!<IID>" line in a first-parent commit of main, which only a merge writes.
  On failure: a red data:build:main leaves the prod nodes after the failure unbuilt; the next
  merge's build compares against the red commit and does not rebuild them, so they stay stale
  until the job is re-run (it keeps the same previous commit) or the nightly rebuilds them;
  scripts/stale_prod_nodes.py catches only a model older than a parent. data:build:main's
  resource group runs queued pipelines in no fixed order, so an older commit's build can land
  after a newer one's, as the full build could; the nightly corrects it. A red cleanup job deletes nothing more and the next push to main
  retries it. A skipped or cancelled main pipeline is not rebuilt by the next merge's narrow build
  (its state is the previous commit, not the last built one); the nightly rebuilds it.
  Lineage: no model, macro, seed or test changes, so no dbt node changes; the selection is the
  only thing that changes.

approved_design:
  - none: no page output changes

depends_on:
  - none: no merge request is open

shared_files:
  - none: no design baseline changes

decisions_taken: >
  The CPO approved the change to the data jobs in .gitlab-ci.yml and the deletion of leftover CI
  datasets (approved in chat, 28 Nov 2026).
  NEW MECHANISM, declared: a CI job that deletes BigQuery datasets, ci_mr<IID> and ci_mr<IID>_*
  only, of merge requests main's history shows as merged (the same approval). A closed merge
  request leaves no trace in git, and its state is readable only through the members-only merge
  request API, which needs a token CI does not hold, so its datasets stay; on 28 Nov that is 45
  datasets of 13 closed merge requests. The five pre-merge-request ci_* datasets do not match the
  pattern and stay.
  NEW MECHANISM, declared: the merge request data gate starts by hand. data:wait-prod-build is
  when: manual with allow_failure: false, so the pipeline is blocked and the merge request cannot
  merge until the gate is started and data:build:mr runs green; it is started once, on the final
  commit. Chosen over skipping drafts because marking a draft ready starts no pipeline, so the last
  pipeline would be green with no data build. The manual job is the entry rather than
  data:build:mr itself, because the prod-build wait must happen when the build starts, not when
  the commit was pushed.
  RECURRING COST, declared: both changes lower it; the MR head gives the before and after numbers.
  data:build:main parses the previous commit with dbt parse (no warehouse connection) and builds
  into prod, so it needs no --defer: every unchanged ref already resolves to the prod table.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python -m pytest tests/test_ci_data_job_invariants.py tests/test_drop_merged_mr_datasets.py is green.
  - python scripts/ci_local.py --mr is green.
  - The merge request pipeline is blocked at data:wait-prod-build until it is started, and green after.

amendments: (none)
