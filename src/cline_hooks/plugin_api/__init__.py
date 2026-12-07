"""The stable import path for external plugins."""

from __future__ import annotations

from cline_hooks.core.hook.hook_kwargs import (
    HookKwargs,
    PreShellKwargs,
    PreToolUseKwargs,
    ToolFailedKwargs,
    TrackToolUseKwargs,
)
from cline_hooks.core.plugin import HookResult, HooksPlugin, UserFacingNote, collect_contributions, hookimpl, hookspec
from cline_hooks.core.vocabulary import CanonicalHook, CanonicalTool, PluginScope
from cline_hooks.handlers.commands import CommandRule, ParsedCommand, extract_commands
from cline_hooks.plugins.ecosystem import ToolingNote
from cline_hooks.plugins.startup_blocks import StartupBlock

__all__ = [
    "CanonicalHook",
    "CanonicalTool",
    "CommandRule",
    "HookKwargs",
    "HookResult",
    "HooksPlugin",
    "ParsedCommand",
    "PluginScope",
    "PreShellKwargs",
    "PreToolUseKwargs",
    "StartupBlock",
    "ToolFailedKwargs",
    "ToolingNote",
    "TrackToolUseKwargs",
    "UserFacingNote",
    "collect_contributions",
    "extract_commands",
    "hookimpl",
    "hookspec",
]
