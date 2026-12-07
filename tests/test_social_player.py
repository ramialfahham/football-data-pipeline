"""The player social image (`design-mocks/social/player.py`): what it draws and what it refuses."""

from __future__ import annotations

import copy
import csv
import importlib.util
import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("social_player", ROOT / "design-mocks" / "social" / "player.py")
player = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(player)

ME = 7
KEYS = [key for key, _ in player.METRICS]


def peer(sk, key, value, rank, count=3, **marks):
    return {"player_sk": sk, "season_sk": "s1", "position_group": "ATT", "page_tab": "club", "metric_key": key,
            "metric_value": value, "peer_median": 1.25, "peer_count": count, "position_player_count": 4,
            "rank_best_first": rank, "minutes": 1260, "appearances": 14, **marks}


def sample():
    rows = [row for key in KEYS for row in (peer(ME, key, 2.25, 2), peer(8, key, 3.0, 1), peer(9, key, 1.25, 3))]
    return {
        "profile": {
            "player_sk": ME, "season_sk": "s1", "season_label": "2031/32", "league_code": "LG",
            "entity_type": "club", "is_featured_season": True, "player_name": "Yann <Young>",
            "player_nationality": "Spain", "player_age": 21, "player_height": "183", "position_group": "ATT",
            "position_role": None, "current_club_team_sk": 10, "current_club_name": "Home & Town",
        },
        "peers": rows,
        "shirt": [{"shirt_number": 9}],
        "cards": [{"metric_key": key, "metric_value": value} for key, value in zip(player.CARD_KEYS, (17.0, 16.0, 0.0))],
        "competitions": [{"league_code": "LG", "competition_name": "The League"}],
    }


def draw(data, lang="en"):
    return player.page(player.model(data, lang))


def notes(markup):
    return re.search(r'<p class="li-note">(.*?)</p>', markup).group(1).split("<br>")


def facts(markup):
    line = re.search(r'<div class="facts-line">(.*?)</div>', markup).group(1)
    return [re.sub(r"</?b>", "", part) for part in re.findall(r"<span>(.*?)</span>", line)]


@pytest.mark.parametrize("lang, status, section, lines, others, line_of_facts", [
    ("de", "Spielerprofil", "Im Vergleich zu anderen Spielern",
     ["Rang unter Stürmern mit mindestens der Hälfte der Mannschaftsminuten (max. 270)",
      "Alle Werte pro 90 Minuten. Yann &lt;Young&gt;: 1.260 Minuten als Stürmer in 14 Einsätzen"],
     "Andere Stürmer", ["Stürmer", "#9", "Home &amp; Town", "Spanien", "Alter 21", "183 cm"]),
    ("en", "Player profile", "Compared with other players",
     ["Ranked among forwards with at least half their team's minutes (max. 270)",
      "Per 90 minutes. Yann &lt;Young&gt;: 1,260 minutes as a forward in 14 appearances"],
     "Other forwards", ["Forward", "#9", "Home &amp; Town", "Spain", "Age 21", "183 cm"]),
])
def test_each_language_states_its_own_words(lang, status, section, lines, others, line_of_facts):
    markup = draw(sample(), lang)
    assert f'<html lang="{lang}">' in markup
    assert f'<div class="status-word">{status} · The League 2031/32</div>' in markup
    assert f'<span class="eyebrow">{section}</span>' in markup
    assert notes(markup) == lines
    assert f"</i>{others}</span>" in markup
    assert facts(markup) == line_of_facts
    assert "<b>Home &amp; Town</b>" in markup
    assert "<Young>" not in markup


def test_the_image_shows_the_crest_and_no_photo():
    markup = draw(sample())
    assert re.findall(r'<img src="([^"]*)"', markup) == ["crests/10-104.webp"]


def test_a_strip_draws_every_peer_the_median_and_the_player():
    row = draw(sample(), "de").split('<div class="rs-row">')[1]
    assert re.findall(r'chart-dot pdot" style="left:([\d.]+)%', row) == ["97.00", "3.00"]
    assert 'chart-me pdot" style="left:56.71%"' in row
    assert 'class="rs-medv" style="left:3.00%">1,3</span>' in row
    assert '<span class="rs-val">2.<small>2,3</small></span>' in row


def test_a_line_with_one_value_holds_its_dots_in_the_middle():
    assert player.place(2.0, 2.0, 2.0) == 50


