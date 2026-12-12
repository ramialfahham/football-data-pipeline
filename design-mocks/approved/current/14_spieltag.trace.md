# 14 Round page, two states: trace

## Current state (CPO decision, approved in chat, 2026-12-11: the round page as before, matches only)

| File | sha256 | Content |
|---|---|---|
| `14_spieltag_vorher.html` | `0dc2b8114d67e44d4aa10ca0c2b15dcb563c6b6c9577836c481548c8213f1374` | restored byte-identical (built by a local builder that is not in the repo): breadcrumb, h1, tabs, step bar ‹ ›, Matchday 13 fixture rows with kick-off, each linking to its match page |
| `14_spieltag_nachher.html` | `b3ddfa1766afb12e96c43ef5760c743c34cc430b31023e8fb53d114298cd0311` | the c1b6aa20 version without the Matchday pulse (built by a local builder that is not in the repo): breadcrumb, h1, tabs, step bar ‹ ›, Matchday 12 result rows, each linking to its match page |

| Block | Status |
|---|---|
| Matchday pulse (after) | **removed**: the page shows only the round's matches |
| Venue, stand line, form, meetings, Top match, half-time, scorers, players board, table | **removed**: not in the restored pages |

Title, meta description, canonical and BreadcrumbList are those of the restored versions. Checked: after page at 1024 (scroll width 1009, one h1, 9 rows, 0 pulse rows), 375 and 280 fit, 0 console errors. The before page is the version checked before.

The sections below describe the block-list build and are kept for reference; the current files are the two above.


Files:
- `14_spieltag_vorher.html`: before the round, Bundesliga 2026/27 Matchday 13, the next unplayed round in prod.
- `14_spieltag_nachher.html`: after the round, Matchday 12, the latest fully played round.

Second build, on the block list the CPO picked (approved in chat, 2026-12-11): before blocks 1–6, after blocks 1–5, each result linking to its match page. Before-block 7 (attack vs defence) is left out. Everything not approved on another page is marked **proposal**.

- **Base:** `03_wettbewerbsseite.html` (current Competition mock), Matchdays tab. 03's frame and its stylesheet, which is main's shared stylesheet, are reused. Every block uses a form that stylesheet already has (row lines `.fxrow .resline`, stand line `.stand`, form pills `.pill`, result rows `.rmatch`, `.bsub` text, the `ctab` table and board, the `facts` rows, the `.topmatch` tag). There is no new CSS. 03's CSS shows a tab and a round through a checked radio, so each page keeps one hidden, checked `tab-matchdays` input and one hidden, checked `md-N` input.
- **Per-fixture details** sit inside the fixture row's `.sides` grid, the slot main uses for its own extra row lines. Main's kick-off script regroups the rows under day headings, so the details must move with their row.
- **Built by:** a local builder that is not in the repo, from the query results in `14_queries/`.
- **Data:** prod, read-only, Bundesliga (`BL1`) 2026/27. Every query was dry-run first and stays under 1 GB.

| Query | Mart | Bytes | Result |
|---|---|---|---|
| `q14a` rounds | `mart_competition_fixtures` | 3,795,148 | 34 rounds; 12 is the last played round, 13 the next |
| `q14b` / `q14c` rows | `mart_competition_fixtures` | 13,721,908 each | Matchday 12: 9 fixtures FT; Matchday 13: 9 NS |
| `r1` venue, half-time, goals, top match | `mart_competition_fixtures` | 22,241,219 | 18 fixtures |
| `r2` table position going in | `mart_fixture_standing_context` | 2,083,639 | 18 of 18 Matchday 13 sides, played 12 |
| `r3` past meetings | `mart_head_to_head` | 12,923,817 | 9 of 9 Matchday 13 pairs |
| `r4` goals, assists, cards per player | `mart_player_fixture_stats` | 268,840,614 | 63 Matchday 12 players with a goal, an assist or a card |
| `r5` table | `mart_standings` | 805,475 | 18 teams, all played 12 |
| `f1`–`f7` fill | as named in each file | 245,520 to 161,878,225 | the fill counts behind the block list |

## Blocks per state

