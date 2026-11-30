"""The team social image (`design-mocks/social/team.py`): what it draws and what it refuses."""

from __future__ import annotations

import copy
import csv
import importlib.util
import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("social_team", ROOT / "design-mocks" / "social" / "team.py")
team = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(team)

ME = 7
GAMES = 12
KEYS = [key for key, _, _ in team.METRICS]
# Per team: shots on target difference per match, season points.
SIDES = {ME: (-0.5, 8), 8: (2.0, 29), 9: (0.5, 17), 10: (-2.0, 12)}


def served(x):
    return (0.25 * x + 1.4) * GAMES


def club(sk):
    x, points = SIDES[sk]
    return {
        "team_sk": sk, "season_sk": "s1", "season_label": "2031/32", "league_code": "LG",
        "is_featured_season": True, "team_name": "Home <&> Town" if sk == ME else f"Club {sk}",
        "played": GAMES, "season_games_played": GAMES, "stat_coverage_season_games": GAMES,
        "goals_for": 14, "goals_against": 27, "goal_diff": -13, "points": points, "latest_rank": 3,
        "shots_on_goal_difference_per_match": x, "deserved_points": served(x),
        "deserved_points_gap": points - served(x),
    }


def benchmark(key, sk):
    # The team has the second highest value of four.
    value = {8: 0.9, ME: 0.7, 9: 0.5, 10: 0.2}[sk]
    best_first = {8: 4, ME: 3, 9: 2, 10: 1} if key in team.LOWER_BETTER else {8: 1, ME: 2, 9: 3, 10: 4}
    return {"team_sk": sk, "season_sk": "s1", "metric_key": key, "metric_value": value,
            "rank": best_first[sk], "team_count": 4, "league_median": 0.6}


def sample():
    return {
        "teams": [club(sk) for sk in SIDES],
        "benchmarks": [benchmark(key, sk) for key in KEYS for sk in SIDES],
        "standings": [
            {"team_sk": sk, "season_sk": "s1", "played": GAMES, "points": points}
            for sk, (_, points) in SIDES.items()
        ],
        "competitions": [{"league_code": "LG", "competition_name": "The League"}],
    }


def draw(data, lang="en"):
    return team.page(team.model(data, ME, lang))


def notes(markup):
    return [line for note in re.findall(r'<p class="note">(.*?)</p>', markup) for line in note.split("<br>")]


def cards(markup):
    return re.findall(r'<div class="card"><b>(.*?)</b><span>(.*?)</span></div>', markup)


def rows(markup):
    return re.findall(
        r'<div class="srow"><span class="chart-name">(.*?)</span>.*?<span class="val">(.*?)</span>'
        r'<span class="rank">(.*?)</span></div>',
        markup,
    )


@pytest.mark.parametrize("lang, status, facts, headings, lines, card_row", [
    ("de", "Teamprofil",
     "<b>3.</b> Platz · <b>8</b> Punkte aus 12 Spielen · Tore 14:27 (−13)",
     ["Verdiente Punkte", "Saisonwerte im Ligavergleich"],
     ["Die Punkte, die man mit dieser Differenz der Schüsse aufs Tor in der Regel holt.",
      "Linie: Zusammenhang beider Werte bei den 4 Teams dieser Saison",
      "Tore und Schüsse pro Spiel · Strich = Median · rechts = höherer Wert",
      "Rang 1 = höchster Wert unter 4 Teams"],
     [("−0,5", "Differenz der Schüsse aufs Tor"), ("8", "Punkte"), ("15,3", "Verdiente Punkte"),
      ("−7,3", "Differenz")]),
    ("en", "Team profile",
     "<b>3rd</b> place · <b>8</b> points from 12 matches · Goals 14:27 (−13)",
     ["Deserved points", "Season values against the league"],
     ["The points a team with this shots on target difference usually earns.",
      "Line: how the two relate across the 4 teams this season",
      "Goals and shots per match · tick = median · further right = higher value",
      "1st = highest value among 4 teams"],
     [("−0.5", "Shots on target difference"), ("8", "Points"), ("15.3", "Deserved points"),
      ("−7.3", "Difference")]),
])
def test_each_language_states_its_own_words(lang, status, facts, headings, lines, card_row):
    markup = draw(sample(), lang)
    assert f'<html lang="{lang}">' in markup
    assert f'<p class="status">{status} · The League 2031/32</p>' in markup
    assert f'<div class="tfacts">{facts}</div>' in markup
    assert re.findall(r"<h2>(.*?)</h2>", markup) == headings
    # The deserved points block stands above the comparison.
    assert markup.index(headings[0]) < markup.index('class="scatter"') < markup.index(headings[1])
    assert notes(markup) == lines
    assert cards(markup) == card_row
    assert '<div class="tname">Home &lt;&amp;&gt; Town</div>' in markup
    assert "<&>" not in markup
    assert re.findall(r'<img src="([^"]*)"', markup) == ["crests/7-104.webp"]


