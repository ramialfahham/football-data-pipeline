# Review — claude/metric-short-names-56720f — 2026-12-01

rounds: 3

## bi-analyst-reviewer
VERDICT: PASS
findings:
- [nit] registry-measured-changed: docs/design/components.yml:271, docs/wireframes/block_standard.md:116 — the head cell's `measured` goes from `fits` to `whole-words`; `whole-words` compares the longest word with `clientWidth` (padding included) and does not measure "every word inside its column" or "right edge on its numbers' right edge".
- [nit] wording-approval-not-verifiable: site_v2/src/i18n/strings.ts:461, :914, :1373 — `pointsShort` is new wording; its approval is not visible from the diff. It displays nowhere.
- [nit] no-script-first-paint: site_v2/src/styles/system.css:863 — before the script runs, the base tracks need 262px against a 248px table at 280px; unchanged from main.
risks_checked:
- Removal of the narrow heads complete in all three languages; no reader left.
- Heads read the full catalogue name via metricLabel, a space before "per match".
- SHORT_TERMS holds only Points; metricShortLabel falls back to metricLabel; the text-parsing tests and gates do not read SHORT_TERMS as a second metric map; no part reads the short name.
- fit-two padding: first number column 0, the others 4px; nth-child indexes line up in head and rows; one-line rows keep 8px.
- Sizing in fitBlocks.mjs read against the narrow-form rule; fit-one/fit-two marked as for every table; the padding probe restores the classes.
- Rendered evidence (round 2): the branch's own dev server, 306 readings, Inter loaded; gaps and narrowest fit consistent with the CSS and the sizing loop.

## bi-analyst-reviewer, round 3 (change since the round-2 PASS)
VERDICT: PASS
findings:
- [nit] head-right-edge-not-in-registry-measure: docs/design/components.yml:271 — `measured: fits` tests the words inside the column; the right edge on the numbers is held by fitBlocks.mjs and measured in rendered_page_evidence.md only.
- [nit] canvas-ignores-tabular-nums: site_v2/src/lib/fitBlocks.mjs — numbers are measured on canvas without `tabular-nums`; a difference under 1px is absorbed by the rounding up and the cell's padding; no case in the 306 readings.
- [nit] comment-placement: site_v2/src/lib/fitBlocks.mjs:137-144 — the `wrapped` comment sits under the tracks block comment.
risks_checked:
- Baseline: `css_outside_system_css` for fitBlocks.mjs is 3; `cssText`, `whiteSpace` and the one `setProperty` in `setCols` are the three writes `check_page_css.py` counts.
- `setCols` is the only `--cols` write: one-line tracks before the name measure, then the chosen form's tracks; no write when the block is not the Deserved table.
- `headNeed`: greedy wrapping between words is monotonic in width and the candidates are every run of consecutive words, so the narrowest holding width is found; never narrower than the longest word; the `.hs` line is measured in its own font (11px/700, letter-spacing 0, no text-transform).
- Font loading: canvas measures after `fonts.ready` as the names and cards measures do; unchanged exposure from main.
- fit-two padding: head and row children line up by index; `.nmh` and the first number column 0, `:nth-child(n+4)` 4px, as the narrow form text in components.yml states.
- `lines()` lost its filter; its one caller passes none.

## closed
- missing-rendered-evidence (round 1, blocking): rendered_page_evidence.md measures this branch's dev server; PASS in round 2.
- registry-measured-changed: the head cell keeps `measured: fits`; `whole-words` read the approved #129 Overview mock's EN and FI head words as one word. The head-to-number alignment is held by fitBlocks.mjs and measured in rendered_page_evidence.md.
- wording-approval-not-verifiable: approved in chat, 1 Dec 2026; the MR head cites it.

## escalations
(none)
