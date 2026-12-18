"""Take a hook's shared fields from the core frontend's `parse_event`."""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING, Any

import fai_core

if TYPE_CHECKING:
    from collections.abc import Mapping

    from cline_hooks.core.payload import StandardPayloadProtocol

from cline_hooks.core.vocabulary import CanonicalTool

_SESSION_ID_KEY = "session_id"

# Core's canonical tool names that differ from hooks' canonical tools. Others share their name.
_CORE_TOOLS: Mapping[str, CanonicalTool] = {
    "shell": CanonicalTool.SHELL,
    "read": CanonicalTool.READ,
    "edit": CanonicalTool.EDIT,
    "write": CanonicalTool.WRITE,
    "skill": CanonicalTool.SKILL,
}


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


def core_session_env_keys(protocol_cls: type[StandardPayloadProtocol]) -> tuple[str, ...]:
    """Return the env vars holding the session id, from the frontend's core definition.

    Returns:
        The env var names in priority order, or () where core has no such frontend.
    """
    spec = protocol_cls.frontend_spec
    core = _core_frontends().get(spec.name) if spec else None
    return core.session_env_keys if core else ()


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


def core_tool_fields(event: fai_core.HookEvent) -> dict[str, Any]:
    """Return the tool fields in hooks' names, with the tool mapped onto hooks' canonical tools."""
    source = event.fields
    tool = str(source["tool_name"])
    fields: dict[str, Any] = {
        "toolName": _CORE_TOOLS.get(tool, tool),
        "rawToolName": source.get("raw_tool_name", ""),
    }
    for core_key, key in (
        ("success", "success"),
        ("result", "result"),
        ("execution_time_ms", "executionTimeMs"),
        ("withheld_report_agent_id", "withheldReportAgentId"),
        ("orphaned_handback", "orphanedHandback"),
    ):
        if core_key in source:
            fields[key] = source[core_key]
    return fields
