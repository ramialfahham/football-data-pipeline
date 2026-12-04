"""The Deserved points table of a league, 1080x1350, English, from the marts and the frozen `assets/`.

    python design-mocks/social/league.py <league_code> [<league_code> ...]
    python design-mocks/social/league.py --all --pdf
    -> design-mocks/social/out/league_<league_code>/<league_code>_deserved_en.png
    -> design-mocks/social/out/league_deserved_carousel.pdf (with --pdf)
"""
import argparse
import importlib.util
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("social_prematch_base", HERE / "prematch.py")
p = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p)

Refused = p.Refused
# The display list and the carousel's order: (league_code, name).
LEAGUES = (("PL", "Premier League"), ("PD", "La Liga"), ("BL1", "Bundesliga"), ("SA", "Serie A"), ("L1", "Ligue 1"))
# The column heads. The site has no short forms of these metrics yet (`SHORT_TERMS` in
# `site_v2/src/i18n/strings.ts`); swap these when it has.
HEADS = {"sotd": "SoT diff.", "per_match": "per match", "deserved": "Deserved", "points": "Pts", "gap": "Diff."}
FOOTER = (
    f"{HEADS['sotd']} = shots on target difference per match · {HEADS['deserved']} = deserved points "
    "(what a team with this shots on target difference usually earns) · "
    f"{HEADS['points']} = points · {HEADS['gap']} = points minus deserved points. Ranked by deserved points."
)
COLUMNS = (
    "team_sk", "team_name", "season_label", "season_games_played", "points",
    "shots_on_goal_difference_per_match", "deserved_points", "deserved_points_gap", "deserved_rank",
)
QUERY = f"""
    select {", ".join(COLUMNS)}
    from `{p.MARTS}.mart_team_profile`
    where league_code = @league_code
      and season_label = (
        select max(season_label) from `{p.MARTS}.mart_team_profile`
        where league_code = @league_code and deserved_rank is not null)
    order by deserved_rank"""

CSS = """<style>
.dt{margin-top:10px;font-size:10px}
.dt .r{display:grid;grid-template-columns:1.4rem minmax(0,1fr) 3.2rem 3.4rem 2.2rem 2.2rem;gap:0 6px;align-items:center;height:21.5px;border-bottom:1px solid var(--line,#262b33)}
.dt .h{height:30px;font-size:8.5px;opacity:.75;align-items:end;padding-bottom:3px;line-height:1.1}
.dt .n{text-align:right;font-variant-numeric:tabular-nums}
.dt .nm{display:flex;align-items:center;gap:5px;white-space:nowrap;overflow:hidden;font-weight:600}
.dt .nm img{width:14px;height:14px;object-fit:contain}
.dt .k{font-weight:800}
.dt .hs{display:block;font-weight:400;opacity:.8}
.foot{margin-top:9px;font-size:8.5px;opacity:.75;line-height:1.35}
</style>"""


def signed(value):
    value = round(value, 1)
    return f"{'+' if value > 0 else '−' if value < 0 else ''}{abs(value):.1f}"


def fetch(league_code):
    from google.cloud import bigquery

    client = bigquery.Client(project=p.PROJECT)
    config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("league_code", "STRING", league_code)],
        maximum_bytes_billed=p.MAX_BYTES,
    )
    job = client.query(QUERY, job_config=config)
    rows = [dict(r) for r in job.result()]
    print(f"{league_code}: BigQuery billed {(job.total_bytes_billed or 0) / 1e6:.1f} MB")
    return rows


def model(league_code, rows):
    if not rows:
        raise Refused(f"{league_code}: the marts hold no season with deserved points")
    for row in rows:
        for column in COLUMNS:
            if row[column] is None:
                raise Refused(f"{league_code}: {row['team_name']} has no {column}")
    seasons = {row["season_label"] for row in rows}
    if len(seasons) != 1:
        raise Refused(f"{league_code}: the season is not one: {', '.join(sorted(seasons))}")
    for row in rows:
        if row["deserved_rank"] != 1 + sum(o["deserved_points"] > row["deserved_points"] for o in rows):
            raise Refused(f"{league_code}: the deserved rank of {row['team_name']} does not follow from the deserved points")
    played = [row["season_games_played"] for row in rows]
    low, high = min(played), max(played)
    return {"season": seasons.pop(), "matchday": f"Matchday {low}" if low == high else f"Matchdays {low}–{high}", "rows": rows}


