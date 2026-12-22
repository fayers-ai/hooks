"""Compatibility imports for the build log rules."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    from llm_prompts.guards.shell.rules.command_checks import (
        build_logs_read as build_logs_read,
        read_instead as read_instead,
        reads_piped_build_output as reads_piped_build_output,
    )
else:
    _NAMES = ("build_logs_read", "read_instead", "reads_piped_build_output")
    __getattr__ = legacy_getattr(__name__, dict.fromkeys(_NAMES, "llm_prompts.guards.shell.rules.command_checks"))