def test_a_metric_with_fewer_peers_leaves_the_note_unchanged():
    data = sample()
    data["peers"] = [r for r in data["peers"] if not (r["metric_key"] == KEYS[4] and r["player_sk"] == 8)]
    for row in data["peers"]:
        if row["metric_key"] == KEYS[4]:
            row["peer_count"] = 2
            if row["player_sk"] == ME:
                row["rank_best_first"] = 1
    assert notes(draw(data))[0] == "Ranked among forwards with at least half their team's minutes (max. 270)"


@pytest.mark.parametrize("value, lang, shown", [
    (0.25, "de", "0,3"), (0.25, "en", "0.3"), (54.7013, "de", "54,7"), (0.0, "en", "0.0"),
])
def test_a_value_has_one_decimal_in_the_languages_form(value, lang, shown):
    assert player.decimal(value, lang) == shown


@pytest.mark.parametrize("rank, english", [
    (1, "1st"), (2, "2nd"), (3, "3rd"), (4, "4th"), (11, "11th"), (12, "12th"), (13, "13th"), (21, "21st"),
    (22, "22nd"), (103, "103rd"), (111, "111th"),
])
def test_a_rank_reads_as_the_site_writes_it(rank, english):
    assert player.ordinal(rank, "en") == english
    assert player.ordinal(rank, "de") == f"{rank}."


@pytest.mark.parametrize("pool, role, word", [
    ("DEF", None, "Verteidigern"), ("MID", None, "Mittelfeldspielern"),
    ("MID", "DM", "defensiven Mittelfeldspielern"), ("MID", "AM", "offensiven Mittelfeldspielern"),
    # A role names a midfielder only.
    ("ATT", "AM", "Stürmern"),
])
def test_the_pool_is_the_pages_position(pool, role, word):
    data = sample()
    data["profile"].update(position_group=pool, position_role=role)
    served = role if pool == "MID" and role else pool
    for row in data["peers"]:
        row["position_group"] = served
    assert player.pool_of(data["profile"]) == served
    assert notes(draw(data, "de"))[0] == f"Rang unter {word} mit mindestens der Hälfte der Mannschaftsminuten (max. 270)"


def test_another_role_the_mart_holds_for_the_player_stops_the_run():
    data = sample()
    data["profile"].update(position_group="MID", position_role="DM")
    for row in data["peers"]:
        row["position_group"] = "CM"
    with pytest.raises(player.Refused, match="another season or position"):
        player.model(data, "en")


def test_a_goalkeeper_is_refused_with_the_reason():
    data = sample()
    data["profile"]["position_group"] = "GK"
    with pytest.raises(player.Refused, match="goalkeeper"):
        player.model(data, "en")


def test_a_nation_without_a_german_word_draws_in_english_only():
    data = sample()
    data["profile"]["player_nationality"] = "Norway"
    assert "Norway" in facts(draw(data, "en"))
    with pytest.raises(player.Refused, match="no German word"):
        player.model(data, "de")


def test_a_player_who_is_not_ranked_is_refused_with_the_reason():
    data = sample()
    data["peers"] = [r for r in data["peers"] if r["player_sk"] != ME]
    with pytest.raises(player.Refused, match="not ranked in `ATT`"):
        player.model(data, "en")


def _profile(key, value):
    def change(data):
        data["profile"][key] = value
    return change


def _rows(keep, key, value):
    def change(data):
        for row in data["peers"]:
            if keep(row):
                row[key] = value
    return change


def _first(row):
    return row["player_sk"] == ME and row["metric_key"] == KEYS[0]


def _every(row):
    return True


def _drop(keep):
    def change(data):
        data["peers"] = [r for r in data["peers"] if not keep(r)]
    return change


