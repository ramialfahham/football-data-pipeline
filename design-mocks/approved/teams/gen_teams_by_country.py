"""Mock of the Teams menu page (/en/teams/) for the review on GitLab #133: clubs grouped by country.

Shell (header, footer, filter rows, stylesheet) is the built Competitions page, unchanged. Data:
prod marts read 2026-10-18 (mart_competition_fixtures latest season per competition, dim_team
country, mart_standings domestic-league rank); league pool and tier from the competition seed.

Drawn: one group per country; inside it, each covered league in table order (tier 1 first), then
the country's other clubs A to Z. Countries with an elite-pool league first, then countries with
another covered league, then the rest; A to Z inside each of the three (placeholder order).
National teams: one group per region, A to Z (not decided).
"""
import csv
import html
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO, SCRATCH, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
DIST = REPO / "site_v2" / "dist"

page = (DIST / "en" / "competitions" / "index.html").read_text(encoding="utf-8")
link = re.search(r'<link rel="stylesheet" href="([^"]+)">', page)
page = page.replace(link.group(0), f"<style>{(DIST / link.group(1).lstrip('/')).read_text(encoding='utf-8')}</style>")

index = json.loads((REPO / "site_v2/src/data/competition_index.json").read_text(encoding="utf-8"))
comps = {c["league_code"]: c for c in index.get("competitions", index)}
seed = {r["league_code"]: r for r in csv.DictReader(open(REPO / "dbt_project/seeds/competition_registry.csv", encoding="utf-8"))}
rows = json.loads((SCRATCH / "teams.json").read_text(encoding="utf-8"))
ranks = {(r["league_code"], r["team_sk"]): int(r["standing_rank"]) for r in json.loads((SCRATCH / "standings.json").read_text())}

teams, team_comps = {}, defaultdict(set)
for r in rows:
    teams[r["team_sk"]] = r
    team_comps[r["team_sk"]].add(r["league_code"])


def is_national(sk):
    return any(comps.get(c, {}).get("entity_type") == "national" for c in team_comps[sk])


def league_of(sk):
    leagues = [c for c in team_comps[sk] if seed.get(c, {}).get("competition_type") == "domestic_league"]
    return min(leagues, key=lambda c: int(seed[c]["tier"] or 9)) if leagues else None


countries = defaultdict(list)
nationals = defaultdict(list)
for sk, t in teams.items():
    if is_national(sk):
        own = [comps[c] for c in team_comps[sk] if c in comps and comps[c]["confederation"] != "FIFA"]
        quali = [c for c in own if c["competition_type"] == "qualifying"]
        pool = quali or own or [comps[c] for c in team_comps[sk] if c in comps]
        confs = [c["confederation"] for c in pool]
        top_conf = max(set(confs), key=lambda k: (confs.count(k), -min(c["region_rank"] for c in pool if c["confederation"] == k)))
        region = next(c for c in pool if c["confederation"] == top_conf)
        nationals[(region["region_rank"], region["region_label_en"], region["confederation"])].append(t)
    else:
        countries[t.get("team_country") or "Country not recorded"].append(t)


SCORE = {}
for r in json.loads((SCRATCH / "country_order.json").read_text(encoding="utf-8")):
    if r.get("team_country"):
        SCORE[r["team_country"]] = (comps[r["league_code"]]["region_rank"], -int(r["total"]))


def country_rank(name, members):
    if name == "Country not recorded":
        return (2, 0, 0, name)
    if name in SCORE:
        return (0, *SCORE[name], name)
    return (1, 0, 0, name)


CHEV = ('<svg class="chev" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M9 6l6 6-6 6" '
        'fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"></path></svg>')


def crest(url):
    return '<div class="crest xs"></div>'


def row(t, ent, conf):
    return (f'<a class="comp-row" href="#" '
            f'data-entity-type="{ent}" data-confederation="{conf}">{crest(t.get("logo_url"))}'
            f'<span class="comp-meta"><span class="comp-name">{html.escape(t["team_name"])}</span></span></a>')


