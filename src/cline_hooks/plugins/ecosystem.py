"""Compatibility imports for the ecosystem tooling notes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    from llm_prompts.guards.session.ecosystem import EcosystemSpec as EcosystemSpec

    from cline_hooks.core.shared.specs import ToolingNote as ToolingNote
else:
    __getattr__ = legacy_getattr(
        __name__,
        {"EcosystemSpec": "llm_prompts.guards.session.ecosystem", "ToolingNote": "cline_hooks.core.shared.specs"},
    )
