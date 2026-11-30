"""The team image of one team, 1080x1350, German or English, from the marts and the frozen `assets/`.

    python design-mocks/social/team.py <team_sk> --lang de|en
    -> design-mocks/social/out/team_<team_sk>_<lang>/team_<team_sk>_linkedin_<lang>.png
"""
import argparse
import importlib.util
import json
import math
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("social_player_base", HERE / "player.py")
player = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(player)
# The player module's own copies, so that every check raises the same `Refused`.
post, base = player.post, player.base

Refused, need, one, esc = base.Refused, base.need, base.one, base.esc
number, whole, agreed, place = player.number, player.whole, player.agreed, player.place

SHEETS = (*base.SHEETS, "team.css")
# The served values are floats; this is the largest difference that still counts as equal.
EXACT = 1e-6
# (mart metric key, format, label), in the image's order.
METRICS = (
    ("goals_per_match", "avg", {"de": "Tore", "en": "Goals"}),
    ("goals_against_per_match", "avg", {"de": "Gegentore", "en": "Goals against"}),
    ("shots_on_goal_per_match", "avg", {"de": "Schüsse aufs Tor", "en": "Shots on target"}),
    ("shots_on_goal_against_per_match", "avg", {"de": "Schüsse aufs Tor gegen", "en": "Shots on target against"}),
    ("shots_inside_box_pct", "pct", {"de": "Schüsse aus dem Strafraum", "en": "Shots inside box"}),
    ("finishing_efficiency_pct", "pct", {"de": "Abschlussquote", "en": "Goals per shot on target"}),
    ("passes_share_pct", "pct", {"de": "Ballbesitz", "en": "Possession"}),
)
# The mart ranks these best first, so its `rank` 1 is their lowest value.
LOWER_BETTER = {"goals_against_per_match", "shots_on_goal_against_per_match"}
TEXT = {
    "de": {
        "status": "Teamprofil",
        "facts": "<b>{place}</b> Platz · <b>{points}</b> {points_word} aus {played} Spielen · Tore {goals} ({diff})",
        "point": "Punkt",
        "points": "Punkte",
        "deserved": "Verdiente Punkte",
        "meaning": "Die Punkte, die man mit dieser Differenz der Schüsse aufs Tor in der Regel holt.",
        "line": "Linie: Zusammenhang beider Werte bei den {teams} Teams dieser Saison",
        "sotd": "Differenz der Schüsse aufs Tor",
        "gap": "Differenz",
        "x_axis": "Differenz der Schüsse aufs Tor pro Spiel",
        "league": "Saisonwerte im Ligavergleich",
        "marks": "Tore und Schüsse pro Spiel · Strich = Median · rechts = höherer Wert",
        "ranks": "Rang 1 = höchster Wert unter {teams} Teams",
        "fewer": "{label}: {count} Teams",
    },
    "en": {
        "status": "Team profile",
        "facts": "<b>{place}</b> place · <b>{points}</b> {points_word} from {played} matches · Goals {goals} ({diff})",
        "point": "point",
        "points": "points",
        "deserved": "Deserved points",
        "meaning": "The points a team with this shots on target difference usually earns.",
        "line": "Line: how the two relate across the {teams} teams this season",
        "sotd": "Shots on target difference",
        "gap": "Difference",
        "x_axis": "Shots on target difference per match",
        "league": "Season values against the league",
        "marks": "Goals and shots per match · tick = median · further right = higher value",
        "ranks": "1st = highest value among {teams} teams",
        "fewer": "{label}: {count} teams",
    },
}
LANGS = tuple(TEXT)

