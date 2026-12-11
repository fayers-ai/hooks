from __future__ import annotations

import ast
from pathlib import Path

import pytest

import cline_hooks

PACKAGE = Path(cline_hooks.__file__).parent
PLUGIN_API = "cline_hooks.plugin_api"
PLUGIN_FILES = sorted((PACKAGE / "plugins").glob("*.py"))
ENGINE_FILES = sorted(path for path in PACKAGE.rglob("*.py") if "plugins" not in path.relative_to(PACKAGE).parts)


def _imported_modules(path: Path) -> list[str]:
    modules: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                modules.append("." * node.level + (node.module or ""))
            elif node.module:
                modules.append(node.module)
    return modules


def _outside_plugin_api(path: Path) -> list[str]:
    return [
        module
        for module in _imported_modules(path)
        if module.startswith(".") or (module.split(".")[0] == "cline_hooks" and module != PLUGIN_API)
    ]


@pytest.mark.parametrize("path", PLUGIN_FILES, ids=lambda path: path.name)
def test_plugin_imports_only_plugin_api(path: Path) -> None:
    allowed = {"cline_hooks.plugins"} if path.name == "__init__.py" else set()

    assert [module for module in _outside_plugin_api(path) if module not in allowed] == []


@pytest.mark.parametrize("path", ENGINE_FILES, ids=lambda path: str(path.relative_to(PACKAGE)))
def test_engine_does_not_import_plugins(path: Path) -> None:
    allowed = {"cline_hooks.plugins"} if path == PACKAGE / "core" / "plugin.py" else set()
    imported = _imported_modules(path)

    assert [module for module in imported if module.startswith("cline_hooks.plugins") and module not in allowed] == []
