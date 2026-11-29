# Task contract — the site header, the logo and the name MatchPivot

objective: >
  Issues #362, #251 and #365, part 3 of 3 (the site): the approved header on every page (logo, five
  sections, a fixed search field shown inactive, a gear holding language, theme and time zone; on
  phones a magnifier, the gear and the menu button in the same row and no bottom bar), the approved
  logo mark with the wordmark "matchpivot", and every kick-off time and kick-off day on the site in
  the fan's chosen time zone, read from the zone days and the kick-off order the marts serve.

refs: >
  #362 (header design approved in chat, 27 Nov 2026, recorded on the issue; the search box ships
  inactive). #251 (logo approved in chat, 2026-11-04). #365 (the name MatchPivot and the wordmark
  with its green, approved in chat, 27 Nov 2026; the site part only, docs and agent files follow in
  a later MR). Part 1 (the marts and the export) and part 2 (the design checks) are on main.

scope_paths:
  - .claude/task/362-header-matchpivot/
  - site_v2/src/assets/logo/
  - site_v2/src/assets/icons/
  - site_v2/src/pages/manifest.webmanifest.ts
  - site_v2/src/pages/index.astro
  - site_v2/src/pages/[[]lang]/index.astro
  - site_v2/src/pages/[[]lang]/[[]matches]/index.astro
  - site_v2/src/pages/[[]lang]/[[]matches]/[[]day].astro
  - site_v2/src/components/chrome/
  - site_v2/src/layouts/Layout.astro
  - site_v2/src/styles/system.css
  - site_v2/src/i18n/strings.ts
  - site_v2/src/lib/format.ts
  - site_v2/src/lib/format.test.mjs
  - site_v2/src/lib/kickoffZone.mjs
  - site_v2/src/lib/kickoffZone.test.mjs
  - site_v2/src/lib/timeZones.json
  - site_v2/src/lib/types.ts
  - site_v2/src/lib/fitBlocks.mjs
  - site_v2/src/lib/filterBar.mjs
  - site_v2/src/lib/filterBar.test.mjs
  - site_v2/src/lib/teamFixtures.ts
  - site_v2/src/components/ui/MatchRow.astro
  - site_v2/src/components/ui/DateHeading.astro
  - site_v2/src/components/ui/ResultRow.astro
  - site_v2/src/components/ui/Fold.astro
  - site_v2/src/components/ui/FilterBar.astro
  - site_v2/src/components/ui/FactRows.astro
  - site_v2/src/components/home/HeroFixtures.astro
  - site_v2/src/components/competition/MatchdaySchedule.astro
  - site_v2/src/components/fixture/NextMatches.astro
  - site_v2/src/components/fixture/Masthead.astro
  - site_v2/src/components/fixture/HeadToHead.astro
  - site_v2/src/components/fixture/RecentMatch.astro
  - site_v2/src/components/player/PlayerRecent.astro
  - site_v2/src/components/team/TeamFixtureGroup.astro
  - site_v2/src/components/team/TeamHighsLows.astro
  - site_v2/src/components/matches/MatchesDay.astro
  - site_v2/src/data/matches/
  - site_v2/src/data/landing.json
  - site_v2/src/data/fixtures/
  - docs/design/components.yml
  - docs/wireframes/block_standard.md
  - docs/wireframes/09_chrome.md
  - docs/wireframes/00_overview.md
  - docs/wireframes/10_home.md
  - tests/test_logo_251.py
  - tests/test_header_362.py
  - tests/test_kickoff_zone_362.py
  - tests/test_phone_fixes_231.py
  - tests/test_phone_built_pages_231.py
  - tests/test_no_decision_history_in_code.py
  - tests/test_no_decision_history_in_docs.py
  - tests/test_sentence_length_in_docs.py
  - tests/fixtures/component_registry/baseline.json
  - tests/fixtures/design_inventory/baseline.json
  - tests/fixtures/design_inventory/baseline_quick.json
  - tests/fixtures/design_inventory/baseline_quick_fi.json
  - tests/fixtures/chart_screenshots/

