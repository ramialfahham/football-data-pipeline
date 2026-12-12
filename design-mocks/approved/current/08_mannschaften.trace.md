# 08 Teams (#133): current mock trace

File: `08_mannschaften.html`.

- **Base:** `seitentypen\08_mannschaften.html` (= `teams_v21_regenerated.html`). It carries the 19 Oct design: #133 n4041282864, "Review closed".
- **Built by:** a local builder that is not in the repo; script names below are its files.
- **Current main:** 300aec37.

## From main's stylesheet as a whole

Main's whole stylesheet is laid over the mock. Main's rules win for every class main also has, and Inter is embedded. The visual details come from that stylesheet; they are the agent's call against `docs/design/design_standard.md`. The stylesheet carries:
- the 960px width (#224, 20 Oct);
- 44px tap areas (#231, 12 Nov);
- text styles (#243, 16 Nov; a8fe8370, 4 Dec);
- crests (#36, 22 Nov).

## From a named approval, in date order

| Change | Approval | Evidence |
|---|---|---|
| **Fold:** "Show all {n}" is a scriptless checkbox. The rest of the list opens in place. The base's `<details>` put the control above the opened rows. | 19 Oct, #221 n4041846379; #133 n4041272218 | Main's fold markup (`fold-in`, `fold-rest`, `fold-ctl`). |
| **Filter bar:** the type and region rows sit in one `fbar`, with dropdowns when the buttons do not fit. The choices are those of the base. | 20 Oct, #223 n4050256948 | Main's `FilterBar` form (built `en/teams/`). |
| **Standings** leaves the menu. | 9 Nov, #137 n4195841169 | Main's header. |
| **Separator dot** removed. No visible change: the only dot was in the old footer. | 16 Nov, #243 n4248983776 | Built 1e150e3a. |
| **Language switch** behind the gear. | 26 Nov, #355 n4330140141 | Main's header. |
| **Header and footer:** a one-row header with the matchPivot logo and Teams marked; the footer as on main. | 27 Nov, #362 n4339643025; #365 n4340095298 | Main's built `en/teams/index.html`. |

## Conflicts and unclear

- **Block heading form.** The base heads "Top clubs" with the group-head form (`.gh`). Main's Teams page uses the block-heading form (`section.tblock > .sechead > .eyebrow`). No named approval for that change was found; the nearest is the 16 Nov part forms (#243 n4249336961), which has no "approved in chat" line. The base's form is kept, so the heading looks different from main's.
- **Crests and links.** The base, regenerated from the recovered generator, has empty crest boxes and `href="#"` rows. The 19 Oct render itself is lost (findings "Teams #133"). Not changed.
- **Count of top clubs.** The base shows 10 top clubs, while #133 n4041264109 says lists show 6. This is a difference inside the recovered base, not a later approval. Listed, not changed.

## Browser check

| Width | Result |
|---|---|
| Desktop 1024 | One header and footer; MatchPivot logo; the five-item menu with Teams marked; Inter. No "·". Scroll width 1009. Breadcrumb "Home › Teams". Fold: 515 rows open to 545; the control below reads "Show less"; it closes back to 515. |
| 375 | Scroll width 375. Both filters show as dropdowns ("All types", "All regions"). South America shows 59 rows. |

## Re-issue, 11 Dec

sha256 `56f3d0e3403e33f1d522504ceb20ab6c62dfb1e466d3bdcfea37119885323bec`.

| Change | Approval | Evidence |
|---|---|---|
| **Fold control stays put.** The "Show all {n}" control sits under the visible rows; the hidden rows open below it, so a long list closes without scrolling. Closed it reads "Show all {n}", opened "Show less" with the chevron up. | #221 box 2 (approved in chat, 2026-12-11) | `edits.fold_under`: the `label.fold-ctl` moves before `div.fold-rest`; main's `.fold-in~` CSS needs no change. Browser: the control's page position is the same closed and opened. |
| **Page title** is main's built title: "All football teams". | main 300aec37 | built `en/teams/index.html` |
| **Cleanup:** no review tool on the page. "#" links left: 1,899, the team rows of the regenerated base (see Conflicts: the 19 Oct render is lost). | cleanup pass, 11 Dec | file scan |
| **No local-server or old-mock links; one language.** `<html lang="en">`; 0 links to 127.0.0.1; 0 links to `*mock*.html`. | cleanup pass, 11 Dec | file scan |

### Browser re-check

| Width | Result |
|---|---|
| Desktop 1024 | Scroll width 1009. 33 folds; the first ("Show all 40") stays at y 508 closed and opened. |
| 375 | Scroll width 375; the fold control keeps its position on opening. |
