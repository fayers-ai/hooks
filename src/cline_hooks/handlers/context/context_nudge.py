"""Deprecated handoff nudge helpers: the agent-team clause and the pi check."""

from __future__ import annotations

from fai_core.definitions.ai.frontends.pi import Pi

from cline_hooks.core.protocol import get_protocol
from cline_hooks.core.shared.legacy import warn_legacy
from cline_hooks.state.track.agents import has_agent_use

_TEAM_ACTIVE_CLAUSE = (
    "An agent team appears to be active this session. Before handing off, MUST collect each teammate's progress "
    "into memory/TODOs and stop the team so it does not keep running after this session ends."
)
_PI_TEAM_ACTIVE_CLAUSE = (
    "An agent team appears to be active this session. Before compacting, MUST collect each teammate's progress "
    "into the summary."
)


def _is_pi() -> bool:
    spec = get_protocol().frontend_spec
    return spec is not None and spec.name == Pi.name


def is_pi() -> bool:
    """Return whether the active frontend is pi, which compacts in place of handing off."""
    warn_legacy(f"{__name__}.is_pi")
    return _is_pi()


def with_team_clause(note: str, task_id: str) -> str:
    """Append the agent-team-stop clause to a nudge when a team is active.

    Args:
        note: The base nudge text.
        task_id: The session or task identifier.

    Returns:
        The note, with the team clause appended when an agent team is active.
    """
    warn_legacy(f"{__name__}.with_team_clause")
    if has_agent_use(task_id):
        clause = _PI_TEAM_ACTIVE_CLAUSE if _is_pi() else _TEAM_ACTIVE_CLAUSE
        return f"{note}\n\n{clause}"
    return note