protected_override: >
  docs/design/components.yml: the header, footer and match-row rows change with the approved
  header (approved in chat, 27 Nov 2026, recorded on #362), the approved logo (approved in chat,
  2026-11-04, recorded on #251) and the kick-off rule that the header approval replaced (the same
  #362 record). The MR head declares the file as locked and the CPO's merge approves it.

impact_map: >
  writers: none in the warehouse or the export; both are on main. This part changes the site and
  its committed sample only.
  downstream: on the site, the header, footer and head of every page; the kick-off text and the
  day headings of every fixture list (Home, competition rounds, match page masthead and next
  matches, team and player lists, the Matches page, head-to-head and recent results); the Matches
  page's day files and their description and item counts.
  leaf: the browser formats a served instant in the fan's zone and files the served rows, in the
  served order, under that zone's day. Nothing reads the site's output.
  layer_rules: the zone days and the order are served by the marts; the page selects, groups and
  formats only.
  deploy_order: none; deploy:site-v2 and the fdp-site job are manual, and the site image built
  from main after this merge carries the export already on main.
  blast_radius: every page in EN, DE and FI; without the script every time stays on today's clock
  (venue clock, the Matches page on UTC). A Matches day file also carries the neighbouring days'
  matches: the committed sample's 61 days hold 1,290 rows, 615 of them hidden on the UTC clock.

acceptance_criteria:
  - On the built pages at 1280 px the header row holds the logo, the five sections, the search field 248 px wide and the gear, in that order, in EN, DE and FI.
  - Where the row cannot hold the sections, they move into today's menu drawer behind the menu button; where it cannot hold the search field, a magnifier stands in its place; no bottom bar is built.
  - The search field and the magnifier are inactive, as on main.
  - The header buttons are drawn 38 px high, the search field's height, and every header button keeps a tap area of at least 44 by 44 px.
  - The gear opens a panel holding Language (a dropdown of English, Deutsch, Suomi), Theme (Light and Dark buttons) and Time zone (a dropdown: Automatic with the browser's city, UTC, then cities A to Z), each under the site's section heading.
  - Choosing a language opens the same page in that language; choosing a theme or a time zone applies at once and is kept for the next page.
  - Every kick-off time on the site is shown in the chosen time zone with that zone's label, and every list of upcoming matches is filed under the chosen zone's days.
  - The Matches page for a day lists the matches that kick off on that day in the chosen zone.
  - The logo shows the approved mark and the wordmark "matchPivot" as one word, "match" bold in the text colour and "Pivot" light in the approved green, outlined to paths; its accessible name is "MatchPivot".
  - The page titles, descriptions and the app manifest name the product MatchPivot.
  - The logo's green is #3bb072 on dark and #008135 on light, from one token that only the logo's rule writes; --accent is unchanged.
  - On a Matches day page the filter offers only choices that leave a match shown in the chosen time zone, so no choice empties the page.
  - A match page's Next matches run in kick-off order, and the day headings of one competition run in date order in every time zone.
  - No page scrolls sideways at any width from 240 to 1440 px in EN, DE and FI, with five sections and with a sixth.

approved_design:
  - home: #127
  - competitions: #128
  - competition: #129
  - matches: #130
  - match: #132
  - teams: #133
  - team: #134
  - players: #135
  - player: #136
  - statistics: #139

depends_on:
  - 362-e-ellipsis-pin: the design inventory test admits this branch's system.css "cuts text off" pin of 6; parts 1 and 2 are merged

shared_files:
  - tests/fixtures/component_registry/baseline.json
  - tests/fixtures/design_inventory/baseline.json
  - tests/fixtures/design_inventory/baseline_quick.json
  - tests/fixtures/design_inventory/baseline_quick_fi.json
  - tests/fixtures/chart_screenshots/

decisions_taken: >
  The header design and the inactive search box: approved in chat, 27 Nov 2026, recorded on #362.
  The logo: approved in chat, 2026-11-04, recorded on #251. The name and wordmark: approved in
  chat, 27 Nov 2026, recorded on #365. Kick-off times follow the fan's zone on every page, the
  Matches page included; the buttons are drawn 38 px and keep a 44 px tap area: the coordinating
  session's calls on the approved lines. Engineering calls left open by the design are taken
  against the design standard and stated in the MR head. New mechanism declared: one client script
  formats kick-off instants in the fan's zone and re-files day headings; it adds no outside service
  and no recurring cost. It is the means of the approved zone rule on a static site, an engineering
  call; no separate approval is claimed for it. The Matches page gains a page for a day that only a
  neighbouring day's match reaches in some zone, shown as "No matches on this day" on the UTC
  clock. That page and its caption have no earlier approval: the MR head lists them for the merge
  to approve, and the caption's registry row is ruled by that merge. The zone city names are committed data generated once from CLDR. The wordmark's green
  is one logo-only token, --logo-green (#3bb072 dark, #008135 light, the colours approved in chat,
  27 Nov 2026, on #365); the coordinating session's call is that --accent stays, and the component
  registry check on main admits this one token in the logo's rule only. block_standard.md takes
  the 520px width the check measures and the "(continued)" Pages row the check joins, both on main
  since part 2. The header work is split into three merge requests because one branch needed four
  reviewers and a branch may need two (working_agreement section 2). A closed dropdown's label that
  does not fit ends in "…" clear of its chevron; the page-CSS "cuts text off" pin for system.css
  rises from 4 to 6 for it: approved in chat, 28 Nov 2026.

decisions_reserved:
  - none: the design is approved on #362, #251 and #365; questions go to the coordinating session.

done_when:
  - python scripts/ci_local.py --mr is green.
  - The site's node tests pass.
  - The built site measured from 240 to 1440 px in EN, DE and FI, with five and six sections, has no sideways scroll.

amendments: (none)
