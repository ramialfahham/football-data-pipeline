"""The chart mark check: each chart mark in the colour the theme gives it, each chart reachable by
a reader, and the scatter plot's difference label clear of everything.

Serves the built site, opens it in headless Chromium and checks:
- colours: on the pages in `CHARTS`, in both themes, every mark in `MARKS` must compute to its
  theme colour, read from the page's own tokens; a selector that matches nothing fails, so a
  renamed class cannot pass by matching nothing;
- reach: each chart in `CHARTS` at 375px and 1010px, in English dark, English light and Finnish
  dark, must be shown by a click on one of its page's tabs;
- scatter labels: on every built page that draws a scatter plot, in every language and at every
  width in `LABEL_WIDTHS`, the difference label meets no line (the deserved points line, the dotted
  distance line, an axis or a tick), no dot, no other text and stays inside the drawing; a run that
  measures no scatter plot fails.

    python scripts/check_chart_marks.py --dist site_v2/dist

Exit 0 clean, 1 on a colour, reach or label finding.
"""

from __future__ import annotations

import argparse
import multiprocessing
import os
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_design_inventory import serve  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DIST = REPO / "site_v2" / "dist"
VIEWPORTS = (375, 1010)
STATES = (("en", "dark"), ("en", "light"), ("fi", "dark"))
TEAM = {"en": "en/teams/1-fc-koln/", "fi": "fi/joukkueet/1-fc-koln/"}
MATCH = {"en": "en/bundesliga/matches/2026-09-05-tsg-1899-hoffenheim-vs-borussia-dortmund/",
         "fi": "fi/bundesliga/ottelut/2026-09-05-tsg-1899-hoffenheim-vs-borussia-dortmund/"}
CHARTS = (("scatter", TEAM, ".chart", 0), ("strip", TEAM, ".chart", 1), ("comparison", MATCH, ".cmp", 0))
MARKS = {
    "team": (
        ("svg .chart-dot.chart-me", "fill", "--chart-team"),
        ("svg .chart-dot:not(.chart-me)", "fill", "--chart-other"),
        (".rs-band .rs-peers circle", "fill", "--chart-other"),
    ),
    "match": (
        (".cmp-val.chart-better", "color", "--chart-better"),
        (".chart-bar > .chart-better > span", "background-color", "--chart-better"),
    ),
}

COLOUR_JS = """([marks]) => {
  const out = [], host = document.body, theme = host.dataset.theme;
  const probe = document.createElement('i');
  host.appendChild(probe);
  for (const [sel, prop, token] of marks) {
    probe.style.color = `var(${token})`;
    const want = getComputedStyle(probe).color;
    const els = [...host.querySelectorAll(sel)];
    if (!els.length) out.push(`${theme} · ${sel} · matches nothing`);
    for (const e of els) {
      const got = getComputedStyle(e).getPropertyValue(prop);
      if (got !== want) { out.push(`${theme} · ${sel} · ${prop} ${got}, the theme's ${token} is ${want}`); break; }
    }
  }
  probe.remove();
  return out;
}"""
REACH_JS = """([sel, n]) => {
  const shown = () => { const el = document.querySelectorAll(sel)[n]; return !!el && el.getBoundingClientRect().width > 0; };
  if (shown()) return true;
  for (const tab of document.querySelectorAll('label[for]:not(.site-header *)')) {
    const input = document.getElementById(tab.htmlFor);
    if (!input || input.type !== 'radio') continue;
    tab.click();
    if (shown()) return true;
  }
  return false;
}"""
THEME_JS = "(t) => { document.body.dataset.theme = t; }"
LABEL_WIDTHS = (280, 320, 360, 375, 414, 479, 480, 560, 700, 768, 900, 1010)
SCATTER_SHOWN = "() => [...document.querySelectorAll('svg.dp-chart')].some((s) => s.getBoundingClientRect().width > 0)"
LABEL_JS = """() => {
  const svg = [...document.querySelectorAll('svg.dp-chart')].find((s) => s.getBoundingClientRect().width > 0);
  const label = svg && svg.querySelector('[data-role="gap"]');
  if (!label) return null;
  const R = label.getBoundingClientRect(), m = svg.getScreenCTM(), out = [];
  const at = (l, x, y) => new DOMPoint(+l.getAttribute(x), +l.getAttribute(y)).matrixTransform(m);
  const side = (p, q, s) => (s.x - p.x) * (q.y - p.y) - (s.y - p.y) * (q.x - p.x);
  const cross = (p, q, s, u) => (side(s, u, p) > 0) !== (side(s, u, q) > 0) && (side(p, q, s) > 0) !== (side(p, q, u) > 0);
  const Q = { l: R.left - 1, t: R.top - 1, r: R.right + 1, b: R.bottom + 1 };
  const inQ = (p) => p.x > Q.l && p.x < Q.r && p.y > Q.t && p.y < Q.b;
  const corners = [{ x: Q.l, y: Q.t }, { x: Q.r, y: Q.t }, { x: Q.r, y: Q.b }, { x: Q.l, y: Q.b }];
  const lineMeets = (l) => { const a = at(l, 'x1', 'y1'), b = at(l, 'x2', 'y2');
    return inQ(a) || inQ(b) || corners.some((s, i) => cross(a, b, s, corners[(i + 1) % 4])); };
  const name = (l) => l.classList.contains('chart-ref') ? 'the deserved points line'
    : l.classList.contains('chart-gap') ? 'the dotted distance line' : 'an axis or tick';
  for (const l of svg.querySelectorAll('line')) if (lineMeets(l)) out.push(name(l));
  for (const c of svg.querySelectorAll('circle')) {
    const d = c.getBoundingClientRect(), cx = (d.left + d.right) / 2, cy = (d.top + d.bottom) / 2, r = (d.right - d.left) / 2;
    const nx = Math.max(R.left, Math.min(cx, R.right)), ny = Math.max(R.top, Math.min(cy, R.bottom));
    if ((nx - cx) ** 2 + (ny - cy) ** 2 < r * r) out.push('a dot');
  }
  for (const t of svg.querySelectorAll('text')) {
    const b = t.getBoundingClientRect();
    if (t !== label && b.left < R.right && R.left < b.right && b.top < R.bottom && R.top < b.bottom) out.push('the text "' + t.textContent + '"');
  }
  const S = svg.getBoundingClientRect();
  if (R.left < S.left || R.right > S.right || R.top < S.top || R.bottom > S.bottom) out.push('the edge of the drawing');
  return [...new Set(out)];
}"""
# The click and the measurement run in one task, so no frame is painted in between.
READER_JS = """() => {
  const shown = %s;
  const measure = %s;
  for (const tab of document.querySelectorAll('label[for]:not(.site-header *)')) {
    const input = document.getElementById(tab.htmlFor);
    if (!input || input.type !== 'radio') continue;
    tab.click();
    if (shown()) return measure();
  }
  return null;
}""" % (SCATTER_SHOWN, LABEL_JS)


