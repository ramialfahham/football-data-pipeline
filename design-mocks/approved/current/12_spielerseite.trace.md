# 12 Player page (Harry Kane, Club and National team tabs): current mock trace

File: `12_spielerseite.html`.

- **Base:** `seitentypen\12_spielerseite.html`, the 6 Nov mock.
- **Built by:** a local builder that is not in the repo; script names below are its files.
- **Current main:** 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock; main's rules win for every class main also has. Inter is embedded. Visual details are the agent's call against `docs/design/design_standard.md`: 44px tap areas (#231, 12 Nov), text styles (#243, 16 Nov; 4 Dec). The base already carries "Show all metrics" (22 Oct) and the six This season cards (6 Nov, #136 n4178574390).

## Was "Recent matches" approved?

Yes. It is kept unmarked.
- **3 Nov, #136 n4152464780:** the approved club tab order ends with "Recent matches": his club matches with minutes above 0, latest first, in the Team page's result row.
- **3 Nov, #136 n4153937534:** the national tab's approved blocks include Recent matches.
- **11 Nov, #289 n4208302586:** the row form, applied below.

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| Recent matches rows take the approved row form. Home or away leaves the name and becomes a word: a home/away word after the opponent on wide screens, and on phones line 2 reads home or away, competition, date. EN home/away, FI koti/vieras, DE Heim/Auswärts. 48 rows across the three panes. | 11 Nov, #289 n4208302586 | main's built `en/players/h-kane-184/` (`.ha` + `.rha`); FI and DE words from main's built fi and de match pages |
| **No player photo and no initials in the header:** the header starts with the name. Main's header today shows "HEK"; #389 says "no initials and no placeholder anywhere" and "no player photo is shown anywhere". The 12 Nov initials (#290) are superseded. | 8 Dec, #389 | #389 description "approved in chat, 2026-12-08"; only the component rule's exact text waits for its MR |
| Separator dot removed. | 16 Nov, #243 n4248983776 | built 1e150e3a; `dots.mjs` |
| Language switch behind the gear. | 26 Nov, #355 n4330140141 | main's header |
| Header and footer from main; Players is marked; Standings is out of the menu (9 Nov, #137). | 27 Nov, #362 n4339643025; #365 n4340095298 | main's header |
| Kick-off in the fan's time zone. The EN pane's 4 Next matches rows carry `data-ko` and `data-kof="row"`. | 27 Nov, #362 n4339643025 | main's built player page, the same attributes |

## Conflicts and unclear

- **Recent matches dates** have no `data-ko`: the base gives no kick-off time, so the date is not shifted to the fan's zone. Main's rows carry it.
- **16 Nov part forms:** no "approved in chat" line. Main's form is kept.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Players marked. No "·" on either tab (Club, National team). Scroll width 1009. EN headings: Tue, 3 Nov 2026, and so on. EN times: 21:00 CET, 15:30 CET, 20:00 CET, 20:45 CET. FI headings and DE headings stay as in the base, with UTC. The header starts with the name. |
| 375 | Scroll width 375 on both tabs. Recent matches use the two-line form ("home, Bundesliga, 31 Oct" / "90 min, 1 assist, 33 ball actions"). |

## Re-issue, 11 Dec

sha256 `91a08193abe5260dc466e0100460122c272a4df7e354d2f5a6da4731920f2d47`.

| Change | Approval | Evidence |
|---|---|---|
| **Fold control stays put.** The "Show all {n}" control sits under the visible rows; the hidden rows open below it, so a long list closes without scrolling. Closed it reads "Show all {n}", opened "Show less" with the chevron up. | #221 box 2 (approved in chat, 2026-12-11) | `edits.fold_under`: the `label.fold-ctl` moves before `div.fold-rest`; main's `.fold-in~` CSS needs no change. Browser: the control's page position is the same closed and opened. |
| **Page title** is main's built title: "Harry Edward Kane (Bayern München): Stats, Performance &amp; Matches". | main 300aec37 | built `en/players/h-kane-184/index.html` |
| **Cleanup: English only, no picker.** The FI and DE panes, their footers, the EN/FI/DE switch and the player picker (`select#case`) are removed; one header, one footer. "#" links left: 26 (was 78). | cleanup pass, 11 Dec | `js/clean.mjs`: `.mock-ctl` 1, `.mock-fi` 1, `.mock-de` 1, `#t-fi` 1, `#t-de` 1; 0 console errors |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009 on Club and National team. One footer, no `select#case`. Fold "Show all 12" stays at y 3170 closed and opened. |
| 375 | Scroll width 375 on both tabs; Recent matches in the #289 two-line form (screenshot taken). |
