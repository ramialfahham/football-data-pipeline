# Design standard

The site is simple and consistent: every part exists once, and pages only assemble parts.

## Who decides

- Visual details are decided by the coordinating agent against this standard. They are sizes, spacing, alignment, corners, separators, and which existing form of a part a page uses.
- The CPO decides what a fan sees and learns (data and blocks), wording, new features and cost. The CPO reviews each page group when it is done and can veto any page.

## Rules

1. Simplicity without a redesign. Approved pages keep their blocks, order and wording. A choice between forms is always one of the forms the site already has.
2. One form per part. A part looks the same on every page. Clubs and national teams use one template.
3. Fixed values only, held in `docs/design/components.yml`. Text sizes: 11, 12, 13, 14, 15, 17, 20 and 30 px, decided at 375 px; from 700 px only Title, Block heading and Group heading grow. Weights: 400 and 700. Corners: 4 px on small marks, 8 px on boxes. Spacing: 2, 4, 8, 12, 16, 24, 36 and 48 px.
4. No separator dot. Facts are unbreakable units with a 12 px gap that wrap whole. A name and its qualifier form a two-line row. Inside wording, a comma.
5. Phone first: every page is judged at 375 px, then wide.
6. When this standard does not settle a case, follow how FotMob solves it, built from our existing parts.
7. Reuse before inventing: no new size, colour, element or look.

## Text styles

Every text element takes one style; `site_v2/src/styles/system.css` holds them as the site's only text rules. Sizes in px.

| Style | Phone | From 700 px | Look |
|---|---|---|---|
| Title | 20 | 30 | bold, ink |
| Block heading | 17 | 20 | bold, ink, no line |
| Group heading | 15 | 17 | bold, ink, no line |
| Sub-heading | 14 | 14 | bold, ink |
| Column head | 12 | 12 | bold, muted |
| Small heading | 12 | 12 | bold, muted |
| Text | 15 | 15 | regular, ink |
| Number | 15 | 15 | bold, ink |
| Big number | 30 on cards, 20 for the match header's goals | 30 | bold; the match header's score regular, the winner bold |
| Supporting | 13 | 13 | regular, muted |
| Caption | 12 | 12 | regular, muted |
| Label | 12 | 12 | bold, muted |
| Control | 13 | 13 | bold, ink-2; ink where on |
| Tag | 11 | 11 | bold, capitals, ink-2 without fill; a form chip white on its result colour |

The accent green is only for the better value and for links. Capitals appear only in the 11 px
tag and form chip.

## Elements

The one form of each recurring element.

- **Headings.** Title, then block heading, then group heading, then date, then row; each level
  stronger than the one inside it. Space separates them, not a line: 36 px above a block and a
  group, 12 px inside. On the fixtures page a competition's group head keeps a 1 px line under it.
  A heading that leads somewhere carries an arrow; on hover the arrow takes the text colour.
- **Board.** Its name in 14 px bold in the head with an arrow and a 1 px line under it. The grid
  sets every gap, 24 px in rows and columns; a board brings no margin of its own, so boards side by
  side start on one line.
- **Page header.** The breadcrumb without the current page sits above the title; below 700 px it
  is one line up to the parent page, and levels that do not fit drop from the left. Team and
  competition: crest 52 px; name with its season. Player: no image spot, no shirt number, no
  initials; the full name; facts position, club (bold link), country, age, height, season. Facts
  take the Supporting style.
- **Tab bar.** Equal widths, one line at 375 px in EN, DE and FI. The active tab bold ink with a
  2 px bar, the others regular muted. No band, no fill. Each tab has its own address.
- **Filters.** Only options that have rows; with fewer than two options the filter is absent.
  Plain words, no box, no fill: the chosen word ink with a 2 px underline, the others ink-2; 16 px
  between words, left-aligned, 44 px high. When a filter row does not fit on one line, every
  filter becomes a dropdown: the chosen word with its arrow right after it, no frame. Order:
  competition; kind, region, position; metric; the block's sentence. Lighter than the tab bar,
  never a second row of tabs.
