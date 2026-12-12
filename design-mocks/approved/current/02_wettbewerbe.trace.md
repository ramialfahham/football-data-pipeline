# 02 Competitions (#128): current mock trace

File: `02_wettbewerbe.html`.

- **Base:** `seitentypen\02_wettbewerbe.html`, the page built at 3cc97f8e. That built page: approved in chat, 2026-09-14 (#128 note 3830613209).
- **Built by:** a local builder that is not in the repo; script names below are its files.
- **Current main:** 300aec37. Its build ran clean: 2,248 pages, audit-seo OK, check-built-pages OK.

## From main's stylesheet as a whole

Main's whole stylesheet (`_astro/_fixture_.B1BweBNW.css`) is laid over the mock. Main's rules win for every class main also has; the mock keeps only its rules for classes main lacks. The Inter font is embedded.

Visual details come from this stylesheet. They are the agent's call against `docs/design/design_standard.md`. The stylesheet carries these approvals:

- 960px page width (#224, 20 Oct);
- tap areas of at least 44px (#231 n4222894819, 12 Nov);
- text styles (#243 16 Nov; a8fe8370, 4 Dec);
- crests fill their space (#36 n4294502334, 22 Nov);
- the Inter font (#243 n4143983174, 2 Nov).

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **Filter bar.** The type row and the region row sit in one `fbar`. The region row loses `wrap`, so "World" no longer sits on a line of its own. Each row gets its dropdown (`selbar`) for when the buttons do not fit. The choices stay those of the base. | 20 Oct, #223 n4050256948 | Main's built `en/competitions/` form, made by `FilterBar` and inlined with the page's own module. The dropdowns open on "All types" and "All regions", as on main. |
| **Standings** leaves the menu. | 9 Nov, #137 n4195841169 | Main's header (below). |
| **Separator dot** removed. No visible change on this page: the base's only dot was in the old footer, which was replaced. | 16 Nov, #243 n4248983776 | Built 1e150e3a. |
| **Language switch** behind the gear button. | 26 Nov, #355 n4330140141 | Main's header (below). |
| **Header and footer.** One header row: matchPivot logo, five sections, search box, gear. Footer as on main. Competitions is marked as the current section. | 27 Nov, #362 n4339643025; wordmark #365 n4340095298 | Taken from main's built `en/competitions/index.html` (header built db5c9e41). The header and footer hashes match main's page. |

## Conflicts and unclear

- **16 Nov part forms** (#243 n4249336961, "One form per part") have no "approved in chat" line in the note. Main's form is kept, so this page does not depend on them.
- **Row order** follows the base's 14 Sep data. The order rule moves with the calendar (#128 n3828521863), so main's current order differs.

## Browser check

| Width | Result |
|---|---|
| Desktop (1024) | One header and one footer, MatchPivot logo. Menu: Competitions / Matches / Teams / Players / Statistics. Inter loaded, no "·", no sideways scroll (scroll width 1009). Breadcrumb "Home › Competitions". Both filter rows show as buttons, with "World" in line. |
| 375 | Menu button. Both filters show as dropdowns, "All types" and "All regions", the same as main's page at 375. No sideways scroll (scroll width 375). |
| Filters at 375 | Region "South America" shows 5 of 48 rows. Adding "National teams" shows 2. The matching radios are checked. |
