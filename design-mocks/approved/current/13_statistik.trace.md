# 13 Statistics hub and a leaderboard (script-rendered mock): current mock trace

File: `13_statistik.html`.

- **Base:** `seitentypen\13_statistik.html`, the 10 Nov mock. It shows "the approved design: the leaderboard page" (#139 n4203251661) and the same-day #140 chain.
- **Built by:** a local builder that is not in the repo; script names below are its files.
- **Current main:** 300aec37.
- The page body is drawn by the mock's own script from its embedded data. Edits to the body are made in that script.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock; main's rules win for every class main also has. Inter is embedded. Visual details are the agent's call against `docs/design/design_standard.md`: 44px tap areas (#231, 12 Nov), text styles (#243, 16 Nov; 4 Dec), crests (#36, 22 Nov).

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **Ties:** equal shown values share a rank and the next rank skips (1, 1, 3). The rank is computed from the shown value, so "0.9" and "0.9" share a rank. Before, ranks were dense (1, 1, 2). The change is one line in the script's `rowsHtml`; it applies to every hub board and to the leaderboard. | 10 Nov, #230 n4205032454 (after the base's n4203251661); 11 Nov, #230 n4208591574 "shared rank follows the shown value" | browser check: Goals per 90 reads 1, 1, 3; Goals and assists reads 1, 1, 3; the leaderboard reads 1, 2, 3, 3, 5 … |
| Separator dot removed. | 16 Nov, #243 n4248983776 | `dots.mjs`; 0 in the rendered page |
| Language switch behind the gear. | 26 Nov, #355 n4330140141 | main's header |
| Header and footer from main; Standings is out of the menu (9 Nov, #137). | 27 Nov, #362 n4339643025; #365 n4340095298 | main's header |
| **Statistics is marked in the menu**, in the header and in the phone drawer. Main has no Statistics page yet, so its item is plain text; the mark uses main's `.on` / `aria-current` form. | 27 Nov, #362 (five sections, the current one marked) | main's `.mainnav .on` rule |

## Conflicts and unclear

- **Competition dropdown → links** (25 Nov, #139 n4326684113, #355, approved). The leaderboard view's competition `select` is kept: links need a Statistics URL per competition, and URLs are the CPO's decision.
- **Percentage-board floors.** 12 Nov (#139 n4222823972): at least 10 attempts. 25 Nov (#139 n4326684113, #358, approved): the floors become 1 attempt per team match, and per 90 counts from half the team's minutes. The embedded lists carry no attempt or minute counts for most rows (shooting accuracy: 312 of 654 rows without a shot count; save percentage: none), so neither floor can be applied: a data gap. Every row whose count is known clears both.
- **Zeros on "fewer is better" boards** (Goals against, Shots on target against, Corners against): the 12 Nov rule reads "a ranking board leaves out a zero"; on these boards zero is the best value. Unclear; the base's zeros are kept there.
- **Photos** do not appear: the boards show crests.
- **16 Nov part forms:** no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Statistics marked, Inter. No "·". Scroll width 1009. 36 boards; no row's rank differs from the rank of the first row with the same shown value. Leaderboard view: scroll width 1009, no "·". |
| 375 | Scroll width 375 on the hub and on the leaderboard. |

## Re-issue, 11 Dec

sha256 `6f340636dc5625137b8bded3c2f6f19d7926ca6a444ee8bc53a85a87aa433d79`.

| Change | Approval | Evidence |
|---|---|---|
| **Zeros left out of ranking boards**, except on a difference: every board drops entries whose value is 0, except the signed Shots on target difference (zero and negative values stay) and the "fewer is better" boards (see Unclear). 548 entries dropped across the embedded lists (clean sheets 344, save percentage 182, goals per shot on target 18, shots inside box percentage 3, shooting accuracy 1). | 12 Nov, #139 n4223444264 "approved in chat, 2026-11-12" | `edits.stats_zero` (filter at load in the mock's script); browser: 0 rows showing 0 on the Players and Teams hubs |
| **Page title** is main's built title: "Statistics". | main 300aec37 | main has no Statistics page; the section name |
| **Cleanup:** the mock bar (`#mkbar`: language EN/DE/FI, view switch, notes, theme) is removed; the board names still open the leaderboard view. "#" links left (rendered hub): 147 = 36 board names, 108 rows, 2 links, 1 tab; the file itself holds 6. | cleanup pass, 11 Dec | `js/clean.mjs`: `#mkbar` 1; browser click on "Goals" opens "Leaderboard" |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009; no `#mkbar`; no row shows 0 (Players hub 108 rows, Teams hub 114 rows); "Goals" opens the leaderboard (28 rows). |
| 375 | Scroll width 375 on the hub (screenshot taken). |

## Re-issue, 12 Dec

sha256 `f2c9f69f6828780fd5cac006bdeab9c7740b50fce24a0e395cc8025cd0789c63`.

| Change | Approval | Evidence |
|---|---|---|
| **Competition and season control shown.** Main's stylesheet (`.selbar{display:none}`) hid the base's control under the tab bar. The base's rule `.stcomp` now reads `.selbar.stcomp` and wins. | 10 Nov, #139 "The approved design" (competition dropdown, season control) | 1024: both controls 44 px, Premier League first of 35, season 2026/27. 375: stacked, scroll width 375. |
| **Boards side by side start on one line.** Main's `.fx .board + .board{margin-top:24px}` pushed every right-hand board 24 px down. The base's `.bgridx` rule now also names `.fx` and wins. | a layering defect of the 11 Dec frame, not a design change | 1024: 17 board pairs, 0 with a top offset. |
