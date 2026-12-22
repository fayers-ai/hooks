"""Compatibility imports for the delegation checks."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    from llm_prompts.guards.delegation.delegation import is_read_only_command as is_read_only_command
else:
    __getattr__ = legacy_getattr(__name__, {"is_read_only_command": "llm_prompts.guards.delegation.delegation"})
