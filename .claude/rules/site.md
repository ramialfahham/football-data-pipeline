---
paths:
  - "site_v2/**"
  - "design-mocks/**"
  - "docs/wireframes/**"
  - "docs/design/**"
---

# Site and design rules

- What a screen shows comes from the design chain whose reading order
  `docs/wireframes/00_overview.md` owns, ending at the surface's GitLab issue. The latest approved
  issue or mock is the design, even when `main` does not show it yet. Read it before building.
- `docs/wireframes/metrics_display.md` is locked: row order, groups and tiers as written.
- Every field a page renders comes from the export. A key in a committed sample under
  `site_v2/src/data/` that the export cannot emit is a fabrication.
- No naked percentage: show its count. Nulls render as "-", never as 0.
- The page computes nothing: logic lives in dbt marts (`.claude/rules/dbt.md`).
- Design work: an independent expert subagent writes the spec from measured reference sites, the
  mock is built to it, an independent designer review checks it against
  `docs/design/design_standard.md`, then the CPO sees it. Never build before the design.
- Before measuring a mock or a page, confirm `document.fonts` shows Inter loaded. A mock that links
  a font outside its served folder measures a fallback.
- Check every mock and page at 280 to 375 px wide.
- The Browser pane drives the dev server (`preview_start` name `v2`); the accessibility tree,
  geometry and console work, `screenshot` fails.
- `astro build` runs out of memory at full scale. Clear `site_v2/src/data` before a local dev
  build (`git clean -fX site_v2/src/data`, run by the CPO: the agent's `git clean` is refused).