def test_one_point_and_a_level_goal_difference():
    data = sample()
    data["teams"][0].update(points=1, deserved_points_gap=1 - served(-0.5), goals_for=9, goals_against=9,
                            goal_diff=0)
    data["standings"][0]["points"] = 1
    assert "<b>1</b> point from 12 matches · Goals 9:9 (0)" in draw(data)
    assert "<b>1</b> Punkt aus 12 Spielen · Tore 9:9 (0)" in draw(data, "de")


def test_rank_one_is_the_highest_value_in_every_row():
    shown = rows(draw(sample()))
    assert [rank for _, _, rank in shown] == ["2nd"] * 7
    assert [value for _, value, _ in shown] == ["0.7"] * 4 + ["70%"] * 3
    assert [value for _, value, _ in rows(draw(sample(), "de"))] == ["0,7"] * 4 + ["70%"] * 3


def test_a_strip_draws_every_team_the_median_and_the_marked_team():
    row = draw(sample()).split('<div class="srow">')[1]
    # Further right is the higher value: 0.9, 0.5 and 0.2 on a line from 0.2 to 0.9.
    assert re.findall(r'chart-dot pdot" style="left:([\d.]+)%', row) == ["97.00", "43.29", "3.00"]
    assert 'chart-me pdot" style="left:70.14%"' in row
    assert 'class="medv" style="left:56.71%">0.6</span>' in row


@pytest.mark.parametrize("lang, line", [
    ("de", "Rang 1 = höchster Wert unter 4 Teams · Schüsse aus dem Strafraum: 3 Teams"),
    ("en", "1st = highest value among 4 teams · Shots inside box: 3 teams"),
])
def test_a_row_ranked_among_fewer_teams_says_so(lang, line):
    data = sample()
    key = "shots_inside_box_pct"
    data["benchmarks"] = [r for r in data["benchmarks"] if not (r["metric_key"] == key and r["team_sk"] == 10)]
    for row in data["benchmarks"]:
        if row["metric_key"] == key:
            row["team_count"] = 3
    assert notes(draw(data, lang))[-1] == line


@pytest.mark.parametrize("column", ["played", "season_games_played"])
def test_unequal_match_counts_stop_the_run(column):
    data = sample()
    data["teams"][2][column] = 11
    with pytest.raises(team.Refused, match=r"match counts are unequal \(11, 12\)"):
        team.model(data, ME, "en")


@pytest.mark.parametrize("capped", [1, 2])
def test_a_served_point_off_the_straight_line_stops_the_run(capped):
    data = sample()
    other = data["teams"][capped]
    other["deserved_points"] -= 0.01
    other["deserved_points_gap"] += 0.01
    with pytest.raises(team.Refused, match="not on one straight line"):
        team.model(data, ME, "en")


def test_the_line_is_the_served_one():
    m = team.model(sample(), ME, "en")
    assert (m["slope"], m["intercept"]) == (pytest.approx(0.25), pytest.approx(1.4))
    assert (m["deserved"], m["gap"]) == (served(-0.5), 8 - served(-0.5))
    assert team.line_ends(m, 3, 40) == [(-3, pytest.approx(served(-3))), (3, pytest.approx(served(3)))]


