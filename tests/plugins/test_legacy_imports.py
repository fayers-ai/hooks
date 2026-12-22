"""The import paths that released llm-prompts and third-party plugins use keep working, with a warning."""

from __future__ import annotations

import importlib
import sys
from types import ModuleType

import pytest

from cline_hooks.config import agent_teams_enabled
from cline_hooks.handlers.context.context_nudge import is_pi, with_team_clause
from cline_hooks.state.track.agents import record_agent_use

_BUILD = "llm_prompts.guards.build.tools"
_CHECKS = "llm_prompts.guards.shell.rules.command_checks"

# (legacy module, name, the module that holds the name now)
_MOVED_OUT = (
    ("build_tools", "BuildToolsPlugin", _BUILD),
    ("build_tools", "BuildToolsSpec", _BUILD),
    ("build_tools", "all_build_commands", _BUILD),
    ("build_tools", "is_build_invocation", _BUILD),
    ("command_rules", "build_logs_read", _CHECKS),
    ("command_rules", "read_instead", _CHECKS),
    ("command_rules", "reads_piped_build_output", _CHECKS),
    ("delegation", "is_read_only_command", "llm_prompts.guards.delegation.delegation"),
    ("ecosystem", "EcosystemSpec", "llm_prompts.guards.session.ecosystem"),
)


@pytest.mark.parametrize(
    ("module", "name", "home"),
    [
        ("ecosystem", "ToolingNote", "cline_hooks.core.shared.specs"),
        ("file_structure", "MAX_FILE_LINES", "cline_hooks.quality.file_length"),
        ("research", "ResearchSpec", "cline_hooks.core.shared.research"),
        ("startup_blocks", "StartupBlock", "cline_hooks.core.shared.specs"),
    ],
)
def test_a_name_still_in_cline_hooks_is_the_same_object(module: str, name: str, home: str) -> None:
    with pytest.warns(DeprecationWarning, match=home):
        value = getattr(importlib.import_module(f"cline_hooks.plugins.{module}"), name)

    assert value is getattr(importlib.import_module(home), name)


@pytest.mark.parametrize(("module", "name", "home"), _MOVED_OUT)
def test_a_name_that_moved_out_comes_from_llm_prompts(
    monkeypatch: pytest.MonkeyPatch, module: str, name: str, home: str
) -> None:
    moved = ModuleType(home)
    value = object()
    setattr(moved, name, value)
    monkeypatch.setitem(sys.modules, home, moved)

    with pytest.warns(DeprecationWarning, match=home) as warned:
        assert getattr(importlib.import_module(f"cline_hooks.plugins.{module}"), name) is value

    assert warned[0].filename == __file__


@pytest.mark.parametrize(("module", "name", "home"), _MOVED_OUT)
def test_a_name_that_moved_out_fails_to_import_without_llm_prompts(
    monkeypatch: pytest.MonkeyPatch, module: str, name: str, home: str
) -> None:
    monkeypatch.setitem(sys.modules, home, None)

    with pytest.raises(ImportError, match=f"moved to {home}. Install llm-prompts"):
        getattr(importlib.import_module(f"cline_hooks.plugins.{module}"), name)


@pytest.mark.parametrize(
    ("module", "name", "value", "home"),
    [
        ("checkout_lock", "LOCK_TTL_SECONDS", 300, "llm_prompts.guards.worktree.checkout_lock"),
        ("file_structure", "MAX_FILES_PER_FOLDER", 8, "llm_prompts.guards.edits.file_structure"),
    ],
)
def test_a_moved_limit_keeps_its_value_without_llm_prompts(module: str, name: str, value: int, home: str) -> None:
    with pytest.warns(DeprecationWarning, match=home):
        assert getattr(importlib.import_module(f"cline_hooks.plugins.{module}"), name) == value


def test_an_unknown_name_is_not_an_attribute() -> None:
    assert not hasattr(importlib.import_module("cline_hooks.plugins.build_tools"), "no_such_name")


def test_the_context_nudge_helpers_still_work() -> None:
    with pytest.warns(DeprecationWarning, match="no replacement"):
        assert not is_pi()
    with pytest.warns(DeprecationWarning, match="no replacement"):
        assert with_team_clause("note", "task-1") == "note"

    record_agent_use("task-1", "Agent")

    with pytest.warns(DeprecationWarning, match="no replacement"):
        assert with_team_clause("note", "task-1").startswith("note\n\nAn agent team appears to be active")


@pytest.mark.parametrize(("value", "enabled"), [("", False), ("0", True)])
def test_agent_teams_enabled_still_reads_the_variable(
    monkeypatch: pytest.MonkeyPatch, value: str, enabled: bool
) -> None:
    monkeypatch.setenv("CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS", value)

    with pytest.warns(DeprecationWarning, match="no replacement"):
        assert agent_teams_enabled() is enabled