TEAM_COLUMNS = (
    "team_sk", "season_sk", "season_label", "league_code", "is_featured_season", "team_name", "played",
    "season_games_played", "stat_coverage_season_games", "goals_for", "goals_against", "goal_diff", "points",
    "latest_rank", "shots_on_goal_difference_per_match", "deserved_points", "deserved_points_gap",
)
BENCHMARK_COLUMNS = ("team_sk", "season_sk", "metric_key", "metric_value", "rank", "team_count", "league_median")
STANDING_COLUMNS = ("team_sk", "season_sk", "played", "points")
QUERIES = {
    "featured": f"""
        select team_sk, season_sk
        from `{base.MARTS}.mart_team_profile`
        where team_sk = @team_sk and is_featured_season""",
    "teams": f"""
        select {", ".join(TEAM_COLUMNS)}
        from `{base.MARTS}.mart_team_profile`
        where season_sk = @season_sk
        order by team_sk""",
    "benchmarks": f"""
        select {", ".join(BENCHMARK_COLUMNS)}
        from `{base.MARTS}.mart_team_competition_benchmarks`
        where season_sk = @season_sk
          and metric_key in ({", ".join(repr(key) for key, _, _ in METRICS)})
        order by metric_key, team_sk""",
    "standings": f"""
        select {", ".join(STANDING_COLUMNS)}
        from `{base.MARTS}.mart_standings`
        where season_sk = @season_sk""",
    "competitions": base.QUERIES["competitions"],
}

# The chart's size and margins in css pixels.
W, H, LEFT, RIGHT, TOP, BOTTOM = 484, 150, 34, 8, 6, 30
# The radius of another team's dot, and how far a label's glyphs reach: a character's width at most,
# and the height above and below the baseline.
DOT, NAME_CHAR, GAP_CHAR, ASCENT, DESCENT = 3.5, 6.9, 6.7, 9, 3
# Where a label may stand, as (anchor, x from the team's dot, baseline from the team's dot), best first.
NAME_PLACES = (
    ("start", 10, 4), ("end", -10, 4),
    *[
        (anchor, x, y)
        for y in (-9, 17, -12, 20, -15, 23, -18, 26, -22, 30, -27, 35)
        for anchor, x in (("start", 4), ("end", -4), ("middle", 0))
    ],
)
GAP_PLACES = tuple((anchor, x, y) for y in (6, -9, 18, -18, 27) for anchor, x in (("end", -7), ("start", 7)))


def integer(row, key, where):
    value = need(row, key, where)
    if isinstance(value, bool) or not isinstance(value, int):
        raise Refused(f"{where}: `{key}` is `{value}`, not a whole number")
    return value


def season_matches(teams):
    """The one match count of the league's teams: a line on season points holds for one count only."""
    counts = {
        need(team, key, f"team {team.get('team_sk')}")
        for team in teams for key in ("played", "season_games_played")
    }
    if len(counts) != 1:
        found = ", ".join(str(count) for count in sorted(counts))
        raise Refused(f"teams: the match counts are unequal ({found}), so one line on season points is wrong")
    return counts.pop()


def served_line(teams, games):
    """Slope and intercept, in points per match, of the straight line the served points lie on."""
    points = []
    for team in teams:
        where = f"team {team.get('team_sk')}"
        points.append((
            number(team, "shots_on_goal_difference_per_match", where),
            number(team, "deserved_points", where) / games,
        ))
    (low_x, low_y), (high_x, high_y) = min(points), max(points)
    if high_x - low_x <= EXACT:
        raise Refused("teams: every team has the same shots on target difference, so no line can be drawn")
    slope = (high_y - low_y) / (high_x - low_x)
    intercept = low_y - slope * low_x
    off = [x for x, y in points if abs(slope * x + intercept - y) * games > EXACT]
    if off:
        raise Refused(
            f"teams: the served deserved points of {len(off)} teams are not on one straight line "
            "(the warehouse caps them at 0 and 3 points per match)"
        )
    return slope, intercept


def check_table_points(rows, team_sk, season, games, points, name):
    """The image states the points beside the table's place, so the table must hold the same points.
    The profile's points come from results: a points deduction is only in the table."""
    where = f"table of {name}"
    current = [
        r for r in rows
        if r.get("team_sk") == team_sk and r.get("season_sk") == season and r.get("played") == games
    ]
    if not current:
        raise Refused(f"{where}: no row counts {games} matches")
    found = {need(r, "points", where) for r in current}
    if found != {points}:
        table = ", ".join(str(value) for value in sorted(found))
        raise Refused(f"{where}: it holds {table} points, the results give {points} (for example a points deduction)")


