import json
import re
import sys

S = sys.argv[1]
nst = {r["team_sk"]: (int(r["wc_stage"]), int(r["continental_stage"]))
       for r in json.load(open(f"{S}/nations.json"))}
h = open(f"{S}/teams_v16.html", encoding="utf-8").read()
for block in re.findall(r'<div class="per-region" data-confederation="([A-Z]+)">(.*?)</div></div>', h):
    pass
teams = {r["team_sk"]: r for r in json.load(open(f"{S}/teams.json", encoding="utf-8"))}
by_name = {t["team_name"]: sk for sk, t in teams.items()}
for chunk in h.split('<div class="per-region" data-confederation="')[1:]:
    conf = chunk.split('"', 1)[0]
    body = chunk.split('<div class="per-region"', 1)[0].split('<div class="fxgroup', 1)[0]
    if 'data-entity-type="national"' not in body:
        continue
    names = re.findall(r'comp-name">([^<]+)<', body)
    ranked = [n for n in names if nst.get(by_name.get(n), (0, 0)) != (0, 0)]
    print(conf, len(names), "ranked by a tournament:", len(ranked), "| first unranked:",
          next((n for n in names if n not in ranked), None))
