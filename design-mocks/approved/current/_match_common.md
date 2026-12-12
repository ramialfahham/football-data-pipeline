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
