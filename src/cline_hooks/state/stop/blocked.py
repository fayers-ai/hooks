"""Track whether a session's last Stop blocked, for frontends that never send `stop_hook_active`."""

from __future__ import annotations

from dataclasses import dataclass

from cline_hooks.core.state import PluginStateStore


@dataclass
class _StopBlock:
    blocked: bool | None = None


_store: PluginStateStore[_StopBlock] = PluginStateStore("stop-blocks.json", _StopBlock, anchored=False)


def mark_blocked(state_key: str) -> None:
    """Record that this session's Stop blocked and no new prompt has come since.

    Args:
        state_key: The session's state key.
    """
    _store.update(state_key, lambda state: setattr(state, "blocked", True))


def consume_blocked(state_key: str) -> bool:
    """Clear the record and say whether it was set.

    Args:
        state_key: The session's state key.

    Returns:
        True when the session's previous Stop blocked and no prompt has come since.
    """
    return _store.consume(state_key, "blocked")


def clear_blocked(state_key: str) -> None:
    """Forget a block, as a new user prompt starts a fresh turn.

    Args:
        state_key: The session's state key.
    """
    _store.consume(state_key, "blocked")
