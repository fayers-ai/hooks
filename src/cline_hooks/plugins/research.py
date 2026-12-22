"""Compatibility imports for the research tools."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    from cline_hooks.core.shared.research import ResearchSpec as ResearchSpec
else:
    __getattr__ = legacy_getattr(__name__, {"ResearchSpec": "cline_hooks.core.shared.research"})
