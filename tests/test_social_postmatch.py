"""The post-match social image (`design-mocks/social/postmatch.py`): what it draws and what it refuses."""

from __future__ import annotations

import copy
import csv
import importlib.util
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("social_postmatch", ROOT / "design-mocks" / "social" / "postmatch.py")
postmatch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(postmatch)

NBSP = " "


def goal(side, player, name, minute, extra=None, **marks):
    return {"side": side, "player_api_id": player, "player_name": name, "minute_elapsed": minute,
            "minute_extra": extra, "goals": 1, "penalties": 0, "is_own_goal": False, **marks}


def sample():
    stats = {key: 1 for key in postmatch.MATCH_GAMES}
    stats.update({column: (0.5 if kind == "pct" else 4.0) for column, _, kind in postmatch.METRICS})
    return {
        "fixture": {
            "fixture_sk": 1, "fixture_slug": "2031-03-02-a-vs-b", "league_code": "LG", "status_short": "FT",
            "is_played": True, "round_label_i18n_key": "compFactMatchday", "round_number": 7,
            "kickoff_local": "2031-03-02 18:30:00", "kickoff_zone_label": "CET", "venue_name": "Ground & Park",
            "home_team_sk": 10, "home_team_name": "Home Town FC",
            "away_team_sk": 20, "away_team_name": "Awayside",
            "goals_home": 3, "goals_away": 1, "shootout_home": None, "shootout_away": None,
            "award_kind": None, "goal_data_state": "goals",
            "goals": [
                goal("home", 1, "A. Early", 12),
                goal("away", 2, "J.-P. De Late", 30, penalties=1),
                goal("home", 3, "Yann Whole", 45, extra=2, is_own_goal=True),
                goal("home", 1, "A. Early", 80),
            ],
        },
        "stats": [{"team_sk": 10, **stats}, {"team_sk": 20, **stats}],
        "competitions": [{"league_code": "LG", "competition_name": "Zeta League"}],
    }


def draw(data):
    return postmatch.page(postmatch.model(data))


def test_the_masthead_states_the_result_and_no_standing_or_note():
    markup = draw(sample())
    for text in (
        "Spielende · Zeta League", "<span>7. Spieltag</span>", "<span>So., 2. März 2031</span>",
        "<span>18:30 CET</span>", "<span>Ground &amp; Park</span>", '<span class="eyebrow">Spielstatistik</span>',
        '<span class="winner">3</span><span class="dash">–</span><span class="">1</span>',
        'src="crests/10-104.webp"', 'href="postmatch.css"',
    ):
        assert text in markup
    for text in ("gegen", "li-note", "Punkt", "Diff.", "pro Spiel", "chart-tick"):
        assert text not in markup


@pytest.mark.parametrize("home, away, winners", [(0, 2, ["", "winner"]), (1, 1, ["", ""])])
def test_only_the_winner_of_the_score_is_marked(home, away, winners):
    block = postmatch.score_block(home, away)
    assert re.findall(r'<span class="(winner|)">\d', block) == winners


def test_rows_stand_in_the_approved_order():
    markup = draw(sample())
    assert [chunk.split("<")[0] for chunk in markup.split('class="chart-name">')[1:]] == [
        "Schüsse", "Schüsse aufs Tor", "Schüsse aus dem Strafraum", "Gespielte Pässe", "Passquote",
        "Schlüsselpässe", "Gewonnene Zweikämpfe",
    ]
    assert [(column, kind) for column, _, kind in postmatch.METRICS] == [
        ("shots_per_match", "count"), ("shots_on_goal_per_match", "count"), ("shots_inside_box_pct", "pct"),
        ("passes_per_match", "count"), ("passes_accuracy_pct", "pct"), ("passes_key_per_match", "count"),
        ("duels_won_pct", "pct"),
    ]


