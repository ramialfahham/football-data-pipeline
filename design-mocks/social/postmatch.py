"""The German post-match image of one match, 1080x1350, from the marts and the frozen `assets/`.

    python design-mocks/social/postmatch.py <fixture_slug>
    -> design-mocks/social/out/<fixture_slug>_spielende/<fixture_slug>_linkedin_spielende.png
"""
import importlib.util
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("social_prematch_base", HERE / "prematch.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

Refused, need, one, esc = base.Refused, base.need, base.one, base.esc

SUFFIX = "_spielende"
SHEETS = (*base.SHEETS, "postmatch.css")
# (mart column, label, format), in the metric catalogue's order
METRICS = (
    ("shots_per_match", "Schüsse", "count"),
    ("shots_on_goal_per_match", "Schüsse aufs Tor", "count"),
    ("shots_inside_box_pct", "Schüsse aus dem Strafraum", "pct"),
    ("passes_per_match", "Gespielte Pässe", "count"),
    ("passes_accuracy_pct", "Passquote", "pct"),
    ("passes_key_per_match", "Schlüsselpässe", "count"),
    ("duels_won_pct", "Gewonnene Zweikämpfe", "pct"),
)
# A share with no value is undefined only where the count it divides by is zero.
UNDEFINED_WHEN_ZERO = {"shots_inside_box_pct": "shots_per_match"}
MATCH_GAMES = ("games_in_window", "games_with_team_stats", "games_with_player_stats")
# The site's German strings.
PENALTY, OWN_GOAL = "Elfmeter", "Eigentor"
DASH = "–"
NBSP = " "
STATUS_REASONS = {
    "AET": "the match went to extra time",
    "PEN": "the match was decided by a shoot-out",
    "AWD": "the result was awarded",
    "WO": "the result was awarded",
}

QUERIES = {
    "fixture": f"""
        select fixture_sk, fixture_slug, league_code, status_short, is_played, round_label_i18n_key,
               round_number, kickoff_local, kickoff_zone_label, venue_name,
               home_team_sk, home_team_name, away_team_sk, away_team_name,
               goals_home, goals_away, shootout_home, shootout_away, award_kind, goal_data_state, goals
        from `{base.MARTS}.mart_competition_fixtures`
        where fixture_slug = @slug""",
    "stats": f"""
        select team_sk, {", ".join(MATCH_GAMES)}, {", ".join(m[0] for m in METRICS)}
        from `{base.MARTS}.mart_team_window_metrics`
        where fixture_sk = @fixture_sk and window_type = 'match'""",
    "competitions": base.QUERIES["competitions"],
}


def check_result(fx):
    """The final score of a match played to a normal full time."""
    status = need(fx, "status_short", "fixture")
    if status != "FT":
        reason = STATUS_REASONS.get(status, "the match has no normal full-time result")
        raise Refused(f"fixture: status is `{status}`: {reason}")
    if fx.get("is_played") is not True:
        raise Refused("fixture: the marts serve no result for this match")
    if fx.get("award_kind") is not None:
        raise Refused("fixture: the result was awarded")
    if fx.get("shootout_home") is not None or fx.get("shootout_away") is not None:
        raise Refused("fixture: the match has a shoot-out score")
    return need(fx, "goals_home", "fixture"), need(fx, "goals_away", "fixture")


def short_names(names):
    """Each served name without its leading initials; names that would then read alike stay whole."""
    short = {n: re.sub(r"^(?:[^\W\d_]\.[\s-]*)+", "", n) or n for n in set(names)}
    alike = Counter(short.values())
    return {n: s if alike[s] == 1 else n for n, s in short.items()}


def scorers(fx, score):
    """Per side, each scorer in the order of the first goal, with every goal's minute and mark."""
    if need(fx, "goal_data_state", "fixture") != "goals":
        raise Refused(f"goals: `goal_data_state` is `{fx['goal_data_state']}`, not every goal with its minute")
    goals = fx.get("goals") or []
    for goal in goals:
        if goal.get("side") not in ("home", "away"):
            raise Refused("goals: a goal counts for neither side")
        need(goal, "player_name", "goal")
        need(goal, "minute_elapsed", "goal")
        if goal.get("goals") != 1:
            raise Refused("goals: an entry does not stand for exactly one goal")
    for side, count in zip(("home", "away"), score):
        listed = sum(g["side"] == side for g in goals)
        if listed != count:
            raise Refused(f"goals: {listed} listed for the {side} side, the score says {count}")

    shown = short_names([g["player_name"] for g in goals])
    sides = {"home": {}, "away": {}}
    for goal in goals:
        extra = goal.get("minute_extra")
        minute = f"{goal['minute_elapsed']}+{extra}'" if extra else f"{goal['minute_elapsed']}'"
        if goal.get("is_own_goal"):
            minute += f" ({OWN_GOAL})"
        elif goal.get("penalties"):
            minute += f" ({PENALTY})"
        who = (goal.get("player_api_id"), goal["player_name"])
        sides[goal["side"]].setdefault(who, (shown[goal["player_name"]], []))[1].append(minute)
    return {side: list(entries.values()) for side, entries in sides.items()}


def metric_values(row, where):
    values = {}
    for column, _, kind in METRICS:
        value = row.get(column)
        denominator = UNDEFINED_WHEN_ZERO.get(column)
        if value is None and denominator and row.get(denominator) == 0:
            values[column] = None
            continue
        value = need(row, column, where)
        if kind == "count" and value != int(value):
            raise Refused(f"{where}: `{column}` is {value}, not one match's count")
        values[column] = value
    return values


def model(data):
    """Every value the image states, checked. Raises `Refused` instead of leaving a gap."""
    fx = data["fixture"]
    score = check_result(fx)
    kickoff = base.kickoff_fields(fx)
    by_side = scorers(fx, score)
    competition = base.competition_names(data)
    teams = {}
    for side, goals in zip(("home", "away"), score):
        sk = need(fx, f"{side}_team_sk", "fixture")
        name = need(fx, f"{side}_team_name", "fixture")
        where = f"match stats of {name}"
        row = one([r for r in data["stats"] if r["team_sk"] == sk], where)
        for key in MATCH_GAMES:
            if row.get(key) != 1:
                raise Refused(f"{where}: not recorded (`{key}` is {row.get(key)})")
        teams[side] = {
            "sk": sk,
            "name": name,
            "goals": goals,
            "scorers": by_side[side],
            "metrics": metric_values(row, where),
        }
    return {"league": competition(need(fx, "league_code", "fixture")), **kickoff, **teams}


def scorer_line(name, minutes):
    # A line may break between two goals, never between a name and its first minute or inside a goal.
    goals = ", ".join(minute.replace(" ", NBSP) for minute in minutes)
    return f'<span class="scorer"><b>{esc(name)}</b>{NBSP}{goals}</span>'


def team_block(team):
    lines = "".join(scorer_line(*entry) for entry in team["scorers"])
    return base.team_head(team, f'<div class="stand num facts-line scorers">{lines}</div>')


def score_block(home, away):
    def number(own, other):
        return f'<span class="{"winner" if own > other else ""}">{own}</span>'

    return (
        f'<div class="vs score num">{number(home, away)}<span class="dash">{DASH}</span>{number(away, home)}</div>'
    )


def shown(value, kind):
    if value is None:
        return DASH
    if kind == "pct":
        return base.fmt(value, kind)
    # A whole number with the German thousands point, as the Match page prints it.
    return f"{int(value):,}".replace(",", ".")


def metric_row(home, away, column, label, kind):
    h, a = home["metrics"][column], away["metrics"][column]
    texts = shown(h, kind), shown(a, kind)
    side = None
    if h is not None and a is not None and texts[0] != texts[1]:
        side = "home" if h > a else "away"
    top = max(h or 0, a or 0) or 1
    widths = round((h or 0) / top * 100), round((a or 0) / top * 100)
    return base.cmp_row(label, "", texts, widths, side)


def page(m):
    rows = "".join(metric_row(m["home"], m["away"], *metric) for metric in METRICS)
    score = score_block(m["home"]["goals"], m["away"]["goals"])
    return base.document(
        m, "Spielende",
        f'{team_block(m["home"])}{score}{team_block(m["away"])}',
        f"""<div class="sechead"><span class="eyebrow">Spielstatistik</span></div>
<div class="cmp">{rows}</div>""",
        SHEETS,
    )


# Writes into the page whether everything stands inside the image, for `check_fit` to read.
FIT_SCRIPT = """<script>
document.fonts.ready.then(function () {
  var list = document.querySelector(".cmp");
  var bottom = list.getBoundingClientRect().bottom;
  var rows = Array.from(list.querySelectorAll(".cmp-row"));
  var inside = bottom <= 675.5 && rows.every(function (row, i) {
    var box = row.getBoundingClientRect();
    var above = i ? rows[i - 1].getBoundingClientRect().bottom : list.getBoundingClientRect().top;
    // Two rows never stand closer than a label stands to its own bar.
    var gap = i ? parseFloat(getComputedStyle(row).rowGap) : 0;
    return box.top >= above + gap - 0.5 && box.bottom <= bottom + 0.5;
  });
  var teams = Array.from(document.querySelectorAll(".team")).every(function (team) {
    var column = team.getBoundingClientRect();
    return Array.from(team.querySelectorAll(".tname, .scorer")).every(function (part) {
      var box = part.getBoundingClientRect();
      return box.left >= column.left - 0.5 && box.right <= column.right + 0.5
        && part.scrollWidth <= part.clientWidth + 1;
    });
  });
  document.documentElement.setAttribute("data-fit", inside && teams ? "yes" : "no");
});
</script>"""


def dump_complete(path):
    return path.is_file() and path.read_bytes().rstrip().endswith(b"</html>")


def rendered_markup(source):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        dump = Path(profile) / "dom.html"
        with dump.open("wb") as handle:
            base.run_until_written(
                base.edge_command(profile, "--virtual-time-budget=5000", "--dump-dom", source.as_uri()),
                dump, done=dump_complete, stdout=handle,
            )
        return dump.read_text(encoding="utf-8")


def check_fit(source):
    """Refuses a match with more or longer lines than the image holds."""
    probe = source.with_name("fit.html")
    probe.write_text(source.read_text(encoding="utf-8").replace("</body>", FIT_SCRIPT + "</body>"), encoding="utf-8")
    found = re.search(r'<html[^>]*\sdata-fit="(yes|no)"', rendered_markup(probe))
    if not found:
        raise Refused("layout: Edge did not report whether the content fits")
    if found.group(1) != "yes":
        raise Refused("layout: the team names or scorers do not fit the image")


def fetch(slug):
    return base.fetch(slug, QUERIES)


def build(data, slug, folder):
    return base.build(data, slug, folder, model, page, SHEETS, check_fit, SUFFIX)


def main(argv=None):
    return base.main(argv, __doc__, fetch, build, SUFFIX)


if __name__ == "__main__":
    sys.exit(main())
