# ruff: file-ignore[print]
"""The file-length check every fayers-ai repo runs: flags changed code files that are too long.

Run it as ``python -m cline_hooks.quality.file_length`` in a checkout. It exits 1 and names each long file.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from cline_hooks.core.host.git import run_git
from cline_hooks.plugins.file_structure import MAX_FILE_LINES

SOURCE_SUFFIXES = (".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts")
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*\.py$|_test\.py$|\.(test|spec)\.[cm]?[jt]sx?$")
GROWTH_ALLOWANCE = 0.1
CHANGE_ALLOWANCE = 10
BASE_ENV = "FILE_LENGTH_BASE"
SLOW_GIT_TIMEOUT_SECONDS = 120
USAGE = "usage: python -m cline_hooks.quality.file_length [limit]"


def grown_limit(limit: int) -> int:
    """Return the lines an existing file may grow to, ``GROWTH_ALLOWANCE`` over ``limit``."""
    return int(limit * (1 + GROWTH_ALLOWANCE))


def _size(path: str, source: str) -> tuple[int, str]:
    """Return the non-import statements of Python ``source``, else its lines, with the unit."""
    if path.endswith(".py"):
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError):
            pass
        else:
            return sum(
                isinstance(node, ast.stmt) and not isinstance(node, (ast.Import, ast.ImportFrom))
                for node in ast.walk(tree)
            ), "non-import statements"
    return len(source.splitlines()), "lines"


def _renamed_from(root: Path, base: str) -> dict[str, str]:
    """Map each path renamed since a base commit, staged or not, to its old path.

    Returns:
        Each new path mapped to its path at ``base``.
    """
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / "index"
        real = root / (_git(root, "rev-parse", "--git-path", "index") or "").strip()
        if real.is_file():
            shutil.copy2(real, index)
        env = {"GIT_INDEX_FILE": str(index)}
        if _git(root, "add", "-A", env=env) is None:
            print("file-length: cannot stage the working tree to find renames", file=sys.stderr)
        diff = _git(root, "diff", "--cached", "-z", "-M", "--name-status", "--diff-filter=R", base, env=env)
    fields = (diff or "").split("\0")
    return {fields[i + 2]: fields[i + 1] for i in range(0, len(fields) - 2, 3)}


def _generated(root: Path, paths: list[str]) -> set[str]:
    """Find the paths that .gitattributes marks ``linguist-generated``.

    Returns:
        The generated paths among ``paths``.
    """
    if not paths:
        return set()
    fields = (_git(root, "check-attr", "-z", "--stdin", "linguist-generated", stdin="\0".join(paths)) or "").split("\0")
    return {path for path, value in zip(fields[0::3], fields[2::3], strict=False) if value in {"set", "true"}}


SPLIT_HINT = "file-length: consider splitting the file into several files, or making a new module folder."


def long_files(root: Path, paths: list[str], base: str, limit: int = MAX_FILE_LINES) -> list[str]:
    """Flag each new non-test file over ``limit``, and each existing one the change grew too far.

    An existing file may grow to ``grown_limit``. Past that, one change may add ``CHANGE_ALLOWANCE`` more.
    Python files grow by non-import statements, other files by lines. Generated files are skipped.

    Returns:
        One message per long file.
    """
    return _measure(root, paths, base, limit)[0]


def growth_warnings(root: Path, paths: list[str], base: str, limit: int = MAX_FILE_LINES) -> list[str]:
    """Warn about each existing non-test file over ``limit`` that the change grew, blocked or not.

    Returns:
        One message per grown long file.
    """
    return _measure(root, paths, base, limit)[1]


def _measure(root: Path, paths: list[str], base: str, limit: int) -> tuple[list[str], list[str]]:
    """Measure each changed file against ``base``.

    Returns:
        The blocking messages, then the growth warnings.
    """
    old: dict[str, str] | None = None
    candidates = [name for name in paths if not TEST_PATH.search(name)]
    skipped = _generated(root, candidates)
    found: list[str] = []
    warned: list[str] = []
    for name in candidates:
        if name in skipped or not (root / name).is_file():
            continue
        source = (root / name).read_text(encoding="utf-8", errors="replace")
        length = len(source.splitlines())
        if length <= limit:
            continue
        if old is None:
            old = _renamed_from(root, base)
        shown = run_git(root, "show", f"{base}:{old.get(name, name)}")
        if shown is None:
            found.append(f"{name}: file has {length} lines, over the limit of {limit}, and is new")
            continue
        was = _size(name, shown)[0]
        now, unit = _size(name, source)
        if now <= was:
            continue
        grew = f"the change grew it from {was} to {now} {unit}"
        if length > grown_limit(limit) and now - was > CHANGE_ALLOWANCE:
            found.append(
                f"{name}: file has {length} lines, over {grown_limit(limit)}, the limit of {limit}"
                f" plus {GROWTH_ALLOWANCE:.0%} for an existing file, and {grew},"
                f" more than the {CHANGE_ALLOWANCE} a change may add"
            )
        else:
            warned.append(f"{name}: file has {length} lines, over the limit of {limit}, and {grew}")
    return found, warned


def _git(root: Path, *args: str, stdin: str | None = None, env: dict[str, str] | None = None) -> str | None:
    """Run a slow git command in a checkout, feeding it ``stdin``, with ``env`` added to the environment.

    Returns:
        The command's stdout, or None where git fails or times out.
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],  # ruff: ignore[start-process-with-partial-path]
            input=stdin,
            env={**os.environ, **(env or {})},
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=SLOW_GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def find_base(root: Path) -> str | None:
    """Return the commit to measure against: ``FILE_LENGTH_BASE``, else the merge base with origin/main.

    It fetches origin/main, unshallows a shallow clone without a merge base,
    and falls back to the first parent of a merge commit.

    Returns:
        The base commit, or None where none is found.
    """
    if override := os.environ.get(BASE_ENV):
        return override
    if _git(root, "fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main") is None:
        print("file-length: cannot fetch origin/main, using the local copy.", file=sys.stderr)
    merge_base = run_git(root, "merge-base", "origin/main", "HEAD")
    if merge_base is None and run_git(root, "rev-parse", "--is-shallow-repository") == "true\n":
        _git(root, "fetch", "-q", "--unshallow", "origin")
        merge_base = run_git(root, "merge-base", "origin/main", "HEAD")
    if merge_base is None:
        merge_base = run_git(root, "rev-parse", "-q", "--verify", "HEAD^2^{commit}") and run_git(
            root, "rev-parse", "HEAD^1"
        )
    return merge_base.strip() if merge_base else None


