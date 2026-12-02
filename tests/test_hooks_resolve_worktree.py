"""The governance hooks judge the worktree an action targets, not CLAUDE_PROJECT_DIR.

CLAUDE_PROJECT_DIR always names the main checkout, and each worktree carries its own contract.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

HOOKS = os.path.join(os.path.dirname(__file__), "..", ".claude", "hooks")

ROUTING = {
    "always": ["scope-auditor"],
    "paths": {},
    "artifact_only": [".claude/task/**"],
    "artifact_only_never": [".claude/task/*/contract.md"],
    "hash_exclude_paths": [".claude/task/*/review.md", ".claude/task/*/review_input.patch"],
    "review_exclude_paths": [".claude/task/*/review.md", ".claude/task/*/review_input.patch"],
}


def _contract(scoped: str) -> str:
    return (
        "# Task contract — test\nobjective: >\n  test\nrefs: test\n\n"
        f"scope_paths:\n  - {scoped}\n\n"
        "depends_on:\n  - none: test\nshared_files:\n  - none: test\n"
        "decisions_taken: >\n  test\ndecisions_reserved:\n  - none\n"
        "done_when:\n  - test\namendments: (none)\n"
    )


def _git(cwd, *args) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True)


def _commit_all(cwd, msg: str) -> None:
    _git(cwd, "add", "-A")
    _git(cwd, "commit", "-qm", msg)


@pytest.fixture()
def trees(tmp_path):
    main = tmp_path / "main"
    (main / ".claude" / "task" / "1-main").mkdir(parents=True)
    (main / "notes").mkdir()
    _git(main, "init", "-q", "-b", "main")
    _git(main, "config", "user.email", "t@t")
    _git(main, "config", "user.name", "t")
    (main / ".gitignore").write_text(".claude/worktrees/\n.venv/\n")
    (main / ".claude" / "review_routing.json").write_text(json.dumps(ROUTING))
    (main / "notes" / "a.txt").write_text("a")
    (main / "notes" / "b.txt").write_text("b")
    _commit_all(main, "init")
    wt = main / ".claude" / "worktrees" / "w"
    _git(main, "worktree", "add", "-q", "-b", "feature", str(wt))
    (wt / ".claude" / "task" / "2-wt").mkdir(parents=True)
    (wt / ".claude" / "task" / "2-wt" / "contract.md").write_text(_contract("notes/b.txt"))
    _commit_all(wt, "worktree contract")
    (main / ".claude" / "task" / "1-main" / "contract.md").write_text(_contract("notes/a.txt"))
    return main, wt


def run_hook(script: str, event: dict, project_dir, env_extra: dict | None = None):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project_dir), **(env_extra or {}))
    r = subprocess.run(
        [sys.executable, os.path.join(HOOKS, script)],
        input=json.dumps(event), capture_output=True, text=True, env=env,
        cwd=str(project_dir), timeout=60,
    )
    return r.stdout


def denied(out: str) -> bool:
    return '"permissionDecision": "deny"' in out


def write(path, content: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Write",
            "tool_input": {"file_path": str(path), "content": content}}


@pytest.fixture()
def sibling(trees, tmp_path):
    main, _ = trees
    path = tmp_path / "sibling"
    _git(main, "worktree", "add", "-q", "-b", "sibling", str(path))
    return path


def test_the_host_fingerprint_gate_judges_a_sibling_worktree_file(trees, sibling):
    main, _ = trees
    address = ".".join(["203", "0", "113", "7"])
    out = run_hook("host_fingerprint_gate.py", write(sibling / "docs" / "a.md", f"at {address}\n"), main)
    assert denied(out) and "docs/a.md" in out
