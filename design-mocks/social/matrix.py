"""The leader per position and metric across seven leagues, 1080x1350, English, from the marts and the frozen `assets/`.

    python design-mocks/social/matrix.py
    -> design-mocks/social/out/matrix/top7_matrix_en.png
"""
import importlib.util
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("social_prematch_base", HERE / "prematch.py")
p = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p)

Refused = p.Refused
LEAGUES = (
    ("PL", "Premier League"), ("PD", "La Liga"), ("BL1", "Bundesliga"), ("SA", "Serie A"), ("L1", "Ligue 1"),
    ("ED", "Eredivisie"), ("LP", "Liga Portugal"),
)
# (metric_key, column head)
METRICS = (
    ("scorer_points_per90", "Goals and assists"), ("passes_key_per90", "Key passes"),
    ("ball_actions_per90", "Ball actions"),
)
# (position_group, row label)
POSITIONS = (
    ("ATT", "Forwards"), ("AM", "Attacking midfield"), ("CM", "Central midfield"), ("DM", "Defensive midfield"),
    ("DEF", "Defenders"),
)
# The most the ranking floor grows to, the dbt var `player_min_minutes`.
MIN_MINUTES = 270
QUERY = f"""
    with latest as (
        select league_code, max(season_api_year) as season_api_year
        from `{p.MARTS}.mart_player_competition_benchmarks`
        where league_code in unnest(@leagues)
        group by league_code
    ),
    leaders as (
        select b.player_sk, b.season_sk, b.season_label, b.league_code, b.player_name,
            b.position_group, b.metric_key, b.metric_value, b.minutes
        from `{p.MARTS}.mart_player_competition_benchmarks` as b
        inner join latest using (league_code, season_api_year)
        where b.metric_key in unnest(@metrics)
        qualify rank() over (partition by b.position_group, b.metric_key order by b.metric_value desc) = 1
    )
    select l.*, f.team_sk,
        (select count(*) from latest) as league_count,
        (select count(distinct season_api_year) from latest) as season_count
    from leaders as l
    left join `{p.MARTS}.mart_player_profile` as f using (player_sk, season_sk)
    order by l.player_name"""

CSS = """<style>
.mx-row{display:grid;grid-template-columns:68px repeat(3,minmax(0,1fr));column-gap:8px;align-items:center;padding:6px 0;border-bottom:1px solid var(--line)}
.mx-row:has(+.mx-foot){border-bottom:0}
.mx-head{margin-top:8px;padding:0 0 8px;border-bottom:1px solid var(--div);font-size:12px;font-weight:700;color:var(--ink);text-align:right;align-items:end}
.mx-pos{font-size:11.5px;font-weight:700;color:var(--muted);line-height:1.25}
.mx-c{text-align:right;min-width:0}
.mx-n{display:flex;justify-content:flex-end;align-items:center;gap:5px;font-size:12.5px;line-height:1.15;color:var(--ink)}
.mx-n img{width:16px;height:16px;object-fit:contain}
.mx-c b{display:block;margin-top:3px;font-size:19px;line-height:1.15;font-variant-numeric:tabular-nums;color:var(--ink)}
.mx-c small{display:block;font-size:10.5px;color:var(--muted)}
.mx-foot{margin-top:10px;padding-top:9px;border-top:1px solid var(--div);font-size:10px;line-height:1.45;text-align:center;color:var(--muted)}
</style>"""


def fetch():
    from google.cloud import bigquery

    client = bigquery.Client(project=p.PROJECT)
    config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ArrayQueryParameter("leagues", "STRING", [code for code, _ in LEAGUES]),
            bigquery.ArrayQueryParameter("metrics", "STRING", [key for key, _ in METRICS]),
        ],
        maximum_bytes_billed=p.MAX_BYTES,
    )
    job = client.query(QUERY, job_config=config)
    rows = [dict(r) for r in job.result()]
    print(f"BigQuery billed {(job.total_bytes_billed or 0) / 1e6:.1f} MB")
    return rows


def model(rows):
    if any(row["league_count"] != len(LEAGUES) or row["season_count"] != 1 for row in rows):
        raise Refused("a league is missing, or the leagues are not in one season")
    seasons = {row["season_label"] for row in rows}
    if len(seasons) != 1:
        raise Refused(f"the season is not one: {', '.join(sorted(map(str, seasons)))}")
    cells = {}
    for row in rows:
        if row["team_sk"] is None:
            raise Refused(f"{row['player_name']} has no club")
        cells.setdefault((row["position_group"], row["metric_key"]), []).append(row)
    for position, _ in POSITIONS:
        for key, _ in METRICS:
            if (position, key) not in cells:
                raise Refused(f"no leader for {position} in {key}")
    return {"season": seasons.pop(), "cells": cells}


def cell(leaders):
    names = "".join(
        f'<span class="mx-n"><img src="crests/{r["team_sk"]}-104.webp" alt="">{p.esc(r["player_name"])}</span>'
        for r in leaders
    )
    value = p.rounded(leaders[0]["metric_value"], "0.1")
    minutes = " / ".join(f'{r["minutes"]:,}' for r in leaders)
    return f'<div class="mx-c">{names}<b>{value}</b><small>{minutes} min</small></div>'


def page(m):
    head = '<div class="mx-row mx-head"><div></div>' + "".join(f"<div>{label}</div>" for _, label in METRICS) + "</div>"
    body = "".join(
        f'<div class="mx-row"><div class="mx-pos">{label}</div>'
        + "".join(cell(m["cells"][(position, key)]) for key, _ in METRICS)
        + "</div>"
        for position, label in POSITIONS
    )
    links = "\n".join(f'<link rel="stylesheet" href="{s}">' for s in p.SHEETS)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Top players by position</title>{links}{CSS}</head>
<body class="fx" data-theme="dark"><main class="li"><div class="li-brand">{p.logo()}</div>
<header class="mast"><div class="status-word">Top players by position</div>
<div class="kick facts-line"><span>{len(LEAGUES)} European leagues {m["season"]}</span><span>Per 90 minutes</span></div></header>
<section>{head}{body}<div class="mx-foot">{", ".join(name for _, name in LEAGUES)}.<br>
At least half their team's minutes in the position (max. {MIN_MINUTES}).<br>
Ball actions: passes, shots, dribbles, tackles, interceptions, blocks and saves.</div></section>
</main></body></html>"""


def build(folder, rows):
    m = model(rows)
    markup = page(m)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "top7_matrix_en.png"
    target.unlink(missing_ok=True)
    for sheet in (*p.SHEETS, "InterVariable.woff2"):
        shutil.copyfile(p.ASSETS / sheet, folder / sheet)
    p.fetch_crests(sorted({r["team_sk"] for r in rows}), folder / "crests")
    source = folder / "index.html"
    source.write_text(markup, encoding="utf-8")
    p.screenshot(source, target)
    return target


def main(read=fetch, draw=build):
    try:
        print(draw(p.OUT / "matrix", read()))
    except Refused as why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
