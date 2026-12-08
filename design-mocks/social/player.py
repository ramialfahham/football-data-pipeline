"""The player image of one player, 1080x1350, German or English, from the marts and the frozen `assets/`.

    python design-mocks/social/player.py <player_sk> --lang de|en
    -> design-mocks/social/out/player_<player_sk>_<lang>/player_<player_sk>_linkedin_<lang>.png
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
_spec = importlib.util.spec_from_file_location("social_postmatch_base", HERE / "postmatch.py")
post = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(post)
# The post-match module's own copy, so that its fit check raises the same `Refused`.
base = post.base

Refused, need, one, esc = base.Refused, base.need, base.one, base.esc

SHEETS = (*base.SHEETS, "player.css")
# The most the ranking floor grows to, the dbt var `player_min_minutes`.
MIN_MINUTES = 270
# The player metrics the catalogue flags `is_key_metric`, in its order, with the site's labels.
# All are higher_better.
METRICS = (
    ("scorer_points_per90", {"de": "Scorerpunkte", "en": "Goals and assists"}),
    ("shots_on_goal_per90", {"de": "Schüsse aufs Tor", "en": "Shots on target"}),
    ("passes_per90", {"de": "Pässe", "en": "Passes"}),
    ("passes_key_per90", {"de": "Schlüsselpässe", "en": "Key passes"}),
    ("ball_actions_per90", {"de": "Ballaktionen", "en": "Ball actions"}),
    ("duels_won_per90", {"de": "Gewonnene Zweikämpfe", "en": "Duels won"}),
    ("defensive_actions_per90", {"de": "Defensivaktionen", "en": "Defensive actions"}),
)
TEXT = {
    "de": {
        "status": "Spielerprofil",
        "section": "Im Vergleich zu anderen Spielern",
        "ranked": "Rang unter {among} mit mindestens der Hälfte der Mannschaftsminuten (max. {cap})",
        "per90": "Alle Werte pro 90 Minuten.",
        "sample": "{name}: {minutes} Minuten {role} in {appearances} Einsätzen",
        "season": "Alle Vereinswettbewerbe",
        "cards": ("Einsätze", "Tore", "Vorlagen"),
        "others": "Andere {others}",
        "median": "Median",
        "age": "Alter {age}",
        "height": "{n} cm",
    },
    "en": {
        "status": "Player profile",
        "section": "Compared with other players",
        "ranked": "Ranked among {among} with at least half their team's minutes (max. {cap})",
        "per90": "Per 90 minutes.",
        "sample": "{name}: {minutes} minutes {role} in {appearances} appearances",
        "season": "All club competitions",
        "cards": ("Appearances", "Goals", "Assists"),
        "others": "Other {others}",
        "median": "Median",
        "age": "Age {age}",
        "height": "{n} cm",
    },
}
# Per pool of the Player page: the facts line's word, the word after "among", the words of the
# player's own minutes, and the legend's other players.
POSITIONS = {
    "de": {
        "ATT": ("Stürmer", "Stürmern", "als Stürmer", "Stürmer"),
        "MID": ("Mittelfeldspieler", "Mittelfeldspielern", "als Mittelfeldspieler", "Mittelfeldspieler"),
        "DEF": ("Verteidiger", "Verteidigern", "als Verteidiger", "Verteidiger"),
        "DM": ("Defensiver Mittelfeldspieler", "defensiven Mittelfeldspielern",
               "als defensiver Mittelfeldspieler", "defensive Mittelfeldspieler"),
        "CM": ("Zentraler Mittelfeldspieler", "zentralen Mittelfeldspielern",
               "als zentraler Mittelfeldspieler", "zentrale Mittelfeldspieler"),
        "AM": ("Offensiver Mittelfeldspieler", "offensiven Mittelfeldspielern",
               "als offensiver Mittelfeldspieler", "offensive Mittelfeldspieler"),
    },
    "en": {
        "ATT": ("Forward", "forwards", "as a forward", "forwards"),
        "MID": ("Midfielder", "midfielders", "as a midfielder", "midfielders"),
        "DEF": ("Defender", "defenders", "as a defender", "defenders"),
        "DM": ("Defensive midfielder", "defensive midfielders", "as a defensive midfielder",
               "defensive midfielders"),
        "CM": ("Central midfielder", "central midfielders", "as a central midfielder",
               "central midfielders"),
        "AM": ("Attacking midfielder", "attacking midfielders", "as an attacking midfielder",
               "attacking midfielders"),
    },
}
# The served nation is its English name. A German image draws only a nation listed here.
GERMAN_NATIONS = {"Spain": "Spanien"}
LANGS = tuple(TEXT)

PROFILE_COLUMNS = (
    "player_sk", "season_sk", "season_api_year", "season_label", "league_code", "entity_type", "is_featured_season",
    "player_name", "player_nationality", "player_age", "player_height", "position_group", "position_role",
    "current_club_team_sk", "current_club_name",
)
PEER_COLUMNS = (
    "player_sk", "season_sk", "position_group", "page_tab", "metric_key", "metric_value", "peer_median",
    "peer_count", "position_player_count", "rank_best_first", "minutes", "appearances",
)
CARD_KEYS = ("appearances", "goals_player", "assists_player")
QUERIES = {
    "cards": f"""
        select metric_key, metric_value
        from `{base.MARTS}.mart_player_window_metrics`
        where player_sk = @player_sk and page_tab = 'club' and is_card
          and metric_key in ({", ".join(repr(key) for key in CARD_KEYS)})""",
    "shirt": f"""
        select distinct shirt_number
        from `{base.MARTS}.mart_player_fixture_stats`
        where player_sk = @player_sk and team_sk = @team_sk and season_api_year = @season_year
          and page_tab = 'club' and has_stat_line""",
    "profile": f"""
        select {", ".join(PROFILE_COLUMNS)}
        from `{base.MARTS}.mart_player_profile`
        where player_sk = @player_sk and is_featured_season""",
    "peers": f"""
        select {", ".join(PEER_COLUMNS)}
        from `{base.MARTS}.mart_player_competition_benchmarks`
        where season_sk = @season_sk and position_group = @position_group
          and metric_key in ({", ".join(repr(key) for key, _ in METRICS)})
        order by metric_key, player_sk""",
    "competitions": base.QUERIES["competitions"],
}


def pool_of(profile):
    """The position the Player page names and compares in: a midfielder's role, else the group."""
    group = need(profile, "position_group", "profile")
    if group == "GK":
        raise Refused("profile: a goalkeeper has another metric set on the Player page; this image has none")
    pool = (profile.get("position_role") or group) if group == "MID" else group
    if any(pool not in words for words in POSITIONS.values()):
        raise Refused(f"profile: the position `{pool}` has no word")
    return pool


