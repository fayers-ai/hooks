"""Build tool command detection and the extension points that contribute shell command rules."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.plugin import collect_contributions, hookspec

if TYPE_CHECKING:
    from cline_hooks.handlers.commands import CommandRule, ParsedCommand

NON_BUILD_FLAGS = frozenset({"--help", "--version"})


class BuildToolsSpec:
    """Extension point for contributing build tool command names."""

    @hookspec
    def build_commands(self) -> frozenset[str]:
        """Return command names that are considered build tools.

        Returns:
            frozenset of command name strings.
        """
        raise NotImplementedError


def all_build_commands() -> frozenset[str]:
    """Return the union of the build commands every plugin contributes.

    Returns:
        frozenset of command name strings; empty if nothing contributes.
    """
    return frozenset().union(*collect_contributions(BuildToolsSpec.build_commands, frozenset))


def is_build_invocation(cmd: ParsedCommand | None) -> bool:
    """Return True when the command runs a build tool and is not a help or version query."""
    return cmd is not None and cmd.name in all_build_commands() and NON_BUILD_FLAGS.isdisjoint(cmd.flags)


class CommandRulesSpec:
    """Extension point for contributing shell command rules."""

    @hookspec
    def command_rules(self) -> list[CommandRule]:
        """Return CommandRule instances this plugin wants to enforce.

        Returns:
            List of CommandRule objects.
        """
        raise NotImplementedError


VALUE_SHORT_OPTIONS = {"grep": frozenset("efmABCdD"), "head": frozenset("nc"), "tail": frozenset("ncs")}
_PATTERN_OPTIONS = frozenset({"e", "f", "--regexp", "--file"})
_VALUE_LONG_OPTIONS = frozenset({
    "--regexp",
    "--file",
    "--max-count",
    "--after-context",
    "--before-context",
    "--context",
    "--directories",
    "--devices",
    "--lines",
    "--bytes",
    "--sleep-interval",
    "--pid",
})


def _operands(cmd: ParsedCommand) -> list[str]:
    """Return the command's non-option words, less grep's pattern operand unless -e/-f supplied it."""
    value_options = VALUE_SHORT_OPTIONS.get(cmd.name, frozenset())
    operands: list[str] = []
    has_pattern_option = False
    pending_value = False
    options_ended = False
    for word in cmd.words:
        if pending_value:
            pending_value = False
        elif options_ended or not word.startswith("-") or word == "-":
            operands.append(word)
        elif word == "--":
            options_ended = True
        elif word.startswith("--"):
            name = word.split("=", 1)[0]
            has_pattern_option |= name in _PATTERN_OPTIONS
            pending_value = name in _VALUE_LONG_OPTIONS and "=" not in word
        else:
            for index, char in enumerate(word[1:], start=1):
                if char in value_options:
                    has_pattern_option |= char in _PATTERN_OPTIONS
                    pending_value = index == len(word) - 1
                    break
    return operands[1:] if cmd.name == "grep" and not has_pattern_option else operands


def file_inputs(cmd: ParsedCommand) -> list[str]:
    """Return the files a command reads: its operands and stdin redirects."""
    return [*_operands(cmd), *cmd.redirect_inputs]


def reads_piped_build_output(cmd: ParsedCommand) -> bool:
    """Return True when a grep, head or tail command reads a build command's output from stdin."""
    inputs = file_inputs(cmd)
    reads_stdin = not inputs or "-" in inputs
    return cmd.name in VALUE_SHORT_OPTIONS and is_build_invocation(cmd.piped_from) and reads_stdin
