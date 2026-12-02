"""The ranking and benchmark floors are dbt vars, and the ranking_rules doc block says the same numbers."""

import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
DBT = REPO / "dbt_project"
FLOORS = {
    "player_min_minutes": r"\bminutes",
    "player_min_shots_on_target": r"\bshots_on_goal_player",
    "player_min_shots": r"\bshots_player",
    "player_min_dribbles": r"\bdribbles_attempts_player",
    "player_min_duels": r"\bduels_player",
    "player_min_shots_on_target_faced": r"\bshots_on_goal_against_player",
    "team_min_matches": r"games_played",
}
ATTEMPT_FLOORS = ("player_min_shots", "player_min_dribbles", "player_min_duels", "player_min_shots_on_target_faced")


def _vars():
    return yaml.safe_load((DBT / "dbt_project.yml").read_text(encoding="utf-8"))["vars"]


def _ranking_rules():
    text = (DBT / "models" / "docs" / "metric_rules.md").read_text(encoding="utf-8")
    match = re.search(r"{% docs ranking_rules %}(.*?){% enddocs %}", text, re.S)
    assert match, "the ranking_rules doc block is missing from models/docs/metric_rules.md"
    return " ".join(match.group(1).split())


def _ranking_models():
    for layer in ("models/4_intermediate", "models/5_marts", "macros"):
        yield from (DBT / layer).rglob("*.sql")


def test_every_floor_is_a_whole_number_var():
    v = _vars()
    for name in FLOORS:
        assert isinstance(v.get(name), int) and v[name] > 0, f"dbt_project.yml var {name} is not a positive integer"


def test_ranking_rules_words_state_the_vars():
    v = _vars()
    words = _ranking_rules()
    assert words.count(f"up to {v['player_min_minutes']} minutes") == 1, words
    assert words.count(f"up to {v['player_min_shots_on_target']} shots on target") == 2, words
    assert f"from {v['team_min_matches']} finished match" in words, words
    assert len({v[name] for name in ATTEMPT_FLOORS}) == 1, "ranking_rules states one attempts floor for all four"
    assert f"up to {v[ATTEMPT_FLOORS[0]]} attempts" in words, words
    numbers = {int(n) for n in re.findall(r"\b\d+\b", words)}
    assert numbers == {v[name] for name in FLOORS}, f"ranking_rules states numbers {numbers} that are not the floor vars"


def test_every_floor_var_is_read_by_a_model():
    sql = "\n".join(p.read_text(encoding="utf-8") for p in _ranking_models())
    for name in FLOORS:
        assert re.search(rf"(?:var|player_attempts_floor)\(\s*['\"]{name}['\"]", sql), f"no model reads var('{name}')"


def test_no_model_writes_a_floor_as_a_number():
    found = []
    for path in _ranking_models():
        text = path.read_text(encoding="utf-8")
        for name, column in FLOORS.items():
            for m in re.finditer(rf"{column}\w*\s*>=\s*(\d+)", text):
                if int(m.group(1)) > 1:
                    found.append(f"{path.relative_to(REPO)}: {m.group(0)} (use var('{name}'))")
    assert not found, "\n".join(found)
