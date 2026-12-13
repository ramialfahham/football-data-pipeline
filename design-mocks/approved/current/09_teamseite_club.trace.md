# 09 Team page (club), Bayern München: current mock trace

File: `09_teamseite_club.html`.

- **Base:** `seitentypen\09_teamseite_club.html`, last approved 12 Nov.
- **Built by:** a local builder that is not in the repo; script names below are its files.
- **Current main:** 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock; main's rules win for every class main also has. Inter is embedded. Visual details are the agent's call against `docs/design/design_standard.md`: 960px width (#224), 44px tap areas (#231, 12 Nov), text styles (#243, 16 Nov; 4 Dec), crests (#36, 22 Nov).

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **No player photo, no initials, no placeholder** in the squad. #389 has squads start with the shirt number, listed by shirt number per position group; neither the base nor main's build has the numbers, so rows start with the name and keep the base's order. The 12 Nov initials (#290) are superseded. | 8 Dec, #389 | #389 description "approved in chat, 2026-12-08"; only the component rule's exact text waits for its MR; main's `.plrow` grid loses its photo column |
| Separator dot removed (facts-line units; a dot inside wording becomes a comma). | 16 Nov, #243 n4248983776 | built 1e150e3a; `dots.mjs` |
| The three explainers no longer name the team: "In all matches of the 2026/27 season: …", "Ranked among all {n} teams of {competition}.", "This season ({n} matches) against last season ({n}), …". The values stay the base's. | 17 Nov, #250 n4254003834 | the note's EN column; main's built team page has the same text |
| Language switch behind the gear. | 26 Nov, #355 n4330140141 | main's header |
| Header and footer from main; one header row with the matchPivot logo; Standings out of the menu (9 Nov, #137). | 27 Nov, #362 n4339643025; #365 n4340095298 | main's header |
| Kick-off in the fan's time zone. All 34 match rows carry `data-ko` and `data-kof="row"`; main's `kickoffZone` writes time and zone. Linked rows take the date from the URL; the 6 rows without a link take it from their date heading. | 27 Nov, #362 n4339643025 | main's built team page, the same attributes |

## Conflicts and unclear

- **Shirt numbers and squad order** (#389): a data gap. No squad mart carries a shirt number (`mart_roster` has none; main's `SquadMember` type has none); only the match line-up does. Not shown; the base's order is kept.
- **Squad and Matches sections:** main's built page today heads with "Next matches"; the base heads with "Upcoming". No named approval for the change was found. Kept as in the base.
- **16 Nov part forms** (#243 n4249336961): no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Inter. No "·" on any tab (Overview, Matches, Performance). Scroll width 1009. Row zones show CET and CEST. Squad rows start with the name. |
| 375 | Scroll width 375 on every tab. Matches tab: "Sat, 31 Oct 2026, 18:30 CET" (17:30 UTC). |

## Re-issue, 11 Dec

sha256 `c75a8e2cf443dd96fc8830de61b4bf362995916fb40142bbe3c60baf1967ede1`.

| Change | Approval | Evidence |
|---|---|---|
| **Page title** is main's built title: "Bayern München: Stats, Form, Squad &amp; Matches". | main 300aec37 | built `en/teams/bayern-munchen/index.html` |
| **Cleanup:** the language bar with links to `team_page_mock*.html` (`.mock-ctl`) is removed; the 50 links to the local test server were already stripped (`no_local_origin`). "#" links left: 0. | cleanup pass, 11 Dec | `js/clean.mjs`: `.mock-ctl` 1 |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009 on Overview, Matches, Performance; no `.mock-ctl`. |
| 375 | Scroll width 375 on all three tabs. |