def metric_strip(rows, teams, team_sk, key):
    """One metric of the league: every ranked value, and the team's value, rank and median."""
    where = f"`{key}`"
    mine = one([r for r in rows if r["team_sk"] == team_sk], f"{where} of the team")
    count = agreed(rows, "team_count", where)
    ranked = {r["team_sk"] for r in rows}
    if not count == len(rows) == len(ranked):
        raise Refused(f"{where}: {len(rows)} rows do not stand for the {count} teams of `team_count`")
    if not ranked <= teams:
        raise Refused(f"{where}: a ranked team is not in the league's season")
    agreed(rows, "league_median", where)
    values = [number(r, "metric_value", where) for r in rows]
    value, median = mine["metric_value"], number(mine, "league_median", where)
    if not min(values) <= median <= max(values):
        raise Refused(f"{where}: the median lies outside the teams' values")
    higher = sum(other > value for other in values)
    best_first = sum(other < value for other in values) if key in LOWER_BETTER else higher
    if whole(mine, "rank", where) != 1 + best_first:
        raise Refused(f"{where}: rank {mine['rank']} does not follow from the teams' values")
    return {
        "key": key,
        "value": value,
        "median": median,
        # Rank 1 is the highest value in every row, so it is counted here for each of them.
        "rank": 1 + higher,
        "count": count,
        "low": min(values),
        "high": max(values),
        "others": [r["metric_value"] for r in rows if r["team_sk"] != team_sk],
    }


def model(data, team_sk, lang):
    """Every value the image states, checked. Raises `Refused` instead of leaving a gap."""
    teams = data["teams"]
    me = one([t for t in teams if t.get("team_sk") == team_sk], "the team in its featured season")
    if me.get("is_featured_season") is not True:
        raise Refused("team: this is not the team's featured season")
    season = need(me, "season_sk", "team")
    league = need(me, "league_code", "team")
    ids = {t.get("team_sk") for t in teams}
    if len(ids) != len(teams) or any(t.get("season_sk") != season or t.get("league_code") != league for t in teams):
        raise Refused("teams: the rows are not one row per team of one league season")
    games = season_matches(teams)
    slope, intercept = served_line(teams, games)

    name = need(me, "team_name", "team")
    if integer(me, "stat_coverage_season_games", name) != games:
        raise Refused(f"{name}: team stats cover {me['stat_coverage_season_games']} of {games} matches")
    points = integer(me, "points", name)
    check_table_points(data["standings"], team_sk, season, games, points, name)
    deserved, gap = me["deserved_points"], number(me, "deserved_points_gap", name)
    if abs(points - deserved - gap) > EXACT:
        raise Refused(f"{name}: points minus `deserved_points` is not `deserved_points_gap`")
    goals_for, goals_against = integer(me, "goals_for", name), integer(me, "goals_against", name)
    goal_diff = integer(me, "goal_diff", name)
    if goal_diff != goals_for - goals_against:
        raise Refused(f"{name}: `goal_diff` does not follow from the goals")

    dots = []
    for team in teams:
        season_points = integer(team, "points", f"team {team['team_sk']}")
        if season_points < 0:
            raise Refused(f"team {team['team_sk']}: the chart has no place for points below zero")
        dots.append((team["team_sk"], team["shots_on_goal_difference_per_match"], season_points))

    benchmarks = data["benchmarks"]
    if any(r.get("season_sk") != season for r in benchmarks):
        raise Refused("benchmarks: a row belongs to another season")
    metrics = [
        metric_strip([r for r in benchmarks if r["metric_key"] == key], ids, team_sk, key)
        for key, _, _ in METRICS
    ]

    return {
        "lang": lang,
        "team_sk": team_sk,
        "name": name,
        "league": base.competition_names(data)(league),
        "season": need(me, "season_label", name),
        "place": whole(me, "latest_rank", name),
        "points": points,
        "played": games,
        "goals_for": goals_for,
        "goals_against": goals_against,
        "goal_diff": goal_diff,
        "sotd": me["shots_on_goal_difference_per_match"],
        "deserved": deserved,
        "gap": gap,
        "teams": len(teams),
        "slope": slope,
        "intercept": intercept,
        "dots": dots,
        "metrics": metrics,
    }


