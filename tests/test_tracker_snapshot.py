"""The tracker's backup is exactly what `scripts/snapshot_tracker.py` wrote."""

from __future__ import annotations

import hashlib
import os
import re
import sys

import pytest

REPO = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import snapshot_tracker  # noqa: E402

SNAPSHOT = os.path.join(REPO, "docs", "tracker", "gitlab_snapshot.md")
HEADER_RE = re.compile(r"<!-- snapshot: (\d{4}-\d\d-\d\d \d\d:\d\d UTC) · sha256\(body\): ([0-9a-f]{64}) -->")
NEEDS_SNAPSHOT = pytest.mark.skipif(not os.path.isfile(SNAPSHOT),
                                    reason="the backup is gitignored and stays on the machine that writes it")


def _split(text: str) -> tuple[str, str]:
    head, _, body = text.partition("\n\n")
    return head, body


# ---------------------------------------------------------------- the checksum pin

@NEEDS_SNAPSHOT
def test_the_snapshot_is_exactly_what_the_script_wrote():
    with open(SNAPSHOT, encoding="utf-8") as f:
        text = f.read()
    head, body = _split(text)
    assert snapshot_tracker.BANNER in head, "the banner names the file for what it is"
    m = HEADER_RE.search(head)
    assert m, "the header carries the UTC stamp and the body's sha256"
    assert hashlib.sha256(body.encode("utf-8")).hexdigest() == m.group(2), (
        "the body was changed without rewriting the header — regenerate with scripts/snapshot_tracker.py")


@NEEDS_SNAPSHOT
def test_a_single_character_change_breaks_the_checksum(tmp_path):
    with open(SNAPSHOT, encoding="utf-8") as f:
        text = f.read()
    head, body = _split(text)
    digest = HEADER_RE.search(head).group(2)
    mutated = body[:200] + ("x" if body[200] != "x" else "y") + body[201:]
    assert hashlib.sha256(mutated.encode("utf-8")).hexdigest() != digest


def test_render_is_deterministic_and_groups_by_milestone():
    milestones = [{"id": 2, "iid": 2, "title": "2 · B", "state": "active", "description": "b"},
                  {"id": 1, "iid": 1, "title": "1 · A", "state": "active", "description": "a"}]
    issues = [
        {"iid": 5, "title": "five", "state": "opened", "created_at": "2026-09-01T00:00:00Z",
         "labels": [], "description": "body 5", "milestone": {"id": 2}},
        {"iid": 3, "title": "three", "state": "closed", "created_at": "2026-08-01T00:00:00Z",
         "closed_at": "2026-08-02T00:00:00Z", "labels": ["bug"], "description": "body 3",
         "milestone": {"id": 1}},
        {"iid": 4, "title": "four", "state": "opened", "created_at": "2026-08-01T00:00:00Z",
         "labels": [], "description": "", "milestone": None},
    ]
    a = snapshot_tracker.render(milestones, issues)
    b = snapshot_tracker.render(list(reversed(milestones)), list(reversed(issues)))
    assert a == b, "input order must not change the output"
    assert a.index("## 1 · A") < a.index("### #3 three") < a.index("## 2 · B") < a.index("### #5 five")
    assert a.index("## No milestone") < a.index("### #4 four")
    assert "closed · created 2026-08-01 · closed 2026-08-02 · labels: bug" in a