def test_the_line_stops_where_it_leaves_the_plot():
    m = {"slope": 1.0, "intercept": 1.0, "played": 10}
    assert team.line_ends(m, 3, 40) == [(-1.0, 0.0), (2.0, 30.0)]
    assert team.line_ends(m, 3, 20) == [(-1.0, 0.0), (1.0, 20.0)]
    assert team.line_ends({"slope": -1.0, "intercept": 1.0, "played": 10}, 3, 40) == [(-2.0, 30.0), (1.0, 0.0)]


def test_the_chart_has_one_dot_per_team_and_the_gap_between_dot_and_line():
    markup = draw(sample(), "de")
    svg = re.search(r"<svg class=\"scatter\".*?</svg>", markup).group(0)
    assert len(re.findall(r'<circle class="other"', svg)) == 3
    assert len(re.findall(r'<circle class="mine"', svg)) == 1
    own = float(re.search(r'<circle class="mine" cx="[\d.]+" cy="([\d.]+)"', svg).group(1))
    top, bottom = re.search(r'<line class="gap" x1="[\d.]+" x2="[\d.]+" y1="([\d.]+)" y2="([\d.]+)"', svg).groups()
    assert float(top) == own
    # Season points on a 0 to 30 axis, 114 pixels high.
    assert float(top) - float(bottom) == pytest.approx((served(-0.5) - 8) / 30 * 114)
    assert re.search(r'class="gapv"[^>]*text-anchor="end">−7,3</text>', svg)
    assert re.search(r'<text class="name" x="[\d.]+" y="[\d.]+">Home &lt;', svg)


def test_a_team_at_the_right_edge_has_its_name_on_the_left():
    data = sample()
    data["teams"][1]["team_name"] = "A Rather Long Club Name FC"
    markup = team.page(team.model(data, 8, "en"))
    assert re.search(r'<text class="name"[^>]*text-anchor="end">A Rather', markup)
    assert re.search(r'<text class="gapv" x="[\d.]+" y="[\d.]+">\+', markup)


# The team's dot stands at (240, 90) and the line at 60, above it; the plot's floor is at 120.
def places(others, name="Home Town FC"):
    return team.label_places(name, "−8.1", others, 240, 90, 60, 120)


def test_the_labels_stand_beside_the_dot_where_nothing_is():
    assert places([]) == (("start", 10, 4), ("end", -7, 6))


@pytest.mark.parametrize("hidden", [(280, 90), (330, 88), (215, 92)])
def test_no_label_stands_on_another_teams_dot(hidden):
    name_place, gap_place = places([hidden])
    for place_of, text, char in ((name_place, "Home Town FC", team.NAME_CHAR), (gap_place, "−8.1", team.GAP_CHAR)):
        assert not team.covers(team.label_box(place_of, text, char, 240, 90), *hidden, team.DOT)
    assert (name_place, gap_place) != (("start", 10, 4), ("end", -7, 6))


def test_a_label_does_not_cross_the_gap_line():
    assert not team.free((200, 70, 280, 80), [], 240, 90, 60, 120)
    assert team.free((250, 70, 330, 80), [], 240, 90, 60, 120)


def test_a_chart_without_a_free_place_stops_the_run():
    crowd = [(x, y) for x in range(34, 485, 6) for y in range(0, 121, 6)]
    with pytest.raises(team.Refused, match="every dot visible"):
        places(crowd)


def test_the_fit_check_measures_the_labels_against_the_other_dots():
    assert 'all(".scatter .other").every' in team.FIT_SCRIPT


def test_a_points_deduction_stops_the_run():
    """The profile's points and the gap both come from results; only the table holds the deduction."""
    data = sample()
    data["standings"][0]["points"] = 5
    with pytest.raises(team.Refused, match="it holds 5 points, the results give 8"):
        team.model(data, ME, "en")


@pytest.mark.parametrize("column, value", [("played", 11), ("season_sk", "s2"), ("team_sk", 99), ("points", None)])
def test_a_table_without_the_teams_current_points_stops_the_run(column, value):
    data = sample()
    data["standings"][0][column] = value
    with pytest.raises(team.Refused, match="table of"):
        team.model(data, ME, "en")