VISIBLE = 6


def grid(items, visible=VISIBLE):
    shown = "".join(items[:visible])
    if len(items) <= visible:
        return f'<div class="comp-grid">{shown}</div>'
    return (f'<div class="comp-grid">{shown}</div><details class="fxmore"><summary><span class="lbl">'
            f'Show all {len(items)}</span>{CHEV}</summary><div class="comp-grid">{"".join(items[visible:])}</div></details>')


parts = []
ucl = json.loads((SCRATCH / "ucl_stage.json").read_text(encoding="utf-8"))[:20]
slug_of = {t["team_sk"]: t.get("team_slug") for t in teams.values()}
ucl_rows = [row({"team_slug": slug_of.get(r["team_sk"]), "team_name": r["team_name"], "logo_url": None}, "club", "UEFA")
            for r in ucl]
cups = json.loads((SCRATCH / "cups_stage.json").read_text(encoding="utf-8"))
hidden = [f'<div data-confederation="UEFA"><div class="comp-grid">{"".join(ucl_rows[10:])}</div></div>']
for code in sorted({r["league_code"] for r in cups}, key=lambda c: comps[c]["region_rank"]):
    c = comps[code]
    top5 = [r for r in cups if r["league_code"] == code and int(r["pos"]) <= 6]
    rows_html = "".join(row({"team_slug": slug_of.get(r["team_sk"]), "team_name": r["team_name"], "logo_url": None},
                            "club", c["confederation"]) for r in top5)
    hidden.append(f'<div data-confederation="{c["confederation"]}"><div class="colhead">{html.escape(c["region_label_en"])}'
                  f'</div><div class="comp-grid">{rows_html}</div></div>')
total = 20 + 6 * len({r["league_code"] for r in cups})
per_region_top = [f'<div class="per-region" data-confederation="UEFA"><div class="comp-grid">{"".join(ucl_rows[:10])}</div></div>']
for code in sorted({r["league_code"] for r in cups}, key=lambda c: comps[c]["region_rank"]):
    c = comps[code]
    top5 = [r for r in cups if r["league_code"] == code and int(r["pos"]) <= 6]
    rows_html = "".join(row({"team_slug": slug_of.get(r["team_sk"]), "team_name": r["team_name"], "logo_url": None},
                            "club", c["confederation"]) for r in top5)
    per_region_top.append(f'<div class="per-region" data-confederation="{c["confederation"]}">'
                          f'<div class="comp-grid">{rows_html}</div></div>')
parts.append(f'<div class="fxgroup comp-category" data-entity-type="club"><div class="gh"><span class="nm">Top clubs</span></div>'
             f'<div class="global"><div class="comp-grid">{"".join(ucl_rows[:10])}</div><details class="fxmore"><summary>'
             f'<span class="lbl">Show all {total}</span>{CHEV}</summary>{"".join(hidden)}</details></div>'
             f'{"".join(per_region_top)}</div>')
for name, members in sorted(countries.items(), key=lambda kv: country_rank(*kv)):
    by_league = defaultdict(list)
    for t in members:
        by_league[league_of(t["team_sk"])].append(t)
    confs = [comps[c]["confederation"] for t in members for c in team_comps[t["team_sk"]] if c in comps]
    conf = max(set(confs), key=confs.count) if confs else ""
    sections = []
    for lc in sorted((c for c in by_league if c), key=lambda c: int(seed[c]["tier"] or 9)):
        c = comps[lc]
        clubs = sorted(by_league[lc], key=lambda t: ranks.get((lc, t["team_sk"]), 999))
        sections.append(f'<div class="colhead"><a class="cnm" href="/en/{c["slug"]}/"><span class="nm">'
                        f'{html.escape(c["competition_name"])}</span>{CHEV}</a></div>'
                        f'{grid([row(t, "club", conf) for t in clubs])}')
    if by_league.get(None):
        label = "Other clubs" if len(by_league) > 1 else "Clubs"
        others = sorted(by_league[None], key=lambda t: t["team_name"].casefold())
        sections.append(f'<div class="colhead">{label}</div>{grid([row(t, "club", conf) for t in others])}')
    parts.append(f'<div class="fxgroup comp-category" data-entity-type="club" data-confederation="{conf}">'
                 f'<div class="gh"><span class="nm">{html.escape(name)}</span>'
                 f'<span class="nm" style="font-weight:400;opacity:.6;margin-left:8px">{len(members)}</span></div>'
                 f'{"".join(sections)}</div>')

