# Players hub (#135): complete mock trace

Output: `design-mocks/approved/complete/players.html` (3,457,511 B). Assembled outside the repo; the builder is not committed.

Sources:
- N = `design-mocks/approved/players/players_hub_nation_review.html` (10 Nov nation pages, hash 9402d3c3).
- W = `players_hub_mock.html`, outside the repo (9 Nov final render).

The file keeps N's own frame and its two states. State 1 is the hub. State 2 is Spain's nation page, opened by the Spain heading or its "Show all 816" link. The page's "Players" breadcrumb link goes back to the hub. N's own render script switches the states, unchanged.

| block | source file | approval date | evidence |
|---|---|---|---|
| Site header (EN) | N `template#mk-header-en`, unchanged | 10 Nov | 1bc5c4ae: sent 08:59:30, "makes sense" 09:09:33; #135 note 2026-11-10T09:09:48Z |
| Hub: breadcrumb Home › Players, h1 "Players" | N `template#mk-hub-en`, unchanged | 10 Nov | as above |
| Hub: filter bar (position row All/Forwards/Midfielders/Defenders/Goalkeepers; region row All/Europe/South America/North & Central America/Africa/Asia/Oceania; narrow-screen selects) | N, unchanged | 10 Nov (rules 9 Nov) | as above; #135 description "Filters" (approved in chat 2026-11-09), "Yes, filter both" 4934698c 11:05:42 |
| Hub: **World's best** (eyebrow "World's best"; Forwards, Midfielders, Defenders, Goalkeepers; All view plus region views; 206 rows) | W, `section.tblock` copied byte for byte, inserted above Players by nation | 9 Nov | 4934698c: "ok, then the design is approved" 11:02:04, "World's best" 12:15:53, render regenerated 12:16:55, "go ahead" 12:28:11. Placement: N's review note "World's best, above Players by nation on the hub, is unchanged and left out"; #135 description "then two blocks: World's best ..., then Players by nation" |
| Hub: **Players by nation** (185 nation groups, regulars then 10 leading club players, "Show all {n}" link to the nation page, per-position counts) | N, unchanged | 10 Nov | 1bc5c4ae 09:09:33; #135 note 2026-11-10T09:09:48Z "Nation pages, approved in chat, 2026-11-10" |
| Hub: pinned "Show less" (sticky fold control) | N's inline CSS `.fold-in:checked ~ .fold-ctl`, unchanged | 9 Nov | #135 description "Lists" |
| Nation page (Spain): breadcrumb Home › Players › Spain, h1 "Spain", position filter, every player in the group's order | N `template#mk-nation-en`, unchanged | 10 Nov | #135 note 2026-11-10T09:09:48Z |
| Site footer (EN) | N `template#mk-footer-en`, unchanged | 10 Nov | 1bc5c4ae 09:09:33 |

Removed from N (not page content):
- The toolbar `div.mk-bar`: State buttons ("1 · Hub", "2 · Nation page: Spain"), Language buttons (EN/DE/FI) and the "outlined = not in the term list" key. Its CSS (6 rules) went with it.
- The review notes `details.mk-notes` ("Review notes (harness, not page content)") and their CSS (3 rules).
- The yellow review outlines: the CSS rules `.mk-new` and `.mk-new-sel`. The outlined words stay on the page. They are "{n} players" (710), "{n} player" (112), "Players by nation" and "No nation recorded".
- The `.mk-src` / `.mk-note` provenance CSS (7 rules). N has no such elements.
- The DE and FI templates (hub, nation page, header, footer).
- Kept: every script. The render script still queries `.mk-bar button`, which now matches nothing. Also kept: `.mk-link .chev`, the right-pointing chevron on the "Show all" link.

From W, not taken: the two `details.mk-src` provenance tables, W's own frame, and W's 9 Nov Players by nation block, which N supersedes.

## Open

1. **World's best lists are a stand-in, not the approved rule.**
   - W: "The seed does not exist yet, so the lists below still show the earlier this-season rule." That rule is regulars of the top 5 clubs in Europe's top 7 leagues, ordered by goals plus assists or ball actions.
   - #135 description: Ballon d'Or nominees (outfield) and Yashin Trophy nominees (goalkeepers), from seed #272, ordered by club in the Top clubs order.
   - Taken unchanged, as N's note says.
2. **World's best has a fold; the approved text says no fold.**
   - W: each list shows the top 10 with "Show all 20". There are 8 folds, on the All views and the Europe views.
   - #135 description: "every nominee of the position; no fold". 4934698c 12:11:56 says "every nominee shown, no 'Show all'".
   - Left as rendered.
3. **Only Spain's nation page exists.**
   - N's review note: "Only Spain's page is in this mock: the other nations' links lead nowhere here."
   - #135 note 2026-11-10 says each nation with more players gets its own page.
   - The other 184 nation headings and "Show all" links do nothing.
4. **English only.**
   - The DE and FI states of N were dropped with the language toggle.
   - BRIEF.md step 1 says English only. The coordinator's correction says to keep every state/level.
   - W is English only. A DE/FI World's best would exist only as names in #135: "Weltklasse" and "Maailman parhaat". Restoring DE/FI would need the World's best rows drawn in those languages.
5. **N's frame kept exactly, including its review-mock metadata.**
   - The `<title>` is "Players hub, nation page proposal (review mock)".
   - The description, og and twitter tags are the Teams page's ("All football teams", `/en/teams/`).
   - The header shows "Table" and "Statistics" as plain text.
   - None of this was changed.
6. **Later approved notes on #135, not applied.** The note of 2026-11-16T12:15:10Z: "Done on main: approved (approved_designs.yml) and built (2a76db55, 06640489). Closed after the open-issue audit, CPO approved in chat, 16 Nov 2026." It is a status note, with no design change.
7. **Not checked in a browser.** The Browser pane refused the local file. The checks were done on the text:
   - every script is identical to N's;
   - the hub template minus the inserted block is byte-identical to N's;
   - the nation template is byte-identical to N's;
   - no duplicate ids in the hub;
   - block order is World's best, then Players by nation.
   
   The hiding of World's best by filter relies on N's `mkHide`, which already handles `.tblock > .fxgroup[data-competition-slot]`. It was not run.
