"""Compatibility imports for the checkout lock."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    LOCK_TTL_SECONDS: int
else:
    __getattr__ = legacy_getattr(
        __name__, {"LOCK_TTL_SECONDS": "llm_prompts.guards.worktree.checkout_lock"}, {"LOCK_TTL_SECONDS": 300}
    )
