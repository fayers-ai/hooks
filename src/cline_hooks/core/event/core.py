"""Take a hook's shared fields from the core frontend's `parse_event`."""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any

import fai_core

if TYPE_CHECKING:
    from collections.abc import Mapping

    from cline_hooks.core.payload import StandardPayloadProtocol

_SESSION_ID_KEY = "session_id"


@functools.cache
def _core_frontends() -> dict[str, type[fai_core.Frontend]]:
    """Return every core frontend by name, overlays included."""
    return {d.name: d for d in fai_core.discover() if issubclass(d, fai_core.Frontend)}


def core_event(data: Mapping[str, Any], protocol_cls: type[StandardPayloadProtocol]) -> fai_core.HookEvent | None:
    """Parse the payload with the frontend's core `parse_event`.

    Returns:
        The core event, or None where the protocol has no core frontend that parses hooks
        or core rejects the payload, such as an unknown hook.
    """
    spec = protocol_cls.frontend_spec
    core = _core_frontends().get(spec.name) if spec else None
    if core is None or not core.has(fai_core.FrontendCapability.HOOKS):
        return None
    try:
        return core().parse_event(data)
    except ValueError:
        return None


def apply_core_event(fields: dict[str, Any], event: fai_core.HookEvent, data: Mapping[str, Any]) -> None:
    """Overwrite the shared hook fields with the core event's values, keeping the env-derived session id."""
    if data.get(_SESSION_ID_KEY):
        fields["taskId"] = event.task_id
    fields["workspaceRoots"] = list(event.workspace_roots)
    fields["transcriptPath"] = event.transcript_path
    fields["agentType"] = event.agent_type
    if event.agent_id is not None:
        fields["agentId"] = event.agent_id
    fields["headless"] = event.headless
    fields["anchorId"] = event.anchor_id
    fields["contextAnchors"] = None if event.context_anchors is None else list(event.context_anchors)


def overlay_core_event(
    fields: dict[str, Any], data: Mapping[str, Any], protocol_cls: type[StandardPayloadProtocol]
) -> None:
    """Overwrite the shared hook fields with the frontend's core event, where it has one."""
    event = core_event(data, protocol_cls)
    if event is not None:
        apply_core_event(fields, event, data)
