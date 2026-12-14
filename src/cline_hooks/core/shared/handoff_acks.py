"""Handoff acknowledgement state shared by the handoff plugin and the CLI."""

from __future__ import annotations

from dataclasses import dataclass, field

from cline_hooks.core.state import PluginStateStore


@dataclass
class _AckState:
    """Acks a session owes after receiving a handoff, and acks it awaits after sending one."""

    owed_ack: str = ""
    awaited_acks: list[str] = field(default_factory=list)


_store: PluginStateStore[_AckState] = PluginStateStore("handoff-ack-state.json", _AckState)


def clear_acks() -> None:
    """Release every session from its owed and awaited handoff acknowledgements."""

    def clear(state: _AckState) -> None:
        state.owed_ack = ""
        state.awaited_acks.clear()

    _store.update_all(clear)
