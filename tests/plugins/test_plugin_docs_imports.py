from __future__ import annotations

import importlib
from pathlib import Path
import re

import pytest

_PLUGINS_DOC = Path(__file__).parents[2] / "docs" / "plugins.md"
_IMPORT_LINE = re.compile(r"^from (cline_hooks[\w.]*) import (\([^)]*\)|.+)$", re.MULTILINE)
_DOCUMENTED_IMPORTS = [
    (module, name.strip())
    for module, names in _IMPORT_LINE.findall(_PLUGINS_DOC.read_text())
    for name in names.strip("()").split(",")
    if name.strip()
]


def test_documented_imports_use_the_stable_plugin_api() -> None:
    assert {module for module, _ in _DOCUMENTED_IMPORTS} == {"cline_hooks.plugin_api"}
    assert "PreToolUseKwargs" in {name for _, name in _DOCUMENTED_IMPORTS}


@pytest.mark.parametrize(("module", "name"), _DOCUMENTED_IMPORTS)
def test_documented_import_resolves(module: str, name: str) -> None:
    assert hasattr(importlib.import_module(module), name)
