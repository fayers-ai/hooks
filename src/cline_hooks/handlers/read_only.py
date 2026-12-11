"""Classify a shell command line as read-only."""

from __future__ import annotations

import contextlib
import re
import shlex
from typing import TYPE_CHECKING

from cline_hooks.handlers.commands import (
    extract_commands,
    is_print_only_sed,
    is_read_only_gh,
    is_read_only_git,
    parse_command,
)

if TYPE_CHECKING:
    from cline_hooks.handlers.commands import ParsedCommand


_READ_ONLY_COMMANDS = frozenset({
    "ls",
    "pwd",
    "cat",
    "head",
    "tail",
    "wc",
    "stat",
    "file",
    "tree",
    "find",
    "grep",
    "rg",
    "fd",
    "which",
    "echo",
    "date",
    "printenv",
    "jq",
    "diff",
    "du",
    "df",
    "cd",
})
_QUOTED_TEXT = re.compile(r"\\.|'[^']*'|\"(?:\\.|[^\"\\])*\"")
_NON_FILE_OUTPUT = re.compile(r"(?:^|\s)#[^\n]*|\d*>&\d+-?|&?\d*>>?\s*/dev/null(?=$|[\s;&|)])")
_ENV_OPTIONS_TAKING_A_VALUE = frozenset({"-u", "--unset", "-C", "--chdir"})
_MUTATING_FLAGS = {
    "find": frozenset({"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"}),
    "fd": frozenset({"-x", "--exec", "-X", "--exec-batch"}),
}


def _env_wrapped_command(words: list[str]) -> list[str]:
    """Drop the options and assignments `env` takes before the command it runs.

    Returns:
        The wrapped command and its arguments, empty if `env` only prints the environment.
    """
    remaining = iter(words)
    for word in remaining:
        if word in _ENV_OPTIONS_TAKING_A_VALUE:
            next(remaining, None)
        elif not (word.startswith("-") or "=" in word):
            return [word, *remaining]
    return []


def _is_read_only_single(cmd: ParsedCommand) -> bool:
    """Check whether a single parsed command only reads state.

    Returns:
        True if the command name (or, for git and gh, its subcommand; for sed, its script) is read-only
        and it carries no flag that runs or writes.
    """
    if cmd.name == "git":
        return is_read_only_git(cmd)
    if cmd.name == "gh":
        return is_read_only_gh(cmd)
    if cmd.name == "sed":
        return is_print_only_sed(cmd)
    if cmd.name == "env":
        wrapped = _env_wrapped_command(cmd.words)
        return not wrapped or is_read_only_command(shlex.join(wrapped))
    option_names = {word.partition("=")[0] for word in cmd.words}
    return cmd.name in _READ_ONLY_COMMANDS and _MUTATING_FLAGS.get(cmd.name, frozenset()).isdisjoint(option_names)


def is_read_only_command(command: str) -> bool:
    """Check whether a shell command line only reads state.

    An unquoted redirect (`>`) to a file is treated as mutating even though bashlex's parsed form
    hides it, and an unparseable or empty command is treated as read-only so a
    classification failure never falsely fires the nudge.

    Returns:
        True if every parsed command in the line is read-only.
    """
    if not command:
        return True
    if ">" in _NON_FILE_OUTPUT.sub(" ", _QUOTED_TEXT.sub("", command)):
        return False
    import bashlex.errors  # ruff: ignore[import-outside-top-level]

    commands: list[ParsedCommand] = []
    with contextlib.suppress(bashlex.errors.ParsingError, NotImplementedError):
        commands = extract_commands(parse_command(command))
    if not commands:
        return True
    return all(_is_read_only_single(cmd) for cmd in commands)
