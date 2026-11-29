# Task contract — the player social image generator

objective: >
  One command with a player and a language writes the accepted LinkedIn player image. The template
  sits beside the two match templates, reuses their code and frozen assets, and reads every value
  about the player from two marts.

refs: >
  #369 (the requirement). #136 (the approved Player page design, whose strip rows the image
  shows). #366 and #368 (the two match templates).

scope_paths:
  - .claude/task/369-social-player-image/
  - design-mocks/social/**
  - tests/test_social_player.py

approved_design:
  - none: no page output changes

depends_on:
  - none: no code of an open merge request is used

shared_files:
  - none: no design baseline, pin or font-coverage file changes

impact_map: >
  No structural path in scope: no ingestion, dbt model, export script, site tree or protected path.
  The new script loads prematch.py and postmatch.py and changes neither. Only its own test loads it.
  scripts/check_design_inventory.py runs only the top-level design-mocks/gen_*.py files. It reads
  mart_player_profile, mart_player_competition_benchmarks and mart_competition_index, copies one
  crest file from the crest bucket, and writes only into the ignored out/ folder.

acceptance_criteria:
  - One command with a player and `--lang de` or `--lang en` writes a 1080x1350 PNG from the marts
    and the frozen assets. No site file and no mock file is read at run time.
  - The rows are the seven player metrics flagged `is_key_metric`, in the catalogue's order
    (metric_group_order, then metric_order), with the site's labels. A test holds both.
  - The position and its pool are the page's, `position_role` or else `position_group` of the
    featured season, in the club tab. `peer_median` is shown as served.
  - From the saved data of the accepted images, both renders match the reference images, or each
    differing pixel is explained.
  - The run stops with `REFUSED:` and a reason when it cannot state a value on the image, which
    includes a goalkeeper and a nation or position without a word in the chosen language.

decisions_taken: >
  The design of the accepted player image and its template moving into the repo (approved in chat,
  2026-11-29): the match images' frame; the club crest and no player photo; the facts line; the
  three note lines, with their accepted wording; the legend; the strip rows; the seven key metrics.
  A goalkeeper is refused, because the page shows a goalkeeper another metric set and no goalkeeper
  image is accepted. The other outfield pools of the page (DEF, MID, DM, CM, AM) draw with the
  site's position words. The German dative after "unter" is that word's plural form, and a test
  holds each word against the site's strings. A nation draws only with a word in the chosen
  language: in English the served name, which the site prints; in German a frozen word, today only
  "Spanien" from the accepted image, because the site holds no German nation word. Dependencies:
  only packages already in requirements.txt, and the Edge browser already on the machine. No new
  gate. Cost: one on-demand BigQuery read, dry-run first and capped in the code at 1 GB; no
  recurring cost.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python -m pytest tests/test_social_player.py tests/test_social_prematch.py tests/test_social_postmatch.py is green.
  - A live run writes both PNGs from the marts; its dry-run size is under 1 GB.
  - The renders from the saved data are compared pixel by pixel with both reference images.
  - python scripts/ci_local.py --mr is green.

amendments: (none)