nst = {r["team_sk"]: (int(r["wc_stage"]), int(r["continental_stage"]))
       for r in json.loads((SCRATCH / "nations.json").read_text(encoding="utf-8"))}


ppm = {r["team_sk"]: float(r["ppm"]) for r in json.loads((SCRATCH / "quali.json").read_text(encoding="utf-8"))}


def nkey(t):
    s = nst.get(t["team_sk"], (0, 0))
    return (-s[0], -s[1], -ppm.get(t["team_sk"], -1), t["team_name"].casefold())


conf_of = {t["team_sk"]: conf for (_, _, conf), ms in nationals.items() for t in ms}
all_nat = sorted((t for ms in nationals.values() for t in ms), key=nkey)
top20 = [row(t, "national", conf_of[t["team_sk"]]) for t in all_nat[:20]]
per_region_nat = []
for (rank, region, conf), members in sorted(nationals.items()):
    ordered = [row(t, "national", conf) for t in sorted(members, key=nkey)]
    per_region_nat.append(f'<div class="per-region" data-confederation="{conf}">{grid(ordered, 10)}</div>')
nat_top = (f'<div class="fxgroup comp-category" data-entity-type="national"><div class="gh"><span class="nm">'
           f'Top national teams</span></div><div class="global">{grid(top20, 10)}</div>{"".join(per_region_nat)}</div>')
nat_groups = []
for (rank, region, conf), members in sorted(nationals.items()):
    ordered = [row(t, "national", conf) for t in sorted(members, key=nkey)]
    nat_groups.append(f'<div class="fxgroup comp-category global" data-entity-type="national" data-confederation="{conf}">'
                      f'<div class="gh"><span class="nm">{html.escape(region)}</span>'
                      f'<span class="nm" style="font-weight:400;opacity:.6;margin-left:8px">{len(members)}</span></div>'
                      f'{grid(ordered)}</div>')
parts.insert(1, nat_top)
parts.extend(nat_groups)
print("top 10 national teams:", [t["team_name"] for t in all_nat[:10]])
print("unranked national teams:", sum(1 for t in all_nat if nkey(t)[:3] == (0, 0, 1)))

start = page.index('<div class="comp-category">')
end = page.index("</div> </section>", start)
page = page[:start] + "".join(parts) + page[end:]
page = page.replace('<input class="seg-in" type="radio" name="region-filter" id="filter-region-fifa" value="FIFA">', "", 1)
page = page.replace('<label class="seg-btn" for="filter-region-fifa">World</label>', "", 1)
MOCK_CSS = ("<style>#filter-region-all:checked ~ .categories .per-region{display:none}"
            ".seg-in[name=region-filter]:not(#filter-region-all):checked ~ .categories .global{display:none}</style>")
page = page.replace("</head>", MOCK_CSS + "</head>", 1)
page = page.replace("<title>", "<title>Teams (mock) | ", 1).replace("<h1>Competitions</h1>", "<h1>Teams</h1>", 1)
page = page.replace('<span class="here">Competitions</span>', '<span class="here">Teams</span>', 1)
OUT.write_text(page, encoding="utf-8")
print(f"{len(teams)} teams; {len(countries)} club countries; {len(nationals)} national-team regions -> {OUT}")
print("first countries:", [n for n, m in sorted(countries.items(), key=lambda kv: country_rank(*kv))][:12])
