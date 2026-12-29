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
from cline_hooks.core.shared.specs import StartupBlock, ToolingNote
from cline_hooks.core.vocabulary import CanonicalHook, CanonicalTool, PluginScope
from cline_hooks.handlers.commands import CommandRule, ParsedCommand, extract_commands, parse_command
from cline_hooks.model import ModelBackend, ModelReply, ModelRequest, complete_model

__all__ = [
    "CanonicalHook",
    "CanonicalTool",
    "CommandRule",
    "HookKwargs",
    "HookResult",
    "HooksPlugin",
    "ModelBackend",
    "ModelReply",
    "ModelRequest",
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
    "complete_model",
    "extract_commands",
    "hookimpl",
    "hookspec",
    "parse_command",
]
