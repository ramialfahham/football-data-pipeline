# Task contract — the post-match social image generator

objective: >
  One command with a fixture slug writes the approved German post-match image of a played match.
  The template sits beside the pre-match one, reuses its code and frozen assets, and reads every
  per-match value from the marts.

refs: >
  #368 (the requirement). #366 (the pre-match generator). The image design was approved in chat,
  28 Nov 2026.

scope_paths:
  - .claude/task/368-social-postmatch/
  - design-mocks/social/**
  - tests/test_social_prematch.py
  - tests/test_social_postmatch.py

approved_design:
  - none: no page output changes

depends_on:
  - none: no code of an open merge request is used

shared_files:
  - none: no design baseline, pin or font-coverage file changes

impact_map: >
  No structural path in scope: no ingestion, dbt model, export script, site tree or protected path.
  Only the two social tests load the files of design-mocks/social/. scripts/check_design_inventory.py
  runs only the top-level design-mocks/gen_*.py files. The new script reads three marts and copies
  two crest files from the crest bucket; it writes only into the ignored out/ folder. The one shared
  file it touches is prematch.py, whose image must stay unchanged.

acceptance_criteria:
  - The rows are Schüsse, Schüsse aufs Tor, Schüsse aus dem Strafraum, Gespielte Pässe,
    Passquote, Schlüsselpässe and Gewonnene Zweikämpfe, in the metric catalogue's order
    (metric_group_order, then metric_order), which a test holds against the catalogue seed. The
    four counts show whole, with no "pro Spiel", and higher is better on all seven.
  - The pre-match image is unchanged, pixel for pixel.

decisions_taken: >
  The design of the accepted post-match image, and its template moving into the repo (approved in
  chat, 28 Nov 2026). The seven rows and their labels, which hold even where the site's string
  differs (approved in chat, 28 Nov 2026). The rows follow the metric catalogue order
  (approved in chat, 28 Nov 2026). Own goals and penalties are marked with the site's
  German strings "Eigentor" and "Elfmeter", in brackets after the minute. A scorer's name is the
  served name without its leading initials, as the accepted image shows surnames; two scorers who
  would then read alike keep the served names. The run refuses every match the design does not
  cover. Dependencies: only packages already in requirements.txt, and the Edge browser already on
  the machine. No new gate. Cost: one on-demand BigQuery read, dry-run first and capped in the code
  at 1 GB; no recurring cost.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python -m pytest tests/test_social_prematch.py tests/test_social_postmatch.py is green.
  - A run on a played match writes a 1080x1350 PNG from the marts; its dry-run size is under 1 GB.
  - The render from a saved file of the first post-match image's values matches the approved PNG, or
    each differing pixel is explained.
  - The pre-match render from saved data is pixel-identical before and after the change.
  - python scripts/ci_local.py --mr is green.

amendments: (none)
