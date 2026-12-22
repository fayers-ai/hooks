"""The shared hooks rule reads the same on every frontend."""

from pathlib import Path

import pytest

_HOOKS_RULE = Path(__file__).parents[2] / "src" / "cline_hooks" / "prompts" / "shared" / "rules" / "hooks.md"


@pytest.fixture
def rule() -> str:
    return _HOOKS_RULE.read_text(encoding="utf-8")


def test_the_rule_names_no_hook_display_prefix(rule: str) -> None:
    assert "hook additional context" not in rule


def test_the_rule_names_the_command_that_lists_plugins_and_hooks(rule: str) -> None:
    assert "`fai-hooks plugins`" in rule


def test_the_rule_uses_no_template_variable(rule: str) -> None:
    assert "{{" not in rule