- **Season control.** Directly after the name: the season bold with a small arrow, no frame, no
  fill; one season is a label without an arrow. It opens a list of plain links directly under the
  button, at least as wide, over the content, newest first, only the seasons the data holds; the
  shown season is marked by colour only. The years line up with the button's year. Up to 20 rows,
  ending at most 16 px above the screen's bottom edge, then the list scrolls with a thin bar
  without arrows. It closes on a choice, Esc, a click outside, the button, or focus leaving it.
- **Rows.** A row with a target is a link: hover ink at 6 % (light theme 4 %), pressed ink at 10 %
  (light theme 5.5 %), the focus ring inside, never underlined. One-line rows are 44 px or more,
  two-line rows 56 to 60 px. A name that does not fit wraps between two words onto a second line,
  never inside a word, never cut with "…"; the crest, rank and number stay on the first line. A
  hyphenated name never breaks at its hyphen. Below 470 px, match rows and the standings use the
  team's short name.
- **Match row.** A played match shows the winner bold; a tag sits beside the teams; a status
  replaces the kick-off time. From 700 px a match row is one line around its middle: the home name
  and crest, the kick-off with its zone or the score, the away crest and name. The middle is 96 px
  wide and on one axis down the list; the tag stands at the right edge. Below 700 px the sides stack.
- **Player row.** In a list of players from several clubs the club crest sits before the name, the
  club under it. In a squad or line-up the shirt number replaces the crest. A list of one club's
  players shows the name only. On Home's Top players the league follows the club.
- **Crest.** The real image, no tile. When it is missing, its place stays empty: no initials, no
  outline.
- **Standings.** One 1 px line between rows, no stripes; the sorted number bold ink. Below 470 px
  without wins, draws and losses; below 360 px two lines, rank and name above the numbers.
- **Comparison table.** Below 360 px each metric's name takes its own line above its values; the
  column heads stay written in full.
- **Form chips.** Colour plus letter, the oldest result on the left, the newest on the right.
- **Day and matchday switcher.** ‹ title ›: the arrows at the edges without a box, 44 px tap
  areas, the title centred, a 1 px line under it. On the first day the back arrow is pale and not a
  link. Days on the fixtures page take the same form.
- **Long lists.** A list shows the row count approved for its page, then one control. With up to
  20 hidden rows, "Show all {n}" is a button that opens the rest in place, moves focus to the first
  new row and disappears; there is no "Show less". With more than 20, "Show all {n} ›" links to the
  list's own page: 50 rows, then "Load 50 more" for each further 50, the address keeping the
  position for Back; no endless scroll, no page numbers.
- **Ranked lists.** Rows in the data's order, ties never re-sorted.
- **Dates.** One form everywhere: "Today", "Tomorrow" or "Yesterday" before the date, otherwise
  weekday and date; the year only outside the current year; never in capitals.
- **Settings panel.** One 44 px row per setting with a 1 px line between: its name on the left, 13 px
  muted, its choice on the right in the form of the filters.
- **Empty state.** A block keeps its heading and shows one line, in the same words wherever the
  case recurs.
- **Ad slot.** Every page type places slots wherever this rule allows, each in one fixed IAB size,
  with the label "Ad", "Anzeige" or "Mainos" in the Label style 4 px above it. **In content:**
  between two blocks or two groups of a list, never inside a block, group, table or leaderboard,
  and never in the page header, centred, with 36 px above and below: 320×100 (at most
  the content width), from 776 px 728×90; at least 667 px lie between two slots. **Side:**
  300×600 as the last item of a side column the design approves, staying in view while the page
  scrolls.
  **Anchor:** on a phone, the ad network's own anchor at the bottom of the screen. On a phone, ads
  take at most 30 % of the page height, the anchor counted on every screen. An empty slot takes
  no space. How a slot behaves when its state is not known at the first paint is decided under
  #383 box 2. On a match page at least one screen height lies between the bottom of the match
  header and the top of the first slot.
- **Focus.** Every control shows a 2 px ink ring 2 px outside it; rows show it inside.
- **Tap areas.** Every control and link is at least 44 px in both directions.

## Before the CPO sees a page

- It is the real site, or a mock that passes `design-mocks/check_mock_css.py`.
- A designer review runs at 375 px and 1280 px in EN, DE and FI. It finds the same kind of thing in the same form everywhere, a clear hierarchy, shared edges and an even rhythm. It finds no split unit, orphan word or needlessly tall row.