@pytest.mark.parametrize("reach, points, limits", [
    (2.33, 29, (3, 10, 30)), (0.4, 8, (3, 10, 20)), (2.6, 35, (4, 10, 40)), (1.0, 95, (3, 25, 100)),
])
def test_the_axes_hold_every_team(reach, points, limits):
    m = {"dots": [(1, reach, points), (2, 0.0, 1)], "slope": 0.0, "intercept": 1.0, "played": 12}
    assert team.axes(m) == limits


@pytest.mark.parametrize("value, lang, text", [
    (-0.083, "de", "−0,1"), (1.25, "en", "+1.3"), (-0.04, "en", "0.0"), (0.0, "de", "0,0"),
])
def test_a_difference_has_its_sign(value, lang, text):
    assert team.signed(value, lang) == text


def _mine(key, value):
    def change(data):
        data["teams"][0][key] = value
    return change


def _other(key, value):
    def change(data):
        data["teams"][1][key] = value
    return change


def _benchmarks(keep, key, value):
    def change(data):
        for row in data["benchmarks"]:
            if keep(row):
                row[key] = value
    return change


def _drop(keep):
    def change(data):
        data["benchmarks"] = [r for r in data["benchmarks"] if not keep(r)]
    return change


def _first(row):
    return row["team_sk"] == ME and row["metric_key"] == KEYS[0]


def _row(row):
    return row["metric_key"] == KEYS[0]


REFUSALS = [
    *[_mine(key, None) for key in team.TEAM_COLUMNS if key != "team_sk"],
    _mine("is_featured_season", False),
    _mine("season_sk", "s2"),
    _other("league_code", "XX"),
    _other("team_sk", ME),
    _other("deserved_points", None),
    _other("shots_on_goal_difference_per_match", None),
    _other("points", None),
    _other("points", -3),
    _mine("stat_coverage_season_games", 11),
    # The dot would not stand the served gap away from the line.
    _mine("points", 5),
    _mine("deserved_points_gap", -1.0),
    _mine("goal_diff", -12),
    _mine("latest_rank", 0),
    lambda data: [t.update(shots_on_goal_difference_per_match=1.0) for t in data["teams"]],
    _drop(lambda r: r["metric_key"] == KEYS[6]),
    _drop(_first),
    # One team short of `team_count`.
    _drop(lambda r: _row(r) and r["team_sk"] == 9),
    _benchmarks(_first, "team_sk", 8),
    _benchmarks(lambda r: _row(r) and r["team_sk"] == 9, "team_sk", 99),
    _benchmarks(_first, "season_sk", "s2"),
    _benchmarks(_first, "metric_value", None),
    _benchmarks(_first, "metric_value", float("nan")),
    _benchmarks(_first, "league_median", 0.5),
    _benchmarks(_row, "league_median", None),
    _benchmarks(_row, "league_median", 9.0),
    _benchmarks(_first, "rank", 1),
    _benchmarks(_first, "rank", None),
    lambda data: data.update(competitions=[]),
]


@pytest.mark.parametrize("change", REFUSALS)
def test_a_value_the_image_cannot_state_stops_the_run(change):
    data = copy.deepcopy(sample())
    change(data)
    with pytest.raises(team.Refused):
        team.model(data, ME, "en")


def seed_rows():
    with (ROOT / "dbt_project" / "seeds" / "metric_catalogue.csv").open(encoding="utf-8", newline="") as seed:
        return {row["metric_id"]: row for row in csv.DictReader(seed) if row["entity"] == "team"}


def test_the_ranked_best_first_rows_are_the_catalogues_lower_better_ones():
    catalogue = seed_rows()
    assert {key for key in KEYS if catalogue[key]["direction"] == "lower_better"} == team.LOWER_BETTER
    assert {catalogue[key]["direction"] for key in KEYS} == {"higher_better", "lower_better"}
    for key, kind, _ in team.METRICS:
        assert kind == ("pct" if catalogue[key]["format"] == "percent" else "avg"), key


