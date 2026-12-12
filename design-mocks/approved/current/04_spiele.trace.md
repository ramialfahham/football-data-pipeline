# 04 Matches hub (#130): current mock trace

File: `04_spiele.html`.

**Base:** `seitentypen\04_spiele.html`, which is render `matches-hub_2026-09-23_03` with the 23 Sep frame.
- Rulings of 23 Sep: #130 n3891745218, list "B, Home's fold".
- Day switcher: #131 n3891822945.

Built by a local builder that is not in the repo; script names below are its files. Current main is 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock. Main's rules win for every class main also has, and Inter is embedded. Visual details come from it; they are the agent's call against `docs/design/design_standard.md`. The stylesheet carries:

- 960px width (#224, 20 Oct);
- 44px tap areas (#231, 12 Nov);
- the text styles (#243, 16 Nov; a8fe8370, 4 Dec);
- crests (#36, 22 Nov).

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **Fold.** "Show all {n}" is a scriptless checkbox. The hidden rows open in place. The base's `<details>` put the control above the rows and never read "Show less". | 19 Oct, #221 n4041846379; #133 n4041272218 | Main's fold markup (`fold-in`, `fold-rest`, `fold-ctl`) from built `en/matches/`. |
| **Filter bar.** Type and region rows sit in one `fbar`; "World" is no longer on a line of its own. Dropdowns appear when the buttons do not fit. The choices stay those of the base. | 20 Oct, #223 n4050256948 | Main's `FilterBar` form, with the page's own module inlined. |
| **Standings** leaves the menu. | 9 Nov, #137 n4195841169 | Main's header. |
| **Short date.** The day line carries a short form, "SA 26.09.", for when the full date does not fit. | 12 Nov, #231 n4222900309 | Main's `data-long` / `data-short` markup in `mdtitle`. |
| **Separator dot** removed. No visible change here: the only dot was in the old footer. | 16 Nov, #243 n4248983776 | Built 1e150e3a. |
| **Language switch** behind the gear. | 26 Nov, #355 n4330140141 | Main's header. |
| **Header, footer, kick-off times.** One-row header with the matchPivot logo; Matches marked as the current section; footer as on main. Kick-off times are shown in the fan's time zone. Every match row carries `data-ko` (UTC kick-off, from the row's date and the base's UTC time) and `data-kof="row"`. Main's `kickoffZone` script sets the time and the zone label, so the base's fixed "UTC" label goes. | 27 Nov, #362 n4339643025; #365 n4340095298 | Main's built `en/matches/index.html` (header db5c9e41; the same row attributes and script). |
| `<html>` gets `lang="en"` so main's scripts format in English (the base had none). | — (frame defect) | — |

## Conflicts and unclear

- **Kick-off clock:** the venue clock with a zone label (14 Sep, #129 n3830420200) is replaced by the fan's time zone (27 Nov). The later approval names the replacement, so it is applied.
- **Type row:** main's Matches page today shows no type row (All / Clubs / National teams). #223 says the choices come from the data, so the base's row is kept. Which rows a Matches day shows is data, not form.
- **Whole page:** #130 has no approval note for the whole page. Only the list ruling exists, and the 23 Sep proposal note 3890403736 says "not yet approved". This is listed as in the ledger.
- **16 Nov part forms** (#243 n4249336961): the note has no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and footer, MatchPivot logo, the five-item menu, Inter. No "·". Scroll width 1009. Breadcrumb "Home › Matches". 13:00 UTC shows as 15:00 CEST in this browser's zone. |
| 375 | Scroll width 375. Both filter rows still fit as buttons, so no dropdown, as #223 says. The full date fits, so the short date stays hidden, as #231 says. Region Europe shows 2 groups. |

## Re-issue, 11 Dec

sha256 `26413a3626446fd606a1821d2795d006394a181cf1b69b752bcf43a4be6fc475`.

| Change | Approval | Evidence |
|---|---|---|
| **Fold control stays put.** The "Show all {n}" control sits under the visible rows; the hidden rows open below it, so a long list closes without scrolling. Closed it reads "Show all {n}", opened "Show less" with the chevron up. | #221 box 2 (approved in chat, 2026-12-11) | `edits.fold_under`: the `label.fold-ctl` moves before `div.fold-rest`; main's `.fold-in~` CSS needs no change. Browser: the control's page position is the same closed and opened. |
| **Page title** is main's built title: "Football today: all matches, Saturday 26 September". | main 300aec37 | built `en/matches/index.html` ("Football today: all matches, {day}"), with this mock's day |
| **Cleanup:** no review tool on the page. "#" links left: 3 (the day-step arrows and one control). | cleanup pass, 11 Dec | file scan |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009, no "·". Five folds; the first ("Show all 10") stays at y 698 closed and opened. |
| 375 | Scroll width 375. Opened, "Show less" sits under the first rows with the revealed rows below it (screenshot taken). |
