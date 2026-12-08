"""Each guard's expected block, through the real `cline-hook` and the pi extension's `tool_call` handler."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from typing import TYPE_CHECKING, Any

import pytest

from tests.test_pi_extension import _run_harness

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

HOOK_TIMEOUT_MS = 30_000
PANE = "w1:p1"
OWN_PANE = "w1:p2"
_AGENT_ENV = (
    "PI_CONTEXT_ROLE",
    "PI_CONTEXT_RUN_ID",
    "PI_CONTEXT_WORKTREE",
    "PI_HERDSMAN_AGENT_DEFINITION",
    "PI_HERDSMAN_RUN_ID",
    "HERDR_PANE_ID",
)
_FAKE_HERDR = """#!/bin/sh
case "$1 $2" in
  "agent get") printf '{"result":{"agent":{"pane_id":"%s"}}}' "$3";;
  "workspace list") printf '{"result":{"workspaces":[{"workspace_id":"ws1",'
    printf '"worktree":{"checkout_path":"%s"}}]}}' "$LINKED";;
esac
"""
_FAKE_LLM_PROMPTS = """from pathlib import Path
def get_managed_files():
    return {str(Path(__file__).parent / "managed.md")}
def get_source_for_managed_file(path):
    return None
"""


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)  # ruff: ignore[start-process-with-partial-path]


def _repo(tmp_path: Path) -> Path:
    """Return a repo whose `a.txt` change is committed but not pushed to its upstream."""
    origin, repo = tmp_path / "origin.git", tmp_path / "repo"
    _git(tmp_path, "init", "-q", "--bare", str(origin))
    _git(tmp_path, "init", "-q", "-b", "main", str(repo))
    _git(repo, "config", "user.email", "test@example.test")
    _git(repo, "config", "user.name", "test")
    (repo / "a.txt").write_text("one\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-qm", "feat: add a")
    _git(repo, "remote", "add", "origin", str(origin))
    _git(repo, "push", "-qu", "origin", "main")
    (repo / "a.txt").write_text("two\n")
    _git(repo, "commit", "-qam", "feat: change a")
    return repo


def _staged_overlap(tmp_path: Path, _env: pytest.MonkeyPatch) -> Path:
    repo = _repo(tmp_path)
    (repo / "a.txt").write_text("three\n")
    _git(repo, "add", "a.txt")
    return repo


def _push_marker(tmp_path: Path, env: pytest.MonkeyPatch) -> Path:
    env.setenv("CLINE_HOOKS_PUSH_BLOCK_MARKERS", "Config")
    repo = _repo(tmp_path)
    (repo / "Config").write_text("")
    return repo


def _locked_by_another_session(tmp_path: Path, _env: pytest.MonkeyPatch) -> Path:
    repo = _repo(tmp_path)
    lock = {
        "git_dir": str((repo / ".git").resolve()),
        "name": str((repo / "a.txt").resolve()),
        "session": "other",
        "at": time.time(),
        "pid": os.getpid(),
    }
    (tmp_path / "checkout-locks.json").write_text(json.dumps([lock]))
    return repo


def _large_file(tmp_path: Path, env: pytest.MonkeyPatch) -> Path:
    (tmp_path / "scratch").mkdir()
    env.setenv("TMPDIR", str(tmp_path / "scratch"))
    (tmp_path / "big.txt").write_text("line\n" * 1500)
    return tmp_path


def _managed_file(tmp_path: Path, env: pytest.MonkeyPatch) -> Path:
    package = tmp_path / "site" / "llm_prompts"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (package / "install.py").write_text(_FAKE_LLM_PROMPTS)
    env.setenv("PYTHONPATH", str(package.parent))
    return tmp_path


def _fork(tmp_path: Path, env: pytest.MonkeyPatch) -> Path:
    env.setenv("PI_CONTEXT_RUN_ID", "a1b2c3d4")
    env.setenv("PI_CONTEXT_ROLE", "reader")
    return tmp_path


def _herdr(tmp_path: Path, env: pytest.MonkeyPatch) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    herdr = bin_dir / "herdr"
    herdr.write_text(_FAKE_HERDR)
    herdr.chmod(0o755)
    env.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    env.setenv("HERDR_PANE_ID", OWN_PANE)
    env.setenv("LINKED", str(tmp_path / "linked"))
    return tmp_path


def _plain(tmp_path: Path, _env: pytest.MonkeyPatch) -> Path:
    return tmp_path


Call = tuple[str, dict[str, Any], tuple[dict[str, Any], ...]]


def _call(tool: str, tool_input: dict[str, Any], *prelude: dict[str, Any]) -> Call:
    """Return a tool call, after the `prelude` steps the harness fires first."""
    return tool, tool_input, prelude


def _bash(command: str, *prelude: dict[str, Any]) -> Call:
    return _call("bash", {"command": command}, *prelude)


_HANDOFF_PROMPT = {
    "event": "before_agent_start",
    "payload": {"messageType": "user", "prompt": f"HANDOFF-ACK {PANE}\nRun the pickup skill on HANDOFF.md."},
}

GUARDS: list[Any] = [
    pytest.param(_plain, _bash("rm -f x"), "rm -f is not allowed", id="CommandRules-rm-force"),
    pytest.param(_plain, _bash("git commit -m 'feat: a\n\nbody'"), "single-line", id="CommandRules-commit-body"),
    pytest.param(_plain, _bash("git commit -F msg.txt"), "from a file", id="CommandRules-commit-file"),
    pytest.param(_plain, _bash("git commit -m 'feat: a, tests pass'"), "MUST NOT claim", id="CommandRules-pass-claim"),
    pytest.param(_plain, _bash("git commit -m 'fix: delve into it'"), "AI-tell", id="CommandRules-ai-tell"),
    pytest.param(_plain, _bash("git commit -m 'fix: test_parse_empty'"), "test names", id="CommandRules-test-name"),
    pytest.param(_plain, _bash("just build > build.log; tail build.log"), "filter build", id="CommandRules-build-log"),
    pytest.param(
        _plain,
        _bash("curl -s x | python3 -c 'import json,sys; print(json.load(sys.stdin))'"),
        "with jq",
        id="CommandRules-inline-json",
    ),
    pytest.param(_plain, _bash("true"), "standalone", id="CommandRules-true"),
    pytest.param(_plain, _bash("echo hi"), "standalone echo", id="CommandRules-echo"),
    pytest.param(_push_marker, _bash("git push"), "git push is blocked", id="ShellGuards-push-marker"),
    pytest.param(
        _plain, _bash("gh pr comment 1 --body 'x\n[more: offset 10]'"), "truncation marker", id="ShellGuards-truncated"
    ),
    pytest.param(_herdr, _bash("git worktree remove linked"), "Herdr workspace ws1", id="ShellGuards-herdr-worktree"),
    pytest.param(_plain, _bash("find / -name x"), "MUST narrow", id="ShellGuards-oversized-search"),
    pytest.param(_staged_overlap, _bash("git commit -m 'fix: tweak a'"), "unpushed", id="FixupGuard"),
    pytest.param(_fork, _bash("llm-prompts watch gh-pr 1"), "A fork's watch", id="ForkWatch"),
    pytest.param(
        _managed_file, _call("edit", {"path": "site/llm_prompts/managed.md"}), "managed by", id="ManagedFiles"
    ),
    pytest.param(_large_file, _call("read", {"path": "big.txt"}), "1500 lines", id="ToolGuards-large-read"),
    pytest.param(_plain, _call("plan_mode_complete", {"plan": "no canary"}), "emoji", id="ToolGuards-plan-canary"),
    pytest.param(_locked_by_another_session, _call("edit", {"path": "a.txt"}), "locked by session", id="CheckoutLock"),
    pytest.param(_herdr, _bash("cline-hook handoff-ack --clear"), "Only the user", id="HandoffAck-clear"),
    pytest.param(_herdr, _call("read", {"path": "x"}, _HANDOFF_PROMPT), "No other tool", id="HandoffAck-owed"),
    pytest.param(_plain, _bash("just build 2>err.log | grep FAIL"), "through a pipe", id="BuildRedirect"),
]


@pytest.mark.parametrize(("setup", "call", "reason"), GUARDS)
def test_the_guard_blocks_the_pi_tool_call(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    setup: Callable[[Path, pytest.MonkeyPatch], Path],
    call: Call,
    reason: str,
) -> None:
    for name in _AGENT_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CLINE_HOOKS_SERVER", "0")
    cwd = setup(tmp_path, monkeypatch)
    monkeypatch.setenv("HARNESS_CWD", str(cwd))
    tool, tool_input, prelude = call
    if "path" in tool_input:
        tool_input = {**tool_input, "path": str(cwd / tool_input["path"])}
    steps = [*prelude, {"event": "tool_call", "payload": {"toolName": tool, "toolCallId": "c1", "input": tool_input}}]
    steps_file = tmp_path / "steps.json"
    steps_file.write_text(json.dumps(steps), encoding="utf-8")
    hook = f"#!/bin/sh\nexec '{sys.executable}' -m cline_hooks\n"
    result = _run_harness(tmp_path, "", {}, str(steps_file), hook_script=hook, hook_timeout_ms=HOOK_TIMEOUT_MS)
    outcome = result["results"][-1] or {}
    assert outcome.get("block") is True, outcome
    assert reason in outcome["reason"]
