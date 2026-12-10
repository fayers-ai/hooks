"""The one way cline-hooks runs git: a subprocess with a timeout."""

from __future__ import annotations

from pathlib import Path
import subprocess

GIT_TIMEOUT_SECONDS = 5


def run_git(root: str | Path, *args: str) -> str | None:
    """Run a git command in a directory.

    Args:
        root: The directory to run git in.
        *args: The git arguments.

    Returns:
        The command's stdout, or None where git fails or times out.
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],  # ruff: ignore[start-process-with-partial-path]
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def default_branch(root: str | Path, remote: str = "origin") -> str | None:
    """Return the branch the remote's HEAD names, else the first main, mainline or master branch the repo holds."""
    head = run_git(root, "symbolic-ref", "-q", "--short", f"refs/remotes/{remote}/HEAD")
    if head and head.strip():
        return head.strip().removeprefix(f"{remote}/")
    refs = ("refs/remotes/{remote}/{name}", "refs/heads/{name}")
    return next(
        (
            name
            for name in ("main", "mainline", "master")
            for ref in refs
            if run_git(root, "rev-parse", "-q", "--verify", ref.format(remote=remote, name=name)) is not None
        ),
        None,
    )


def is_repo_root(root: str | Path) -> bool:
    """Return whether a directory is the top level of a git work tree."""
    return run_git(root, "rev-parse", "--show-prefix") == "\n"


def repo_root(directory: str | Path) -> Path | None:
    """Return the top of the work tree holding a directory, or None outside any work tree."""
    top = run_git(directory, "rev-parse", "--show-toplevel")
    return Path(top.strip()) if top and top.strip() else None


def source_directories(directory: str | Path) -> list[Path]:
    """Return the committed, non-hidden top-level directories of the work tree holding a directory."""
    top = repo_root(directory)
    names = (run_git(top, "ls-tree", "-d", "--name-only", "HEAD") or "").splitlines() if top else []
    return [top / name for name in names if top and not name.startswith(".")]


def primary_checkout(directory: str | Path) -> Path | None:
    """Return the primary checkout path where a directory is in a linked worktree, else None."""
    dirs = run_git(directory, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir")
    lines = dirs.splitlines() if dirs else []
    if len(lines) != 2 or lines[0] == lines[1]:  # ruff: ignore[magic-value-comparison]
        return None
    common_dir = Path(lines[1])
    return common_dir.parent if common_dir.name == ".git" else None


def has_linked_worktrees(directory: str | Path) -> bool:
    """Return whether the repo holding a directory has more than one work tree."""
    listing = run_git(directory, "worktree", "list", "--porcelain") or ""
    return sum(line.startswith("worktree ") for line in listing.splitlines()) > 1
