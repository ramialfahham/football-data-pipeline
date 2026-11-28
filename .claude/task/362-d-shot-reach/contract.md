# Task contract — the chart screenshots reach a chart without touching the header

objective: >
  Issue #362: the chart screenshot check reveals a chart by clicking the page's tab labels, and it
  clicks every radio label on the page. The approved header's settings panel holds the theme as
  two radio labels, so the check would switch a page to dark before taking its light screenshot.
  The check now clicks no label inside the site header; a test proves the header's theme choice
  survives the reach.

refs: >
  #362 (header design approved in chat, 27 Nov 2026, recorded on the issue; its settings panel
  holds the theme). Part 3 of the header build, the site, is checked by this script and follows
  this merge.

scope_paths:
  - .claude/task/362-d-shot-reach/
  - scripts/check_chart_screenshots.py
  - tests/test_check_chart_screenshots.py

impact_map: >
  writers: none; the script reads the built site and writes only its artifact screenshots.
  downstream: validate:ui steps 17 and 18 (check_chart_screenshots.py and its tests) and
  tests/fixtures/chart_screenshots/, which is unchanged.
  leaf: on main the header holds no radio label, so the reach clicks the same labels as before
  and every screenshot stays the same.
  layer_rules: not a warehouse change.
  deploy_order: none.
  blast_radius: the chart screenshot check only.

acceptance_criteria:
  - The reach clicks no label inside the site header.
  - A test with a theme radio in the header fails without the change and passes with it.
  - On main's built site every chart screenshot is unchanged.

approved_design:
  - none: no page changes

depends_on:
  - none: the work starts from main

shared_files:
  - none: the change touches no pin, baseline or fixture another stream writes

decisions_taken: >
  The reach skips the site header's labels: the header is the site's chrome and never holds a
  chart's tab (engineering call). It is its own merge request because part 3 already takes two
  reviewers and this script needs two others (working_agreement section 2). No check is loosened
  and no pin changes.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python scripts/ci_local.py --mr is green.

amendments: (none)
