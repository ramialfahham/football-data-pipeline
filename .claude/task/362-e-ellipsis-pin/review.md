# Review — claude/362-e-ellipsis-pin — 2026-11-28

diff_sha256: a77dde6b9114781561dad0ab567ab5ceda7cecdadab16e4af4efea32278d7e2d

rounds: 2

## cto-reviewer
VERDICT: PASS
findings:
- [nit] dead allowance: ELLIPSIS_RISE in tests/test_design_inventory.py - once the site merge lands, main's pin is 6 and the "6, main 4" line matches nothing again, like SAMPLE_DRIFT_RISE; one follow-up removes both.
risks_checked:
- Round 1's missing protected_override is resolved: the contract names the pin rise, its exact-line allowance and the approval, approved in chat, 28 Nov 2026, with a full impact_map.
- Loosening: whole-string equality against di.rises output admits exactly static / banned_properties / system.css / 6 over 4; 7, a base of 5, another file, another group or a second rise still fail.
- Round 1's unpinned allowance is resolved by test_the_ellipsis_allowance_admits_one_rise_and_no_other.
- The comment now says "two more declarations that cut text off", which matches what check_page_css counts.
- The group key and path match the committed baseline.json entry (4 today).
- No new mechanism: the pattern copies SAMPLE_DRIFT_RISE / _unapproved_quick_rises.
- No dependency, credential, workflow or recurring-cost change; the diff touches only the two scope_paths.

## platform-reviewer
VERDICT: PASS
findings:
- [nit] dead allowance: ELLIPSIS_RISE in tests/test_design_inventory.py - the allowance goes dead after the site merge and nothing names its removal; if the ellipsis were later removed and two other text-cutting declarations added, the same line would pass unruled; SAMPLE_DRIFT_RISE has the same shape.
risks_checked:
- The unit test calls the same _unapproved_rises the main test uses, and fails without the allowance (both the == [] and the beside assertions).
- 7 over 4, 6 over 5, another file, another group and a second rise beside it are still returned; checked against design_inventory.rises and _pins.
- On main the system.css pin is 4 in both baselines, so the filter does nothing there.
- banned_properties exists only in baseline.json, so the quick-pin tests are unaffected.
- Exact-string match, no prefix or regex: the check still fails closed.
- Pure in-memory test: no writes, safe to re-run or interrupt.
- No dependency, credential, workflow permission, build or hosting change.

## fixes
- protected path without protected_override | sweep: the contract's protected paths read against task_contract_gate's list; tests/test_design_inventory.py is the only one in the diff | test: tests/test_design_inventory.py::test_no_pin_rises_above_mains
- allowance not pinned by a test | sweep: every di.rises filter in tests/test_design_inventory.py; the quick-pin one already had its unit test | test: tests/test_design_inventory.py::test_the_ellipsis_allowance_admits_one_rise_and_no_other

## escalations
(none)