def featured(rows):
    """The player's one featured season, which must be a club season."""
    profile = one(rows, "featured season of the player")
    if profile.get("is_featured_season") is not True:
        raise Refused("profile: this is not the player's featured season")
    if need(profile, "entity_type", "profile") != "club":
        raise Refused("profile: the featured season is not a club season")
    return profile


def nation_word(nation, lang):
    if lang == "en":
        return nation
    if nation not in GERMAN_NATIONS:
        raise Refused(f"profile: the nation `{nation}` has no German word in `GERMAN_NATIONS`")
    return GERMAN_NATIONS[nation]


def whole(row, key, where):
    value = need(row, key, where)
    if isinstance(value, bool) or not re.fullmatch(r"[1-9]\d*", str(value)):
        raise Refused(f"{where}: `{key}` is `{value}`, not a whole number above zero")
    return int(value)


def number(row, key, where):
    value = need(row, key, where)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise Refused(f"{where}: `{key}` is `{value}`, not a number")
    return value


def agreed(rows, key, where):
    """The one value every row holds."""
    values = {need(row, key, where) for row in rows}
    if len(values) != 1:
        raise Refused(f"{where}: `{key}` differs between rows")
    return values.pop()


def metric_strip(rows, player, key):
    """One metric of the pool: every peer's value, and the player's value, rank and median."""
    where = f"`{key}`"
    found = [r for r in rows if r["player_sk"] == player]
    if not found:
        raise Refused(f"{where}: the player has no ranked value, and the image draws all {len(METRICS)} rows")
    mine = one(found, f"{where} of the player")
    count = agreed(rows, "peer_count", where)
    if not count == len(rows) == len({r["player_sk"] for r in rows}):
        raise Refused(f"{where}: {len(rows)} rows do not stand for the {count} players of `peer_count`")
    agreed(rows, "peer_median", where)
    values = [number(r, "metric_value", where) for r in rows]
    value, median = mine["metric_value"], number(mine, "peer_median", where)
    if not min(values) <= median <= max(values):
        raise Refused(f"{where}: the median lies outside the peers' values")
    rank = whole(mine, "rank_best_first", where)
    if rank != 1 + sum(other > value for other in values):
        raise Refused(f"{where}: rank {rank} does not follow from the peers' values")
    return {
        "key": key,
        "value": value,
        "median": median,
        "rank": rank,
        "low": min(values),
        "high": max(values),
        "others": [r["metric_value"] for r in rows if r["player_sk"] != player],
    }


