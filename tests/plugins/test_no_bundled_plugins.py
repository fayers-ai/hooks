"""cline-hooks ships no plugins of its own, so only installed external plugins load."""

from __future__ import annotations

import ast
import importlib
import importlib.metadata
import io
import json
from pathlib import Path
import pkgutil
import sys
from types import ModuleType
from typing import TYPE_CHECKING
from unittest.mock import patch
import warnings

from fai_core.definitions.ai.frontends.claude_code import ClaudeCode
import pytest

from cline_hooks._main import _run_hook, main
from cline_hooks.core.host.frontends import FRONTENDS_BY_NAME
from cline_hooks.core.plugin import (
    ENTRY_POINT_GROUP,
    HookResult,
    HooksPlugin,
    load_plugins,
    plugins_override,
)
import cline_hooks.plugins

if TYPE_CHECKING:
    from collections.abc import Iterator
    import logging

pytestmark = pytest.mark.usefixtures("fresh_plugin_cache")

_REPO = Path(__file__).parents[2]
_COMPATIBILITY = ("cline_hooks.plugins", "cline_hooks.handlers.context.context_nudge")
_COMPATIBILITY_TEST = _REPO / "tests" / "plugins" / "test_legacy_imports.py"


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


def _run_bash_hook(command: str) -> int | str | None:
    """Run a Claude Code PreToolUse hook for this Bash command.

    Returns:
        The hook's exit code.
    """
    payload = {
        "hook_event_name": "PreToolUse",
        "session_id": "task-1",
        "cwd": "/workspace",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    with (
        patch("sys.stdin", io.StringIO(json.dumps(payload))),
        patch("cline_hooks._main.select_protocol", return_value=FRONTENDS_BY_NAME[ClaudeCode.name].protocol),
    ):
        with pytest.raises(SystemExit) as excinfo:
            _run_hook()
        return excinfo.value.code


class _LegacyImporter(HooksPlugin):
    def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
        from cline_hooks.plugins.research import ResearchSpec

        return HookResult(notes=[ResearchSpec.__name__])


def test_no_plugins_load_without_an_external_one(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch)

    assert load_plugins() == []


def test_a_hook_with_no_external_plugin_exits_cleanly_with_no_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install(monkeypatch)

    assert _run_bash_hook("rm -rf /tmp/test") == 0
    assert capsys.readouterr() == ("", "")


def test_a_hook_that_uses_a_legacy_import_shows_no_warning(capsys: pytest.CaptureFixture[str]) -> None:
    with warnings.catch_warnings(), plugins_override([_LegacyImporter()]):
        warnings.simplefilter("error")
        code = _run_bash_hook("ls")

    out, err = capsys.readouterr()
    assert (code, err) == (0, "")
    assert "ResearchSpec" in out
    assert "deprecated" not in out
    assert "failed" not in out


def test_the_compatibility_modules_define_no_plugin() -> None:
    modules = [
        importlib.import_module(info.name)
        for info in pkgutil.iter_modules(cline_hooks.plugins.__path__, "cline_hooks.plugins.")
    ]

    assert [
        value
        for module in modules
        for value in vars(module).values()
        if isinstance(value, type) and issubclass(value, HooksPlugin) and value.__module__ == module.__name__
    ] == []


def test_nothing_else_imports_the_compatibility_modules() -> None:
    importers = [
        f"{path.relative_to(_REPO)}: {name}"
        for root in (_REPO / "src" / "cline_hooks", _REPO / "tests")
        for path in root.rglob("*.py")
        if path not in {_COMPATIBILITY_TEST, Path(__file__)}
        for name in _imported_names(path)
        if any(name == legacy or name.startswith(f"{legacy}.") for legacy in _COMPATIBILITY)
    ]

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
