# 15 Season archive: trace

File: `15_saisonarchiv.html`, sha256 `4b9a7908e37d41d219d3d99a20cc9fafc2a3f0b80950491d95ff6c746651af0c`. Bundesliga 2024/25, provisional address `/en/bundesliga/2024-25/` (#360). Drafted on the CPO's approval in chat, 2026-12-11. Built by a local builder that is not in the repo, from `03_wettbewerbsseite.html` and the query results in `15_queries/`.

## Data (prod, read-only, every query dry-run first)

| Query | Mart | Bytes | Result |
|---|---|---|---|
| `s1` columns of every mart with a rank or points field | `marts.INFORMATION_SCHEMA` | 10,485,760 | candidates: `mart_standings`, `mart_team_season`, `mart_team_competitions`, `mart_team_profile` |
| `s2` seasons in the standings | `mart_standings` | 134,828 | BL1 2017/18 to 2025/26: 18 teams each, all on 34 played, ranks 1–18; 2026/27 on 12. So the mart holds every past season's final table, not only the current one |
| `s3` / `s4` same check | `mart_team_season` / `mart_team_competitions` | 452,246 / 259,288 | 19 rows per season from 2018, one of them with no rank (cause not investigated); not used |
| `s5` rounds per season | `mart_competition_fixtures` | 1,323,320 | 2024/25: 34 rounds, plus 2 matches with no `round_order` |
| `a1` final table 2024/25 | `mart_standings` | 760,718 | 18 rows, played 34, ranks 1–18 (asserted in the builder) |
| `a2` rounds 2024/25 | `mart_competition_fixtures` | 3,120,268 | 34 rounds of 9 played matches each (asserted); "Relegation Round", 2 matches, 22–26 May 2025, no `round_order` |

## Elements

| Element | Status | Source |
|---|---|---|
| Site header, footer | approved (27 Nov, #362, #365), as 03 | none |
| Breadcrumb "Home › Competitions › Bundesliga › 2024/25", the last step as plain text | 03's approved crumb form; the season step is a **proposal** | none |
| Competition header: crest, h1 "Bundesliga 2024/25", "Germany", "Season 2024/25" | 03's approved header; the h1 naming the season is a **proposal** | `season_label` |
| No tab bar | **proposal**: 03's tabs (Overview, Matchdays, Rankings) are the current season's pages | – |
| Final table: #, team, P, W, D, L, Goals, GD, Points, each row linking to the team page | 03's approved Table form (Overview); "Final table" as its heading is a **proposal** | `mart_standings` 2024/25: `standing_rank`, `team_name`, `team_slug`, `played`, `wins`, `draws`, `losses`, `goals_scored`, `goals_conceded`, `goals_diff`, `points` |
| Matchdays: 34 rows "Matchday N" with the round's dates, each a link to its round page | the round page itself is approved (`14_spieltag_*` 0dc2b811 / b3ddfa17); this list is a **proposal**, in 03's `frow` row form (Season pulse rows) | `mart_competition_fixtures` 2024/25: `round_order`, min and max `fixture_date` |
| Title "Bundesliga 2024/25: final table and all matchdays" | **proposal for #357** | – |
| Meta description "Bundesliga 2024/25: the final table, with Bayern München champions on 82 points, and all 34 matchdays with their results." | **proposal for #357** | rank 1 of `a1` |
| Canonical `https://matchpivot.com/en/bundesliga/2024-25/`, BreadcrumbList JSON-LD with the 4 crumb steps | **proposal** (the CPO's SEO rules for the round page, applied here) | – |

## Link from the competition page (`03_wettbewerbsseite_klick.html` only, a click-through copy that is not in the repo)

| Element | Status |
|---|---|
| "Past seasons" at the end of the Overview tab, after its last block (Season pulse), before the footer: one line, the label followed by year links 2025/26 to 2017/18, newest first, the seasons with a final table in `mart_standings`. Each is an `<a href>`: 2024/25 opens `15_saisonarchiv.html`, the others carry `/en/bundesliga/YYYY-YY/`. The line wraps on phones | placement and form: the CPO's decision (approved in chat, 2026-12-11); the element stays a **proposal** in the mock |
| One style rule (`<style data-edit="proposal">`): each year link gets `min-height: 44px`. 03's stylesheet gives 44px only to row links and controls; the wrap comes from 03's `facts-line` | **proposal** |

`03_wettbewerbsseite_klick.html` is now sha256 `8067fa49c26030f1ccaaea3720cd9c74b9ff5d819c9afb97609f046c17d4efb0`. The other click copies were rebuilt and came out byte-identical. Checked: at 1024 one line (scroll width 1009); at 375 three lines and at 280 four (scroll widths 375 and 280); every link 44px tall; 0 console errors.

## In the mock only

- The round links carry the provisional address `/en/bundesliga/2024-25/matchday-N/`, which does not exist in the mock folder. Matchday 12 opens `14_spieltag_nachher.html` as a stand-in so the CPO can click through; that page shows 2026/27 data.
- The crests are 03's placeholder.

## Open points

1. **Round addresses in a past season:** the current round page's provisional address `/en/bundesliga/matches/matchday-N/` has no season in it. The mock uses `/en/bundesliga/2024-25/matchday-N/`.
2. **The relegation play-off** (2 matches, no round number in the mart) is not listed. Should it get a round page and a row?
3. **The 2016/17 season** has fixtures in the mart but no table in `mart_standings`, so it gets no archive row.
4. **Indexing line** for archive pages (#355).

## Browser check

| Width | `15_saisonarchiv.html` | `03_wettbewerbsseite_klick.html` |
|---|---|---|
| 1024 | Scroll width 1009, Inter loaded, one h1, no "·", 0 "#" links, 0 console errors. 18 table rows, 34 round rows, crumb "Home › Competitions › Bundesliga › 2024/25", no tab bar. "Matchday 12" opens `14_spieltag_nachher.html` | "Past seasons", 9 rows; "2024/25" opens `15_saisonarchiv.html` |
| 375 | Scroll width 375 | Scroll width 375 |
| 280 | Scroll width 280 (screenshot taken) | Scroll width 280 |