def shown(value, kind, lang):
    text = base.fmt(value, kind)
    return text if lang == "de" else text.replace(",", ".")


def signed(value, lang):
    """One decimal with its sign; a value that rounds to zero has none."""
    size = shown(abs(value), "avg", lang)
    if float(size.replace(",", ".")) == 0:
        return size
    return ("+" if value > 0 else "−") + size


def axes(m):
    """The chart's limits: the shots on target difference to either side of zero, and the points."""
    reach = max(abs(x) for _, x, _ in m["dots"])
    x_limit = max(3, math.ceil(reach + 0.5))
    highest = max(
        max(points for _, _, points in m["dots"]),
        max((m["slope"] * x + m["intercept"]) * m["played"] for _, x, _ in m["dots"]),
    )
    for step in (10, 20, 25, 30, 40, 50):
        if highest <= 4 * step:
            return x_limit, step, max(1, math.ceil(highest / step - EXACT)) * step
    raise Refused(f"chart: {highest:.0f} points are more than the axis holds")


def line_ends(m, x_limit, y_top):
    """The served line across the chart, cut where it leaves the plot or the points a team can have."""
    slope, intercept, games = m["slope"], m["intercept"], m["played"]
    start, end = -x_limit, x_limit
    if slope:
        at_floor, at_ceiling = sorted((-intercept / slope, (min(y_top, 3 * games) / games - intercept) / slope))
        start, end = max(start, at_floor), min(end, at_ceiling)
    return [(x, (slope * x + intercept) * games) for x in (start, end)]


def label_box(place_of, text, char, at, own):
    anchor, x, y = place_of
    width = len(text) * char
    left = at + x - {"start": 0, "middle": width / 2, "end": width}[anchor]
    return left, own + y - ASCENT, left + width, own + y + DESCENT


def covers(box, x, y, radius):
    left, top, right, bottom = box
    return math.hypot(x - min(max(x, left), right), y - min(max(y, top), bottom)) < radius


def free(box, others, at, own, line, floor):
    """A label's place: inside the plot, on no other team's dot, and not across the gap line."""
    left, top, right, bottom = box
    if left < LEFT + 1 or right > W or top < 0 or bottom > floor - 1:
        return False
    if left < at < right and top < max(own, line) and bottom > min(own, line):
        return False
    return not any(covers(box, x, y, DOT) for x, y in others)


def label_places(name, gap_text, others, at, own, line, floor):
    """Where the team's name and the gap's value stand, so that every dot stays visible."""
    gaps = [(p, label_box(p, gap_text, GAP_CHAR, at, own)) for p in GAP_PLACES]
    gaps = [(p, box) for p, box in gaps if free(box, others, at, own, line, floor)]
    for name_place in NAME_PLACES:
        box = label_box(name_place, name, NAME_CHAR, at, own)
        if not free(box, others, at, own, line, floor):
            continue
        for gap_place, other in gaps:
            if box[2] <= other[0] or other[2] <= box[0] or box[3] <= other[1] or other[3] <= box[1]:
                return name_place, gap_place
    raise Refused("chart: there is no place for the team's name and gap value that leaves every dot visible")


