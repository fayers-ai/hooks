"""Checkout lock storage and release, shared by the lock plugin and the CLI."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from cline_hooks.state.files.jsonfile import updated_json
from cline_hooks.state.paths import get_data_dir


def _locks_path() -> Path:
    return get_data_dir() / "checkout-locks.json"


_TREE = ""


_OPERATION_MARKERS = ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "BISECT_LOG")


class _Lock(TypedDict):
    git_dir: str
    name: str  # a file's resolved path, or _TREE for the whole working tree
    session: str
    at: float
    pid: int | None


def _mid_operation(lock: _Lock) -> bool:
    return lock["name"] == _TREE and any((Path(lock["git_dir"]) / marker).exists() for marker in _OPERATION_MARKERS)


def release(session: str, path: str | None = None, *, idle: bool = False) -> None:
    """Drop the session's locks, or only the one on `path`; `idle` keeps a tree lock while a git operation runs."""
    with updated_json(_locks_path(), list[_Lock]()) as locks:
        if path is None:
            locks[:] = [lock for lock in locks if lock["session"] != session or (idle and _mid_operation(lock))]
        else:
            locks[:] = [lock for lock in locks if lock["name"] != str(Path(path).resolve())]
