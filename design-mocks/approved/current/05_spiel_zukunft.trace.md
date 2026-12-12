# 05 Future match (further ahead), Bayern München vs Borussia Dortmund (#132): current mock trace

File: `05_spiel_zukunft.html`.

- **Base:** `seitentypen\05_spiel_zukunft.html`, render `future-match-page_2026-09-28_31`. It was approved 28 Sep: "state 3 decided" (#132 n3912913774).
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
| **No player photo, no initials, no placeholder:** the photo slot leaves the rows of the hidden "Built today" Recent matches / Players to watch blocks; the row starts with the name. These blocks do not show on the future page. The 12 Nov initials (#290 n4218026224) are superseded. | 8 Dec, #389 | #389 description "approved in chat, 2026-12-08"; only the component rule's exact text waits for its MR |

The "Show all metrics" switch (22 Oct) has no place here: the future page shows no comparison, because State 2 says the form waits until the match is next.

## Conflicts and unclear

- **Kick-off clock:** the venue clock (14 Sep) is replaced by the fan's time zone (27 Nov). Applied.
- **16 Nov part forms** (#243 n4249336961): no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Inter. No "·". Scroll width 1009. Header: "Sat, 31 Oct 2026", 18:30 CET (17:30 UTC). Next matches show 20:30 CEST and 15:30 CEST. Title uses "–". |
| 375 | Scroll width 375. The header teams are stacked (under 700px, as approved 27 Sep). |

## Re-issue, 11 Dec

sha256 `a00fa0be7a345121d911e4d7bf7d4a02e037a32b69822ca7ee247f5ffb329aea`.

| Change | Approval | Evidence |
|---|---|---|
| **Cleanup: review tools removed.** The control bar (Built today / Proposed / Data sources / Link areas / Clean page), the "For comparison, not part of the page" boxes, the numbered notes, references, legend and the source tables are removed; the page is the Proposed state only. "#" links left: 0. | cleanup pass, 11 Dec | `js/clean.mjs` counts: `.mk-ctl` 1, `.mk-src` 5, `.mk-b` 9, `.mk-gone` 5, `.mk-n` 5, `.mk-ref` 2, `.mk-legend` 1 |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009, no "·", no review text. |
| 375 | Scroll width 375, no review text. |