| Block | Before (13) | After (12) | Status | Data source |
|---|---|---|---|---|
| Site header, footer | yes | yes | approved (27 Nov, #362 n4339643025; #365 n4340095298) | none |
| Breadcrumb "Home › Competitions › Bundesliga › Matchday N", all links | yes | yes | **proposal** (CPO's SEO rules of 11 Dec) | `round_order` |
| Competition header, h1 "Bundesliga Matchday N" | yes | yes | approved block (03); the h1 naming the round is a **proposal** | `round_order` |
| Tab bar as links, Matchdays marked | yes | yes | approved block (03) | none |
| Step bar "‹ Matchday N ›", ‹ › as `<a href>` | yes | yes | approved block (03 `mdnav`); the links are a **proposal** | `round_order` |
| 1 Fixtures by day, kick-off in the fan's zone | yes | – | approved (03 unplayed rows; kick-off #362) | `mart_competition_fixtures.kickoff_datetime`, `fixture_slug` |
| 1 Venue under each fixture | – | – | **removed: duplicate of the pre-match page** (06 header venue line) | – |
| 2 Table position, points, goal difference per team | – | – | **removed: duplicate of the pre-match page** (06 header stand line "#1 12 pts GD +7") | – |
| 3 Form pills per team | – | – | **removed: duplicate of the pre-match page** (06 Form comparison pills) | – |
| 4 Past meetings: all-time record and last meeting with competition and date | yes | – | **proposal**; 06 Head to head shows the last-5 sentence and a list of meetings, not the all-time record or this sentence | `mart_head_to_head` (`total_meetings`, `wins`, `draws`, `losses`, `last_meeting_*`, `recent_meetings[0].home_away`), 9/9 |
| 4 Past meetings: last-5 sentence | – | – | **removed: duplicate of the pre-match page** (06 Head to head, same sentence) | – |
| 5 "Top match" tag on the round's match that matters | yes | – | approved form (03 Matchdays rows, `span.topmatch`); 1 of 9, Werder Bremen v Bayer 04 Leverkusen | `mart_competition_fixtures.is_match_that_matters` |
| 6 Table going into the round | – | – | **table removed: duplicate of the competition Overview** (03 Overview Table) | – |
| 1 Results by day, winner in bold, each linking to its match page | – | yes | approved (03 played rows) | `mart_competition_fixtures.goals_home`, `goals_away`, `winner_team_sk`, `fixture_slug` |
| 1 Half-time score under each result | – | yes | **proposal** | `mart_competition_fixtures.halftime_home`, `halftime_away`, 9/9 |
| 2 Goals: running score, scorer, minute, own goal or penalty | – | – | **removed: duplicate of the played-match page** (07 Goals, same form) | – |
| 3 Players of the round: a "Goals plus assists" board of players with 2 or more | – | yes | board form approved (07 Match leaders, 03 boards); **proposal** here. 4 players: Schick 3, Futkeu 2, Pejčinović 2, Krattenmacher 2. The cut at 2 is mine: 17 players have 1 assist each, so a separate assists board would rank only ties | `mart_player_fixture_stats.goals_total`, `goals_assists` |
| 4 Matchday pulse: goals per match, home wins, biggest margin, most goals in a match, yellow cards | – | yes | the Season pulse form (03); **proposal** here. The yellow-cards row is new | computed in the mock from the 9 results and `mart_player_fixture_stats.cards_yellow` / `cards_red` (31 yellow, 0 red); no mart serves round facts |
| 5 Table after the round | – | – | **table removed: duplicate of the competition Overview** (03 Overview Table) | – |
| "All matchdays" list of every round | – | – | **removed: not approved** (CPO, 11 Dec); the ‹ › chain and the sitemap reach every round | – |
| Attack vs defence per fixture | – | – | left out: not on the list shown to the CPO | – |
| Title, meta description, canonical, BreadcrumbList JSON-LD | yes | yes | **proposal for #357** | see below |

Computed in the mock, where a build needs a mart field (`.claude/rules/site.md`: the page computes nothing):
- the running score per goal;
- the head-to-head sentence's leader;
- the board's cut at 2 and its ranks;
- the four pulse facts and the card totals.

Data checks:
- In each result, the goals array gives the final score (asserted in the builder).
- 24 player goals plus 3 own goals make 27.
- The table is the same in both states (all teams played 12), and it is true only while Matchday 12 is the latest played round.

## SEO rules (CPO, 11 Dec): how the mock meets them

1. **One address per round.** Each round's content is served only at its address, `/en/bundesliga/matches/matchday-N/` (provisional). The canonical points there (`https://matchpivot.com/…`, the approved domain, #365, approved in chat 2026-11-27, confirmed 2026-12-10). In `03_wettbewerbsseite_klick.html` the Matchdays tab is a link to the current round's page, and the Matchdays panel with every round is removed, so 03 holds no second copy.
2. **Real links only.** The breadcrumb, the tab bar, and the step bar's ‹ › arrows are all `<a href>`; the ‹ › chain from round to round plus the sitemap reaches every round. The only `<select>`s on the page are the gear menu's language, theme and time zone; they are settings, not navigation.
3. **Breadcrumb.** "Home › Competitions › Bundesliga › Matchday N" as links, plus a BreadcrumbList with the same four items and absolute URLs.
4. **Title, description, h1:**

| State | `<title>` | meta description | h1 |
|---|---|---|---|
| Before | Bundesliga Matchday 13 2026/27: fixtures and past meetings | Bundesliga Matchday 13, 2026/27: all 9 fixtures with kick-off times, 11–13 Dec 2026, and each pairing's record in past meetings. | Bundesliga Matchday 13 |
| After | Bundesliga Matchday 12 2026/27: results | Bundesliga Matchday 12, 2026/27: all 9 results from 4–6 Dec 2026. 27 goals; biggest win SV Elversberg 5–2 VfB Stuttgart. | Bundesliga Matchday 12 |

5. **Canonical** to the round's own address, in both states.

## SEO profile, #399's five points, as far as the evidence goes

| Point | Evidence | Source | Open |
|---|---|---|---|
| 1 Demand | No round query was measured. #399's keyword sample has no "matchday", "Spieltag" or "gameweek" keyword. Nearest measured demand is competition-level: UK "fa cup fixtures" 100k–1M, "fa cup results" 10k–100k; DE "2. bundesliga ergebnisse" 10k–100k. | #399 "Demand" and "Results: the fan's questions" (Keyword Planner, 2026-12-10, UK and DE) | Volume for round queries ("bundesliga spieltag 13", "premier league gameweek 13 fixtures") per country: a Keyword Planner run is needed |
| 2 Questions | UK competition ideas ask for fixtures, results, scores and "today" (58 % of 461 UK ideas are competition-class); "fa cup time table" 1k–10k, "fa cup next fixtures" 100–1k. DE asks for the table and results. | #399 "Results: the fan's questions (Discover)" | Whether fans ask by round number at all, per language |
| 3 Content | Before: 9 fixtures with kick-off, venue, table position, form and meetings per fixture, the Top match, the table. After: 9 results with half-time and scorers, Players of the round, Matchday pulse, the table. Measured only for Bundesliga 2026/27: 34 rounds, 12 played, 9 matches each. | the two queries above | Coverage per segment (other leagues, cups with named rounds where `round_order` is null, history seasons); a postponed match; two legs |
| 4 Own analysis | Nothing on these two pages is shown to be our own. The Matchday pulse reuses the Season pulse facts. #399 read competitors' league tables (kicker's includes a results matrix; FotMob a schedule tab), not their round pages. | #399 "Competitors" | kicker, FotMob, SofaScore and Flashscore round pages are unread |
| 5 Google | No sports rich result: `SportsEvent` needs a bookable event, premise 14; BreadcrumbList is supported. Results and scores are "Factual lookup", rated high AI-answer exposure. Title, description and h1 are proposals for #357. | #399 "Google and AI answers", premises 14 and 15 | AI Overview rate for round queries; the round page's indexing line (#355) |

## Open points for the CPO

1. **Address:** `/en/bundesliga/matches/matchday-N/` is provisional. Open: the round word per locale (and so `hreflang`, left out of this EN mock) and the slug of a named cup round.
2. **What `/en/bundesliga/matches/` becomes.** It is main's Matchdays tab address today. Under rule 1 it would be a second copy of the current round. #355 says an address never breaks, so does it redirect to the current round?
3. **Indexing line** (#355): from the first published fixture, or only once played?
4. **A postponed match:** the mart keeps it in its round. Does the before or after page list it with the new date, and when does the after state begin while it is unplayed?
5. **A two-legged cup round:** one page per round with both legs per tie, or a page per leg?
6. **Matchday pulse:** its name and the yellow-cards row are proposals; a build needs a mart for round facts.
7. **The before-state facts disappear after the round:** `mart_fixture_standing_context` and `mart_matchday_insights` keep upcoming fixtures only, so a played round page cannot keep its preview blocks.

## Browser check (re-issue 11 Dec: duplicates removed)

| Width | Before (13), sha256 `e6406cc473bd3f84d31b542ba6f35612a6d6808d7d77b17ed14bd858fc2ad746` | After (12), sha256 `6c9533280890fe4b1b3bbdbbb5bf81d3c64385ce67fc9a3ed2e3875a6159e90e` |
|---|---|---|
| 1024 | Scroll width 1009, Inter loaded, one h1, no "·", 0 "#" links, 0 console errors. 9 fixtures, 18 meeting lines, 1 Top match; sections: Schedule only | Scroll width 1009, one h1. 9 results, 9 half-time lines, 0 goal rows, board 4 players, pulse 5 rows; sections: Schedule, Players of the round, Matchday pulse |
| 375 | Scroll width 375 (screenshot taken) | Scroll width 375 |
| 280 | Scroll width 280 | Scroll width 280 |
