# 11 Players hub: current mock trace

File: `11_spieler.html`.

- **Base:** `seitentypen\11_spieler.html`, the 10 Nov mock (the Players page's last approved mock, c89870ab).
- **Built by:** a local builder that is not in the repo; script names below are its files.
- **Current main:** 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock; main's rules win for every class main also has. Inter is embedded. Visual details are the agent's call against `docs/design/design_standard.md`: 44px tap areas (#231, 12 Nov), text styles (#243, 16 Nov; 4 Dec). The base already carries main's filter bar (20 Oct, #223) and fold ("Show all {n}", 19 Oct).

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **No player photo, no initials, no placeholder:** 9,127 rows start with the name, including the rows inside the page's `<template>` blocks. The 12 Nov initials (#290) are superseded. | 8 Dec, #389 | #389 description "approved in chat, 2026-12-08"; only the component rule's exact text waits for its MR; main's `.plrow` grid loses its photo column |
| Separator dot removed, including inside the templates. | 16 Nov, #243 n4248983776 | built 1e150e3a; `dots.mjs` |
| Language switch behind the gear. | 26 Nov, #355 n4330140141 | main's header |
| Header and footer from main; Players is marked; Standings is out of the menu (9 Nov, #137). | 27 Nov, #362 n4339643025; #365 n4340095298 | main's header |

## Conflicts and unclear

- **Row links:** the base's rows link to player pages (`a.lrow`), but main's built page has unlinked rows (`div.lrow`). No named approval for either was found after 10 Nov, so the base is kept.
- **16 Nov part forms:** no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Players marked, Inter. No "·". Scroll width 1009. No photo and no initials; rows start with the name. Filter buttons are on one line, "North & Central America" included. |
| 375 | Scroll width 375. Filters are dropdowns ("All positions", "All regions"). |

## Re-issue, 11 Dec

sha256 `085ed5d77df318545b229a54759e84320ff5295c4489a885a529b3ac19c4e869`.

| Change | Approval | Evidence |
|---|---|---|
| **Fold control stays put.** The "Show all {n}" control sits under the visible rows; the hidden rows open below it, so a long list closes without scrolling. Closed it reads "Show all {n}", opened "Show less" with the chevron up. | #221 box 2 (approved in chat, 2026-12-11) | `edits.fold_under`: the `label.fold-ctl` moves before `div.fold-rest`; main's `.fold-in~` CSS needs no change. Browser: the control's page position is the same closed and opened. |
| **Page title** is main's built title: "Football players". | main 300aec37 | built `en/players/index.html` |
| **Cleanup:** no visible review tool. "#" links left: 0. | cleanup pass, 11 Dec | file scan |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009. 4 folds; the first ("Show all 20") stays at y 737 closed and opened. |
| 375 | Scroll width 375; the fold control keeps its position on opening. |
