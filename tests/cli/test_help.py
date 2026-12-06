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


def test_top_level_help_omits_serve(capsys: pytest.CaptureFixture[str]) -> None:
    assert "serve" not in _help(capsys)


def test_serve_still_parses() -> None:
    assert build_parser().parse_args(["serve", "--stop"]).stop is True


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
