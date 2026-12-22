"""Compatibility imports for startup blocks."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    from cline_hooks.core.shared.specs import StartupBlock as StartupBlock
else:
    __getattr__ = legacy_getattr(__name__, {"StartupBlock": "cline_hooks.core.shared.specs"})
