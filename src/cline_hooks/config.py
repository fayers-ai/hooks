"""Shared configuration for the cline-hooks package."""

from __future__ import annotations


def get_push_block_markers() -> tuple[str, ...]:
    """Return directory/file names marking a workspace where `git push` is blocked, empty unless configured."""
    from cline_hooks.settings import load_settings  # ruff: ignore[import-outside-top-level]

    return tuple(marker.strip() for marker in load_settings().push_block_markers if marker.strip())


def get_max_memory_mb() -> int:
    """Return the data-segment (private writable memory) cap for one hook process, in megabytes."""
    from cline_hooks.settings import load_settings  # ruff: ignore[import-outside-top-level]

    return load_settings().max_memory_mb
