# Rendered pages — metric short names, Deserved points table narrow form

- **Instrument:** this branch's Astro dev server (`npm run dev`, preview `v2`) on the committed sample, read through the page DOM in the Browser pane. Each page loaded in a same-origin iframe laid out as a phone (scrollbar width none, so the table is the viewport minus 32px), its width set per reading, then the `change` event `fitBlocks.mjs` listens to dispatched after `document.fonts.ready`. Inter loaded in every reading (`document.fonts.check("bold 11px Inter")`, no font face in error). No screenshot: the pane's screenshot does not work (CLAUDE.md, Frontend).
- **Page:** the Bundesliga competition page, `/en/bundesliga/`, `/de/bundesliga/`, `/fi/bundesliga/` (sample season 2026, 18 clubs in the Deserved points table).
- **Widths:** every 10px from 280 to 1280px, plus 375px, in EN, DE and FI: 306 readings.
- **Per reading:** the table is marked `fit-one` or `fit-two`; each head's text inside its cell (padding excluded, ±0.5px); every word of every head and club name on one line; every number inside its cell; each head's right edge against every number's right edge in its column; in `fit-two` every row's numbers below its name, in `fit-one` beside it; the table's `scrollWidth` within its `clientWidth`; the page's `scrollWidth` within its `clientWidth`; no `NaN` in the table's tracks.
- **Result:** 306 of 306 readings pass. Heads are 0px off their numbers at every width. Adjacent heads are at least 4px apart; "#" is at least 7.7px clear of the first head.
- **Forms:** narrow rows (`fit-two`, all four numbers across the second line) EN 280–570px, DE 280–610px, FI 280–570px; one-line rows (`fit-one`) above.
- **Tallest head, lines and head-row height:**

| Width | EN | DE | FI |
|---|---|---|---|
| 280 | 4/2/1/4, 64px | 5/2/1/4, 78px | 4/2/1/3, 64px |
| 320 | 3/2/1/3, 50px | 4/2/1/3, 64px | 3/2/1/2, 50px |
| 375 | 3/1/1/2, 50px | 3/2/1/2, 50px | 2/2/1/2, 37px |
| 1280 | 2/1/1/1, 37px | 2/1/1/1, 37px | 2/1/1/1, 37px |

  Lines per head: shots on target difference (with "per match"), deserved points, points, difference from deserved points.
- **Narrowest fit:** FI at 280px takes 247 of the table's 248px: the 1.5rem rank, then tracks 64.6 / 49.6 / 41.4 / 67.3px.
- **Script time:** one `change` pass, the whole page's fit included, takes at most 19ms, median 4ms.
- **Console:** no script error; the only errors are crest images the sample does not carry (404).