REFUSALS = [
    *[_profile(key, None) for key in (
        "player_sk", "season_sk", "season_label", "league_code", "entity_type", "player_name",
        "player_nationality", "player_age", "player_height", "position_group", "current_club_team_sk",
        "current_club_name",
    )],
    _profile("is_featured_season", False),
    _profile("entity_type", "national"),
    _profile("position_group", "WB"),
    _profile("player_height", "183 cm"),
    _profile("player_height", "0"),
    _profile("player_age", 0),
    _drop(lambda r: r["metric_key"] == KEYS[6]),
    _drop(_first),
    # One peer short of `peer_count`.
    _drop(lambda r: r["metric_key"] == KEYS[2] and r["player_sk"] == 9),
    _rows(_first, "player_sk", 8),
    _rows(_first, "season_sk", "s2"),
    _rows(_first, "page_tab", None),
    _rows(_first, "page_tab", "national_team"),
    _rows(_first, "metric_value", None),
    _rows(_first, "metric_value", float("nan")),
    _rows(_first, "peer_median", 1.5),
    _rows(lambda r: r["metric_key"] == KEYS[0], "peer_median", None),
    _rows(lambda r: r["metric_key"] == KEYS[0], "peer_median", 9.0),
    _rows(_first, "rank_best_first", 1),
    _rows(_first, "rank_best_first", None),
    _rows(_first, "minutes", 900),
    _rows(_first, "appearances", None),
    _rows(_first, "position_player_count", 5),
    _rows(_every, "position_player_count", 2),
    _rows(_every, "appearances", 1),
    lambda data: data.update(competitions=[]),
    lambda data: data.update(shirt=[]),
    lambda data: data["shirt"].append({"shirt_number": 17}),
    lambda data: data["shirt"][0].update(shirt_number=None),
    lambda data: data["shirt"][0].update(shirt_number=0),
    lambda data: data.update(cards=[]),
    lambda data: data["cards"].pop(),
    lambda data: data["cards"].append(dict(data["cards"][0])),
    lambda data: data["cards"][0].update(metric_value=None),
    lambda data: data["cards"][1].update(metric_value=-1.0),
]


@pytest.mark.parametrize("change", REFUSALS)
def test_a_value_the_image_cannot_state_stops_the_run(change):
    data = copy.deepcopy(sample())
    change(data)
    with pytest.raises(player.Refused):
        player.model(data, "en")


@pytest.mark.parametrize("rows", [[], [sample()["profile"]] * 2])
def test_a_player_has_one_featured_season(rows):
    with pytest.raises(player.Refused, match="exactly one row"):
        player.featured(rows)


def seed_rows():
    with (ROOT / "dbt_project" / "seeds" / "metric_catalogue.csv").open(encoding="utf-8", newline="") as seed:
        return [row for row in csv.DictReader(seed) if row["entity"] == "player"]


def test_the_season_cards_stand_in_the_pages_order_with_a_zero_drawn():
    markup = player.page(player.model(sample(), "en"))
    cards = markup.split('class="kpi-row" data-n="3">')[1].split("</section>")[0]
    assert [c.split("<")[0] for c in cards.split('class="kpi-v">')[1:]] == ["17", "16", "0"]
    assert [c.split("<")[0] for c in cards.split('class="kpi-l">')[1:]] == [
        "Appearances", "Goals", "Assists"]


def test_the_rows_are_the_key_metrics_in_the_catalogues_order():
    key_metrics = sorted(
        (row for row in seed_rows() if row["is_key_metric"].lower() == "true"),
        key=lambda row: (int(row["metric_group_order"]), int(row["metric_order"])),
    )
    assert KEYS == [row["metric_id"] for row in key_metrics]
    # The rank check counts the higher values, and every value is a per-90 one.
    assert {row["direction"] for row in key_metrics} == {"higher_better"}
    assert all(key.endswith("_per90") for key in KEYS)
    drawn = [chunk.split("<")[0] for chunk in draw(sample()).split('class="chart-name">')[1:]]
    assert drawn == [labels["en"] for _, labels in player.METRICS]


STRINGS = (ROOT / "site_v2" / "src" / "i18n" / "strings.ts").read_text(encoding="utf-8")


def site(key, lang):
    """A site string; the file holds English, German and Finnish in that order."""
    found = re.findall(rf'(?<![\w.]){key}: "([^"]*)"', STRINGS)
    assert len(found) == 3, key
    return found[("en", "de", "fi").index(lang)]


@pytest.mark.parametrize("lang", player.LANGS)
def test_the_row_labels_are_the_sites_strings(lang):
    label_keys = {row["metric_id"]: row["label_i18n_key"] for row in seed_rows()}
    for key, labels in player.METRICS:
        term = re.search(rf'"{re.escape(label_keys[key])}": "(\w+)"', STRINGS).group(1)
        assert labels[lang] == site(term, lang), key


@pytest.mark.parametrize("lang", player.LANGS)
def test_the_shared_texts_are_the_sites_strings(lang):
    text = player.TEXT[lang]
    assert text["section"] == site("playerVsOthers", lang)
    assert text["others"] == site("playerOthers", lang).replace("{positions}", "{others}")
    for ours, theirs in (("median", "median"), ("age", "playerAge"), ("height", "playerHeight")):
        assert text[ours] == site(theirs, lang)