STRINGS = (ROOT / "site_v2" / "src" / "i18n" / "strings.ts").read_text(encoding="utf-8")


def site(key, lang):
    """A site string; the file holds English, German and Finnish in that order."""
    found = re.findall(rf'(?<![\w.]){key}: "([^"]*)"', STRINGS)
    assert len(found) == 3, key
    return found[("en", "de", "fi").index(lang)]


def test_the_english_row_labels_are_the_sites_strings():
    catalogue = seed_rows()
    for key, _, labels in team.METRICS:
        term = re.search(rf'"{re.escape(catalogue[key]["label_i18n_key"])}": "(\w+)"', STRINGS).group(1)
        assert labels["en"] == site(term, "en"), key


def test_the_german_row_labels_are_the_accepted_images():
    assert [labels["de"] for _, _, labels in team.METRICS] == [
        "Tore", "Gegentore", "Schüsse aufs Tor", "Schüsse aufs Tor gegen", "Schüsse aus dem Strafraum",
        "Abschlussquote", "Ballbesitz",
    ]
    assert [label for label, _, _ in rows(draw(sample(), "de"))] == [labels["de"] for _, _, labels in team.METRICS]


def test_the_queries_read_only_marts_in_a_fixed_order():
    for sql in team.QUERIES.values():
        assert set(re.findall(r"from `[^`]*\.(\w+)\.\w+`", sql)) == {"marts"}
    assert "where team_sk = @team_sk and is_featured_season" in team.QUERIES["featured"]
    assert "order by team_sk" in team.QUERIES["teams"]
    # The translucent dots are painted in row order.
    assert "order by metric_key, team_sk" in team.QUERIES["benchmarks"]


@pytest.mark.parametrize("report, refused", [
    ('<html data-fit="yes"></html>', False),
    ('<html lang="de" data-fit="no"></html>', True),
    ('<html lang="de"><script>setAttribute("data-fit", "yes")</script></html>', True),
])
def test_only_a_reported_fit_lets_the_image_be_drawn(tmp_path, monkeypatch, report, refused):
    source = tmp_path / "index.html"
    source.write_text(draw(sample()), encoding="utf-8")
    monkeypatch.setattr(team.post, "rendered_markup", lambda probe: report)
    if refused:
        with pytest.raises(team.Refused):
            team.check_fit(source)
    else:
        team.check_fit(source)
    assert team.FIT_SCRIPT in (tmp_path / "fit.html").read_text(encoding="utf-8")
    assert "<script>" not in source.read_text(encoding="utf-8")


def saved(tmp_path, data):
    path = tmp_path / "data.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def test_each_language_of_a_team_has_its_own_folder(tmp_path, monkeypatch):
    folders = []
    monkeypatch.setattr(team.base, "OUT", tmp_path)

    def record(data, team_sk, lang, folder):
        folders.append(folder.name)
        return folder / "x.png"

    for lang in team.LANGS:
        assert team.main([str(ME), "--lang", lang, "--data", saved(tmp_path, sample())], draw=record) == 0
    assert folders == ["team_7_de", "team_7_en"]


def test_a_refused_run_leaves_no_earlier_image(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(team.base, "OUT", tmp_path)
    old = team.target_of(tmp_path / "team_7_en", ME, "en")
    old.parent.mkdir()
    old.write_bytes(b"old")
    data = sample()
    data["teams"][1]["played"] = 11
    assert team.main([str(ME), "--lang", "en", "--data", saved(tmp_path, data)]) == 1
    assert "REFUSED: teams: the match counts are unequal" in capsys.readouterr().err
    assert not old.exists()


def test_saved_data_without_the_team_is_refused(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(team.base, "OUT", tmp_path)
    assert team.main(["99", "--lang", "en", "--data", saved(tmp_path, sample())]) == 1
    assert "holds another league" in capsys.readouterr().err


def test_every_asset_the_template_names_is_there():
    for name in (*team.SHEETS, "InterVariable.woff2", "mark.svg", "wordmark.svg"):
        assert (team.base.ASSETS / name).is_file(), name
