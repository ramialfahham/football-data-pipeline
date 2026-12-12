# 03 Competition page, a league (#129): current mock trace

File: `03_wettbewerbsseite.html`.

**Base:** `seitentypen\03_wettbewerbsseite.html` (= `complete-mocks\competition.html`). It is made of:
- the 16/17 Sep renders: Overview, Matchdays, Rankings ("fully approved", #129 n3844171666);
- the 1 Dec narrow form of the Deserved points table.

**Built by:** a local builder that is not in the repo; script names below are its files. Current main is 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock. Main's rules win for every class main also has, and Inter is embedded. Visual details are the agent's call against `docs/design/design_standard.md`. The stylesheet carries these approvals:
- 960px width (#224, 20 Oct)
- the link inside text (#168, 9 Oct)
- 44px tap areas (#231, 12 Nov)
- the text styles (#243 16 Nov; a8fe8370 4 Dec; 879ba124 "row styles")
- crests (#36, 22 Nov)
- tabs sharing the row (#254, 5 Nov)

Main's table-fit script, inlined with the page's module, sizes the standings and Deserved points tables. At 375 both take main's two-line rows, the same as main's built `en/bundesliga/` at 375.

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **"The season in numbers"** is renamed **"Season pulse"**. | 20 Oct, #129 n4049134381 | Main's built Overview uses the same name. |
| **Ties:** equal shown values share a rank and the next rank skips. 11 Rankings boards changed, for example 1, 2, 2, 3, 3 → 1, 2, 2, 4, 4. | 10 Nov, #230 n4205032454 | `edits.ties`. |
| **Standings** leaves the menu. | 9 Nov, #137 n4195841169 | Main's header. |
| **Separator dot removed.** The meta line now reads "Germany", "Season 2026/27" and "Matchday 4" as separate units. | 16 Nov, #243 n4248983776 | Built 1e150e3a. |
| **Language switch** moves behind the gear. | 26 Nov, #355 n4330140141 | Main's header. |
| **Header and footer:** one-row header with Competitions marked; footer as on main. | 27 Nov, #362 n4339643025; #365 n4340095298 | Main's built `en/bundesliga/index.html`. |
| **Kick-off times in the fan's time zone:** 279 Schedule rows carry `data-ko`, computed from the row's date and the venue clock (CEST = UTC+2, CET = UTC+1), plus `data-kof="row"`. Main's `kickoffZone` script sets the time, the zone and the date headings. | 27 Nov, #362 n4339643025 | Main's match-row markup and script. |
| **Deserved points table heads** take main's built markup: no `hn` wrapper. The mock's own sizing script is removed, because it needed `hn` and left 1000px measuring copies (sideways scroll at 375). Main's script sizes the table as on main. | 1 Dec (the block's approval); built 0eda894a | Main's built `en/bundesliga/` at 375: scroll width 375, the same head widths (90 / 61 / 41 / 99px). |

## Conflicts and unclear

- **Ball actions board on Rankings** (10 Nov, #132 n4204029157). It needs Matchday 4 data that the base does not have. Not added.
- **Board-name links** (10 Nov #139 n4204768181; 17 Nov link rule #243 n4253999647). The base already links board names to `/en/leaderboards/…`. Nothing changed.
- **Page titles** (17 Oct, #129 n4035553054). They are `<title>` texts; the mock's own title names the mock. Not changed.
- **Tabs inside the header card:** part of the 16 Nov part forms (#243 n4249336961), which have no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Tab | Result |
|---|---|---|
| Desktop 1024 | every tab | One header and footer, MatchPivot logo, five-item menu, Inter. No "·". Scroll width 1009. The breadcrumb follows the tab ("… › Matchdays", "… › Rankings"). Both tables fit on one line each. |
| Desktop 1024 | Matchdays | "Fri, 18 Sept 2026"; 18:30 UTC shows as 20:30 CEST; the Top match tag is kept. |
| 375 | every tab | Scroll width 375. No console errors. The tables use two-line rows, as on main. |
| 375 | Deserved points table | The four heads read in full. |

## Re-issue, 11 Dec

sha256 `a6379d5da40c37ffb46d4fbb6cffaecc4735c0f4d3fc66f92854220484d21bfa`.

| Change | Approval | Evidence |
|---|---|---|
| **Standings head reads "Points"** (was "Pts"). | 6 Nov, #243 n4180302090; settled 11 Dec: the site shows "Points" | built 0eda894a; main's built `en/bundesliga/` head reads "Points" |
| **Page title** is main's built title: "Bundesliga: Overview". | main 300aec37 | built `en/bundesliga/index.html` |
| **Cleanup:** no review tool on the page. "#" links left: 0. | cleanup pass, 11 Dec | file scan |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009 on Overview, Matchdays and Rankings. |
| 375 | Scroll width 375 on all three tabs; the standings and Deserved points heads end in "Points" and "Difference from deserved points". |
