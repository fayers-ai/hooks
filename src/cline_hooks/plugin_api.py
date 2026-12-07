"""The stable import path for external plugins."""

from __future__ import annotations

from cline_hooks.core.hook.hook_kwargs import (
    HookKwargs,
    PreShellKwargs,
    PreToolUseKwargs,
    ToolFailedKwargs,
    TrackToolUseKwargs,
)
from cline_hooks.core.plugin import HookResult, HooksPlugin, collect_contributions, hookimpl, hookspec
from cline_hooks.handlers.commands import CommandRule
from cline_hooks.plugins.ecosystem import ToolingNote

__all__ = [
    "CommandRule",
    "HookKwargs",
    "HookResult",
    "HooksPlugin",
    "PreShellKwargs",
    "PreToolUseKwargs",
    "ToolFailedKwargs",
    "ToolingNote",
    "TrackToolUseKwargs",
    "collect_contributions",
    "hookimpl",
    "hookspec",
]
