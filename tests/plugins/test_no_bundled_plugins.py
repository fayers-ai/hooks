"""cline-hooks ships no plugins of its own, so only installed external plugins load."""

from __future__ import annotations

import ast
import importlib.metadata
import io
import json
from pathlib import Path
import sys
from types import ModuleType
from typing import TYPE_CHECKING
from unittest.mock import patch

from fai_core.definitions.ai.frontends.claude_code import ClaudeCode
import pytest

from cline_hooks._main import _run_hook, main
from cline_hooks.core.host.frontends import FRONTENDS_BY_NAME
from cline_hooks.core.plugin import ENTRY_POINT_GROUP, HooksPlugin, load_plugins

if TYPE_CHECKING:
    from collections.abc import Iterator

pytestmark = pytest.mark.usefixtures("fresh_plugin_cache")

_REPO = Path(__file__).parents[2]
_REMOVED = ("cline_hooks.plugins", "cline_hooks.handlers.context.context_nudge")


def _install(monkeypatch: pytest.MonkeyPatch, *specs: tuple[str, str]) -> None:
    """Make these entry points the only installed plugins."""
    entry_points = tuple(importlib.metadata.EntryPoint(name, value, ENTRY_POINT_GROUP) for name, value in specs)
    monkeypatch.setattr(importlib.metadata, "entry_points", lambda **_kwargs: entry_points)


def _imported_names(path: Path) -> Iterator[str]:
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield from (f"{node.module}.{alias.name}" for alias in node.names)


def test_no_plugins_load_without_an_external_one(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch)

    assert load_plugins() == []


def test_a_hook_with_no_external_plugin_exits_cleanly_with_no_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install(monkeypatch)
    payload = {
        "hook_event_name": "PreToolUse",
        "session_id": "task-1",
        "cwd": "/workspace",
        "tool_name": "Bash",
        "tool_input": {"command": "rm -rf /tmp/test"},
    }

    with (
        patch("sys.stdin", io.StringIO(json.dumps(payload))),
        patch("cline_hooks._main.select_protocol", return_value=FRONTENDS_BY_NAME[ClaudeCode.name].protocol),
        pytest.raises(SystemExit) as excinfo,
    ):
        _run_hook()

    assert excinfo.value.code == 0
    assert capsys.readouterr() == ("", "")


def test_no_bundled_plugin_or_context_nudge_code_is_left() -> None:
    package = _REPO / "src" / "cline_hooks"
    left = [*package.glob("plugins/**/*.py"), *package.glob("handlers/context/context_nudge.py")]
    importers = [
        f"{path.relative_to(_REPO)}: {name}"
        for root in (package, _REPO / "tests")
        for path in root.rglob("*.py")
        for name in _imported_names(path)
        if any(name == removed or name.startswith(f"{removed}.") for removed in _REMOVED)
    ]

    assert left == []
    assert importers == []


def test_the_plugin_list_names_only_the_external_plugin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = ModuleType("fakeep_only")
    module.OnlyPlugin = type("OnlyPlugin", (HooksPlugin,), {"__module__": module.__name__})  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, module.__name__, module)
    _install(monkeypatch, ("only", "fakeep_only:OnlyPlugin"))

    with patch("sys.argv", ["fai-hooks", "plugins"]), pytest.raises(SystemExit) as excinfo:
        main()

    assert excinfo.value.code == 0
    headings = [line for line in capsys.readouterr().out.splitlines() if not line.startswith((" ", "check_pending:"))]
    assert headings == ["OnlyPlugin (fakeep_only)"]
