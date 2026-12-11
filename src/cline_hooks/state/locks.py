"""Checkout locks: which session holds a file or working tree, and releasing them."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from cline_hooks.state.files.jsonfile import updated_json
from cline_hooks.state.paths import get_data_dir

TREE = ""
OPERATION_MARKERS = ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "BISECT_LOG")


class Lock(TypedDict):
    git_dir: str
    name: str  # a file's resolved path, or TREE for the whole working tree
    session: str
    at: float
    pid: int | None


def locks_path() -> Path:
    """Return the file holding every session's checkout locks."""
    return get_data_dir() / "checkout-locks.json"


def mid_operation(lock: Lock) -> bool:
    """Return True when a tree lock's checkout is mid rebase, merge, cherry-pick or bisect."""
    return lock["name"] == TREE and any((Path(lock["git_dir"]) / marker).exists() for marker in OPERATION_MARKERS)


def release(session: str, path: str | None = None, *, idle: bool = False) -> None:
    """Drop the session's locks, or only the one on `path`; `idle` keeps a tree lock while a git operation runs."""
    with updated_json(locks_path(), list[Lock]()) as locks:
        if path is None:
            locks[:] = [lock for lock in locks if lock["session"] != session or (idle and mid_operation(lock))]
        else:
            locks[:] = [lock for lock in locks if lock["name"] != str(Path(path).resolve())]
