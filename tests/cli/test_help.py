from __future__ import annotations

import re
from unittest.mock import patch

import pytest

from cline_hooks._main import main
from cline_hooks.core.host.cli import build_parser


def _help(capsys: pytest.CaptureFixture[str], *argv: str) -> str:
    with patch("sys.argv", ["cline-hook", *argv, "--help"]), pytest.raises(SystemExit):
        main()
    return capsys.readouterr().out


@pytest.mark.parametrize("hidden", ["serve", "retro-count", "unlock"])
def test_top_level_help_omits_the_agent_only_commands(capsys: pytest.CaptureFixture[str], hidden: str) -> None:
    assert hidden not in re.findall(r"[\w-]+", _help(capsys))


def test_top_level_help_lists_handoff_ack(capsys: pytest.CaptureFixture[str]) -> None:
    assert "handoff-ack" in _help(capsys)


def test_the_agent_only_commands_still_parse() -> None:
    parser = build_parser()
    assert parser.parse_args(["serve", "--stop"]).stop is True
    assert parser.parse_args(["retro-count", "--get"]).get is True
    assert parser.parse_args(["unlock", "--session", "s"]).session == "s"


def test_unlock_help_omits_session(capsys: pytest.CaptureFixture[str]) -> None:
    assert "--session" not in _help(capsys, "unlock")


def test_unlock_still_requires_session(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["unlock"])
    assert "--session" in capsys.readouterr().err


@pytest.mark.parametrize("hidden", ["copilot", "cline"])
def test_uninstall_help_omits_the_legacy_commands(capsys: pytest.CaptureFixture[str], hidden: str) -> None:
    assert hidden not in re.findall(r"[\w-]+", _help(capsys, "uninstall"))


def test_the_legacy_uninstall_commands_still_parse() -> None:
    parser = build_parser()
    assert parser.parse_args(["uninstall", "copilot"]).uninstall_mode == "copilot"
    assert parser.parse_args(["uninstall", "cline", "dir"]).target_dir == "dir"