def model(data, lang):
    """Every value the image states, checked. Raises `Refused` instead of leaving a gap."""
    profile = featured([data["profile"]])
    pool = pool_of(profile)
    player = need(profile, "player_sk", "profile")
    season = need(profile, "season_sk", "profile")

    peers = data["peers"]
    if any(r.get("season_sk") != season or r.get("position_group") != pool for r in peers):
        raise Refused("peers: a row belongs to another season or position")
    own = [r for r in peers if r["player_sk"] == player]
    if not own:
        raise Refused(
            f"peers: the player is not ranked in `{pool}` in this season: under the minutes floor "
            "in the position, or the season's player stats are withheld"
        )
    if any(r.get("page_tab") != "club" for r in own):
        raise Refused("peers: the Player page's club tab does not show this comparison")
    metrics = [metric_strip([r for r in peers if r["metric_key"] == key], player, key) for key, _ in METRICS]

    entered = agreed(peers, "position_player_count", "peers")
    ranked = len({r["player_sk"] for r in peers})
    if entered < ranked:
        raise Refused(f"peers: `position_player_count` is {entered}, but {ranked} players are ranked")
    minutes = agreed(own, "minutes", "the player's rows")
    appearances = agreed(own, "appearances", "the player's rows")
    if appearances < 2:
        raise Refused("the player's rows: the note has no wording for fewer than 2 appearances")

    served = {r.get("metric_key"): r.get("metric_value") for r in data["cards"]}
    if len(data["cards"]) != len(CARD_KEYS) or set(served) != set(CARD_KEYS):
        raise Refused(f"cards: expected one row each of {', '.join(CARD_KEYS)}, found {len(data['cards'])} rows")
    cards = [number(served, key, "cards") for key in CARD_KEYS]
    if any(value < 0 for value in cards):
        raise Refused("cards: a value is below zero")

    numbers = {r.get("shirt_number") for r in data["shirt"]}
    if len(numbers) != 1:
        raise Refused(f"shirt: expected one shirt number at the club this season, found {sorted(map(str, numbers))}")
    shirt = whole({"shirt_number": numbers.pop()}, "shirt_number", "shirt")

    competition = base.competition_names(data)
    club_sk = need(profile, "current_club_team_sk", "profile")
    return {
        "lang": lang,
        "pool": pool,
        "name": need(profile, "player_name", "profile"),
        "league": competition(need(profile, "league_code", "profile")),
        "season": need(profile, "season_label", "profile"),
        "club": need(profile, "current_club_name", "profile"),
        "club_sk": club_sk,
        "nation": nation_word(need(profile, "player_nationality", "profile"), lang),
        "age": whole(profile, "player_age", "profile"),
        "height": whole(profile, "player_height", "profile"),
        "minutes": minutes,
        "appearances": appearances,
        "metrics": metrics,
        "cards": cards,
        "shirt": shirt,
    }


def grouped(value, lang):
    text = f"{value:,}"
    return text.replace(",", ".") if lang == "de" else text


def decimal(value, lang):
    text = base.fmt(value, "avg")
    return text if lang == "de" else text.replace(",", ".")


def ordinal(rank, lang):
    if lang == "de":
        return f"{grouped(rank, lang)}."
    suffix = "th" if 11 <= rank % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(rank % 10, "th")
    return f"{rank}{suffix}"


def place(value, low, high):
    """Where a value stands on its line in percent, inside an inset that keeps each dot whole."""
    return 50 if high == low else 3 + (value - low) / (high - low) * 94


def card_row(m):
    """The Player page's This season cards: appearances, goals, assists."""
    lang = m["lang"]
    shown = [base.rounded(value, "1") for value in m["cards"]]
    cards = "".join(
        f'<div class="kpi"><div class="kpi-in"><span class="kpi-v">{grouped(int(value), lang)}</span>'
        f'<span class="kpi-t"><span class="kpi-l">{label}</span></span></div></div>'
        for value, label in zip(shown, TEXT[lang]["cards"])
    )
    return (
        f'<div class="kpis"><div class="kpi-row" data-n="{len(shown)}">{cards}</div></div>'
    )


