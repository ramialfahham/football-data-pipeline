# Task contract — remove the process paperwork checks

objective: >
  Remove the repo parts of the process-only checks: the task contract requirement, the review
  hash and committed review patch with `scripts/check_task_artifacts.py`, the review tiers and
  the rounds and finding-format rules, the doc-style pin tests, and the sentences describing them.
  The hook parts are a diff for the owner to apply.

refs: >
  #374 (the requirement, What exactly lines 4-8). The audit's items 1, 3, 6, 8, 9 and 10.

scope_paths:
  - .claude/task/374-process-paperwork/
  - .claude/task/TEMPLATE.md
  - .claude/task/REVIEW_TEMPLATE.md
  - .claude/review_routing.json
  - .gitlab-ci.yml
  - scripts/check_task_artifacts.py
  - scripts/merge_ready.py
  - scripts/ci_local.py
  - scripts/report_process_health.py
  - tests/test_check_task_artifacts.py
  - tests/test_governance_hooks.py
  - tests/test_governance_doc_parity.py
  - tests/test_hooks_resolve_worktree.py
  - tests/test_merge_ready.py
  - tests/test_no_dead_issue_refs.py
  - tests/test_no_decision_history_in_code.py
  - tests/test_no_decision_history_in_docs.py
  - tests/test_research_fix_merge_hook.py
  - tests/test_check_research_fix_mr.py
  - tests/test_review_tiers.py
  - tests/test_reviewer_standard.py
  - tests/test_sentence_length_in_docs.py
  - tests/test_task_folders.py
  - tests/test_memory_budget_gate.py
  - tests/test_context_guard.py
  - tests/test_report_process_health.py
  - tests/test_ci_local.py
  - tests/test_tracker_snapshot.py
  - docs/working_agreement.md
  - docs/agent_guardrails.md
  - CLAUDE.md
  - .claude/skills/validate-local/SKILL.md
  - .claude/skills/research-provider-errors/SKILL.md

protected_override: >
  Removal of the task contract, review hash, review tiers, rounds and finding-format rules,
  doc-style pins and check_task_artifacts.py approved in chat, 30 Nov 2026 (#374).

impact_map: >
  Guard paths `.claude/review_routing.json` and `.gitlab-ci.yml`. Readers of the routing file:
  `git_discipline.py` (agent merge reads `agent_merge_paths`/`agent_merge_except` from
  gitlab/main; the commit gate reads `tiers`, `paths`, `artifact_only`, `hash_exclude_paths`),
  `scripts/check_task_artifacts.py`, `scripts/report_process_health.py` (`always`, `paths`) and
  the tests (`grep -rln review_routing scripts .claude/hooks tests`). The narrowed file keeps
  `agent_merge_paths`, `agent_merge_except`, `always` and `paths`, so the agent-merge path and
  the process report are unchanged. Until the owner applies the hook diff, the live commit gate
  reads the narrowed `paths` (no tiers, so its tier check returns early) and requires review.md
  only for dbt, site and catalogue paths. `.gitlab-ci.yml`: validate:governance drops the
  `check_task_artifacts.py` step; every other step stays, and `GIT_DEPTH: 0` stays for the
  research-fix step, which reads the target branch and its merge base. `scripts/merge_ready.py` drops the
  contract `shared_files` read, its only use of task_contract_gate.py. Blast radius: no dbt
  model, data test, mart, export, deploy or BigQuery job changes.

depends_on:
  - none: no code of an open merge request is used

shared_files:
  - none: no design baseline, pin or font-coverage file changes

decisions_taken: >
  The removals of #374 What exactly lines 4-8 (approved in chat, 30 Nov 2026). No new mechanism,
  no new dependency, no recurring cost. `tests/test_sentence.py` stays: it tests the match page's
  intro sentence, not a document.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python -m pytest tests/ -q is green, with and without the owner-apply hook diff.
  - python scripts/ci_local.py --mr is green.
  - The MR pipeline is green.

amendments: >
  scope_paths adds tests/test_tracker_snapshot.py: its routing-key pin covers keys the
  owner-apply hook diff removes. The impact_map says GIT_DEPTH: 0 stays on validate:governance.
