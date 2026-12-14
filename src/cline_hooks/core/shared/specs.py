"""Shared contribution types and extension points that plugins and the engine both use."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from cline_hooks.core.plugin import hookspec

if TYPE_CHECKING:
    from collections.abc import Callable

    from cline_hooks.handlers.commands import CommandRule


@dataclass
class ToolingNote:
    """A plugin-supplied ecosystem tooling note.

    Attributes:
        note: The guidance text to show.
        replaces_generic: If True, suppress the generic ecosystem tooling
            note in favour of this one. If False, this note is shown
            alongside the generic note (or lack thereof).
    """

    note: str
    replaces_generic: bool = True


@dataclass(frozen=True)
class StartupBlock:
    """Text injected at session start in place of a step the model would otherwise do.

    Attributes:
        title: What the block is, shown in its header.
        replaces: The step the block makes unnecessary.
        body: Builds the block text from the characters left, or None where there is no cap.
        skill: Skill name recorded as loaded when the block is injected, or empty.
        subagents: Whether the block is also injected in subagents.
        on_resume: Whether the block is also injected on resume and compaction.
        order: Lower values are injected first.
    """

    title: str
    replaces: str
    body: Callable[[int | None], str]
    skill: str = ""
    subagents: bool = False
    on_resume: bool = False
    order: int = 100


class CommandRulesSpec:
    """Extension point for contributing shell command rules."""

    @hookspec
    def command_rules(self) -> list[CommandRule]:
        """Return CommandRule instances this plugin wants to enforce.

        Returns:
            List of CommandRule objects.
        """
        raise NotImplementedError
