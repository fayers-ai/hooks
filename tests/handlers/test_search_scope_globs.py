from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.handlers.commands import ParsedCommand, extract_commands, parse_command
from cline_hooks.handlers.search_scope import find_oversized_search, search_scope

if TYPE_CHECKING:
    from pathlib import Path

    import pytest

COMMAND = "rg -l pat ~/*.json"


def _commands() -> list[ParsedCommand]:
    return extract_commands(parse_command(COMMAND))


def test_resolves_a_glob_to_its_matches(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    matches = [tmp_path / "a.json", tmp_path / "b.json"]
    for match in matches:
        match.write_text("{}")
    scope = search_scope(_commands()[0], "/w")
    assert scope is not None
    assert sorted(scope.roots) == [str(match) for match in matches]
    assert find_oversized_search(_commands(), "/w") is None


def test_allows_a_glob_that_matches_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    assert find_oversized_search(_commands(), "/w") is None


def test_skips_hidden_entries_like_the_shell(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    (tmp_path / "src").mkdir()
    command = extract_commands(parse_command("rg foo *"))[0]
    scope = search_scope(command, str(tmp_path))
    assert scope is not None
    assert scope.roots == (str(tmp_path / "src"),)


def test_resolves_a_recursive_glob_to_the_directory_before_it() -> None:
    command = extract_commands(parse_command("rg foo src/**/*.py"))[0]
    scope = search_scope(command, "/w")
    assert scope is not None
    assert scope.roots == ("/w/src",)
