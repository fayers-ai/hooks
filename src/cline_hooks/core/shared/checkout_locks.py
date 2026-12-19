"""Checkout lock storage and release, shared by the lock plugin and the CLI."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from cline_hooks.core.host.git import run_git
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


def _git_dir_of(path: str) -> str | None:
    """Return the git directory of the working tree holding the path, or None outside any repo."""
    absolute = Path(path).absolute()
    directory = next(candidate for candidate in (absolute, *absolute.parents) if candidate.is_dir())
    state = run_git(directory, "rev-parse", "--absolute-git-dir", "--is-bare-repository")
    if state is None:
        return None
    git_dir, bare = state.splitlines()
    return None if bare == "true" else git_dir


def _mid_operation(lock: _Lock) -> bool:
    return lock["name"] == _TREE and any((Path(lock["git_dir"]) / marker).exists() for marker in _OPERATION_MARKERS)


def _held_on(lock: _Lock, target: Path, tree_dir: str | None) -> bool:
    return lock["name"] == str(target) or (lock["name"] == _TREE and lock["git_dir"] == tree_dir)


def release(session: str, path: str | None = None, *, idle: bool = False) -> None:
    """Drop the session's locks, or only those on `path`; `idle` keeps a tree lock while a git operation runs."""
    with updated_json(_locks_path(), list[_Lock]()) as locks:
        if path is None:
            locks[:] = [lock for lock in locks if lock["session"] != session or (idle and _mid_operation(lock))]
        else:
            target = Path(path).resolve()
            tree_dir = _git_dir_of(path) if (target / ".git").exists() else None
            locks[:] = [lock for lock in locks if lock["session"] != session or not _held_on(lock, target, tree_dir)]
