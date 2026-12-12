# 06 Pre-match (next matchday), Borussia Dortmund vs SV Werder Bremen (#132): current mock trace

File: `06_spiel_vorher.html`.

- **Base:** `seitentypen\06_spiel_vorher.html`, render `match-page_2026-10-07_75`, approved 7 Oct (!280).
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
| Kick-off in the fan's time zone. The Proposed header's date and time carry `data-ko`, with `data-kof="date"` and `data-kof="timeZone"`; this is main's header markup. Next-match rows carry `data-ko` and `data-kof="row"`. Main's `kickoffZone` script writes the text. | 27 Nov, #362 n4339643025 | main's built match page, the same attributes |

## Page-specific named approvals

| Change | Approval | Evidence |
|---|---|---|
| **"Show all metrics" switch on the Form comparison.** It is off by default and shows the key team metrics; switched on, it shows every metric in its place. A group heading with no key row is hidden while the switch is off. Key metrics are the 14 that main's built Form comparison marks: goals, goals against, shots, shots on target, shots on target against, passes, pass accuracy, possession, duels, duels won %, defensive actions, fouls, yellow and red cards. Shots off target and Blocked shots are dropped (#134 n4068770473). Last 5: 9 of 16 rows. This season: 14 of 35 rows, with 2 dropped. | 22 Oct, #132 n4069141243; copy #134 n4069024967 | snippet 6069923 `gen_match_switch_mock.py` logic; main's `tsw` / `nonkey` markup. One mock rule (`#mk-prop:checked ~ .mk-page .win-w1 .mrow`) would have shown the hidden rows, so one scoped rule hides them. |
| **No player photo, no initials, no placeholder:** Players to watch rows (and the hidden blocks) start with the name. The 12 Nov initials (#290 n4218026224) are superseded. | 8 Dec, #389 | #389 description "approved in chat, 2026-12-08"; only the component rule's exact text waits for its MR; the mock's `.prow` grid loses its photo column |

## Conflicts and unclear

- **Players to watch:** the 10 Nov note (#132 n4204797876) says "The block's design is not approved yet", and no later approval was found. It is kept as in the base.
- **"Last 5 / This season" choice:** main's built page today has no such choice, but no named approval that removes it was found. Kept.
- **16 Nov part forms:** no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Inter. No "·". Scroll width 1009. Header: "Fri, 9 Oct 2026", 20:30 CEST. The switch is off: 14 rows; on: 34. "This season" behaves the same. Players to watch rows start with the name. |
| 375 | Scroll width 375. The switch sits right-aligned above the comparison. |

## Re-issue, 11 Dec

sha256 `a29b71e7ac8018f67075ffe259c6c39e63704334cd177335697eefb7ad604f73`.

| Change | Approval | Evidence |
|---|---|---|
| **Form comparison card rows read as totals** over the window: Last 5 "Yellow cards 9 / 6" (was 1.8 / 1.2 per match), "Red cards 0 / 0" (was 0.0). Both teams have 5 matches in the window, so total = per-match value × 5, exact at one decimal. The bars keep their ratio. | 23 Oct, #132 n4076070224 "approved in chat, 2026-10-23" | `edits.form_card_totals`; main's built pre-match page shows "Yellow cards 12 / 9", "Red cards 0 / 2" as totals |
| **Cleanup: review tools removed.** The control bar (Built today / Proposed / Data sources / Link areas / Clean page), the "For comparison, not part of the page" boxes, the numbered notes, references, legend and the source tables are removed; the page is the Proposed state only. "#" links left: 0. | cleanup pass, 11 Dec | `js/clean.mjs` counts: `.mk-ctl` 1, `.mk-src` 8, `.mk-b` 40, `.mk-gone` 3, `.mk-n` 7, `.mk-ref` 1, `.mk-legend` 1 |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009, no review text. Switch on: "9 Yellow cards 6" visible. |
| 375 | Scroll width 375; Discipline reads Fouls / Offsides per match, Yellow cards 9 / 6, Red cards 0 / 0 (screenshot taken). |
