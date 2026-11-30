#!/usr/bin/env python
"""Stop gate — the turn-end correctness check.

When the agent tries to end its turn with a dirty tree, this asks whether the fast
offline gates still pass.

It exists because otherwise NOTHING verifies correctness at turn end: on any
turn nobody watched closely, "I made the change" and "the change works" were the
same claim backed by nothing. That gap matters more under auto mode, whose
classifier guards INTENT and explicitly not correctness — broken code is not
dangerous, so broken code goes through.

WHY THESE GATES AND NOT THE TEST SUITE. Measured: the five offline checks run in
2.9s total; `tests/test_governance_hooks.py` alone takes 5m07s. A five-minute
turn-end hook is unusable and would be disabled within a day, which is worse than
no hook.

`FAST_GATES` below is the SOURCE OF TRUTH for that set. `validate-local` runs a
superset and names these five explicitly; `test_fast_gates_and_validate_local_agree`
pins the two against each other, because a docstring and a skill can each declare the
OTHER as the reference while listing different scripts.

It blocks the stop ONCE — the `stop_hook_active` flag prevents infinite
loops, so an agent that ignores the message ends its turn on the second attempt.
That makes this a loud net, not an impassable one. Fails OPEN on unexpected errors.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _command_utils import cwd_root, read_event  # noqa: E402

# Offline, no network, no warehouse. Ordered cheapest-first so an early failure
# reports fast.
FAST_GATES = (
    "scripts/check_layer_contract.py",
    "scripts/check_registry_var_sync.py",
    "scripts/check_competition_type_seed.py",
    "scripts/check_ui_i18n_metrics.py",
    "scripts/check_copy_gate.py",
    # Runs here AND in CI, deliberately. CI catches a bad description after it is
    # written and pushed, while this catches it in the turn that wrote it — and the
    # whole programme exists because prose-only rules did not hold. Offline, parses
    # YAML off disk, no network and no warehouse.
    "scripts/check_description_hygiene.py",
)
# Generous against a cold filesystem; the measured total is ~2.9s.
GATE_TIMEOUT_S = 90

def _repo_root() -> str:
    return os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


def _dirty(root: str) -> bool:
    """True when `git status` lists a change; a clean tree cannot have broken a passing gate."""
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10,
        )
    except Exception:
        return False
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _gate_python(root: str) -> str:
    """The repo's `.venv` interpreter when setup has created it, else the one running this hook.

    The hook is started with whatever `python` is on PATH. On a fresh machine that is the system
    Python, which lacks the packages the gates import (PyYAML), so every gate reported a false
    failure. `scripts/bootstrap.py` creates `.venv` with every requirement. A worktree has none of
    its own, so the main checkout's comes next.
    """
    for base in filter(None, (root, _main_checkout(root))):
        for rel in (os.path.join(".venv", "Scripts", "python.exe"), os.path.join(".venv", "bin", "python")):
            candidate = os.path.join(base, rel)
            if os.path.isfile(candidate):
                return candidate
    return sys.executable


def _main_checkout(root: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", root, "rev-parse", "--git-common-dir"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=10)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    common = r.stdout.strip()
    if r.returncode != 0 or not common:
        return None
    return os.path.dirname(os.path.abspath(os.path.join(root, common)))


def _failing_gates(root: str, python: str) -> list[tuple[str, str]]:
    """(script, first meaningful output line) for each fast gate that fails.

    A gate whose SCRIPT IS ABSENT is skipped, not reported: this hook also runs in
    worktrees and on branches where a checker legitimately does not exist yet, and a
    hook that cries wolf about a missing file teaches the agent to ignore it.
    """
    failures: list[tuple[str, str]] = []
    for rel in FAST_GATES:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        try:
            proc = subprocess.run(
                [python, path], cwd=root, capture_output=True,
                timeout=GATE_TIMEOUT_S,
            )
        except Exception:
            continue  # a broken runner must not block the turn (house rule)
        if proc.returncode != 0:
            out = (proc.stdout or b"").decode("utf-8", "replace")
            err = (proc.stderr or b"").decode("utf-8", "replace")
            lines = [ln.strip() for ln in (out + "\n" + err).splitlines() if ln.strip()]
            detail = next((ln for ln in lines if ln.startswith("-") or "FAIL" in ln),
                          lines[0] if lines else f"exit {proc.returncode}")
            failures.append((rel, detail[:300]))
    return failures


def main() -> int:
    event = read_event()
    if event.get("stop_hook_active"):
        return 0
    try:
        root = cwd_root(event, _repo_root())

        # Only when the turn actually touched something — a conversational turn should not
        # pay 2.9s, and a clean tree cannot have broken a gate that was passing.
        if not _dirty(root):
            return 0
        python = _gate_python(root)
        failures = _failing_gates(root, python)
        if failures:
            detail = "; ".join(f"{rel} -> {msg}" for rel, msg in failures)
            print(json.dumps({
                "decision": "block",
                "reason": (
                    "STOP GATE (correctness): "
                    f"{len(failures)} offline gate(s) FAIL. {detail}. These are the same "
                    "checks CI runs, so ending the turn here ships a known-red branch. "
                    "Fix them, or — if a failure is pre-existing and unrelated — say so "
                    "explicitly with the command output rather than ending silently. "
                    f"Run `{python} <script>` for the full report."
                ),
            }))
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
