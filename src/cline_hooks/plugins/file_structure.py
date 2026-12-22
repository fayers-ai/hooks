"""Compatibility imports for the file and folder limits."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.core.shared.legacy import legacy_getattr

if TYPE_CHECKING:
    from cline_hooks.quality.file_length import MAX_FILE_LINES as MAX_FILE_LINES

    MAX_FILES_PER_FOLDER: int
else:
    __getattr__ = legacy_getattr(
        __name__,
        {
            "MAX_FILE_LINES": "cline_hooks.quality.file_length",
            "MAX_FILES_PER_FOLDER": "llm_prompts.guards.edits.file_structure",
        },
        {"MAX_FILES_PER_FOLDER": 8},
    )
