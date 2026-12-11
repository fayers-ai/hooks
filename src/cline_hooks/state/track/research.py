"""Research lookup state and the extension point that names research tools."""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from typing import TYPE_CHECKING, Any

from cline_hooks.core.plugin import collect_contributions, hookspec
from cline_hooks.core.state import PluginStateStore

if TYPE_CHECKING:
    from collections.abc import Callable

logger = logging.getLogger("hooks.ResearchPlugin")


@dataclass
class ResearchState:
    """Research lookups recorded for a session."""

    records: list[dict[str, str]] = field(default_factory=list)


research_store: PluginStateStore[ResearchState] = PluginStateStore("research-state.json", ResearchState)


def record_research(task_id: str, tool: str, detail: str, agent: str = "") -> None:
    """Record that a research lookup was made for a session.

    Every lookup is recorded so the surfaced trace reflects the full set of
    external information gathered during the turn.

    Args:
        task_id: The session or task identifier.
        tool: The research tool that was called.
        detail: A short identifier for the lookup (e.g. a URL or query).
        agent: The label of the subagent that made the lookup, empty for the main agent.
    """

    def append(state: ResearchState) -> None:
        state.records.append({"tool": tool, "detail": detail, **({"agent": agent} if agent else {})})

    research_store.update(task_id, append)


def get_research(task_id: str) -> list[dict[str, str]]:
    """Return the research lookups recorded for a session.

    Args:
        task_id: The session or task identifier.

    Returns:
        A list of {"tool": ..., "detail": ...} records in call order, each with an
        "agent" label when a subagent made the lookup.
    """
    return research_store.get(task_id).records


def reset(task_id: str) -> None:
    """Clear recorded research for a session.

    Args:
        task_id: The session or task identifier.
    """
    research_store.reset(task_id)


def drain_research(task_id: str) -> list[dict[str, str]]:
    """Remove and return the research lookups recorded for a session and its finished subagents.

    Args:
        task_id: The session or task identifier.

    Returns:
        A list of {"tool": ..., "detail": ...} records, the session's own first.
    """
    return [record for state in research_store.drain(task_id, finished_only=True) for record in state.records]


class ResearchSpec:
    """Extension point for contributing research lookup tools."""

    @hookspec
    def research_tools(self) -> dict[str, Callable[[dict[str, Any]], str]]:
        """Return the tools that count as research lookups, with their detail extractors.

        Each tool name maps to a callable that derives a short detail string (e.g. a URL
        or query) from that tool's arguments; MCP arguments for MCP tools.

        Returns:
            Mapping of tool name to a detail-extraction callable.
        """
        raise NotImplementedError


def record_research_use(
    task_id: str,
    tool_name: str,
    mcp_tool_name: str | None,
    arguments: dict[str, Any],
    agent: str = "",
) -> None:
    """Record a research lookup for a tool call, if a plugin contributes it as one.

    The first contributor of the tool name supplies the detail extractor; extractors
    are third-party plugin code, so a failing extractor is logged and records no detail.

    Args:
        task_id: The session or task identifier.
        tool_name: The tool name as reported by the frontend.
        mcp_tool_name: The resolved MCP tool name, if this was an MCP call.
        arguments: The tool arguments (MCP arguments when applicable).
        agent: The label of the subagent making the call, empty for the main agent.
    """
    research_tool = mcp_tool_name or tool_name
    for tools in collect_contributions(ResearchSpec.research_tools, dict):
        extractor = tools.get(research_tool)
        if extractor is None:
            continue
        try:
            detail = str(extractor(arguments) or "")
        except Exception:
            logger.exception("Research detail extractor for %s failed", research_tool)
            detail = ""
        record_research(task_id, research_tool, detail, agent)
        return
