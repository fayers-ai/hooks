"""The handoff acknowledgements a session owes or awaits."""

from __future__ import annotations

from dataclasses import dataclass, field

from cline_hooks.core.state import PluginStateStore


@dataclass
class AckState:
    """Acks a session owes after receiving a handoff, and acks it awaits after sending one."""

    owed_ack: str = ""
    awaited_acks: list[str] = field(default_factory=list)


ack_store: PluginStateStore[AckState] = PluginStateStore("handoff-ack-state.json", AckState)


def clear_acks() -> None:
    """Release every session from its owed and awaited handoff acknowledgements."""

    def clear(state: AckState) -> None:
        state.owed_ack = ""
        state.awaited_acks.clear()

    ack_store.update_all(clear)
