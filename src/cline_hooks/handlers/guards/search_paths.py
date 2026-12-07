from __future__ import annotations

import glob
import os
from pathlib import Path

_GLOB_CHARS = frozenset("*?[")
_UNRESOLVED_CHARS = ("$", "`")


def expand_path(word: str) -> str:
    """Return the word with environment variables and a leading ~ expanded."""
    return str(Path(os.path.expandvars(word)).expanduser())


def resolve_roots(word: str, cwd: str) -> list[str]:
    """Return the absolute paths a search path word refers to, expanding a glob to its matches."""
    path = os.path.normpath(Path(cwd, expand_path(word)))
    if any(char in path for char in _UNRESOLVED_CHARS):
        return []
    if not _GLOB_CHARS.intersection(path):
        return [path]
    if "**" in path:
        parts = Path(path).parts
        literal = next(i for i, part in enumerate(parts) if _GLOB_CHARS.intersection(part))
        return [str(Path(*parts[:literal]))]
    return sorted(glob.glob(path))  # ruff: ignore[glob]