def test_rows_follow_the_metric_catalogue_order():
    columns = [column for column, _, _ in postmatch.METRICS]
    with (ROOT / "dbt_project" / "seeds" / "metric_catalogue.csv").open(encoding="utf-8", newline="") as seed:
        order = {
            row["metric_id"]: (int(row["metric_group_order"]), int(row["metric_order"]))
            for row in csv.DictReader(seed) if row["entity"] == "team" and row["metric_id"] in columns
        }
    assert columns == sorted(columns, key=order.__getitem__)


def test_scorers_stand_under_their_side_in_goal_order_with_the_site_marks():
    markup = draw(sample())
    home, away = markup.split('src="crests/20-104.webp"')
    assert f"<b>Early</b>{NBSP}12', 80'" in home
    assert f"<b>Yann Whole</b>{NBSP}45+2'{NBSP}(Eigentor)" in home
    assert home.index("Early") < home.index("Yann Whole")
    assert f"<b>De Late</b>{NBSP}30'{NBSP}(Elfmeter)" in away


def test_the_marks_are_the_sites_german_strings():
    german = (ROOT / "site_v2" / "src" / "i18n" / "strings.ts").read_text(encoding="utf-8")
    for key, word in (("goalPenalty", postmatch.PENALTY), ("goalOwnGoal", postmatch.OWN_GOAL)):
        assert f'{key}: "{word}"' in german


def test_two_scorers_who_would_read_alike_keep_the_served_names():
    names = postmatch.short_names(["A. Meier", "B. Meier", "C. Solo", "A. Meier"])
    assert names == {"A. Meier": "A. Meier", "B. Meier": "B. Meier", "C. Solo": "Solo"}


def test_a_match_with_no_goal_has_no_scorer():
    data = sample()
    data["fixture"].update(goals_home=0, goals_away=0, goals=None)
    assert 'class="scorer"' not in draw(data)


@pytest.mark.parametrize("value, shown", [(33.0, "33"), (0.0, "0"), (671.0, "671"), (1023.0, "1.023")])
def test_a_count_over_one_match_shows_whole(value, shown):
    assert postmatch.shown(value, "count") == shown


@pytest.mark.parametrize("home, away, winner", [
    (0.6, 0.4, "home"), (0.4, 0.6, "away"), (0.501, 0.499, None), (0.4, None, None), (None, None, None),
])
def test_green_marks_the_better_shown_value_and_neither_beside_a_dash(home, away, winner):
    row = postmatch.metric_row({"metrics": {"x": home}}, {"metrics": {"x": away}}, "x", "X", "pct")
    assert ("cmp-home chart-better" in row) == (winner == "home")
    assert ("cmp-away chart-better" in row) == (winner == "away")
    assert row.count(">–<") == [home, away].count(None)


@pytest.mark.parametrize("column, denominator", sorted(postmatch.UNDEFINED_WHEN_ZERO.items()))
def test_a_share_of_nothing_is_a_dash(column, denominator):
    data = sample()
    data["stats"][1].update({column: None, denominator: 0.0})
    assert ">–</div>" in draw(data)


def _set(path, value):
    def change(data):
        target = data
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
    return change


