# The block standard — the site's elements, their rules and their measurements

> The design chain's inventory of elements. **A page has no styling of its own; it composes
> elements from this table, and every element's CSS lives in `site_v2/src/styles/system.css` and
> nowhere else.** An element not listed here is a design decision: it is put to the CPO and
> rendered on every page it touches before it is ruled (#153). What a page SHOWS is the page's
> wireframe and its GitLab issue; what an element IS, and how it measures, is this file.
>
> The Elements table is generated from `docs/design/components.yml`, the component registry, by
> `scripts/check_component_registry.py --write`; the registry is edited, never the table.
> Two scripts read the two tables below and nothing else. `scripts/check_page_css.py` is the lint:
> a `<style>` block, a `style=` attribute or a mock's CSS string touching a Selector class fails.
> `scripts/check_design_inventory.py` is the measured check. It renders every built page and every
> page a `design-mocks/gen_*.py` writes, at 280, 320, 360, 375, 520, 700 and 1010px. A built page is
> rendered in EN, DE and FI, and a mock in EN and, with its FI switch, in FI. Every element is
> measured as its `Measured as` column says.
> `scripts/design_inventory.py` parses both tables and fails closed on a column, key, token or
> status it does not know.
>
> Both scripts also count the site's design gaps, and `tests/fixtures/design_inventory/baseline.json`
> pins each count. The lint counts CSS outside `system.css`, width rules, banned line-break
> properties and literal text. The measured check counts sideways scroll, overflowing text, split
> words, overlapping text, classes the component registry does not list and element misses. It also counts four
> coverage gaps: a built page no row owns, a generator that fails, a generator page no row names,
> and a language a mock does not carry. A count above its pin fails. The rendered counts depend on the
> font, so they are compared only on the platform the baseline names. Main, and a merge request that
> changes `site_v2/src/` or `docs/design/components.yml`, render every width against `baseline.json`;
> any other merge request renders the narrowest and the widest width in EN and DE against
> `baseline_quick.json`. Text overflows when it runs
> more than 1px past its box. Two lines overlap when they still cross with a fifth of each line's
> height trimmed at the top and the bottom.

## How to read a row

- **Selector** — the CSS the element is found by, on the built pages and in the design mocks alike.
  The class names in it are the lint's guarded set.
- **Rule** — the ruling in words.
- **Measured as** — the assertions, `;`-separated: `font-size=13px` (a computed style);
  `gap(next)=14px` (this box's bottom to the next sibling's first line — its box top plus every
  padding and border down to its first text or image, so a padded date heading or fact row opening
  a block is caught); `gap(prev)=34px` (the previous sibling's box bottom to this element's box top);
  `left-edge=section` (starts where its section starts); `stripe=ink@5% from 2` (row 2, 4, …
  tinted, the rest plain); `tracks=head` (a row's grid tracks equal its table head's);
  `hover(background-color)=ink@11%` and `press(background-color)=sunk` (the pointer resting on,
  or pressing, the first visible match); `fits` (no sideways overflow); `one-line`; `visible=1`;
  `min-box=34px`. Colours are tokens read from the page (`ink`, `muted`, `accent`, `sunk`,
  `pill-ink`, …), `transparent`, or `token@pct` for a tint. Tolerances: ±0.5px on a style, ±1px on a gap, ±1/255 a colour channel.
  An assertion ending in `[>=1010px]` or `[<1010px]` is measured only at those widths, for an
  element the stylesheet shows from one width on.
- **Status** — `ruled`: the check fails on a miss. `proposed`: measured and reported, never fails.
- **Ruled on** — the issue (and date where it matters) that fixed the rule.

## Elements

| Element | Selector | Rule | Measured as | Status | Ruled on |
|---|---|---|---|---|---|
| Page shell parts | `.legacy-width, .mp` | the page shell's other parts: registered, no text of their own |  | ruled | the component registry |
| Search field | `.header-actions .searchbox` | the header's search field, 248px wide and 38px high, with its placeholder on one line. It stands in the row from 520px, where it replaces the search button | `visible=1 [>=520px]; visible=0 [<520px]; one-line; fits` | ruled | `09_chrome.md` (the search field) |
| Search button | `.iconbtn.search-m` | the header's icon-only search button below 520px; gone from 520px | `visible=1 [<520px]; visible=0 [>=520px]; min-box=34px` | ruled | `09_chrome.md` (phone: the search icon) |
| Header row | `.header-in` | the header's logo, menu and controls fit its row; the menu stands in the row when it fits there, otherwise the menu button | `fits` | ruled | the narrow-screen fix |
| Site header logo | `.site-header .brand` | the header's logo: the mark and "match" in the ink colour, "Pivot" in the logo green. It is one link to the home page of the page's language, with a 44px tap area. On a narrow screen it scales down so the whole logo fits beside the buttons | `color=ink; min-box=44px; fits` | ruled | the logo design |
| Header icon button | `.header-actions .iconbtn` | the header's search, settings and menu buttons, 38px high like the search field, each with a 44px tap area. Where they do not fit beside the logo they narrow to 34px | `min-box=34px` | ruled | the header design |
| Site header parts | `.site-header, .logo, .pv, .drawer, .hamburger, .gearbtn, .gwrap, .gpanel, .gset, .sph, .ico, .site-header .on` | the site header's other parts: registered, no text of their own |  | ruled | the component registry |
| Site footer meta | `.fmeta` | the site footer's meta, in the 13-400-muted text style | `font-size=13px; font-weight=400; color=muted` | ruled | the component registry |
| Site footer imprint | `.imp` | the site footer's imprint, in the 13-400-muted text style | `font-size=13px; font-weight=400; color=muted` | ruled | the component registry |
| Site footer logo | `.site-footer .brand` | the footer's logo: the header's logo at its smaller size, in the same colours. It is one link to the home page of the page's language, with a 44px tap area | `color=ink; min-box=44px; fits` | ruled | the logo design |
| Site footer parts | `.site-footer, .flinks` | the site footer's other parts: registered, no text of their own |  | ruled | the component registry |
| Navigation link | `nav.trail a.lnk` | a link known by its place: the logo, the menu, search, the breadcrumb, the tabs, the picker and the filters. A breadcrumb level has a 44px touch area | `min-box=44px` | ruled | the match page review |
| Breadcrumb current page | `.crumb .here` | the page you are on differs from the links at rest by colour: the current page ink, the links muted, both regular | `color=ink; font-weight=400` | proposed | put to the CPO on the #153 MR; measured, never fails, until ruled |
| Breadcrumb separator | `.sep` | the breadcrumb's separator, in the 13-400-muted text style, never broken | `font-size=13px; font-weight=400; color=muted; one-line; fits` | ruled | the component registry |
| Breadcrumb parts | `.lvl, .far` | the breadcrumb's other parts: registered, no text of their own |  | ruled | the component registry |
| Facts line | `.facts-line` | the facts of one line. Each fact is one unbreakable unit. The units sit in one wrapping line with a 12px gap and no glyph. On a narrow screen a whole unit moves to the next line. A unit wider than the line takes a line of its own and breaks between words | `fits` | ruled | the separator rule |
| Page heading | `.crumb + h1` | a menu page's heading under its breadcrumb, the menu item's word, in the page title style: 30px bold ink, 20px below 700px | `font-size=30px [>=700px]; font-size=20px [<700px]; font-weight=700; color=ink` | ruled | #130; the design standard |
| Entity header parts | `.thead, .tid` | the entity header's other parts: registered, no text of their own |  | ruled | the component registry |
| Tab bar | `nav.tabs` | the tabs share the row equally and fit in one row at 375px in EN, DE and FI, no sideways scrolling; a label that needs more than its share takes it | `fits` | ruled | #129 header |
| Tab | `nav.tabs .tab` | one line each, never wrapped, in the Control style, 13px bold; the tab you are on ink with the 2px line, every other tab ink-2 | `one-line` | ruled | #129 header; #230 |
| Tab bar parts | `.comp-tabs, .tab-in` | the tab bar's other parts: registered, no text of their own |  | ruled | the component registry |
| Block | `section` | 36px above each block; every content block has a name; a block with nothing to show is absent | `margin-top=36px` | ruled | #129 binding rules |
| Block heading | `.sechead .eyebrow` | the block's name in the Block heading style: 20px bold ink, 17px below 700px, over a 2px line | `font-size=20px [>=700px]; font-size=17px [<700px]; font-weight=700; text-transform=none; color=ink` | ruled | #230 |
| Block heading gap | `.sechead` | the block owns the space between its parts: 12px between every two of them, the name's rule and the explainer included; no part brings margin of its own, and a list opening the block carries no top padding; the name starts at the block's left edge | `gap(next)=12px; left-edge=section` | ruled | #129 binding rules; #127 correction 3; the design standard |
| Block explainer | `.bsub` | the one sentence under a block name, 13px muted | `font-size=13px; color=muted` | ruled | #129 Deserved points |
| Tab explainer | `.bsub.tab-intro` | a tab's opening sentence under the tab bar, in the block explainer's style: 13px muted | `font-size=13px; color=muted` | ruled | the Team page review |
| Group spacing | `.fxgroup + .fxgroup:not([data-matchday] .fxgroup:not(.fxgroup:not([hidden]) ~ .fxgroup))` | 36px from one group's last row to the next group's heading. A Matches day's first shown group is its first group | `gap(prev)=36px` | ruled | #50; the design standard |
| Competition group head | `.fxgroup:not(.rkgroup) > .gh` | the level-1 heading over a competition's match rows: crest, name and chevron when it links, name and count on an index page; the Group heading style, a 1px line under it, 36px above the group; on Home, inside the Next matches block, it keeps its line | `border-bottom-width=1px; left-edge=section` | ruled | #50; #129; 2026-09-17 ("Home with line"); #230 |
| Competition group name | `.fxgroup:not(.rkgroup) > .gh .nm` | the Group heading style: 17px bold ink, 15px below 700px | `font-size=17px [>=700px]; font-size=15px [<700px]; font-weight=700; color=ink` | ruled | #50; #230 |
| Group count | `.fxgroup > .gh .cnt` | the team count at the right of a group head: 13px muted | `font-size=13px; font-weight=400; color=muted` | ruled | the Teams page review |
| Metric group heading | `.rkgroup > .gh` | the level-1 heading over a metric group's boards or rows: the competition group head, its 1px line under it; 12px to what follows | `border-bottom-width=1px; gap(next)=12px; left-edge=section` | ruled | #129 Rankings; #230 |
| Metric group name | `.rkgroup > .gh .nm` | the Group heading style, a clear step over the 14px board names | `font-size=17px [>=700px]; font-size=15px [<700px]; font-weight=700; color=ink` | ruled | #129 Rankings; #230 |
| Date heading | `.fxgroup .dh` | the date once per day, over its rows, in the Small heading style: 12px bold capitals, muted | `font-size=12px; font-weight=700; text-transform=uppercase; color=muted` | ruled | #127 (2026-09-14); #50; the design standard |
| Match row name | `.fxrow .side .nm` | a club's name, 15px ink, wraps and never truncates | `font-size=15px; color=ink; white-space=normal` | ruled | #50 |
| Match row kick-off | `.fxrow .when .t` | the kick-off in the fan's time zone, 15px bold ink, on one line inside its column; "TBC" when no time | `font-size=15px; font-weight=700; color=ink; one-line; fits` | ruled | #50; #129 Matchdays; #146; the component registry |
| Match row zone | `.fxrow .when .rowtz` | the label of the fan's time zone under the kick-off, on every unplayed row, in the Caption style: 12px muted | `font-size=12px; color=muted` | ruled | #50; #146 |
| Match row score | `.fxrow .side .g.winner` | a played row is the row plus the score; the winner by weight, never hue | `font-weight=700; color=ink` | ruled | #50; #129 Matchdays |
| Match row shoot-out line | `.fxrow .resline` | a match decided on penalties shows the shoot-out where the score stands, the side that went through by weight. Under the sides, at the names' edge, the score before the shoot-out, its numbers bold, with the score after 90 minutes and at half-time in brackets where the data holds them, as one unit; the penalties marker under the shoot-out, flush with its right edge | `font-size=13px; color=muted` | ruled | #178 |
| Match row penalties marker | `.fxrow .resline .pk` | the match row's penalties marker, in the 13-400-muted text style, never broken | `font-size=13px; font-weight=400; color=muted; one-line; fits` | ruled | the component registry |
| Match row parts | `.sides, .played` | the match row's other parts: registered, no text of their own |  | ruled | the component registry |
| Table head | `.ctab-head` | the head row with the column labels (or, on a board, the board's name); its 1px rule is the table's only line; it starts at the block's left edge | `border-bottom-width=1px; left-edge=section` | ruled | #129 Table; 2026-09-17 ("head only") |
| Table head label | `.ctab:not(.heads-step) .ctab-head .h:not(.rk)` | the Label style: 12px bold muted. It keeps the label's own case, since capitals overflow the number columns at 280px. It steps down to 11px only where 12px leaves a head's longest word outside its column or the head row outside the table | `font-size=12px; font-weight=700; color=muted` | ruled | #129 Table; the design standard |
| Table head label stepped down | `.ctab.heads-step .ctab-head .h:not(.rk)` | a table whose 12px head labels leave a longest word outside its column or the head row outside the table: every head label at 11px bold muted, each word whole | `font-size=11px; font-weight=700; color=muted` | ruled | #230 |
| Table parts | `.ctab, .ctab.heads-step` | the table's other parts: registered, no text of their own |  | ruled | the component registry |
| Table row | `.ctab-row` | a 1px line between rows, no stripe; the row's tracks are the head's (one fixed track list per table kind) | `stripe=transparent from 1; tracks=head` | ruled | #129 Table; the design standard |
| Table name cell | `.ctab .tm .nm` | 15px ink, wraps and never truncates | `font-size=15px; font-weight=400; color=ink; white-space=normal` | ruled | #129 Table; the design standard |
| Table sub-line | `.ctab .tm .sub` | the line under a row's name (a player's club, a value's unit), in the Caption style, 12px muted | `font-size=12px; color=muted` | ruled | #129 Rankings; the design standard |
| Table narrow row | `.ctab.fit-two .ctab-row` | a table row that no longer fits on one line takes two lines: rank, crest and name, then the numbers under their column heads. Nothing is dropped. A row that fits keeps one line | `tracks=head` | ruled | the narrow-screen fix |
| Ordered-by number | `.ctab .n.pts` | the number a table is ordered by, in the Number style: bold 15px ink, everywhere | `font-size=15px; font-weight=700; color=ink` | ruled | #129 binding rules; #230 |
| Board name | `.ctab.rkt .ctab-head .nmh .bt .nm` | a board is a single-value table; its name sits in the head row with the chevron, in the Sub-heading style: 14px bold ink, not capitals, at the block's left edge | `font-size=14px; font-weight=700; color=ink; text-transform=none` | ruled | #129 board rules; #127 correction 1; the design standard |
| Board name cell | `.ctab.rkt .ctab-head .nmh` | at the block's left edge | `left-edge=section` | ruled | #127 correction 3 |
| Board spacing | `.board + .board` | 24px between boards | `gap(prev)=24px` | ruled | #40, #41 (the shipped board); the design standard |
| Board parts | `.bt, .board .ent .sub` | the board's other parts: registered, no text of their own |  | ruled | the component registry |
| Board name over two columns | `.board > .bt` | the name of a board in two team columns: the board name's style, 14px bold ink, 8px over the column heads | `font-size=14px; font-weight=700; color=ink; text-transform=none; left-edge=section` | ruled | the match page review; the design standard |
| Board over two columns parts | `.board` | the board over two columns's other parts: registered, no text of their own |  | ruled | the component registry |
| Table group heading | `.ctab-section > .gh` | the heading over one table of a group stage ("Group A"): the Sub-heading style, 14px bold. It has no line of its own; the table head's rule is under it | `border-bottom-width=0px; left-edge=section` | ruled | #129 Table; the design standard |
| Table group name | `.ctab-section > .gh .nm` | the Sub-heading style, 14px bold ink | `font-size=14px; font-weight=700; color=ink` | ruled | #129 Table; #230 |
| Standings table goal difference | `.ctab .n.gd` | the standings table's goal difference, in the 13-400-muted text style, never broken | `font-size=13px; font-weight=400; color=muted; one-line; fits` | ruled | the component registry |
| Standings table wdl head | `.ctab-head .h.wdl` | the standings table's wdl head, in the 12-700-muted text style, never broken | `font-size=12px; font-weight=700; color=muted; one-line; fits` | ruled | the component registry |
| Standings table wdl | `.ctab .n.wdl` | the standings table's wdl, in the 13-400-muted text style, never broken | `font-size=13px; font-weight=400; color=muted; one-line; fits` | ruled | the component registry |
| Deserved points table shots head | `.ctab:not(.heads-step) .ctab-head .hs` | the deserved points table's shots head, in the 12-700-muted text style | `font-size=12px; font-weight=700; color=muted` | ruled | the component registry |
| Deserved points head cell | `.ctab.dpt .ctab-head .h` | a head holds its metric's full name from the catalogue, breaks only between words, keeps every word inside its column and its right edge on its numbers' right edge | `fits` | ruled | the metric short-name review |
| Deserved points table parts | `.dpt` | the deserved points table's other parts: registered, no text of their own |  | ruled | the component registry |
| Trend | `.ctab.yoyt .n.tr` | ▲ in the accent when this season is better, ▼ in the loss red when worse, "–" when the shown values are equal; empty when either season has no value | `font-size=13px` | ruled | the Team page review |
| Last-season table parts | `.yoy-list` | the last-season table's other parts: registered, no text of their own |  | ruled | the component registry |
| Fact row label | `.frow .fl` | label, 15px ink regular | `font-size=15px; color=ink; font-weight=400` | ruled | #129 the fact row; the design standard |
| Fact row value | `.frow .fvv b` | the value in the Number style, bold 15px ink — the number the row is about; right-aligned at every width | `font-size=15px; font-weight=700; color=ink` | ruled | #129 binding rules, Block 3; #230 |
| Fact row context | `.frow .sub` | the context under the value, in the Caption style, 12px muted, 2px under it | `font-size=12px; color=muted` | ruled | #129 the fact row; the design standard |
| Fact row block | `.frow` | a block of fact rows keeps label and value side by side while its longest row fits on one line; below that, every row puts its value under its label, 2px apart, the value still right-aligned | `fits` | ruled | the narrow-screen fix; the design standard |
| Fact row parts | `.facts, .fv` | the fact row's other parts: registered, no text of their own |  | ruled | the component registry |
| Chevron heading link | `a.cnm` | a heading that leads somewhere carries a chevron at rest and is never underlined | `text-decoration-line=none` | ruled | #52; #129 binding rules |
| Chevron | `a.cnm .chev` | 15px, muted at rest | `color=muted` | ruled | #52 |
| Header team link | `.mast a.team` | a team in the match header leads to its team page: one link with the chevron at rest, never underlined; its name and chevron inside its box | `text-decoration-line=none; fits` | ruled | the match page review; the narrow-screen fix |
| Match header competition head | `.mast .mcomp > .gh` | the competition group head opening the match header: a heading link to the competition's page, the 1px line under it | `border-bottom-width=1px` | ruled | the match page review; #230 |
| Match header competition name | `.mast .mcomp > .gh .nm` | the Group heading style: 17px bold ink, 15px below 700px | `font-size=17px [>=700px]; font-size=15px [<700px]; font-weight=700; color=ink` | ruled | #230 |
| Match header score | `.mast .vs.score` | a played match's final score where "vs" stands, regular weight, ink; from 700px only, below which each team's goals close its line | `font-weight=400; color=ink` | ruled | the played match page review |
| Match header winner | `.mast .winner` | the winning side's goals by weight, never by hue | `font-weight=700` | ruled | the played match page review |
| Match header team goals | `.mast .team .sg` | under 700px a team's goals close its line, 20px ink like the team's name, the winner's bold | `font-size=20px; color=ink` | ruled | the played match page review; the design standard |
| Match header result line | `.mast .resline` | the line under the score, 13px muted: after penalties the score after extra time, its numbers bold; on an award, how it came about | `font-size=13px; color=muted` | ruled | the played match page review |
| Match header status word | `.mast .status-word` | the match header's status word, in the 12-700-muted-caps text style | `font-size=12px; font-weight=700; color=muted; text-transform=uppercase` | ruled | the component registry |
| Match header kick off | `.mast .kick` | the match header's kick off, in the 13-400-muted text style | `font-size=13px; font-weight=400; color=muted` | ruled | the component registry |
| Match header dash | `.mast .dash` | the match header's dash, in the 30-400-muted text style, never broken | `font-size=30px; font-weight=400; color=muted; one-line; fits` | ruled | the component registry |
| Match header parts | `.vh, .played` | the match header's other parts: registered, no text of their own |  | ruled | the component registry |
| List row | `.lrow` | one row of a list, a 1px line between rows, nothing cut off; a crest or photo 8px from its name; 8px above and below a one-line row, 12px a two-line row. Its name is 15px, a position or club under it 12px muted, a meta line 13px muted, its numbers 15px bold | `fits` | ruled | the match page review; the design standard |
| Row list parts | `.rlist, .rlist.pm` | the row list's other parts: registered, no text of their own |  | ruled | the component registry |
| Result row | `.resrow` | result chip / score / opponent (crest, name, home or away) / competition / date on one line where every row of its list fits; otherwise the first line holds chip / score / crest / opponent. Under the opponent come home or away / competition / date, whose facts wrap as whole words | `fits` | ruled | the match page review; the phone review |
| Result row score | `.resrow .rscore` | the score from the row's side, 15px bold ink | `font-size=15px; font-weight=700; color=ink` | ruled | the match page review |
| Result row name | `.resrow .ropp` | the club, 15px ink, wrapping, never cut off | `font-size=15px; color=ink; white-space=normal` | ruled | the match page review |
| Result row meta | `.resrow:not(.goal) .rmeta` | the competition's name and the date, after home or away when a result row takes two lines, 13px muted; each fact is one unit of a facts line | `font-size=13px; color=muted` | ruled | the match page review; the component registry |
| Meeting row | `.resrow.meet` | a meeting of the two teams: the result row without its chip. The score is in the match's order, the home side first, the date with its year. On one line where every meeting of its list fits; otherwise the score, the home name, the away name, one line each, then the competition and date | `fits` | ruled | the match page review |
| Goal row | `.resrow.goal` | a goal: the score after it, then the scorer with the crest of the side it counts for. The second line holds the minute with the assist, own goal or penalty. Without minutes the row has no score | `fits` | ruled | the played match page review |
| Goal row meta | `.resrow.goal .rmeta` | the goal's minute and its assist, own goal or penalty, in a list row's second-line style: 13px muted | `font-size=13px; color=muted` | ruled | the played match page review; the design standard |
| Result row club name | `.club` | a club's name in a row wraps between words. A hyphen-joined word stays whole on its line and breaks at its hyphens only where it is wider than the line | `fits` | ruled | the narrow-screen fix |
| Result row home away | `.resrow .ha` | the result row's home away, in the 12-400-muted text style, never broken | `font-size=12px; font-weight=400; color=muted; one-line; fits` | ruled | the component registry |
| Result row home or away line | `.resrow .rha` | home or away opening the second line in the two-line form, 13px muted, never split | `font-size=13px; color=muted` | ruled | the phone review |
| Result row penalties marker | `.resrow .pk` | a match decided on penalties shows the shoot-out as its score, from the row's side or in the match's order on a meeting, and the penalties marker under it, flush with the score's right edge | `font-size=13px; color=muted; one-line` | ruled | #178 |
| Result row score before the shoot-out | `.resrow .rpen` | the score before the shoot-out, its numbers bold, the first fact after home or away, one unit | `font-size=13px; color=muted; one-line` | ruled | #178 |
| Result row parts | `.rm-c, .rm-p, .scorer, .meet-dash` | the result row's other parts: registered, no text of their own |  | ruled | the component registry |
| Result chip | `.resrow .pill` | one match's W, D or L from a team's side, in the page's language, on the result colour; a match decided on penalties is W for the side that went through and L for the other. It is 11px bold with 4px corners and one fixed width, the same chip in every list | `font-size=11px; font-weight=700; color=pill-ink` | ruled | the match page review; the design standard |
| Result chip count chip | `.cchip .pill` | the result chip's count chip, in the 11-700-pill-ink-caps text style, never broken | `font-size=11px; font-weight=700; color=pill-ink; text-transform=uppercase; one-line; fits` | ruled | the component registry |
| Status tag | `.stag` | a match not played says why: Postponed, Abandoned, Cancelled or Awaiting result. It stands where the score or kick-off would. On a narrow row it takes the row tag's own line | `font-size=11px; font-weight=700; text-transform=uppercase; background-color=accent; color=pill-ink` | ruled | the status display approval; the design standard |
| Form parts | `.pill.W, .pill.D, .pill.L` | the form's other parts: registered, no text of their own |  | ruled | the component registry |
| Player row | `.plrow` | photo / name over position / the numbers, or a board's value alone, on the right at every width; two lines below 375px when the row is short of room; under 280px the name takes the whole line and the position shares the second line with the numbers; on a line-up, the minutes played | `fits` | ruled | the match page review; the component registry |
| Player row name | `.plrow .pname .nm` | 15px regular ink, wrapping, never cut off | `font-size=15px; font-weight=400; color=ink; white-space=normal` | ruled | the match page review |
| Player row position | `.plrow .pname .ps` | 12px muted. On a line-up the substitution follows as a unit in the same line. It is the minute a starter went off, or a substitute came on and for whom | `font-size=12px; color=muted` | ruled | the match page review |
| Player row number | `.plrow .pstat b` | 15px bold ink | `font-size=15px; font-weight=700; color=ink` | ruled | the match page review |
| Player row parts | `.pphoto` | the player row's other parts: registered, no text of their own |  | ruled | the component registry |
| Column head | `.rcol .colhead` | a list column's name in the Column head style, 13px bold muted; one fact may follow on a second 13px muted line (a team's formation); a second head inside the column opens its second list, 12px under the first | `font-size=13px; font-weight=700; text-transform=none; color=muted` | ruled | the played match page review; #230 |
| Two columns formation | `.rcol .colhead .formation` | the two columns's formation, in the 13-400-muted text style | `font-size=13px; font-weight=400; color=muted` | ruled | the component registry |
| Two columns parts | `.rsplit, .sheets, .off` | the two columns's other parts: registered, no text of their own |  | ruled | the component registry |
| Competition row | `.lrow.tc` | one competition of a team's season: crest, name and a muted note, with the standing or the cup's outcome on the right. A table's row adds the W, D and L counts, each the result chip and its count, then goals and points below. Narrow, the standing opens the second line | `fits` | ruled | the Team page review; the design standard |
| Competition row name | `.tc .tc-name` | 15px ink; the note under it 12px muted | `font-size=15px; font-weight=400; color=ink` | ruled | the Team page review; the design standard |
| Competition row parts | `.cchip` | the competition row's other parts: registered, no text of their own |  | ruled | the component registry |
| Squad grid | `.sqgrid` | the squad's player rows in two columns where each keeps 280px, otherwise one | `fits` | ruled | the Team page review |
| Strip plot row | `.rs-row` | a metric's name, the compared set's values with every mark, the median ticked with its value, and the rank over the value; drawn by `ui/StripPlot.astro` | `fits` | ruled | the Team page review |
| Strip plot value | `.rs-val` | the rank over its value; drawn by `ui/StripPlot.astro` | `font-size=15px; font-weight=700; color=ink` | ruled | the Team page review |
| Strip plot band | `.rs-row .rs-band` | a strip plot row's strip: its line with every team's mark on it | `fits` | ruled | the chart theme |
| Strip plot parts | `.rs-plot, .rs-peers, .rs-tick, .rs-tick-value, .rs-tick-key, .cmp-panels, .cmp-p` | the strip plot's other parts: registered, no text of their own |  | ruled | the component registry |
| Card parts | `.kpis, .kpi-row, .kpi, .kpi-in, .kpi-v, .kpi-t, .kpi-l, .kpis.narrow, .kpis.tight` | the card's other parts: registered, no text of their own |  | ruled | the component registry |
| Scatter plot | `.dp-chart` | each team's shots on target difference per match against its points, with the deserved points line; drawn by `team/TeamDeserved.astro` | `fits` | ruled | the Team page review |
| Comparison element | `.cmp` | two teams' numbers on one metric list: each metric's name start-aligned on its own line, then the two values with the bar between them; drawn by `fixture/MetricComparison.astro` | `fits` | ruled | the played match page review; the design standard |
| Comparison team name | `.cmp .formhead .h` | each team's name over its column, in the Column head style | `font-size=13px; font-weight=700; color=muted` | ruled | #230 |
| Comparison parts | `.cmp .cmp-team, .cmp-home, .cmp-away, .cmp-row, .cmp-val, .cmp-mid, .cmp-label` | the comparison element's parts, drawn by `fixture/MetricComparison.astro` and `fixture/MetricRow.astro` | `fits` | ruled | the match page review |
| Switched-off row | `.nonkey` | a row or group heading that Show all metrics hides while off | `fits` | ruled | the match page review |
| Comparison better value | `.cmp-val.chart-better` | the better team's value | `color=accent` | ruled | the match page review |
| Comparison better bar | `.cmp .chart-bar > .chart-better > span` | the better team's bar | `background-color=accent` | ruled | the match page review |
| Metric switch | `.tsw-lbl` | "Show all metrics" at the top right of a metric comparison: off by default, the key metrics only; on, every metric in its place, the order never changing; a group heading with no key row hidden while off; the track neutral grey when on | `font-size=13px; font-weight=700; color=ink-2` | ruled | the match page review; #230 |
| Chart | `.chart, .chart .chart-wide, .chart .chart-narrow` | every chart's box. Under 480px every chart takes its narrow form. The look is in `system.css` (Charts), the layout numbers in `lib/chartTheme.ts` | `fits` | ruled | the chart theme |
| Chart legend | `.chart-legend .chart-key` | above its chart, one key per mark: the mark, then its name; drawn by `ui/ChartLegend.astro` | `font-size=12px; color=muted` | ruled | the chart theme |
| Chart axis | `.chart-axis` | an axis line and its outward ticks; a strip plot's line | `fits` | ruled | the chart theme |
| Chart tick label | `.chart-tick` | a tick label and an axis title's second line, in the Caption size | `font-size=12px` | ruled | the chart theme |
| Chart note | `.chart-note` | an axis title and the label of the team's difference | `font-size=12px` | ruled | the chart theme |
| Chart label | `.chart-label` | the team's name beside its mark | `font-size=12px` | ruled | the chart theme |
| Chart name | `.chart-name` | a metric's name in a strip plot or a comparison, in the Text style, start-aligned | `font-size=15px; font-weight=400; color=ink` | ruled | the chart theme; #230 |
| Chart mark | `.chart-dot, .chart-dot.chart-me` | every other team's mark and the team's mark, the same in every chart and its legend | `fits` | ruled | the chart theme |
| Chart bar | `.chart-bar, .chart-bar > .chart-better` | two bars meeting at the centre, each its value's share of the larger | `fits` | ruled | the chart theme |
| Chart line | `.chart-line, .chart-ref, .chart-gap` | a reference line the values are read against, and the dotted line of the team's distance from it | `fits` | ruled | the chart theme |
| Chart parts | `.chart-dot:not(.chart-me), .chart-dot.chart-me` | the chart's other parts: registered, no text of their own |  | ruled | the component registry |
| Schedule block | `.md > section` | the Matchdays tab's only block, under its round's picker line: its name, then the date heading per day and the match rows; one round's block on screen at a time, no script | `visible=1; margin-top=36px` | ruled | #129 Matchdays |
| Matchday picker | `.mdnav .mdstep` | its own full-width line under the tab bar: ‹ Matchday N › with the Next tag, the arrows pinned to the edges, the title centred, a 1px line under; where the title and the Next tag do not fit on one line, the tag takes its own line under the title; one matchday on screen at a time; no script | `visible=1; border-bottom-width=1px` | ruled | #129 Matchdays; #230 |
| Picker title | `.mdstep .mdtitle .num` | the Sub-heading style, 14px bold ink | `font-size=14px; font-weight=700; text-transform=none; color=ink` | ruled | #129 Matchdays; #230 |
| Picker arrow | `.mdstep .step` | a 34px target at each edge | `min-box=34px` | ruled | #129 Matchdays |
| Empty day caption | `[data-matchday-empty]` | a Matches day with no match in the fan's time zone says so in one line, 13px muted | `font-size=13px; color=muted` | ruled | the header design |
| Matchday picker parts | `.md-in, .next` | the matchday picker's other parts: registered, no text of their own |  | ruled | the component registry |
| Filter row | `.seg` | one segmented control per filter: a sunk ground with 8px corners holding its buttons edge to edge, without inner padding. A long list takes its dropdown | `background-color=sunk` | ruled | the Filter bar design; the design standard |
| Filter button | `.seg .seg-btn` | 13px bold, each on one line; the chosen one ink on the surface, the others ink-2 | `font-size=13px; font-weight=700; one-line` | ruled | the Filter bar design; the design standard |
| Filter button tap area | `.fbar .seg-btn` | a tap area at least 44px high and wide, the button never narrower than its text | `min-box=44px` | ruled | the narrow-screen fix |
| Filter bar | `.fbar` | the buttons while each row of them fits on one line, otherwise a dropdown per filter. A filter offers only the choices its rows carry, and none that would leave no row | `fits` | ruled | the Filter bar design |
| Filter dropdown | `.seg.sel .sel-in` | 13px bold ink; side by side while each holds its longest choice, stacked full width below that | `font-size=13px; font-weight=700; color=ink; fits` | ruled | the Filter bar design |
| Filter bar parts | `.seg-in, .categories` | the filter bar's other parts: registered, no text of their own |  | ruled | the component registry |
| Fold | `.fold-ctl` | Under a list's shown rows: "Show all {n}" closed, "Show less" open, with the chevron down or up: the Control style, 13px bold ink-2 | `font-size=13px; font-weight=700; color=ink-2` | ruled | the shared fold review; the design standard |
| Fold link | `a.fold-ctl` | Under a list whose other rows are on their own page: "Show all {n}" as a link to that page, the chevron pointing to it | `font-size=13px; font-weight=700; color=ink-2` | ruled | the Players page review |
| Fold label | `.lbl` | the fold's label, in the 13-700-ink-2 text style, never broken | `font-size=13px; font-weight=700; color=ink-2; one-line; fits` | ruled | the component registry |
| Fold parts | `.closed, .opened, .fold-in, .fold-rest` | the fold's other parts: registered, no text of their own |  | ruled | the component registry |
| Competition list parts | `.compindex, .comp-grid, .comp-category` | the competition list's other parts: registered, no text of their own |  | ruled | the component registry |
| Index row name | `.comp-row .comp-name` | the index row's name, in the 15-400-ink text style | `font-size=15px; font-weight=400; color=ink` | ruled | the component registry |
| Index row region | `.comp-row .comp-region` | the index row's region, in the 12-400-muted text style | `font-size=12px; font-weight=400; color=muted` | ruled | the component registry |
| Index row parts | `.comp-row, .comp-meta` | the index row's other parts: registered, no text of their own |  | ruled | the component registry |
| Team list parts | `.teamindex, .tblock, .tgroups-region, .tview-all, .tview-region` | the team list's other parts: registered, no text of their own |  | ruled | the component registry |
| Fitted block parts | `.fit-one` | the fitted block's other parts: registered, no text of their own |  | ruled | the component registry |
| Crest parts | `.crest` | the crest's other parts: registered, no text of their own |  | ruled | the component registry |
| Unbreakable unit parts | `.nb` | the unbreakable unit's other parts: registered, no text of their own |  | ruled | the component registry |
| Name in whole words | `.ctab .tm .nm, .fxrow .side .nm, p.bsub.cmp-p, .cmp-p .chart-legend` | a team name wraps only between words; no word splits or runs past the name's space; in the Finnish Player intro and legend the team name stays with the hyphen that joins it to its Finnish compound; below 700px the match header's names take 20px, 17px or 15px. A step down comes only where the larger size leaves a team's longest word and chevron outside its space. The crest stays 52px. A table's head labels follow the same rule: 12px, and 11px only where 12px leaves a head's longest word outside its column or the head row outside the table | `whole-words` | ruled | the narrow-screen fix |
| Legacy board value | `.brow .v b` | the legacy Home mocks' boards: the value follows the ordered-by number | `font-size=15px; font-weight=700; color=ink` | ruled | #129 binding rules |
| Fitted block | `.header-in, .ctab, :has(> .frow), .fbar, .selbar, .fxrow:has(.topmatch), .fxrow:has(> .stag), .rlist.pm, .rlist:has(.resrow:not(.meet, .goal, .scorer)), .rsplit > .rcol:has(.resrow:not(.meet, .goal, .scorer)), .rlist:has(.resrow.meet:not(.goal))` | a block with a narrow form carries its measured form, fit-one or fit-two, once the page has loaded | `fit-marked` | ruled | the narrow-screen fix |
| Row link | `a.ctab-row, a.fxrow, a.frow, a.brow, a.comp-row` | a row that leads somewhere is one link, the whole row; one hover tint for every row link, ink at 11%; the press tint `sunk`; no underline inside a row | `hover(background-color)=ink@11%; press(background-color)=sunk; text-decoration-line=none` | ruled | #129 binding rules; #52; #127 (2026-09-14) |
| Prose link | `p a, .lede a, .sub a, .bnote a` | the one place an underline stays: a link inside running text | `text-decoration-line=underline` | ruled | #52 |
| Tag | `.nexttag, .fxrow .topmatch, .stag` | Next (on the picker's title), Top match (on the flagged row, before the kick-off) and a match's status. Each is the small label, 11px bold capitals, on an accent mark with 4px corners. Narrow, a row's tag takes its own line above the home team, left-aligned | `font-size=11px; font-weight=700; text-transform=uppercase; background-color=accent; color=pill-ink` | ruled | the competition Matchdays design; the Home design; the narrow-screen fix; the design standard |
| Image spot | `.crest, .pphoto` | A crest, a league logo or a photo fills its spot, with no tile, box, border or filled background, in light and dark mode. With no image, a spot shows its initials on the bare background: ink on a crest, muted ink on a player spot | `background-color=transparent; border-bottom-width=0px` | ruled | the crest and placeholder ruling |
| Page width | `body:not(.legacy-width) :is(.header-in, .footer-in)` | the header row and the footer share the content column's one width, 960px; a page awaiting its new design keeps the earlier widths | `max-width=960px` | ruled | the page width review |

Not measured, still the rule: the header is identical on every tab (crest · name · meta line) and
there is no page title under the tab bar (#129); a board shows five rows on a competition page and
seven on Home, a zero is not a rank on a most-first board (#129 board rules); a board does not say
which way it ranks — its name and its top value do (CPO, #151 MR, replacing #129's "fewest first"
note); a name, a "Matchday N" and a date never break inside themselves
(#129 the fact row). Those are content rules, checked where the content is built.

Not measured, still the rule: a team's crest in the match header is 52px, and every other crest is
24px.

## Separators

No glyph separates items of one line. Each item is one unbreakable unit, and the units sit in one
wrapping line with a 12px gap. Items in their own columns are separated by space. An en dash joins a score and stands for a missing value. The em dash is not
used.

## Tap areas

Every link and button has a tap area of at least 44px high and wide, sitewide; the text and look do
not change, and links stacked closely gain the spacing they need. A link inside running text keeps
its line. A linked row has square edges and sits flush with its block.

## Pages

Every built page type and every mock page. `Source` is `site_v2/dist` for a built page, or the
mock's generator, which the check runs as `gen_*.py --out DIR`, writing every page it draws into
DIR. `URL` is a glob under `site_v2/dist` that owns every file it matches (a literal URL wins over
a glob), or the file the generator writes. `FI` governs the
MOCKS only — it says how the check reaches a mock's Finnish (`toggle`: the mock's FI switch;
`none`: EN only) — while a built page's other locales come from its URL, so `path` on a built row
means every locale the site publishes, German included;
`Expect` names elements the page must show;
an entry ending in a width condition (`Search field [>=520px]`) is required at those widths only.
A row named `X (continued)`, repeating row `X`'s other cells up to `FI`, adds its `Expect` to that page.
The lint reads this table too: a mock generator listed here (and every module it imports) may
carry no CSS that touches an inventory class; a generator not listed is counted against the
baseline. A page no row names is still rendered and measured, and counted as a gap. The renders
of record in `design-mocks/renders/` are not pages; the generators that wrote them are.

| Page | Kind | Source | URL | FI | Expect |
|---|---|---|---|---|---|
| Home | built | `site_v2/dist` | `en/index.html` | path | Block heading, Block explainer, Competition group head, Date heading, Fold, Match row kick-off, Match row zone, Board name, Search field [>=520px], Search button [<520px] |
| Competitions index | built | `site_v2/dist` | `en/competitions/index.html` | path | Filter row, Row link, Search field [>=520px], Search button [<520px] |
| Competition overview | built | `site_v2/dist` | `en/bundesliga/index.html` | path | Block heading, Table head, Table row, Ordered-by number, Tab bar, Search field [>=520px], Search button [<520px] |
| Competition matchdays | built | `site_v2/dist` | `en/bundesliga/matches/index.html` | path | Block heading, Schedule block, Matchday picker, Tag, Date heading, Match row kick-off, Tab bar, Search field [>=520px], Search button [<520px] |
| Competition rankings | built | `site_v2/dist` | `en/bundesliga/stats/index.html` | path | Block heading, Metric group heading, Board name, Table sub-line, Ordered-by number, Tab bar, Search field [>=520px], Search button [<520px] |
| Match page | built | `site_v2/dist` | `en/*/matches/*/index.html` | path | Block heading, Match header competition head, Navigation link, Search field [>=520px], Search button [<520px] |
| Played match page | built | `site_v2/dist` | `en/bundesliga/matches/2026-09-05-tsg-1899-hoffenheim-vs-borussia-dortmund/index.html` | path | Match header winner, Goal row meta, Comparison element, Metric switch, Comparison team name, Column head, Search field [>=520px], Search button [<520px] |
| Team page | built | `site_v2/dist` | `en/teams/*/index.html` | path | Block heading, Tab bar, Competition row, Result row, Match row kick-off, Tag, Fact row value, Player row, Squad grid, Search field [>=520px], Search button [<520px] |
| Teams page | built | `site_v2/dist` | `en/teams/index.html` | path | Page heading, Filter row, Block heading, Competition group head, Group count, Fold, Row link, Search field [>=520px], Search button [<520px] |
| Player page | built | `site_v2/dist` | `en/players/h-kane-184/index.html` | path | Block heading, Tab bar, Strip plot row, Result row, Match row kick-off, Search field [>=520px], Search button [<520px] |
| Player pages | built | `site_v2/dist` | `en/players/*/index.html` | path | Block heading, Search field [>=520px], Search button [<520px] |
| Players page | built | `site_v2/dist` | `en/players/index.html` | path | Page heading, Filter row, Block heading, Competition group head, Group count, Player row, Fold link, Search field [>=520px], Search button [<520px] |
| Nation page | built | `site_v2/dist` | `en/players/spain/index.html` | path | Page heading, Filter row, Block heading, Player row, Search field [>=520px], Search button [<520px] |
| Matches page | built | `site_v2/dist` | `en/matches/index.html` | path | Page heading, Filter row, Fold, Match row kick-off, Match row score, Search field [>=520px], Search button [<520px] |
| Matches page (continued) | built | `site_v2/dist` | `en/matches/index.html` | path | Matchday picker, Picker title, Picker arrow, Block heading, Competition group head, Competition group name |
| Matches day page | built | `site_v2/dist` | `en/matches/*/index.html` | path | Page heading, Fold, Match row score, Search field [>=520px], Search button [<520px] |
| Matches day page (continued) | built | `site_v2/dist` | `en/matches/*/index.html` | path | Matchday picker, Picker title, Picker arrow, Block heading, Competition group head, Competition group name |
| competition-overview | mock | `gen_overview_after_teams.py` | `competition_overview_after_teams_v2.html` | toggle | Block heading, Table head, Table row, Ordered-by number, Fact row value, Tab bar |
| competition-matchdays | mock | `gen_competition_matchdays.py` | `competition_matchdays_mock_v1.html` | toggle | Block heading, Matchday picker, Tag, Date heading, Match row kick-off, Tab bar |
| competition-rankings | mock | `gen_competition_teams.py` | `competition_teams_mock_v1.html` | toggle | Block heading, Metric group heading, Board name, Table sub-line, Tab bar |
| home | mock | `gen_home_with_rules.py` | `home_with_rules_v1.html` | toggle | Block heading, Competition group head, Board name, Date heading |
| competition-hub league | mock | `gen_competition_hub.py` | `competition_hub_mock_league.html` | toggle | Block heading, Table head, Table row, Tab bar |
| competition-hub groups | mock | `gen_competition_hub.py` | `competition_hub_mock_groups.html` | toggle | Table group heading, Table row |
| competition-hub cup | mock | `gen_competition_hub.py` | `competition_hub_mock_cup.html` | toggle | Block heading, Tab bar |
| competition-hub offseason | mock | `gen_competition_hub.py` | `competition_hub_mock_offseason.html` | toggle | Block heading, Tab bar |
| matches next | mock | `gen_matches.py` | `matches_next_mock.html` | toggle | Competition group head, Date heading, Match row kick-off |
| matches past | mock | `gen_matches.py` | `matches_past_mock.html` | toggle | Competition group head, Match row score |
| matches hub | mock | `gen_matches_hub.py` | `matches-hub_2026-09-19.html` | toggle | Block heading, Matchday picker, Competition group head, Match row kick-off |
| top players | mock | `gen_top_players.py` | `top_players_mock.html` | toggle | Legacy board value |
| top teams | mock | `gen_top_teams.py` | `top_teams_mock.html` | toggle | Legacy board value |
| home legacy | mock | `gen_home.py` | `home_mock.html` | toggle | Block heading, Competition group head, Legacy board value |