def capitalised(word):
    return word[0].upper() + word[1:]


@pytest.mark.parametrize("lang", player.LANGS)
@pytest.mark.parametrize("pool", ["ATT", "MID", "DEF", "DM", "CM", "AM"])
def test_the_position_words_are_the_sites(lang, pool):
    word, among, role, others = player.POSITIONS[lang][pool]
    one = site(f"playerPosOne{pool}", lang)
    peers = site(f"playerPosPeers{pool}", lang)
    assert word == capitalised(one)
    assert others == site(f"playerPosOthers{pool}", lang)
    if lang == "de":
        # After "unter" the plural stands in the dative, which adds the final n.
        assert among == f"{peers}n"
        # An adjective is lower case inside a sentence; a German noun keeps its capital.
        assert role == "als " + (one[0].lower() + one[1:] if " " in one else one)
    else:
        assert among == peers
        assert role == f"as {'an' if one[0] in 'aeiou' else 'a'} {one}"


def test_every_position_with_a_word_has_it_in_both_languages():
    assert set(player.POSITIONS["de"]) == set(player.POSITIONS["en"])


def test_the_floor_is_the_warehouses():
    project = (ROOT / "dbt_project" / "dbt_project.yml").read_text(encoding="utf-8")
    assert re.search(rf"^\s*player_min_minutes: {player.MIN_MINUTES}\b", project, re.MULTILINE)


def test_the_queries_read_only_marts_in_a_fixed_order():
    for sql in player.QUERIES.values():
        assert re.findall(r"from `[^`]*\.(\w+)\.\w+`", sql) == ["marts"]
    assert "where player_sk = @player_sk and is_featured_season" in player.QUERIES["profile"]
    assert "season_sk = @season_sk and position_group = @position_group" in player.QUERIES["peers"]
    # The translucent dots are painted in row order.
    assert "order by metric_key, player_sk" in player.QUERIES["peers"]


@pytest.mark.parametrize("report, refused", [
    ('<html data-fit="yes"></html>', False),
    ('<html lang="de" data-fit="no"></html>', True),
    ('<html lang="de"><script>setAttribute("data-fit", "yes")</script></html>', True),
])
def test_only_a_reported_fit_lets_the_image_be_drawn(tmp_path, monkeypatch, report, refused):
    source = tmp_path / "index.html"
    source.write_text(draw(sample()), encoding="utf-8")
    monkeypatch.setattr(player.post, "rendered_markup", lambda probe: report)
    if refused:
        with pytest.raises(player.Refused):
            player.check_fit(source)
    else:
        player.check_fit(source)
    assert player.FIT_SCRIPT in (tmp_path / "fit.html").read_text(encoding="utf-8")
    assert "<script>" not in source.read_text(encoding="utf-8")


def saved(tmp_path, data):
    path = tmp_path / "data.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def test_each_language_of_a_player_has_its_own_folder(tmp_path, monkeypatch):
    folders = []
    monkeypatch.setattr(player.base, "OUT", tmp_path)

    def record(data, lang, folder):
        folders.append(folder.name)
        return folder / "x.png"

    for lang in player.LANGS:
        assert player.main([str(ME), "--lang", lang, "--data", saved(tmp_path, sample())], draw=record) == 0
    assert folders == ["player_7_de", "player_7_en"]


def test_a_refused_run_leaves_no_earlier_image(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(player.base, "OUT", tmp_path)
    old = player.target_of(tmp_path / "player_7_en", ME, "en")
    old.parent.mkdir()
    old.write_bytes(b"old")
    data = sample()
    data["profile"]["position_group"] = "GK"
    assert player.main([str(ME), "--lang", "en", "--data", saved(tmp_path, data)]) == 1
    assert "REFUSED: profile: a goalkeeper" in capsys.readouterr().err
    assert not old.exists()


def test_saved_data_of_another_player_is_refused(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(player.base, "OUT", tmp_path)
    assert player.main(["8", "--lang", "en", "--data", saved(tmp_path, sample())]) == 1
    assert "holds another player" in capsys.readouterr().err


def test_every_asset_the_template_names_is_there():
    for name in (*player.SHEETS, "InterVariable.woff2", "mark.svg", "wordmark.svg"):
        assert (player.base.ASSETS / name).is_file(), name
