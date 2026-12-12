# 01 Home (#127): current mock trace

File: `01_startseite.html`.

**Base:** `seitentypen\01_startseite.html`. It is `complete-mocks\home.html`: render `home_2026-09-17_02` in the 17 Oct frame, last approved at the 17 Oct recheck (#127 n4035641432, n4035643333, n4035654518).

**Built by:** a local builder that is not in the repo; script names below are its files. Current main is 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock. Main's rules win for every class main also has. Inter is embedded. Visual details are the agent's call against `docs/design/design_standard.md`.

The stylesheet carries:
- 960px width (#224, 20 Oct)
- 44px tap areas (#231, 12 Nov)
- text styles (#243, 16 Nov; a8fe8370, 4 Dec)
- crests (#36, 22 Nov)

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **Block intros:** the intros of Top players and Top teams are the 13px grey block explainer, class `bsub` (was `tt-intro`). | 17 Oct, #127 n4035464708 (the recheck states it for the rebuild) | Main's built `en/` uses `p.bsub`. Measured 13px. |
| **Fold:** "Show all {n}" is a scriptless checkbox. It opens in place. | 19 Oct, #221 n4041846379; #133 n4041272218 | Main's fold markup. |
| **Board names link with a chevron.** The base already has this (`a.bt.cnm`), so nothing was changed. | 10 Nov, #139 n4204768181 | Base markup. Main's Home does not link them yet, because Statistics is not built. |
| **Ties:** equal shown values share a rank, the next rank skips; one board changed (ranks 1–7 → 1–6, 6: the last two rows both show 9). | 10 Nov, #230 n4205032454 | `edits.ties`. |
| **Standings** leaves the menu. | 9 Nov, #137 n4195841169 | Main's header. |
| **Separator dot** removed. Top-player rows now read club and league as two units ("Real Madrid", "La Liga"), 12px apart, with no "·". | 16 Nov, #243 n4248983776 | Built 1e150e3a. `dots.mjs` made 29 rows into `facts-line`. |
| **Language switch** behind the gear. | 26 Nov, #355 n4330140141 | Main's header. |
| **Header and footer:** one-row header with the matchPivot logo, footer as on main. | 27 Nov, #362 n4339643025; #365 n4340095298 | Main's built `en/index.html`. |
| **Kick-off times in the fan's time zone:** every Next matches row carries `data-ko` (UTC) and `data-kof="row"`, and main's `kickoffZone` script sets the time, the zone label and the per-day date headings. The base showed venue clocks (GMT and CET). Its "Sat 14 Feb" headings fit 2026 (14 Feb 2026 is a Saturday), so UTC = venue time minus 0 (GMT) or 1 (CET). | 27 Nov, #362 n4339643025 | Main's built `en/index.html`: same row attributes and script. |
| **Page language:** `<html>` gets `lang="en"`, so the script writes the date headings in English. The base had no `lang`, so the browser's locale (German) was used. | — (a defect of the frame, not a design change) | — |

## Conflicts and unclear

- **Kick-off clock.** The venue clock with zone (14 Sep #129 n3830420200; 17 Oct #127 n4035641432) is replaced by the fan's time zone (27 Nov). The later note names the replacement, so it was applied.
- **Top match tag.** It is approved on Home's Next matches (16 Sep #127 n3844445134; 17 Oct). Which match is "top" is data, and the render flags none, so no tag was added.
- **Template sentence.** "Every page carries one data-backed template sentence" (14 Sep #129 n3830294103) is listed UNCLEAR in the ledger, and the render has none. Not added.
- **Board name links.** The base links to `#`; main's Statistics pages are not built yet.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and footer. MatchPivot logo. Five-item menu. Inter. No "·". Scroll width 1009. Date headings read "Sat, 14 Feb 2026" and so on. Zone label CET (this browser's zone). Fold: see the 11 Dec re-check below. Intro 13px. |
| 375 | Scroll width 375. Next matches with date headings and right-aligned times. Boards with board-name chevrons. No photos (crest boxes only). |

## Re-issue, 11 Dec

sha256 `a7da502001a9f9b72938e14a3afa1e3f7c2577409bdeb9c2682a3f60763add51`.

| Change | Approval | Evidence |
|---|---|---|
| **Fold control stays put.** The "Show all {n}" control sits under the visible rows; the hidden rows open below it, so a long list closes without scrolling. Closed it reads "Show all {n}", opened "Show less" with the chevron up. | #221 box 2 (approved in chat, 2026-12-11) | `edits.fold_under`: the `label.fold-ctl` moves before `div.fold-rest`; main's `.fold-in~` CSS needs no change. Browser: the control's page position is the same closed and opened. |
| **Page title** is main's built title: "Football stats and match previews". | main 300aec37 | built `en/index.html` |
| **Cleanup:** the page had no review tool to remove. "#" links left: 83 (board rows and names whose pages are not built). | cleanup pass, 11 Dec | file scan |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009, no "·", no review text. Fold "Show all 9": the control stays at y 1150 closed and opened, and reads "Show less" when open. |
| 375 | Scroll width 375; the fold control keeps its position on opening. |