def changed_sources(root: Path, base: str) -> list[str]:
    """List the code files changed since a base commit, renames under their new path, plus untracked ones.

    Returns:
        The sorted repo-relative paths.
    """
    changed = (run_git(root, "diff", "-z", "-M", "--name-only", "--diff-filter=d", base) or "").split("\0")
    untracked = (run_git(root, "ls-files", "-z", "--others", "--exclude-standard") or "").split("\0")
    return sorted({name for name in changed + untracked if name.endswith(SOURCE_SUFFIXES)})


def main(argv: list[str] | None = None) -> int:
    """Check the current checkout, an optional first argument overriding the line limit.

    Returns:
        1 where a file is too long, 2 on a bad argument, else 0.
    """
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1 or (args and not args[0].isdigit()):
        print(USAGE, file=sys.stderr)
        return 2
    limit = int(args[0]) if args else MAX_FILE_LINES
    if (top := run_git(Path.cwd(), "rev-parse", "--show-toplevel")) is None:
        print("file-length: not in a git checkout, skipping.", file=sys.stderr)
        return 0
    root = Path(top.strip())
    if (base := find_base(root)) is None:
        print("file-length: cannot find the merge base with origin/main, skipping.", file=sys.stderr)
        return 0
    found, warned = _measure(root, changed_sources(root, base), base, limit)
    for line in found + warned:
        print(f"file-length: {line}", file=sys.stderr)
    if found or warned:
        print(SPLIT_HINT, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
