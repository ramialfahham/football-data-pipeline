# Review — claude/374-process-paperwork — 2026-11-30

diff_sha256: 092df01d3f69ce97b60cd843c4f94d5966db1637a5c8440c4331fe4b7db010ce

rounds: 2

## cto-reviewer
VERDICT: PASS
findings:
- [nit] guard paths: after the owner patch no edit-time gate covers `.claude/hooks/*`, `.claude/settings.json`, `.claude/review_routing.json` and `.gitlab-ci.yml`; the CPO merge remains, and `agent_merge_paths` keeps them out of agent merges — name them in the MR head's Locked files line.
- [nit] hooks-path guard runs on raw command parts, so a quoted phrase `git config core.hooksPath x` is denied — over-denial only.
- [nit] stale mentions outside the branch: `.claude/agents/*.md` (review_input.patch), `docs/north_star.md`, `dbt_project/docs/engineering_standards.md:86`, `docs/roles/platform_reliability.md:33`, `tests/test_merged_result_ci.py:44`.
risks_checked:
- Every removal maps to audit items 1, 3, 6, 8, 9 or 10; no new mechanism, dependency or cost.
- Kept guards present in the hook-applied tree: merge gate, amend/no-verify block, hooks-path writes, FAST_GATES, host-fingerprint, tracker, memory-budget, dbt-layer.
- Transition: the routing file keeps the hash keys the live gate reads until the owner patch removes them.

## platform-reviewer
VERDICT: PASS
findings:
- [nit] test text that describes the live contract gate stays until the owner patch lands: `tests/test_governance_hooks.py` `_install_fast_gate` docstring, `tests/test_hooks_resolve_worktree.py:3`.
- [nit] `stop_gate._dirty` also runs the gates when only `.claude/task/` changed — fails open, negligible cost.
- [nit] read flags count anywhere before the key in one command part (`ls -l $(git config core.hooksPath /x)`) — contrived.
risks_checked:
- validate:governance keeps `GIT_DEPTH: 0` for the research-fix step.
- The owner patch applies on the branch, `settings.json` stays valid JSON, no import of a deleted module remains.
- The stop-gate worktree pin fails when `root = _repo_root()`.

## closed
- platform-reviewer | nit | `docs/working_agreement.md` 103 and 325-328 state working rules (issue acceptance criteria, one open MR per shared file) that do not depend on a removed gate.

## fixes
- validate:governance lost GIT_DEPTH: 0, which the research-fix step needs | sweep: every remaining governance step read for git history use | test: tests/test_governance_hooks.py::test_governance_clones_the_full_history_for_the_research_fix_step
- the narrowed hooks-path guard let wrapped writes through | sweep: 22 command forms probed against the original and the new hook | test: tests/test_governance_hooks.py::test_forbidden_git_commands_denied
- the stop gate's worktree resolution lost its pin | sweep: every kept hook's cwd handling checked for a remaining test | test: tests/test_hooks_resolve_worktree.py::test_the_stop_gate_runs_the_gates_of_the_worktree_it_runs_in
- six guard paths lost their agent-merge pin with the contract-gate test | sweep: the deleted test's 14 guard paths compared with the explicit list | test: tests/test_research_fix_merge_hook.py::test_the_agent_may_not_merge_these

## escalations
(none)
