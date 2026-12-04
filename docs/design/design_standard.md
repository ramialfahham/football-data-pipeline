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
| Block heading | 17 | 20 | bold, ink, 2 px line under |
| Group heading | 15 | 17 | bold, ink, 1 px line under |
| Sub-heading | 14 | 14 | bold, ink |
| Column head | 13 | 13 | bold, muted |
| Small heading | 12 | 12 | bold, muted, capitals |
| Text | 15 | 15 | regular, ink |
| Number | 15 | 15 | bold, ink |
| Big number | 30 on cards, 20 for the match header's goals | 30 | bold; the match header's score regular, the winner bold |
| Supporting | 13 | 13 | regular, muted |
| Caption | 12 | 12 | regular, muted |
| Label | 12 | 12 | bold, muted |
| Control | 13 | 13 | bold, ink-2; ink where on |
| Tag | 11 | 11 | bold, capitals, on its colour |

The accent green is only for the better value and for links.

## Before the CPO sees a page

- It is the real site, or a mock that passes `design-mocks/check_mock_css.py`.
- A designer review runs at 375 px and 1280 px in EN, DE and FI. It finds the same kind of thing in the same form everywhere, a clear hierarchy, shared edges and an even rhythm. It finds no split unit, orphan word or needlessly tall row.