def chart(m):
    lang, text = m["lang"], TEXT[m["lang"]]
    x_limit, step, y_top = axes(m)

    def sx(value):
        return LEFT + (value + x_limit) / (2 * x_limit) * (W - LEFT - RIGHT)

    def sy(value):
        return TOP + (y_top - value) / y_top * (H - TOP - BOTTOM)

    svg = [
        f'<svg class="scatter" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        f'<line class="ax" x1="{LEFT}" x2="{W - RIGHT}" y1="{sy(0)}" y2="{sy(0)}"/>'
        f'<line class="ax" x1="{LEFT}" x2="{LEFT}" y1="{TOP}" y2="{sy(0)}"/>',
    ]
    for value in range(0, y_top + 1, step):
        svg.append(f'<text class="tick" x="{LEFT - 6}" y="{sy(value) + 4}" text-anchor="end">{value}</text>')
    for value in range(1 - x_limit, x_limit):
        label = f"+{value}" if value > 0 else str(value).replace("-", "−")
        svg.append(
            f'<line class="ax" x1="{sx(value)}" x2="{sx(value)}" y1="{sy(0)}" y2="{sy(0) + 3}"/>'
            f'<text class="tick" x="{sx(value)}" y="{sy(0) + 14}" text-anchor="middle">{label}</text>'
        )
    svg.append(f'<text class="title" x="{(LEFT + W - RIGHT) / 2}" y="{H - 2}" text-anchor="middle">{text["x_axis"]}</text>')
    svg.append(
        f'<text class="title" transform="translate(9 {(TOP + sy(0)) / 2}) rotate(-90)" '
        f'text-anchor="middle">{text["points"].capitalize()}</text>'
    )
    (x1, y1), (x2, y2) = line_ends(m, x_limit, y_top)
    svg.append(f'<line class="fit" x1="{sx(x1)}" x2="{sx(x2)}" y1="{sy(y1)}" y2="{sy(y2)}"/>')
    others = [(sx(x), sy(points)) for team, x, points in m["dots"] if team != m["team_sk"]]
    svg += [f'<circle class="other" cx="{x:.1f}" cy="{y:.1f}" r="{DOT}"/>' for x, y in others]
    at, own, line = sx(m["sotd"]), sy(m["points"]), sy(m["deserved"])
    gap_text = signed(m["gap"], lang)
    name_place, gap_place = label_places(m["name"], gap_text, others, at, own, line, sy(0))

    def label(css, place_of, content):
        anchor, x, y = place_of
        anchored = "" if anchor == "start" else f' text-anchor="{anchor}"'
        return f'<text class="{css}" x="{at + x}" y="{own + y}"{anchored}>{content}</text>'

    svg += [
        f'<line class="gap" x1="{at}" x2="{at}" y1="{own}" y2="{line}"/>',
        f'<circle class="mine" cx="{at}" cy="{own}" r="5.5"/>',
        label("name", name_place, esc(m["name"])),
        label("gapv", gap_place, gap_text),
        "</svg>",
    ]
    return "".join(svg)


def strip_row(metric, kind, label, lang):
    def at(value):
        return f'style="left:{place(value, metric["low"], metric["high"]):.2f}%"'

    dots = "".join(f'<i class="chart-dot pdot" {at(value)}></i>' for value in metric["others"])
    return (
        f'<div class="srow"><span class="chart-name">{label}</span><span class="band"><span class="axis"></span>{dots}'
        f'<span class="med" {at(metric["median"])}></span>'
        f'<span class="medv" {at(metric["median"])}>{shown(metric["median"], kind, lang)}</span>'
        f'<i class="chart-dot chart-me pdot" {at(metric["value"])}></i></span>'
        f'<span class="val">{shown(metric["value"], kind, lang)}</span>'
        f'<span class="rank">{player.ordinal(metric["rank"], lang)}</span></div>'
    )


