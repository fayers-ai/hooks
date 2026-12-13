"""The private socket folder and the server lock."""

from __future__ import annotations

import contextlib
import fcntl
import os
import stat
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

_DIR_MODE = 0o700
_MAX_SOCKET_PATH_BYTES = 107


def _is_private_dir(path: Path) -> bool:
    """Create `path` with mode 0700 where missing, and check it is a private folder that fits the socket path.

    Returns:
        Whether the socket can live in `path`.
    """
    try:
        path.parent.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
        with contextlib.suppress(FileExistsError):
            path.mkdir(mode=_DIR_MODE)
        info = path.lstat()
    except OSError:
        return False
    return (
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.getuid()
        and stat.S_IMODE(info.st_mode) == _DIR_MODE
        and len(os.fsencode(path / "hook.sock")) <= _MAX_SOCKET_PATH_BYTES
    )


def _acquire_lock(lock_path: Path) -> int | None:
    """Take the server lock without blocking.

    Returns:
        The lock file descriptor, or None where another server holds it.
    """
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd
