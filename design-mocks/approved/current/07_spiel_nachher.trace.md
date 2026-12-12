# 07 Played match, TSG 1899 Hoffenheim vs Borussia Dortmund (#132): current mock trace

File: `07_spiel_nachher.html`.

- **Base:** `seitentypen\07_spiel_nachher.html`, render `played-match-page_2026-10-07_41`, approved 7 Oct (!280).
- **Built by:** a local builder that is not in the repo; script names below are its files.
- **Current main:** 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock. Main's rules win for every class main also has. The mock's own `mk-*` review machinery is removed (see the 11 Dec rows); the sentence that follows describes the base: the control bar, Built today / Proposed, numbered notes and the decision table. Proposed is still the default state. Inter is embedded.

Visual details are the agent's call against `docs/design/design_standard.md`. The stylesheet carries:
- 960px width (#224, 20 Oct);
- the link inside text (#168, 9 Oct);
- 44px tap areas (#231, 12 Nov);
- the text styles (#243, 16 Nov; a8fe8370 and 879ba124, 4 Dec);
- crests (#36, 22 Nov).

## Sitewide named approvals (the same on 05, 06, 07)

| Change | Approval | Evidence |
|---|---|---|
| The page title reads "{home} – {away}, {date}" (en dash) instead of "vs". | 7 Nov, #243 n4185014476 | `<title>` of the file |
| Standings leaves the menu. | 9 Nov, #137 n4195841169 | main's header |
| Separator dot removed: header lines, row lines and the standing chips are facts-line units; a dot inside wording becomes a comma. | 16 Nov, #243 n4248983776 | built 1e150e3a; `dots.mjs` |
| Language switch behind the gear. | 26 Nov, #355 n4330140141 | main's header |
| Header and footer from main's built match page. The header is one row with the matchPivot logo; Competitions is marked, as on main's match pages. | 27 Nov, #362 n4339643025; #365 n4340095298 | `en/bundesliga/matches/2026-09-05-…/index.html` |
| Kick-off in the fan's time zone. The Proposed header's date and time carry `data-ko`, with `data-kof="date"` and `data-kof="timeZone"`; this is main's header markup. Next-match rows carry `data-ko` and `data-kof="row"`, and so do the 3 rows of the "For comparison" reference (Home's Next matches), with the date taken from their date heading (year 2026, as on 01). Without that, main's script empties their date headings. Main's `kickoffZone` script writes the text. | 27 Nov, #362 n4339643025 | main's built match page, the same attributes |

## Page-specific named approvals

| Change | Approval | Evidence |
|---|---|---|
| **"Show all metrics" switch on Match stats.** Off by default: 12 key rows of 31. On: every row in its place. Groups with no key row (Goalkeeping, Set pieces) are hidden while off. Shots off target and Blocked shots are dropped. | 22 Oct, #132 n4069141243; #134 n4068770473 | snippet 6069923 logic; key set as marked on main's built page of this same match |
| **Ball actions board** added to Match leaders, after Key passes, in the order of main's built page of this match. | 10 Nov, #132 n4204029157 | board markup and values from main's built `2026-09-05-tsg-1899-hoffenheim-vs-borussia-dortmund` |
| **No player photo, no initials, no placeholder** in the line-ups (42 rows). #389 has line-ups start with the shirt number; neither the base nor main's build has one, and #389 says "a row without a number shows none", so the row starts with the name. The 12 Nov initials (#290) are superseded. | 8 Dec, #389 | #389 description "approved in chat, 2026-12-08"; only the component rule's exact text waits for its MR; the mock's `.prow` grid loses its photo column |

## Conflicts and unclear

- **Ball actions values** come from main's current data for this match. The other boards keep the render's 7 Oct values, which differ from main's today (Shots: render Guirassy 5, main Kabak 3 and Guirassy 3).
- **Minutes "min"** (6 Nov, #243 n4180302090): the base already reads "90 min".
- **Minutes count regular time** (#380): the issue has no "approved in chat" line, and a Bundesliga league match has no extra time, so the "90 min" shown is unaffected.
- **16 Nov part forms:** no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Inter. No "·". Scroll width 1009. Header: "Sat, 5 Sept 2026", 15:30 CEST. Switch off: 12 rows in Shooting, Passing, One-on-one, Defending and Discipline. Switch on: 31 rows plus Goalkeeping and Set pieces. Match leaders boards: Shots, Passes, Key passes, Ball actions, Dribbles attempted, Duels won, Defensive actions, Fouls. |
| 375 | Scroll width 375. Line-ups start with the name; position and the minute line below. |

## Re-issue, 11 Dec

sha256 `c74cb60c2a45008508333202c7ef0ecd58375a7737195481d0db558acfb3582b`.

| Change | Approval | Evidence |
|---|---|---|
| **Line-up rows start with the shirt number**, from prod `core.fct_fixture_lineup.shirt_number` for fixture 1575150 (Hoffenheim–Dortmund, 5 Sept 2026). 32 of 32 line-up rows got a number (22 starters, 10 substitutes shown); the number uses the approved 10 squad form `span.pphoto > span`. | 8 Dec, #389 "approved in chat, 2026-12-08" | read-only query, dry run 77,833,877 bytes; 40 rows returned, all 40 with a number; Hoffenheim 1 Baumann, 34 Coufal, 5 Kabak … |
| **Cleanup: review tools removed.** The control bar (Built today / Proposed / Data sources / Link areas / Clean page), the "For comparison, not part of the page" boxes, the numbered notes, references, legend and the source tables are removed; the page is the Proposed state only. "#" links left: 0. | cleanup pass, 11 Dec | `js/clean.mjs` counts: `.mk-ctl` 1, `.mk-src` 7, `.mk-b` 1, `.mk-n` 7, `.mk-ref` 8, `.mk-legend` 1 |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |
| **Head names this match.** Description, canonical, the four hreflang links, og and twitter tags and the JSON-LD (BreadcrumbList, SportsEvent) are taken from main's built page for this match. Before, the frame's Dortmund–Bremen head was left in. The domain stays main's built `matchdaypilot.com`; the move to `matchpivot.com` is #365/#384 work. | — (a defect of the frame, not a design change) | main 300aec37 `dist/en/bundesliga/matches/2026-09-05-tsg-1899-hoffenheim-vs-borussia-dortmund/`; file scan: SportsEvent "TSG 1899 Hoffenheim vs Borussia Dortmund", the 2 remaining "Werder Bremen" are the body's next-match row |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009, no review text. Line-ups: "1 O. Baumann", "34 V. Coufal", "5 O. Kabak" … |
| 375 | Scroll width 375; numbers left of the names (screenshot taken). |