REFUSALS = [
    *[_set(("fixture", key), None) for key in (
        "status_short", "league_code", "is_played", "round_label_i18n_key", "round_number", "kickoff_local",
        "kickoff_zone_label", "venue_name", "home_team_name", "away_team_name", "goals_home", "goals_away",
        "goal_data_state", "goals",
    )],
    *[_set(("fixture", "status_short"), status) for status in ("NS", "AET", "PEN", "AWD", "WO", "ABD", "2H")],
    _set(("fixture", "is_played"), False),
    _set(("fixture", "award_kind"), "played"),
    _set(("fixture", "shootout_home"), 4),
    _set(("fixture", "shootout_away"), 0),
    *[_set(("fixture", "goal_data_state"), state) for state in ("goals_without_minutes", "not_recorded", "awarded")],
    _set(("fixture", "round_label_i18n_key"), "roundOf16"),
    _set(("fixture", "goals_home"), 2),
    _set(("fixture", "goals", 0, "side"), None),
    _set(("fixture", "goals", 0, "player_name"), None),
    _set(("fixture", "goals", 0, "minute_elapsed"), None),
    _set(("fixture", "goals", 0, "goals"), 2),
    _set(("stats",), []),
    *[_set(("stats", 1, key), 0) for key in postmatch.MATCH_GAMES],
    # Null with a count to divide by, or in a share that is never of nothing, is not recorded.
    *[_set(("stats", 1, column), None) for column, _, _ in postmatch.METRICS],
    _set(("stats", 0, "shots_per_match"), 4.5),
    _set(("competitions",), []),
]


@pytest.mark.parametrize("change", REFUSALS)
def test_a_match_the_design_does_not_cover_stops_the_run(change):
    data = copy.deepcopy(sample())
    change(data)
    with pytest.raises(postmatch.Refused):
        postmatch.model(data)


@pytest.mark.parametrize("status, reason", [
    ("AET", "extra time"), ("PEN", "shoot-out"), ("AWD", "awarded"), ("PST", "no normal full-time result"),
])
def test_the_refusal_names_the_reason(status, reason):
    data = sample()
    data["fixture"]["status_short"] = status
    with pytest.raises(postmatch.Refused, match=reason):
        postmatch.model(data)


def test_the_queries_read_only_marts_and_one_matchs_stats():
    for sql in postmatch.QUERIES.values():
        assert re.findall(r"from `[^`]*\.(\w+)\.\w+`", sql) == ["marts"]
    assert "window_type = 'match'" in postmatch.QUERIES["stats"]


@pytest.mark.parametrize("report, refused", [
    ('<html data-fit="yes"></html>', False),
    ('<html lang="de" data-fit="no"></html>', True),
    ('<html lang="de"><script>setAttribute("data-fit", "yes")</script></html>', True),
])
def test_only_a_reported_fit_lets_the_image_be_drawn(tmp_path, monkeypatch, report, refused):
    source = tmp_path / "index.html"
    source.write_text(draw(sample()), encoding="utf-8")
    monkeypatch.setattr(postmatch, "rendered_markup", lambda probe: report)
    if refused:
        with pytest.raises(postmatch.Refused):
            postmatch.check_fit(source)
    else:
        postmatch.check_fit(source)
    assert postmatch.FIT_SCRIPT in (tmp_path / "fit.html").read_text(encoding="utf-8")
    assert "<script>" not in source.read_text(encoding="utf-8")


def test_the_dumped_page_ends_the_wait_when_the_process_stays_alive(tmp_path):
    target = tmp_path / "dom.html"
    code = "import sys,time; sys.stdout.write('<html></html>\\n'); sys.stdout.flush(); time.sleep(60)"
    with target.open("wb") as handle:
        postmatch.base.run_until_written(
            [sys.executable, "-c", code], target, timeout=30, done=postmatch.dump_complete, stdout=handle,
        )
    assert target.read_bytes().rstrip() == b"<html></html>"


def test_the_two_images_of_one_match_never_share_a_file(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(postmatch.base, "OUT", tmp_path)

    def record(data, slug, folder):
        seen["folder"] = folder
        return folder / "x.png"

    monkeypatch.setattr(postmatch, "build", record)
    saved = tmp_path / "data.json"
    saved.write_text('{"fixture": {"fixture_slug": "a-vs-b"}}', encoding="utf-8")
    assert postmatch.main(["a-vs-b", "--data", str(saved)]) == 0
    assert seen["folder"] == tmp_path / "a-vs-b_spielende"


def test_every_asset_the_template_names_is_there():
    for name in postmatch.SHEETS:
        assert (postmatch.base.ASSETS / name).is_file(), name