def colour_findings(page, base: str) -> list[str]:
    out = []
    for kind, pages in (("team", TEAM), ("match", MATCH)):
        page.set_viewport_size({"width": 1010, "height": 900})
        page.goto(base + pages["en"], wait_until="load")
        for theme in ("dark", "light"):
            page.evaluate(THEME_JS, theme)
            out += ["%s · %s" % (pages["en"], f) for f in page.evaluate(COLOUR_JS, [[list(m) for m in MARKS[kind]]])]
    return out


def unreached(page, base: str) -> list[str]:
    missing = []
    for name, pages, sel, n in CHARTS:
        for vw in VIEWPORTS:
            for lang, theme in STATES:
                page.set_viewport_size({"width": vw, "height": 4000})
                page.goto(base + pages[lang], wait_until="load")
                page.evaluate(THEME_JS, theme)
                if not page.evaluate(REACH_JS, [sel, n]):
                    missing.append("%s · %s · no tab shows it" % (pages[lang], name))
    return missing


def scatter_pages(dist: Path) -> list[str]:
    """Every built page that draws a scatter plot, found by its markup, not by a list of paths."""
    return sorted(p.parent.relative_to(dist).as_posix() for p in dist.glob("*/*/*/index.html")
                  if 'class="dp-chart' in p.read_text(encoding="utf-8"))


def label_findings(page, base: str, pages: list[str]) -> tuple[list[str], int]:
    """Every (page, width) whose difference label meets something after a fresh load and a tab click,
    and how many were measured."""
    out, measured = [], 0
    for path in pages:
        for w in LABEL_WIDTHS:
            page.set_viewport_size({"width": w, "height": 812})
            page.goto(base + path + "/", wait_until="domcontentloaded")
            hits = page.evaluate(READER_JS)
            if hits is None:
                out.append("%s · %dpx · no tab shows a scatter plot" % (path, w))
                continue
            measured += 1
            if hits:
                out.append("%s · %dpx · the difference label meets %s" % (path, w, ", ".join(hits)))
    return out, measured


def _labels_in_process(job: tuple[str, list[str]]) -> tuple[list[str], int]:
    from playwright.sync_api import sync_playwright

    base, pages = job
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--font-render-hinting=none"])
        found = label_findings(browser.new_page(viewport={"width": 1010, "height": 900}), base, pages)
        browser.close()
    return found


def labels_in_parallel(base: str, pages: list[str], workers: int) -> tuple[list[str], int]:
    """`label_findings` over contiguous slices of the pages, one process each, in page order."""
    size = -(-len(pages) // workers) if pages else 1
    jobs = [(base, pages[k:k + size]) for k in range(0, len(pages), size)]
    # Spawned, not forked: this runs beside a thread that drives a browser.
    with ProcessPoolExecutor(max_workers=max(1, len(jobs)), mp_context=multiprocessing.get_context("spawn")) as pool:
        parts = list(pool.map(_labels_in_process, jobs))
    return [f for out, _n in parts for f in out], sum(n for _out, n in parts)


def measure(dist: Path) -> tuple[list[str], list[str], list[str], int]:
    """Colour findings, charts no tab shows, label findings and label measurements."""
    from playwright.sync_api import sync_playwright

    srv, base = serve(dist)
    try:
        # The label measurements, most of the work, run in their own processes beside this one.
        with ThreadPoolExecutor(max_workers=1) as side:
            labelled = side.submit(labels_in_parallel, base, scatter_pages(dist), os.cpu_count() or 1)
            with sync_playwright() as pw:
                # The same text widths as the design check.
                browser = pw.chromium.launch(args=["--font-render-hinting=none"])
                page = browser.new_page(viewport={"width": 1010, "height": 900})
                colours = colour_findings(page, base)
                missing = unreached(page, base)
                browser.close()
            labels, measured = labelled.result()
    finally:
        srv.shutdown()
    return colours, missing, labels, measured


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dist", default=str(DIST), help="the built site")
    args = ap.parse_args(argv)
    colours, missing, labels, measured = measure(Path(args.dist))
    if not measured:
        labels = labels + ["no scatter plot was measured"]
    findings = ["colour · " + f for f in colours] + ["chart · " + f for f in missing] + ["scatter label · " + f for f in labels]
    for f in findings:
        print("FAIL  " + f)
    print("check_chart_marks: %d colour finding(s), %d chart(s) no tab shows, %d scatter label finding(s) over %d measurements"
          % (len(colours), len(missing), len(labels), measured))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
