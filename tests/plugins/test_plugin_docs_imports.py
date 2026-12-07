from __future__ import annotations

import importlib
from pathlib import Path
import re

import pytest

from cline_hooks import plugin_api

_PLUGINS_DOC = Path(__file__).parents[2] / "docs" / "plugins.md"
_IMPORT_LINE = re.compile(r"^from (cline_hooks[\w.]*) import (\([^)]*\)|.+)$", re.MULTILINE)
_DOCUMENTED_IMPORTS = [
    (module, name.strip())
    for module, names in _IMPORT_LINE.findall(_PLUGINS_DOC.read_text())
    for name in names.strip("()").split(",")
    if name.strip()
]

# fmt: off
_EXPECTED_API = {
    "CanonicalHook", "CanonicalTool", "CommandRule", "HookKwargs", "HookResult", "HooksPlugin",
    "ParsedCommand", "PluginScope", "PreShellKwargs", "PreToolUseKwargs", "StartupBlock",
    "ToolFailedKwargs", "ToolingNote", "TrackToolUseKwargs", "UserFacingNote", "collect_contributions",
    "extract_commands", "hookimpl", "hookspec",
}
# fmt: on


def test_plugin_api_exports_exactly_the_expected_names() -> None:
    assert set(plugin_api.__all__) == _EXPECTED_API
    assert all(hasattr(plugin_api, name) for name in plugin_api.__all__)


def test_documented_imports_use_the_stable_plugin_api() -> None:
    assert {module for module, _ in _DOCUMENTED_IMPORTS} == {"cline_hooks.plugin_api"}
    assert "PreToolUseKwargs" in {name for _, name in _DOCUMENTED_IMPORTS}


@pytest.mark.parametrize(("module", "name"), _DOCUMENTED_IMPORTS)
def test_documented_import_resolves(module: str, name: str) -> None:
    assert hasattr(importlib.import_module(module), name)
