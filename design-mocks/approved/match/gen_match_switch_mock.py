"""Mock for the "Show all metrics" switch on the match page (#132, approved): the played match's Match stats
and the upcoming match's Form comparison.

The rule, as approved for the Team page (#134): a comparison shows the key metrics (the catalogue's
is_key_metric, 14 team metrics) with the switch off; on, every metric in its place, the order never
changing. Shots off target and Blocked shots are dropped from the pages. The switch sits at the top of
the comparison, right-aligned, off by default, neutral when on.
"""
import csv
import json
import re
from pathlib import Path

REPO = Path(r"C:/01_Projects/football-data-pipeline")
DIST = REPO / "site_v2/dist"
OUT = Path(__file__).parent
strings = (REPO / "site_v2/src/i18n/strings.ts").read_text(encoding="utf-8")
CAT = {r["metric_id"]: r for r in csv.DictReader(open(REPO / "dbt_project/seeds/metric_catalogue.csv", encoding="utf-8"))}
SERVED = json.loads((REPO / "site_v2/src/data/metric_rows.json").read_text(encoding="utf-8"))["rows"]
KEY = {"goals_per_match", "goals_against_per_match", "shots_per_match", "shots_on_goal_per_match",
       "shots_on_goal_against_per_match", "passes_per_match", "passes_accuracy_pct", "passes_share_pct",
       "duels_per_match", "duels_won_pct", "defensive_actions_per_match", "fouls_per_match",
       "cards_yellow_per_match", "cards_red_per_match"}
DROPPED = {"shots_off_target_per_match", "shots_blocked_per_match"}
SHARE_BY_COUNT = {"clean_sheets_pct", "shots_inside_box_pct", "duels_won_pct", "dribbles_success_pct", "saves_pct"}


def label(key):
    m = re.search(r'"%s": "([^"]*)"' % re.escape(key), strings)
    return m.group(1) if m else key


# a row on the page is known by its name and whether it says "percentage" (two metrics can share a name)
BY_NAME = {}
for r in SERVED:
    pct = r["metric_id"] in SHARE_BY_COUNT
    BY_NAME[(label(r["label_i18n_key"]), pct)] = r["metric_id"]
BY_NAME[("Clean sheets", True)] = "clean_sheets"

CSS = ('<style>.tsw:not(:checked) ~ * .t3, .tsw:not(:checked) ~ * .t3g { display: none; } '
       '.tsw { position: absolute; opacity: 0; width: 1px; height: 1px; pointer-events: none; } '
       '.tsw-lbl { display: flex; align-items: center; justify-content: flex-end; gap: 10px; margin: 4px 0 6px; '
       'font-size: 13px; font-weight: 600; color: var(--ink-2); cursor: pointer; } '
       '.tsw-track { position: relative; width: 36px; height: 20px; border-radius: 10px; background: var(--sunk); '
       'border: 1px solid var(--line); flex: 0 0 auto; } '
       '.tsw-knob { position: absolute; top: 2px; left: 2px; width: 14px; height: 14px; border-radius: 50%; '
       'background: var(--ink-2); transition: transform .15s; } '
       '.tsw:checked ~ .tsw-lbl .tsw-track { background: var(--ink-2); border-color: var(--ink-2); } '
       '.tsw:checked ~ .tsw-lbl .tsw-knob { transform: translateX(16px); background: var(--page); } '
       '.tsw:focus-visible ~ .tsw-lbl .tsw-track { outline: 2px solid var(--accent); outline-offset: 2px; } '
       '.mp .formhead .h { font-size: 14px; font-weight: 600; color: var(--ink); } '
       '.mockbar{font:600 12px/1.45 system-ui,sans-serif;background:#fff3c4;color:#3a2f00;padding:8px 16px;'
       'border-bottom:1px solid #e0c96a} .mockbar a{color:inherit;margin-right:10px} .mockbar .note{font-weight:400;display:block}'
       '</style>')
SWITCH = ('<input class="tsw" type="checkbox" role="switch" id="{id}"><label class="tsw-lbl" for="{id}">Show all metrics'
          '<span class="tsw-track" aria-hidden="true"><span class="tsw-knob"></span></span></label>')


def balanced_div(h, start):
    depth = 0
    for m in re.finditer(r"<(/?)div\b[^>]*>", h[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return start + m.end()
    raise ValueError("unbalanced")


def apply(h, n_block):
    unknown, counts = [], {"key": 0, "all": 0, "dropped": 0}
    starts = [m.start() for m in re.finditer(r'<div class="cmp"', h)]
    for k, s in enumerate(reversed(starts)):
        e = balanced_div(h, s)
        block = h[s:e]
        # rows, in order; a group heading is hidden when none of its rows is key
        parts = re.split(r'(<div class="mgroup">[^<]*</div>)', block)
        out = [parts[0]]
        for i in range(1, len(parts), 2):
            head, body = parts[i], parts[i + 1]
            new_body, any_key = [], False
            pos = 0
            for m in re.finditer(r'<div class="mrow">', body):
                if m.start() < pos:
                    continue
                re_end = balanced_div(body, m.start())
                new_body.append(body[pos:m.start()])
                row = body[m.start():re_end]
                lab = re.search(r'<div class="mlabel">([^<]*)(?:<small>([^<]*)</small>)?', row)
                name, small = lab.group(1).strip(), (lab.group(2) or "").strip()
                mid = BY_NAME.get((name, small == "percentage")) or BY_NAME.get((name, False))
                if mid in DROPPED:
                    counts["dropped"] += 1
                elif mid is None:
                    unknown.append(name)
                    new_body.append(row.replace('<div class="mrow">', '<div class="mrow t3">', 1))
                    counts["all"] += 1
                else:
                    is_key = mid in KEY
                    any_key |= is_key
                    counts["all"] += 1
                    counts["key"] += is_key
                    new_body.append(row if is_key else row.replace('<div class="mrow">', '<div class="mrow t3">', 1))
                pos = re_end
            new_body.append(body[pos:])
            out.append(head if any_key else head.replace('class="mgroup"', 'class="mgroup t3g"', 1))
            out.append("".join(new_body))
        sid = f"tsw-{n_block}-{k}"
        h = h[:s] + SWITCH.format(id=sid) + "".join(out) + h[e:]
    return h, unknown, counts


PAGES = [("match_played.html", "Played match: Match stats",
          DIST / "en/bundesliga/matches/2026-09-05-tsg-1899-hoffenheim-vs-borussia-dortmund/index.html"),
         ("match_upcoming.html", "Upcoming match: Form comparison",
          DIST / "en/2-bundesliga/matches/2026-10-18-arminia-bielefeld-vs-vfl-osnabruck/index.html")]
nav = " ".join(f'<a href="{o}">{t}</a>' for o, t, _ in PAGES)
for i, (out, title, src) in enumerate(PAGES):
    h, unknown, counts = apply(src.read_text(encoding="utf-8"), i)
    h = h.replace("</head>", CSS + "</head>", 1)
    bar = (f'<div class="mockbar">MOCK: the "Show all metrics" switch on the match page · {nav}'
           f'<span class="note">{title}: off shows the key metrics, on shows all, in their places. '
           f'Shots off target and Blocked shots are dropped.</span></div>')
    h = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + bar, h, count=1)
    (OUT / out).write_text(h, encoding="utf-8")
    print(out, counts, "unknown rows:", unknown)
