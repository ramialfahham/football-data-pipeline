# Review — claude/374-ci-duplicates — 2026-11-30

rounds: 3

## cto-reviewer
VERDICT: PASS
findings:
- [nit] secrets on main: `.gitlab-ci.yml` validate:secrets, build:nightly-image, build:site-image - the image builds no longer wait for gitleaks on main, so the image's secret scan is pre-merge only; state it in the MR description.
- [nit] leftovers: GitLab resource group `validate-ui-main`, `.claude/skills/validate-local/SKILL.md:38,42` - the resource group has no job and the skill text still mentions main's full scope; list as follow-ups.
risks_checked:
- Every removal traces to the approval in chat, 30 Nov 2026; the widened full-sweep list traces to the coordinator engineering ruling, 30 Nov 2026.
- No new job, hook, package or requirements entry: deletions, one `when: never`, a longer `changes:` list.
- build:site-v2 and validate:ui share `&ui_rules`, so no `needs:` target is absent on any source; validate:secrets stays on MR and web runs and fails closed.
- Net runner time falls by about 33 h per 60 days; no BigQuery, API or hosting change.

## platform-reviewer
VERDICT: FAIL
findings:
- [blocking] untested-changed-behaviour: `.gitlab-ci.yml` UI_FULL_SCOPE `changes:` entries `docs/wireframes/block_standard.md`, `scripts/export_pages_data.py`, `scripts/build_match_preview_site.sh`, `scripts/build_match_preview_site.ps1` - no test row fails if one is deleted, so an MR could silently drop to the quick sweep | proof: `python -m pytest tests/test_ci_local.py tests/test_merge_ready.py -q`
- [nit] untested-changed-behaviour: `.gitlab-ci.yml` entries `requirements-ui.txt`, `scripts/design_inventory.py`, `scripts/check_design_inventory.py` - no test row either.
- [nit] stale-wording: `scripts/ci_local.py:97,682`, `scripts/validate_ui_docker.py:66`, `tests/test_design_inventory.py:411` - still say "as a push to main runs it"; outside scope_paths, listed as follow-ups.
risks_checked:
- Round-2 fixes hold: `tests/test_merge_ready.py:158` expects full for `site_v2/scripts/check-font-coverage.mjs`; the design-mocks row in `tests/test_ci_local.py` expects full.
- No other test expects quick scope on a now-full path.
- `scripts/merge_ready.py` and `scripts/ci_local.py` evaluate the rules dynamically; nothing hard-codes the list.
- Pipeline constructible on MR, push to main, web and schedule; no `needs:` points at validate:secrets.
- Every file the width-scoped sweep renders or reads is in the full list; the rest of `.ui_paths` runs unscoped checks only.

## closed
- platform-reviewer | untested-changed-behaviour | coordinator engineering ruling, 30 Nov 2026: this task is remove-only under a freeze and adds no new pin; the full-sweep paths are stated in the MR description.

## fixes
- `tests/test_merge_ready.py` expected the quick sweep for a `site_v2/scripts/` file the widened list makes full | sweep: every quick-scope expectation in tests/ checked against the widened list | test: tests/test_merge_ready.py::test_needs_full_sweep_reads_validate_ui_rule
- design-mocks, block_standard.md, export_pages_data.py and the build scripts were left with the quick sweep only once main's sweep was gone | sweep: every `.ui_paths` entry compared with what `check_design_inventory.py` renders or reads | test: tests/test_ci_local.py::test_an_mr_that_changes_the_rendered_site_gets_the_full_sweep

## escalations
(none)
