# Home (01): the approved mock

**File:** `01_startseite.html`, English, with prod values after the nightly build of 15 Dec 2026.
**Approved:** content and form, approved in chat, 2026-12-16. Design issue: #127.

## Where each value comes from

| Block | Table |
|---|---|
| Next matches | `mart_next_matchday`, `mart_competition_fixtures`, `mart_competition_index` |
| Top players | `mart_leaderboards`, `mart_home_rotation` |
| Top teams | `mart_team_leaderboards`, `mart_home_rotation`, `mart_competition_index` |

All 249 matches and all 56 board rows equal these tables as of 15 Dec 2026, 11:00 UTC: teams, crests,
kick-offs, order, "Top match", addresses, values, ranks.

## Which decision each form follows

| Part | Decision |
|---|---|
| Match row from 700 px | #172 note 4498416631 |
| Ad slot sizes | #383 note 4498417091 |
| Settings panel, player row, long lists, text styles | `docs/design/design_standard.md` |
| Intro sentences | `homeTopPlayersIntro`, `homeTopTeamsIntro` in `site_v2/src/i18n/strings.ts` |

## What the build does that the mock does not

- "Show all {n}" opens its list without JavaScript (#127, "No JavaScript needed for the fold").
- The eight board names lead to `#` in the mock; their target is open.
- The ad slots are empty boxes; the dashed outline is a mark of the mock.
