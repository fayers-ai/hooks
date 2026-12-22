"""Compatibility imports for the build tool names."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    from llm_prompts.guards.build.tools import (
        BuildToolsPlugin as BuildToolsPlugin,
        BuildToolsSpec as BuildToolsSpec,
        all_build_commands as all_build_commands,
        is_build_invocation as is_build_invocation,
    )
else:
    _NAMES = ("BuildToolsPlugin", "BuildToolsSpec", "all_build_commands", "is_build_invocation")
    __getattr__ = legacy_getattr(__name__, dict.fromkeys(_NAMES, "llm_prompts.guards.build.tools"))
