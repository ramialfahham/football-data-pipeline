# Task contract — Belgian Pro League halving rows for 2024-25 and 2025-26

objective: >
  Four Pro League team-seasons have their regular-season points halved before the play-offs with
  no row in `standings_points_adjustments`, so their season record does not equal the league
  table and stays withheld. Add one sourced halving row for each, and add `www.proleague.be` for
  BPL to the research skill's site table.

refs: >
  #372 fix 1 (data correctness); the BPL rows the final-table test withholds. proleague.be added
  to the research site table for BPL, approved in chat, 2026-11-29. Each rule page read twice
  by separate readers, who agreed on every value. Regular-season points from
  `dbt_analytics.base_apif__standings` (prod, 0.4 MB read). Taken points equal (wins x 3 +
  draws) over the 40 games less the table points for each of the four.

scope_paths:
  - .claude/task/372-bpl-halving-rows/
  - dbt_project/seeds/standings_points_adjustments.csv
  - .claude/skills/research-provider-errors/SKILL.md

approved_design:
  - none: no page output changes

depends_on:
  - none: the rows apply on main as it is; MR 558 reads them but does not need them first

shared_files:
  - none: no design baseline or chart file changes

decisions_taken: >
  The site-table row `www.proleague.be | BPL | fetch` is approved in chat, 2026-11-29; nothing
  else in the skill changes. Rows follow the existing BPL rows: rule halving, source_kind
  official, group_name as in base_apif__standings, effective_date empty. The source is the
  season's proleague.be rule page that the season's other rows already cite. 2024-25: the page
  states the halving of the 12 play-off clubs and rounding up. 2025-26: the format page states the
  halving for the Champions' and Europe Play-offs; the matchday-1 page prints Gent's start of 23
  and Genk's 21. Rows landed: 2024 Antwerp 46 to 23 (taken 23), 2024 Charleroi 37 to 19 (taken
  18), 2025 Gent 45 to 23 (taken 22), 2025 Genk 42 to 21 (taken 21).
  Not landed: 2023-24 Genk and Gent (47 points each). The 2023-24 rule page states the halving
  but not the rounding, and no proleague.be page found prints their start points, so the value
  the row needs is not printed. They stay withheld.
  NEW MECHANISM: none. RECURRING COST: none.

decisions_reserved:
  - none: the site-table row is approved; the rows apply an official rule as printed

done_when:
  - "`python scripts/ci_local.py --mr` is green"
  - "data:build:mr is green, including assert_team_season_equals_league_table"
  - "on the MR's ci_mr dataset, the four team-seasons' season record equals their table row"

amendments: (none)
