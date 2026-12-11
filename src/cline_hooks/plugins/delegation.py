"""Nudge the main session to delegate its first unit of work to a teammate."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from cline_hooks.plugin_api import (
    FILE_EDIT_TOOLS,
    CanonicalHook,
    HookResult,
    HooksPlugin,
    PluginScope,
    PluginStateStore,
    PreShellKwargs,
    PreToolUseKwargs,
    agent_teams_enabled,
    has_agent_use,
    is_read_only_command,
    is_subagent,
    reset_on_lifecycle,
)

if TYPE_CHECKING:
    import logging


@dataclass
class _DelegationState:
    """Whether the one-shot inline-work delegation nudge has fired for a session."""

    nudged: bool = False


_store: PluginStateStore[_DelegationState] = PluginStateStore("delegation-state.json", _DelegationState)


def should_nudge_inline_work(task_id: str) -> bool:
    """Check whether the inline-work delegation nudge should fire, consuming it.

    Fires True the first time it is called for a session; every subsequent
    call for the same session returns False.

    Args:
        task_id: The session or task identifier.

    Returns:
        True only on the first call for this task_id.
    """
    return _store.claim(task_id, "nudged")


def reset(task_id: str) -> None:
    """Clear the delegation-nudge record for a session.

    Args:
        task_id: The session or task identifier.
    """
    _store.reset(task_id)


_DELEGATION_NUDGE = (
    "DELEGATION CHECK: An agent team is enabled and this session is about to do work "
    "inline with no subagent spawned yet. MUST delegate the first unit of real work - "
    "research, design, large edits, verification - to a teammate and keep this session on "
    "orchestration. A small fix to a few files you can already name MAY run inline or with one worker."
)


class DelegationPlugin(HooksPlugin):
    """Nudges the main session to delegate its first unit of work to a teammate."""

    def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
        """Fire a one-shot delegation nudge before the first inline edit/write/mutating-shell call.

        Args:
            hook_name: The hook or plugin-scope name.
            logger: This plugin's hook-scoped child logger.
            **kwargs: Hook-specific keyword arguments.

        Returns:
            A HookResult carrying the nudge, or None.
        """
        if reset_on_lifecycle(hook_name, kwargs, reset, frozenset({CanonicalHook.TASK_START})):
            return None
        if hook_name not in {CanonicalHook.PRE_TOOL_USE, PluginScope.PRE_SHELL}:
            return None
        if not agent_teams_enabled():
            return None

        if hook_name == PluginScope.PRE_SHELL:
            shell_kwargs = PreShellKwargs.build(kwargs)
            if is_subagent(kwargs) or has_agent_use(shell_kwargs.task_id):
                return None
            if is_read_only_command(shell_kwargs.command):
                return None
            task_id = shell_kwargs.task_id
        else:
            tool_kwargs = PreToolUseKwargs.build(kwargs)
            if is_subagent(kwargs) or has_agent_use(tool_kwargs.task_id):
                return None
            if tool_kwargs.tool_name not in FILE_EDIT_TOOLS:
                return None
            task_id = tool_kwargs.task_id

        if not should_nudge_inline_work(task_id):
            return None
        logger.debug("Fired inline-work delegation nudge")
        return HookResult(notes=[_DELEGATION_NUDGE])
