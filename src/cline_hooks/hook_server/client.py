"""The client side of the hook server: connect to it, spawn it and read its reply."""

from __future__ import annotations

import contextlib
import json
import logging
import os
import socket
import subprocess
import sys
import time
from typing import TYPE_CHECKING

from cline_hooks.hook_server.wire import _LENGTH, _read_exact
from cline_hooks.proc.scope import in_user_scope

if TYPE_CHECKING:
    from pathlib import Path

logger = logging.getLogger("hooks.server")

_INSTALL_KEY_ENV = "CLINE_HOOKS_INSTALL_KEY"
_CONNECT_SECONDS = 1
_CONNECT_POLL_SECONDS = 0.02
_UNAVAILABLE_SECONDS = 10 * 60
_SPAWN_ENV_KEYS = (
    "PATH",
    "HOME",
    "XDG_RUNTIME_DIR",
    "PYTHONPATH",
    "VIRTUAL_ENV",
    "LLM_PROMPTS_HOME",
    "XDG_DATA_HOME",
    "XDG_STATE_HOME",
)


class _NotStartedError(Exception):
    """The server did not start the request, so it must run in the client process."""


class _RetryError(_NotStartedError):
    """The server answered `retry`, so the event runs again on fresh code."""


def _connect(socket_path: Path) -> socket.socket:
    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        conn.connect(str(socket_path))
    except OSError:
        conn.close()
        raise
    return conn


def _spawn(key: str) -> subprocess.Popen[bytes]:
    """Start `cline-hook serve` fully detached in `/`, so the cwd cannot shadow imports, with only the env it needs.

    Returns:
        The server process.
    """
    env = {key: value for key, value in os.environ.items() if key in _SPAWN_ENV_KEYS or key.startswith("CLINE_HOOKS_")}
    env[_INSTALL_KEY_ENV] = key
    return subprocess.Popen(
        in_user_scope([sys.executable, "-m", "cline_hooks", "serve"], env),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        cwd="/",
        start_new_session=True,
        close_fds=True,
    )


def _unavailable_path(directory: Path) -> Path:
    return directory / "server-unavailable"


def _mark_unavailable(directory: Path) -> None:
    with contextlib.suppress(OSError):
        _unavailable_path(directory).touch()


def _recently_unavailable(directory: Path) -> bool:
    try:
        return time.time() - _unavailable_path(directory).stat().st_mtime < _UNAVAILABLE_SECONDS
    except OSError:
        return False


def _start(directory: Path, key: str) -> socket.socket:
    """Connect to the server, spawning it where none listens.

    Returns:
        The connection.

    Raises:
        _NotStartedError: The server is not up after the spawn. A failed spawn also marks the server unavailable.
    """
    socket_path = directory / "hook.sock"
    with contextlib.suppress(OSError):
        return _connect(socket_path)
    try:
        process = _spawn(key)
    except OSError as error:
        _mark_unavailable(directory)
        raise _NotStartedError from error
    deadline = time.monotonic() + _CONNECT_SECONDS
    while time.monotonic() < deadline:
        with contextlib.suppress(OSError):
            return _connect(socket_path)
        if process.poll() not in {None, 0}:
            _mark_unavailable(directory)
            raise _NotStartedError
        time.sleep(_CONNECT_POLL_SECONDS)
    raise _NotStartedError


def _read_reply(conn: socket.socket) -> tuple[int, str, str]:
    """Read the reply that follows the ack.

    Returns:
        The exit status, stdout and stderr. A server that dies, times out or sends a malformed reply allows
        with a warning.

    Raises:
        _RetryError: The reply asks for a retry on fresh code.
    """
    reply = None
    try:
        header = _read_exact(conn, _LENGTH.size)
        body = _read_exact(conn, _LENGTH.unpack(header)[0]) if header else None
        reply = json.loads(body) if body else None
    except (OSError, ValueError, TypeError):
        pass
    if isinstance(reply, dict) and reply.get("retry"):
        raise _RetryError
    try:
        if isinstance(reply, dict):
            return int(reply.get("code", 0)), str(reply.get("stdout", "")), str(reply.get("stderr", ""))
    except (OSError, ValueError, TypeError):
        pass
    logger.warning("The hook server started the event but sent no answer, so the event is allowed")
    return 0, "", ""
