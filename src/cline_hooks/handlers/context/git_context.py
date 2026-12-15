from __future__ import annotations

import logging
from pathlib import Path

from cline_hooks.core.host.git import default_branch, is_repo_root, primary_checkout, run_git

logger = logging.getLogger("hooks.git_context")

MAX_UNMERGED_BRANCHES = 5


def _dirty_count(root: str) -> int | None:
    """Count the files with unstaged changes plus the untracked files in a repo.

    Args:
        root: The repo to inspect.

    Returns:
        The dirty file count, or None where git fails.
    """
    unstaged = run_git(root, "diff", "--name-only", "-z")
    untracked = run_git(root, "ls-files", "--others", "--exclude-standard", "-z")
    if unstaged is None or untracked is None:
        return None
    return unstaged.count("\0") + untracked.count("\0")


def _unmerged_branches_line(root: str) -> str | None:
    """List the local branches not merged into the default branch, capped with a count of the rest.

    Args:
        root: The repo to inspect.

    Returns:
        The summary line, or None where there is no local default branch or no unmerged branch.
    """
    no_merged = f"--no-merged=refs/heads/{default_branch(root)}"
    names = (run_git(root, "for-each-ref", no_merged, "--format=%(refname:short)", "refs/heads") or "").splitlines()
    if len(names) > MAX_UNMERGED_BRANCHES:
        names = [*names[:MAX_UNMERGED_BRANCHES], f"+{len(names) - MAX_UNMERGED_BRANCHES} more"]
    return f"Unmerged local branches: {', '.join(names)}" if names else None


def _upstream_line(root: str) -> str | None:
    """Compare the branch with its cached remote-tracking ref, without fetching.

    Args:
        root: The repo to inspect.

    Returns:
        The ahead/behind line, or None where there is no upstream or the branch is level with it.
    """
    upstream = run_git(root, "rev-parse", "--abbrev-ref", "@{u}")
    if not upstream:
        return None
    counts = run_git(root, "rev-list", "--left-right", "--count", "HEAD...@{u}")
    if not counts:
        return None
    summary = ", ".join(
        f"{count} {label}" for count, label in zip(counts.split(), ("ahead", "behind"), strict=True) if count != "0"
    )
    return f"Upstream {upstream.strip()}: {summary}" if summary else None


def _worktree_line(root: str, branch: str) -> str | None:
    """Name the linked worktree a directory is, with its branch and the primary checkout.

    Args:
        root: The repo to inspect.
        branch: The branch checked out in it.

    Returns:
        The note, or None where the directory is not a linked worktree.
    """
    primary = primary_checkout(root)
    if primary is None:
        return None
    return f"Linked worktree: {Path(root).resolve()} (branch {branch}). Primary checkout: {primary}"


def get_git_context(workspace_roots: list[str]) -> str | None:
    """Build a context string with git state for the first valid repo found.

    Args:
        workspace_roots: List of workspace root paths to search.

    Returns:
        Formatted string with branch, dirty file count, recent commits, and
        TODO.md status, plus upstream ahead/behind counts, unmerged branches and HANDOFF.md/RULES.md where
        present; or None if no valid git repo found.
    """
    for root in workspace_roots:
        if not is_repo_root(root):
            continue

        head_ref = run_git(root, "symbolic-ref", "-q", "HEAD")
        branch = head_ref.strip().removeprefix("refs/heads/") if head_ref else "detached HEAD"

        log = run_git(root, "log", "-3", "-z", "--no-show-signature", "--format=%B")
        commits = [message.split("\n", 1)[0] for message in (log or "").split("\0")[:-1]]
        commits_str = "\n".join(f"  - {s}" for s in commits)

        root_path = Path(root)
        todo_exists = (root_path / "TODO.md").exists()

        dirty_count = _dirty_count(root)
        lines = [
            f"Branch: {branch}",
            _worktree_line(root, branch),
            f"Dirty files: {'unknown' if dirty_count is None else dirty_count}",
            f"Recent commits:\n{commits_str}",
            f"TODO.md present: {todo_exists}",
            _upstream_line(root),
            _unmerged_branches_line(root),
            "HANDOFF.md present: run pickup" if (root_path / "HANDOFF.md").exists() else None,
            "RULES.md present" if (root_path / "RULES.md").exists() else None,
        ]
        return "\n".join(line for line in lines if line)

    return None


def get_dirty_count(workspace_roots: list[str]) -> int | None:
    """Return the number of dirty files in the first valid git repo found.

    Args:
        workspace_roots: List of workspace root paths to search.

    Returns:
        Dirty file count, or None if no valid repo found or git fails.
    """
    return next((_dirty_count(root) for root in workspace_roots if is_repo_root(root)), None)
