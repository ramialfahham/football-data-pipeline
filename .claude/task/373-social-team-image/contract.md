# Task contract — the team social image template

objective: >
  One command with a team and a language writes the matchPivot team image for LinkedIn. The
  template sits beside the other social templates, reuses their code and frozen assets, and draws
  served mart values only.

refs: >
  #373 (the requirement). #368 and #369 (the other social templates). #358, #359 and #370 are not
  touched.

scope_paths:
  - .claude/task/373-social-team-image/
  - design-mocks/social/team.py
  - design-mocks/social/assets/team.css
  - design-mocks/social/README.md
  - tests/test_social_team.py

approved_design:
  - none: no page output changes

depends_on:
  - none: no code of an open merge request is used

shared_files:
  - none: no design baseline, pin or font-coverage file changes

impact_map: >
  No structural path in scope: no ingestion, dbt model, export script, site tree or protected path.
  The new script loads player.py, which loads postmatch.py and prematch.py, and changes none of
  them. Only its own test loads it. It reads mart_team_profile,
  mart_team_competition_benchmarks, mart_standings and mart_competition_index, copies one crest
  file from the crest bucket, and writes only into the ignored out/ folder.

acceptance_criteria:
  - One command with a team and `--lang de` or `--lang en` writes the matchPivot team image,
    1080x1350, in the frame of the other social images (dark).
  - The image shows, from top, "team profile · league season"; crest, name, place, points, matches
    and goals; the deserved points block; the league comparison.
  - The deserved points block shows four served values (shots on target difference, points,
    deserved points, difference) and a chart of season points against shots on target difference
    per match, one dot per team, the shown team marked, with a dashed gap line and its value.
  - The line is the served one, and the note under the heading says what it is. The template fits
    nothing of its own.
  - The comparison has seven strip rows, which are goals, goals against, shots on target, shots on
    target against, shots inside box (share), finishing and possession. In every row further right
    means the higher value and 1st means the highest value, and the footnote says so.
  - A row ranked among fewer teams than the league says so in the footnote.
  - The run stops with `REFUSED:` and a reason when the league's teams have unequal match counts,
    when the served points do not lie on one straight line, or when a value is missing.

decisions_taken: >
  The design of the team image and its template moving into the repo (approved in chat,
  2026-11-30): the frame of the other social images; the block order; the four values and the chart
  with season points on the y axis; the seven rows in their order; further right and 1st mean the
  higher value in every row, so the rank of a lower_better row is counted from the served values
  and not taken from `rank`; the German labels of the accepted German image; the site's strings in
  English; a wider English rank column. The one-off line of the accepted images is not carried
  over: the template draws the served `deserved_points` and `deserved_points_gap`. The chart's
  line is the straight line through the served points of the teams, which the template checks and
  does not fit. The second note line under the heading states what the served line is. The
  league's name is read from mart_competition_index, as in the player template. mart_standings is
  read to refuse a team whose table points differ from the points of its results, because the
  header states the points beside the table's place. The name and the gap value stand where they
  cover no other team's dot. Dependencies: only
  packages already in requirements.txt, and the Edge browser already on the machine. No new gate.
  Cost: one on-demand BigQuery read per run, dry-run first and capped in the code at 1 GB; no
  recurring cost.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - python -m pytest tests/test_social_team.py and the other three social test files are green.
  - A live run writes both PNGs of team 33 from the marts; its dry-run size is under 1 GB.
  - From the saved data of the accepted images, the header and the seven rows are compared pixel by
    pixel with both reference images, and each difference is explained.
  - python scripts/ci_local.py --mr is green.

amendments: (none)
