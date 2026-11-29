# Review — claude/367-not-null-per-model-1a60b9 — 2026-11-29

diff_sha256: 90746ca4ce1c4d8e78590689a44a3f3bb2b879054ae34ecd3fe115349bb0a4d0

rounds: 1

## analytics-engineer-reviewer
VERDICT: PASS
findings:
- [nit] untested-behaviour: dbt_project/tests/generic/not_null_columns.sql:12 — no committed test pins that a `where` entry counts only its rows; tests/test_not_null_columns.py checks one scan and one unpivot, and the `where` behaviour rests on the prod mutation run in acceptance_evidence.md.
- [nit] paperwork-number: .claude/task/367-not-null-per-model/contract.md refs — says about 9 GiB a night expected; the measured saving is about 7.2 GiB, which the MR head states.
risks_checked:
- No model SQL changes; the only new code is the generic test under dbt_project/tests/generic/, picked up by test-paths; no layer rule applies.
- 191 not_null_columns declarations across the 28 YAML files, one per model or seed; test totals consistent (2,211 − 1,044 + 191 = 1,358).
- Removed lines are only not_null items and emptied tests: headers; no removed not_null carried severity, store_failures, warn_if, error_if, limit or enabled; every where (config and bare forms) became a name and where pair.
- Inline lists kept their other tests; no orphaned tests: key remains in dbt_project/**/*.yml.
- countif(col is null and (cond)) matches dbt's filtered subquery, a NULL condition included; unpivot over INT64 counts needs no INCLUDE NULLS.
- dbt_project.yml sets no test severity or store_failures the new test would bypass.
- No script, hook, skill, CI or deploy file names not_null or a not_null_<model>_<column> test; engineering_standards.md §3.1 states the form.
- The three wiring tests moved to the parsed model-level list without weakening; the new pin test bans dbt's not_null and checks names, uniqueness and declared columns.
- Nothing competition-specific; no catalogue, export or frontend file touched; impact map complete for a test-only change.

## closed

## fixes

## escalations
(none)
