"""The per-session turn state, and whether a session has edited a file."""

from __future__ import annotations

from dataclasses import dataclass

from cline_hooks.core.state import PluginStateStore, counter


@dataclass
class TurnsState:
    """Per-session turn count, edit and ask flags, and whether subagents ran at the last Stop."""

    count: int = counter()
    edited: bool = False
    title_unreadable_noted: bool = False
    asked: bool = False
    awaiting_delegates: bool = False


turns_store: PluginStateStore[TurnsState] = PluginStateStore("turns-state.json", TurnsState)


def has_edited(task_id: str) -> bool:
    """Check whether a session has made a file edit.

    Args:
        task_id: The session or task identifier.

    Returns:
        True if the session has edited a file.
    """
    return turns_store.get(task_id).edited