def page(name, m):
    head = (
        f'<div class="r h"><span class="n">#</span><span></span>'
        f'<span class="n">{HEADS["sotd"]}<span class="hs">{HEADS["per_match"]}</span></span>'
        f'<span class="n">{HEADS["deserved"]}</span><span class="n">{HEADS["points"]}</span>'
        f'<span class="n">{HEADS["gap"]}</span></div>'
    )
    body = "".join(
        f'<div class="r"><span class="n">{r["deserved_rank"]}</span>'
        f'<span class="nm"><img src="crests/{r["team_sk"]}-104.webp" alt="">{p.esc(r["team_name"])}</span>'
        f'<span class="n">{signed(r["shots_on_goal_difference_per_match"])}</span>'
        f'<span class="n k">{r["deserved_points"]:.1f}</span><span class="n">{r["points"]}</span>'
        f'<span class="n">{signed(r["deserved_points_gap"])}</span></div>'
        for r in m["rows"]
    )
    links = "\n".join(f'<link rel="stylesheet" href="{s}">' for s in p.SHEETS)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{name}</title>{links}{CSS}</head>
<body class="fx" data-theme="dark"><main class="li"><div class="li-brand">{p.logo()}</div>
<header class="mast"><div class="status-word">Deserved points · {name}</div>
<div class="kick facts-line"><span>Season {m["season"]}</span><span>{m["matchday"]}</span></div></header>
<section><div class="dt">{head}{body}</div>
<div class="foot">{FOOTER}</div></section>
</main></body></html>"""


def target_of(folder, league_code):
    return folder / f"{league_code}_deserved_en.png"


def build(league_code, name, folder, rows):
    m = model(league_code, rows)
    markup = page(name, m)
    folder.mkdir(parents=True, exist_ok=True)
    target = target_of(folder, league_code)
    target.unlink(missing_ok=True)
    for sheet in (*p.SHEETS, "InterVariable.woff2"):
        shutil.copyfile(p.ASSETS / sheet, folder / sheet)
    p.fetch_crests([r["team_sk"] for r in m["rows"]], folder / "crests")
    source = folder / "index.html"
    source.write_text(markup, encoding="utf-8")
    p.screenshot(source, target)
    played = [r["season_games_played"] for r in m["rows"]]
    print(f"{league_code}: {len(m['rows'])} teams, {min(played)} to {max(played)} games played")
    return target


def carousel(targets):
    from PIL import Image

    images = [Image.open(t).convert("RGB") for t in targets]
    target = p.OUT / "league_deserved_carousel.pdf"
    images[0].save(target, save_all=True, append_images=images[1:], resolution=150)
    return target


def main(argv=None, read=fetch, draw=build):
    names = dict(LEAGUES)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("leagues", nargs="*", help="league codes: " + ", ".join(names))
    parser.add_argument("--all", action="store_true", help="every league of the carousel, in its order")
    parser.add_argument("--pdf", action="store_true", help="join the images into one carousel PDF")
    args = parser.parse_args(argv)
    codes = [code for code, _ in LEAGUES] if args.all else args.leagues
    if not codes:
        parser.error("name a league or pass --all")
    if any(code not in names for code in codes):
        parser.error("a league is one of " + ", ".join(names))
    if args.pdf and not args.all:
        parser.error("--pdf joins all leagues: pass --all")
    try:
        targets = [draw(code, names[code], p.OUT / f"league_{code}", read(code)) for code in codes]
        for target in targets:
            print(target)
        if args.pdf:
            print(carousel(targets))
    except Refused as why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