def strip_row(metric, label, lang):
    def at(value):
        return f'style="left:{place(value, metric["low"], metric["high"]):.2f}%"'

    dots = "".join(f'<i class="chart-dot pdot" {at(value)}></i>' for value in metric["others"])
    return (
        f'<div class="rs-row"><span class="chart-name">{label}</span>'
        f'<span class="rs-band"><span class="chart-axis"></span>{dots}'
        f'<span class="rs-med" {at(metric["median"])}></span>'
        f'<span class="rs-medv" {at(metric["median"])}>{decimal(metric["median"], lang)}</span>'
        f'<i class="chart-dot chart-me pdot" {at(metric["value"])}></i></span>'
        f'<span class="rs-val">{ordinal(metric["rank"], lang)}<small>{decimal(metric["value"], lang)}</small></span></div>'
    )


def page(m):
    lang = m["lang"]
    text = TEXT[lang]
    word, among, role, others = POSITIONS[lang][m["pool"]]
    name = esc(m["name"])
    facts = "".join(
        f"<span>{fact}</span>"
        for fact in (
            word,
            f"#{m['shirt']}",
            f"<b>{esc(m['club'])}</b>",
            esc(m["nation"]),
            text["age"].format(age=m["age"]),
            text["height"].format(n=m["height"]),
        )
    )
    notes = "<br>".join((
        text["ranked"].format(among=among, cap=MIN_MINUTES),
        text["per90"] + " " + text["sample"].format(
            name=name, minutes=grouped(m["minutes"], lang), role=role, appearances=m["appearances"]
        ),
    ))
    labels = dict(METRICS)
    rows = "".join(strip_row(metric, labels[metric["key"]][lang], lang) for metric in m["metrics"])
    links = "\n".join(f'<link rel="stylesheet" href="{sheet}">' for sheet in SHEETS)
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{name}</title>
{links}
</head>
<body class="fx" data-theme="dark"><main class="li">
<div class="li-brand">{base.logo()}</div>
<header class="mast">
<div class="status-word">{text["status"]} · {esc(m["league"])} {esc(m["season"])}</div>
<div class="phead2"><div class="crest"><img src="crests/{m["club_sk"]}-104.webp" alt="" width="52" height="52"></div>
<div class="pname">{name}</div>
<div class="facts-line">{facts}</div></div>
</header>
<section class="cards">
<div class="sechead"><span class="eyebrow">{text["season"]}</span></div>
{card_row(m)}
</section>
<section>
<div class="sechead"><span class="eyebrow">{text["section"]}</span></div>
<p class="li-note">{notes}</p>
<div class="chart-legend"><span class="chart-key"><i class="chart-dot chart-me"></i>{name}</span><span class="chart-key"><i class="chart-dot"></i>{text["others"].format(others=others)}</span><span class="chart-key"><i class="rs-k-med"></i>{text["median"]}</span></div>
<div class="rows">{rows}</div>
</section>
</main>
</body></html>"""


# Writes into the page whether everything stands inside the image, for `check_fit` to read.
FIT_SCRIPT = """<script>
document.fonts.ready.then(function () {
  var all = function (selector, root) { return Array.from((root || document).querySelectorAll(selector)); };
  var whole = all(".status-word, .pname, .facts-line > span, .li-note, .chart-key, .rs-val")
    .every(function (part) {
      var box = part.getBoundingClientRect();
      return box.left >= -0.5 && box.right <= 540.5 && part.scrollWidth <= part.clientWidth + 1;
    });
  var floor = document.querySelector(".chart-legend").getBoundingClientRect().bottom;
  var rows = all(".rs-row").every(function (row) {
    var parts = [row].concat(all(".chart-name, .rs-medv, .rs-val", row));
    var boxes = parts.map(function (part) { return part.getBoundingClientRect(); });
    var top = Math.min.apply(null, boxes.map(function (box) { return box.top; }));
    var bottom = Math.max.apply(null, boxes.map(function (box) { return box.bottom; }));
    // A row starts below what stands above it, its median value included.
    var clear = top >= floor - 0.5 && bottom <= 675.5;
    floor = bottom;
    // A long label may run into the gap before the strip, never up to the strip itself.
    var name = row.querySelector(".chart-name");
    var end = name.getBoundingClientRect().left + Math.max(name.scrollWidth, name.clientWidth);
    var strip = row.querySelector(".rs-band").getBoundingClientRect();
    var median = row.querySelector(".rs-medv").getBoundingClientRect();
    var value = row.querySelector(".rs-val").getBoundingClientRect();
    return clear && end <= strip.left - 8 && median.left >= end && median.right <= value.right;
  });
  document.documentElement.setAttribute("data-fit", whole && rows ? "yes" : "no");
});
</script>"""


def check_fit(source):
    """Refuses a player whose names or lines are longer than the image holds."""
    probe = source.with_name("fit.html")
    probe.write_text(source.read_text(encoding="utf-8").replace("</body>", FIT_SCRIPT + "</body>"), encoding="utf-8")
    found = re.search(r'<html[^>]*\sdata-fit="(yes|no)"', post.rendered_markup(probe))
    if not found:
        raise Refused("layout: Edge did not report whether the content fits")
    if found.group(1) != "yes":
        raise Refused("layout: the player's names or lines do not fit the image")


def fetch(player_sk):
    from google.cloud import bigquery

    client = bigquery.Client(project=base.PROJECT)

    def config(params, **kwargs):
        return bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter(*p) for p in params], **kwargs
        )

    def params(name, season="", pool="", team=0, year=0):
        return {
            "profile": [("player_sk", "INT64", player_sk)],
            "cards": [("player_sk", "INT64", player_sk)],
            "shirt": [("player_sk", "INT64", player_sk), ("team_sk", "INT64", team), ("season_year", "INT64", year)],
            "peers": [("season_sk", "STRING", season), ("position_group", "STRING", pool)],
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

    def run(name, bound):
        nonlocal billed
        job = client.query(QUERIES[name], job_config=config(bound, maximum_bytes_billed=base.MAX_BYTES))
        rows = [dict(r) for r in job.result()]
        billed += job.total_bytes_billed or 0
        return rows

    profile = featured(run("profile", params("profile")))
    peers = run("peers", params("peers", need(profile, "season_sk", "profile"), pool_of(profile)))
    shirt = run("shirt", params(
        "shirt", team=int(need(profile, "current_club_team_sk", "profile")),
        year=int(need(profile, "season_api_year", "profile")),
    ))
    data = {"profile": profile, "peers": peers, "shirt": shirt, "cards": run("cards", params("cards")), "competitions": run("competitions", params("competitions"))}
    print(f"BigQuery billed: {billed / 1e6:.1f} MB")
    return json.loads(json.dumps(data, default=str, ensure_ascii=False))


def fetch_crest(team_sk, folder):
    from google.api_core.exceptions import NotFound

    try:
        base.fetch_crests((team_sk,), folder)
    except NotFound:
        raise Refused(f"crest teams/{team_sk}-104.webp does not exist") from None


def target_of(folder, player_sk, lang):
    return folder / f"player_{player_sk}_linkedin_{lang}.png"


def build(data, lang, folder):
    m = model(data, lang)
    markup = page(m)
    folder.mkdir(parents=True, exist_ok=True)
    target = target_of(folder, data["profile"]["player_sk"], lang)
    target.unlink(missing_ok=True)
    for name in (*SHEETS, "InterVariable.woff2"):
        shutil.copyfile(base.ASSETS / name, folder / name)
    fetch_crest(m["club_sk"], folder / "crests")
    source = folder / "index.html"
    source.write_text(markup, encoding="utf-8")
    check_fit(source)
    base.screenshot(source, target)
    return target


def main(argv=None, read=fetch, draw=build):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("player_sk", type=int, help="the player's `player_sk` in the marts")
    parser.add_argument("--lang", choices=LANGS, required=True, help="the image's language")
    parser.add_argument("--data", type=Path, help="draw from a saved data.json instead of reading BigQuery")
    args = parser.parse_args(argv)
    folder = base.OUT / f"player_{args.player_sk}_{args.lang}"
    try:
        target_of(folder, args.player_sk, args.lang).unlink(missing_ok=True)
        if args.data:
            data = json.loads(args.data.read_text(encoding="utf-8"))
            if data["profile"].get("player_sk") != args.player_sk:
                raise Refused(f"{args.data} holds another player")
        else:
            data = read(args.player_sk)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        target = draw(data, args.lang, folder)
    except Refused as why:
        print(f"REFUSED: {why}", file=sys.stderr)
        return 1
    print(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
