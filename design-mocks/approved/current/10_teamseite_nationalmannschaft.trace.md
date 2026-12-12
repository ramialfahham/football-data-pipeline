# 10 Team page (national team), Germany, Mock v5: current mock trace

File: `10_teamseite_nationalmannschaft.html`. Its first version was byte-identical to the base (sha256 eddc0dce…); the 11 Dec re-issue below changed it (sha256 03a9e2b2…).

- **Base:** `seitentypen\10_teamseite_nationalmannschaft.html`, "Mock v5", approved in chat 8 Dec (#342 n4425816978). It carries every #342 decision of that day. Its pages are rendered from the embedded `const P=` data, as Today and Proposed in EN, DE and FI.

## From main's stylesheet as a whole

The base was built on main's site as of 8 Dec. No commit to `site_v2/src` lands between then and current main 300aec37; the last is 41873945, 7 Dec. Its stylesheet and scripts are therefore current.

## From a named approval after the base

No design approval dated after 8 Dec was found (ledger rows 1–155; the latest are 8 Dec). Each sitewide item was checked in the rendered page:

| Item | Approval | State in the base |
|---|---|---|
| Header, one row, matchPivot wordmark, Standings out of the menu, gear with language | 27 Nov, #362 / #365; 9 Nov, #137; 26 Nov, #355 | present; Teams marked |
| Kick-off in the fan's time zone | 27 Nov, #362 n4339643025 | 16 `data-ko` elements; rows show CET / CEST |
| Separator dot removed | 16 Nov, #243 n4248983776 | 0 in the page. (Before the cleanup, 6 "·" sat in the mock's own review bar ("for approval · showing …", "Today EN · …"), which is not part of the page. |
| Explainers without the team's name | 17 Nov, #250 n4254003834; 8 Dec, #342 n4424631728 | "In all matches of the current competitions: UEFA Nations League 2026/27." |
| No player photo, no initials; squad by shirt number | 8 Dec, #342 n4425393764; #389 | the squad shows shirt numbers; no photo image |

## Conflicts and unclear

- **#390 element standard** (8 Dec, n4425987629, after the v5 approval) and the build gate (#342 n4425945430): v5 is built only after it passes the element standard. That is a build check, not a mock change; not applied here.
- **#389:** its component rule text is still to be approved in its MR. The national squad already follows it.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and one footer, five-item menu, Teams marked. Scroll width 1009 on the Overview, Matches and Performance tabs. No "·" outside the review bar. |
| 375 | Scroll width 375 on all three tabs. |

## Re-issue, 11 Dec

sha256 `03a9e2b2285968bd2ca2de6138836e3998a8c4ca8ea0fd51f2cbc261e79bf136`.

| Change | Approval | Evidence |
|---|---|---|
| **Cleanup: one page, English.** The file is the base's "Proposed EN" version on its own, with the embedded font; the review bar ("Mock v5 — for approval", links to Today EN/DE/FI and Proposed DE/FI) and the five other versions are removed. "#" links left: 0. | cleanup pass, 11 Dec | local builder, not in the repo |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009 on Overview, Matches, Performance; no review text. |
| 375 | Scroll width 375 on all three tabs (screenshot taken). |
