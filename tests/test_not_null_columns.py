"""Every not-null check is an entry in its model's one `not_null_columns` test.

One test per model checks all its required columns in one scan, so a NULL is still caught per column
and the nightly runs one query per model instead of one per column.
"""

import pathlib
import re

import pytest
import yaml

DBT = pathlib.Path(__file__).resolve().parents[1] / "dbt_project"
GENERIC = DBT / "tests" / "generic" / "not_null_columns.sql"
YML = sorted(
    p
    for folder in ("models", "seeds")
    for p in (DBT / folder).rglob("*.yml")
)


def _tests(raw):
    for test in raw or []:
        if isinstance(test, str):
            yield test, {}
        else:
            ((name, body),) = test.items()
            body = body or {}
            yield name, {**{k: v for k, v in body.items() if k != "arguments"}, **(body.get("arguments") or {})}


def _nodes():
    for path in YML:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for kind in ("models", "seeds", "sources", "snapshots"):
            for node in doc.get(kind) or []:
                yield path, node


NODES = list(_nodes())


def _columns(node):
    return node.get("columns") or [c for t in node.get("tables") or [] for c in t.get("columns") or []]


def test_no_column_or_model_carries_dbts_own_not_null():
    found = []
    for path, node in NODES:
        for name, _ in _tests(node.get("tests") or node.get("data_tests")):
            if name == "not_null":
                found.append((path.name, node["name"]))
        for column in _columns(node):
            for name, _ in _tests(column.get("tests") or column.get("data_tests")):
                if name == "not_null":
                    found.append((path.name, node["name"], column["name"]))
    assert found == []


def test_a_model_has_at_most_one_not_null_columns_test_named_after_it():
    for path, node in NODES:
        bodies = [b for n, b in _tests(node.get("tests") or node.get("data_tests")) if n == "not_null_columns"]
        assert len(bodies) <= 1, (path.name, node["name"])
        for body in bodies:
            assert body.get("name") == f"not_null_columns_{node['name']}", (path.name, node["name"])
            assert set(body) == {"name", "columns"}, (node["name"], sorted(body))


def test_every_entry_is_a_listed_column_once_and_a_where_pair_has_only_its_two_keys():
    checked = 0
    for path, node in NODES:
        declared = {c["name"] for c in _columns(node)}
        for name, body in _tests(node.get("tests") or node.get("data_tests")):
            if name != "not_null_columns":
                continue
            names = []
            for entry in body["columns"]:
                if isinstance(entry, dict):
                    assert set(entry) == {"name", "where"}, (node["name"], entry)
                    assert str(entry["where"]).strip(), (node["name"], entry)
                    names.append(entry["name"])
                else:
                    names.append(entry)
            assert names, node["name"]
            assert len(names) == len(set(names)), node["name"]
            assert set(names) <= declared, (node["name"], sorted(set(names) - declared))
            checked += len(names)
    assert checked > 0


@pytest.mark.parametrize("pattern", [r"from \{\{ model \}\}", r"\bunpivot\b"])
def test_the_generic_test_reads_the_model_once(pattern):
    text = GENERIC.read_text(encoding="utf-8")
    assert len(re.findall(pattern, text)) == 1
