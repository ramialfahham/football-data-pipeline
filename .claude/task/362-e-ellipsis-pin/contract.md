# Task contract — the design check admits the dropdown ellipsis pin

objective: >
  Issue #362: in the header's settings panel, a closed dropdown whose label does not fit ends in
  "…" clear of its chevron. The page-CSS check counts every declaration that cuts text off, and
  the site's stylesheet takes two more for the dropdown's ellipsis. The design inventory test
  refuses any pin above main's; it now admits this one rise by its exact line, and no other.

refs: >
  #362 (header design approved in chat, 27 Nov 2026, recorded on the issue). The rise of the
  system.css "cuts text off" pin from 4 to 6: approved in chat, 28 Nov 2026. Part 3 of the header
  build, the site, raises the pin and follows this merge.

scope_paths:
  - .claude/task/362-e-ellipsis-pin/
  - tests/test_design_inventory.py

protected_override: >
  the system.css "cuts text off" pin rise 4 -> 6 and its exact-line allowance in
  tests/test_design_inventory.py, approved in chat, 28 Nov 2026

impact_map: >
  writers: none; the test reads the committed baseline and main's.
  downstream: validate:ui's design inventory tests. On main the pin stays at 4, so the admitted
  line matches nothing and every test result stays the same.
  leaf: the allowance names the file, the property class and both counts; a rise to 7, or any
  other pin's rise, still fails.
  layer_rules: not a warehouse change.
  deploy_order: this merge first, then the header site merge that raises the pin.
  blast_radius: test_no_pin_rises_above_mains only.

acceptance_criteria:
  - test_no_pin_rises_above_mains admits "static · banned_properties · site_v2/src/styles/system.css · 6, main 4" and no other rise.
  - A unit test on synthetic pins shows the allowance admits 6 over 4 and still returns 7 over 4, 6 over 5, another file at 6 over 4, another group, and a second rise beside it.
  - On main every design inventory test passes unchanged.

approved_design:
  - none: no page changes

depends_on:
  - none: the work starts from main

shared_files:
  - tests/fixtures/design_inventory/baseline.json: read only; the site merge raises its system.css pin

decisions_taken: >
  The system.css "cuts text off" pin rises from 4 to 6 for the closed dropdown's ellipsis:
  approved in chat, 28 Nov 2026. It is its own merge request because the site part already takes
  two reviewers and this test needs two others (working_agreement section 2).

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python scripts/ci_local.py --mr is green.

amendments: (none)
