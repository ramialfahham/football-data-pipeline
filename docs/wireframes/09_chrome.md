# Chrome — global header, footer, search, settings, mobile nav (#391 / #825)

## 1. Purpose

The chrome that wraps every screen: brand, primary navigation, search, locale/theme controls,
and the footer. Unlike the other screens in this folder, chrome has no "stop-scrolling moment" of
its own — its job is to be the same, predictable frame on every page so a reader always knows
where they are and how to get anywhere else. Built as the frontend-foundation task (#825), from
the CPO-approved mock (artifact `87d14109`).

## 2. URL

N/A — chrome wraps every route in `site_architecture.md` §3. It renders once, inside
`Layout.astro`, around every page's content.

## 3. Data sources

None. Chrome is fixed product IA (`site_architecture.md` §4: a five-item nav, its keys in §5 below),
not registry- or mart-driven — it does not vary
by competition, team, or any exported payload. Labels are static i18n strings
(`site_v2/src/i18n/strings.ts`). This means the binding rule (00_overview.md — "may reference only
fields that exist in today's exported JSON") does not apply here; there is no payload to bind to.

## 4. Layout

```
┌──────────────────────────────────────────────────────────────┐
│ (p) matchPivot  Competitions … Statistics  [search…]  [gear] │  (1) header, sticky, one row
├──────────────────────────────────────────────────────────────┤
│ (p) matchPivot                        [search] [gear] [menu] │  (1) phone, below 520px
├──────────────────────────────────────────────────────────────┤
│ settings, under the gear (opens on [gear])                   │  (2) settings
│   Language    [English ▾]                                    │
│   Theme       [Light | Dark]                                 │
│   Time zone   [Automatic, Berlin ▾]                          │
├──────────────────────────────────────────────────────────────┤
│ drawer (opens on [menu] where the sections do not fit)       │  (3) drawer
│   Competitions                                               │
│   Matches                                                    │
│   Teams / Players / Statistics                               │
├──────────────────────────────────────────────────────────────┤
│                        (page content)                        │
├──────────────────────────────────────────────────────────────┤
│ (p) matchPivot                                               │  (4) footer; the logo
│ Competitions · Matches · Teams · Players · Statistics ·      │
│ About · Imprint (pending)                                    │
│ EN · DE · FI · Data: API-Football                            │
└──────────────────────────────────────────────────────────────┘
```

**The row**: the logo, the sections (`.mainnav`), the 248px search field and the settings button
(the gear). The row keeps room for a sixth section. The buttons are 38px, the search field's
height, and each keeps a 44px tap area.

**Where the sections do not fit**: they move to the drawer behind the menu button
(`#menuBtn` toggles `.drawer.open`). `fitBlocks.mjs` measures the row in the page's language;
without the script the sections stand in the row from 800px.

**Phone (below 520px)**: the logo, the search button (`.search-m`), the gear and the menu button
in one row. Where they do not fit beside the logo, the buttons narrow to 34px.

**≥ 900px**: a generic two-column page grid (`.shell > .page-grid { main | aside.rail }`, max
width 960px, rail border-left) becomes available for any page that needs a context rail
alongside its main content. **Not wired into any page this task** — home, competition hub, and
leaderboards are the candidates (per the home-content mock `1c35e7aa`'s rail: standings/
trending/top-scorers), but per-page rail contents is a reserved CPO call (`.claude/task/contract.md`).
Every page renders one column, `.inner`, 960px wide like the header and the footer. A page whose
new design is not yet approved keeps the earlier widths, 680px and 1100px (`legacyWidth`).

**From 520px**: the search field (`.searchbox`) stands in the row instead of the search button.

## 5. Module bindings

All chrome text is chrome-string i18n (`t(lang, key)`), not catalogue-bound (§3). Keys, all in
`site_v2/src/i18n/strings.ts`:

| Element | Key(s) |
|---|---|
| Brand | the logo (`components/chrome/Logo.astro`): the mark and the outlined wordmark "matchPivot" as one inline SVG. The mark and "match" take the ink colour, "Pivot" the logo green (`--logo-green`: #3bb072 dark, #008135 light). It links to `localeHref(lang)`, accessible name `BRAND` ("MatchPivot", a proper noun, not translated). The wordmark is paths, so no webfont and no text node carries the name |
| Main nav (5 items) | `navCompetitions`, `navMatches`, `navTeams`, `navPlayers`, `navStatistics` |
| Main nav aria-label | `mainNavAria` |
| Search placeholder / icon-button aria | `searchPlaceholder`, `searchAria` |
| Settings button aria | `settingsAria` |
| Settings headings | `settingsLanguage`, `settingsTheme`, `settingsTimeZone` |
| Theme choices | `themeLight`, `themeDark` |
| Time zone list | `timeZoneAuto`, then UTC and the cities from `lib/timeZones.json`, each with its UTC offset |
| Hamburger aria | `menuAria` |
| Footer link row (the main nav's 5 items, from `lib/menu.ts`, then About) | the main nav's keys, `footerAbout` |
| Footer Imprint slot | `footerImprintPending` |
| Footer data-source line | `footerDataSource` (prefix only — "EN · DE · FI" itself is locale-invariant literal text, language codes are not translated) |

## 6. States

- **No dead links.** A nav or footer item is an inert `<span>` (not `<a>`) until the page behind
  it is built. Competitions, Matches and Teams are links; Players, Statistics and
  About have no built index page, so they are spans. The footer's row repeats the menu, each
  item a link exactly when the menu's is. `.mainnav a, .mainnav span` (and the footer/drawer
  equivalents) apply identical styling to both, so an inert item looks no different from a real
  one until it's wired. This mirrors the existing convention on the fixture page's breadcrumb and
  the team page's Explore chips (both already ship this pattern, pre-dating this task). The brand
  links to `localeHref(lang)`, which resolves — the locale root is a real, if placeholder, route.
- **The page's section is marked.** The menu and the drawer mark the section the page sits in.
  The marked item carries `aria-current="true"` and the tab bar's selected style: ink, bold and,
  in the menu, the 2px line. A competition's pages and its matches sit under Competitions, the
  Matches pages under Matches, a team under Teams, a player under Players. Home marks none.
- **Imprint**: permanently labelled "(pending)" until the CPO settles the operator/address
  question (#799); not a data state, a publication gate.
- **Search**: visually present, functionally inert — no input element wired, no keystroke
  behaviour, no results. Search mechanism/style is a reserved CPO call.
- **Settings**: closed by default. The panel opens under the gear, its right edge on the gear's,
  and keeps 16px from the screen's left edge. Every part is a site component: the section head,
  and the filter bar as buttons or as a dropdown.
- **Language**: a dropdown of the three languages; a choice opens the same page in that language.
- **Theme**: two states, `data-theme="dark"` (default) / `"light"`, chosen in the settings. The
  choice is persisted to `localStorage` (`mdp-theme`) so it survives navigating to a different
  static page.
- **Time zone**: a dropdown of Automatic (the browser's zone), UTC, then the cities A to Z. The
  choice is persisted to `localStorage` (`mdp-tz`); every kick-off on the page follows it, per the
  timezone convention in `00_overview.md`. A blocking inline script (`Layout.astro`, `<script is:inline>`, first thing inside
  `<body>`) applies a saved choice before the header renders, avoiding a flash of the hard-coded
  default for a returning light-theme reader. No-preference default is fixed dark; whether the
  site should ever read `prefers-color-scheme` instead is a separate, reserved question.
- **Drawer**: closed by default on every page load (no persisted open state).

## 7. Interactions

- Hamburger (`#menuBtn`) toggles `.drawer.open` and its own `aria-expanded`; no outside-click or
  Escape-key close.
- The gear (`#gearBtn`) opens and closes the settings and sets its own `aria-expanded`. Opening
  one of the settings and the drawer closes the other. Escape, a tap outside and focus leaving the
  panel close the settings.
- A theme choice sets `data-theme` on `<body>` and writes it to `localStorage`. A time zone choice
  writes it and reprints the page's kick-offs (`lib/kickoffZone.mjs`). The handlers live in
  `SiteHeader.astro`'s own `<script>` (module, not blocking — only the FOUC-prevention read in
  `Layout.astro` needs to block).
- These are vanilla JS, not the site's existing JS-free radio-toggle CSS pattern (tabs, segments):
  that pattern only shows/hides a sibling panel within one component tree, but these mutate
  the whole shell (theme, kick-offs) or toggle a landmark nav's visibility (drawer).

## 8. SEO

N/A for this spec — chrome carries no schema.org markup of its own (`BreadcrumbList` is per-page,
already shipped on the fixture and team pages). `robots: noindex` stays on every page while v2 is
a build-phase preview (`Layout.astro`, pre-existing, unchanged by this task).

## 9. Component census

New this task, added to the aggregate census in `00_overview.md`:

| Component | File | Brief §7? |
|---|---|---|
| Site header (brand, nav, search, settings, hamburger) | `components/chrome/SiteHeader.astro` | ✓ ("nav … desktop header") |
| Mobile nav drawer | `components/chrome/SiteHeader.astro` (same file — one component, two rendered regions) | ✓ ("nav … mobile bottom-bar or burger") |
| Site footer (brand, link row, locale/data-source meta) | `components/chrome/SiteFooter.astro` | ✓ ("footer (legal links)") |
| Generic page grid (`.shell`/`.page-grid`/`.rail`) | `styles/system.css` (no dedicated component — a layout primitive, not a visual component) | ➕ (system-level, not in the brief's component list) |

## 10. Gaps

Not a data gap (chrome has no export dependency, §3) — one open, non-data item, recorded here
rather than silently resolved:

- **Rail contents.** The `.page-grid`/`.rail` primitive exists but is wired into zero pages. The
  home-content mock (`1c35e7aa`, reference only) shows one candidate rail (standings/trending/
  top-scorers) for the eventual home page — CPO decides per page type when that page is built.