def page(m):
    lang = m["lang"]
    text = TEXT[lang]
    name = esc(m["name"])
    goal_diff = f'{m["goal_diff"]:+d}'.replace("-", "−") if m["goal_diff"] else "0"
    facts = text["facts"].format(
        place=player.ordinal(m["place"], lang),
        points=m["points"],
        points_word=text["point"] if m["points"] == 1 else text["points"],
        played=m["played"],
        goals=f'{m["goals_for"]}:{m["goals_against"]}',
        diff=goal_diff,
    )
    cards = "".join(
        f'<div class="card"><b>{value}</b><span>{label}</span></div>'
        for value, label in (
            (signed(m["sotd"], lang), text["sotd"]),
            (m["points"], text["points"].capitalize()),
            (shown(m["deserved"], "avg", lang), text["deserved"]),
            (signed(m["gap"], lang), text["gap"]),
        )
    )
    rows, fewer = [], []
    for metric, (_, kind, labels) in zip(m["metrics"], METRICS):
        rows.append(strip_row(metric, kind, labels[lang], lang))
        if metric["count"] < m["teams"]:
            fewer.append(text["fewer"].format(label=labels[lang], count=metric["count"]))
    ranks = " · ".join(filter(None, (text["ranks"].format(teams=m["teams"]), ", ".join(fewer))))
    links = "\n".join(f'<link rel="stylesheet" href="{sheet}">' for sheet in SHEETS)
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{name}</title>
{links}
</head>
<body class="fx" data-theme="dark"><main class="li">
<div class="li-brand">{base.logo()}</div>
<p class="status">{text["status"]} · {esc(m["league"])} {esc(m["season"])}</p>
<div class="thead"><img src="crests/{m["team_sk"]}-104.webp" alt=""><div><div class="tname">{name}</div>
<div class="tfacts">{facts}</div></div></div>
<h2>{text["deserved"]}</h2>
<p class="note">{text["meaning"]}<br>{text["line"].format(teams=m["teams"])}</p>
<div class="cards">{cards}</div>
{chart(m)}
<div class="cmpblock"><h2>{text["league"]}</h2>
<p class="note">{text["marks"]}<br>{ranks}</p>
<div class="srows">{"".join(rows)}</div></div>
</main>
</body></html>"""


# Writes into the page whether everything stands inside the image, for `check_fit` to read.
FIT_SCRIPT = """<script>
document.fonts.ready.then(function () {
  var all = function (selector, root) { return Array.from((root || document).querySelectorAll(selector)); };
  var box = function (part) { return part.getBoundingClientRect(); };
  var whole = all(".status, .tname, .tfacts, h2, .note, .card b, .card span, .val, .rank").every(function (part) {
    return box(part).left >= -0.5 && box(part).right <= 540.5 && part.scrollWidth <= part.clientWidth + 1;
  });
  var chart = box(document.querySelector(".scatter"));
  var plotLeft = chart.left + box(document.querySelector(".scatter .ax")).left - chart.left;
  var labels = all(".scatter .name, .scatter .gapv").every(function (label) {
    var text = box(label);
    // The measured glyphs, without the font box's room above them, stand on no other team's dot.
    var uncovered = all(".scatter .other").every(function (dot) {
      var d = box(dot);
      return d.right <= text.left + 0.5 || d.left >= text.right - 0.5
        || d.bottom <= text.top + 2.5 || d.top >= text.bottom - 0.5;
    });
    return uncovered && text.left >= plotLeft - 0.5 && text.right <= chart.right + 0.5;
  });
  var floor = box(all(".note")[1]).bottom;
  var rows = all(".srow").every(function (row) {
    var boxes = [row].concat(all(".chart-name, .medv, .val, .rank", row)).map(box);
    var top = Math.min.apply(null, boxes.map(function (b) { return b.top; }));
    var bottom = Math.max.apply(null, boxes.map(function (b) { return b.bottom; }));
    // A row starts below what stands above it and ends inside the image.
    var clear = top >= floor - 0.5 && bottom <= 675.5;
    floor = box(row).bottom;
    // A long label may run into the gap before the strip, never up to the strip itself.
    var name = row.querySelector(".chart-name");
    var end = box(name).left + Math.max(name.scrollWidth, box(name).width);
    var median = box(row.querySelector(".medv"));
    return clear && end <= box(row.querySelector(".band")).left - 2 && median.left >= end
      && median.right <= box(row.querySelector(".val")).right;
  });
  document.documentElement.setAttribute("data-fit", whole && labels && rows ? "yes" : "no");
});
</script>"""


def check_fit(source):
    """Refuses a team whose names or lines are longer than the image holds."""
    probe = source.with_name("fit.html")
    probe.write_text(source.read_text(encoding="utf-8").replace("</body>", FIT_SCRIPT + "</body>"), encoding="utf-8")
    found = re.search(r'<html[^>]*\sdata-fit="(yes|no)"', post.rendered_markup(probe))
    if not found:
        raise Refused("layout: Edge did not report whether the content fits")
    if found.group(1) != "yes":
        raise Refused("layout: the team's names or lines do not fit the image")


def fetch(team_sk):
    from google.cloud import bigquery

    client = bigquery.Client(project=base.PROJECT)

    def config(params, **kwargs):
        return bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter(*p) for p in params], **kwargs
        )

    def params(name, season=""):
        return {
            "featured": [("team_sk", "INT64", team_sk)],
            "teams": [("season_sk", "STRING", season)],
            "benchmarks": [("season_sk", "STRING", season)],
            "standings": [("season_sk", "STRING", season)],
            "competitions": [],
        }[name]

    estimate = sum(
        client.query(sql, job_config=config(params(name), dry_run=True, use_query_cache=False)).total_bytes_processed
        for name, sql in QUERIES.items()
    )
    print(f"BigQuery dry run: {estimate / 1e6:.1f} MB")
    if estimate >= base.MAX_BYTES:
        raise Refused(f"the read would be {estimate / 1e6:.0f} MB; the limit is {base.MAX_BYTES / 1e6:.0f} MB")

    billed = 0

    def run(name, season=""):
        nonlocal billed
        job = client.query(QUERIES[name], job_config=config(params(name, season), maximum_bytes_billed=base.MAX_BYTES))
        rows = [dict(r) for r in job.result()]
        billed += job.total_bytes_billed or 0
        return rows

    season = need(one(run("featured"), "featured season of the team"), "season_sk", "team")
    data = {name: run(name, season) for name in ("teams", "benchmarks", "standings", "competitions")}
    print(f"BigQuery billed: {billed / 1e6:.1f} MB")
    return json.loads(json.dumps(data, default=str, ensure_ascii=False))


def target_of(folder, team_sk, lang):
    return folder / f"team_{team_sk}_linkedin_{lang}.png"


def build(data, team_sk, lang, folder):
    markup = page(model(data, team_sk, lang))
    folder.mkdir(parents=True, exist_ok=True)
    target = target_of(folder, team_sk, lang)
    target.unlink(missing_ok=True)
    for name in (*SHEETS, "InterVariable.woff2"):
        shutil.copyfile(base.ASSETS / name, folder / name)
    player.fetch_crest(team_sk, folder / "crests")
    source = folder / "index.html"
    source.write_text(markup, encoding="utf-8")
    check_fit(source)
    base.screenshot(source, target)
    return target


def main(argv=None, read=fetch, draw=build):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("team_sk", type=int, help="the team's `team_sk` in the marts")
    parser.add_argument("--lang", choices=LANGS, required=True, help="the image's language")
    parser.add_argument("--data", type=Path, help="draw from a saved data.json instead of reading BigQuery")
    args = parser.parse_args(argv)
    folder = base.OUT / f"team_{args.team_sk}_{args.lang}"
    try:
        target_of(folder, args.team_sk, args.lang).unlink(missing_ok=True)
        if args.data:
            data = json.loads(args.data.read_text(encoding="utf-8"))
            if not any(t.get("team_sk") == args.team_sk for t in data["teams"]):
                raise Refused(f"{args.data} holds another league")
        else:
            data = read(args.team_sk)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        target = draw(data, args.team_sk, args.lang, folder)
    except Refused as why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 1
    print(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
