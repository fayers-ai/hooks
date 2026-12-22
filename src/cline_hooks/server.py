"""The persistent hook server behind `cline-hook serve`, which runs each hook request in a forked child, and its client.

The module imports only the standard library and `tool_paths`, so `serve` can bind its socket, and a client can send
an event, before either imports the hook code.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import logging
import os
from pathlib import Path
import signal
import socket
import struct
import sys
import tempfile
import time
import traceback
from typing import Any, NoReturn

from cline_hooks.hook_server.client import (
    _INSTALL_KEY_ENV,
    _UNAVAILABLE_SECONDS as _UNAVAILABLE_SECONDS,
    _mark_unavailable,
    _NotStartedError,
    _read_reply,
    _recently_unavailable,
    _RetryError,
    _start,
)
from cline_hooks.hook_server.files import (
    _DIR_MODE as _DIR_MODE,
    _acquire_lock,
    _is_private_dir,
)
from cline_hooks.hook_server.fp import (
    fingerprint as fingerprint,
    fingerprint_files as fingerprint_files,
)
from cline_hooks.hook_server.loop import Handlers, _Server
from cline_hooks.hook_server.timings import timing_line
from cline_hooks.hook_server.wire import (
    _LENGTH,
    ACK as ACK,
    GO as GO,
    RETRY,
    _exit_code,
    _read_request,
    _reply,
    _retry_reply,
)
from cline_hooks.state.paths import RUN
from cline_hooks.state.tool_paths import tool_dir

logger = logging.getLogger("hooks.server")

V = 2
MIN_V = 2

_SOCKET_UMASK = 0o177
_PEER_CREDENTIALS = struct.Struct("3i")
_ENVELOPE_BYTES = 1024 * 1024
# Matches Claude Code's 60s default hook timeout.
_CHILD_DEADLINE_SECONDS = 60
_INSTALL_KEY_CHARS = 12
_BACKLOG = 64
_ACK_SECONDS = 5
_served_agent_pid: list[int] = []


def agent_pid() -> int:
    """Return the pid of the agent that ran `cline-hook`: the client's parent in a served call, else this one's parent.

    Returns:
        The pid.
    """
    return _served_agent_pid[0] if _served_agent_pid else os.getppid()


def socket_dir() -> Path | None:
    """Return the private folder that holds the socket and lock, creating it, or None where none passes the check.

    The folder is `<install key>` in `$XDG_RUNTIME_DIR/cline-hooks`, else in `run` in the cline-hooks state folder,
    so each Python environment and cline-hooks package path gets its own server.
    It and its parent must be real folders, not links, owned by this user with mode 0700, and short enough
    for the socket path to fit.

    Returns:
        The folder, or None.
    """
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    bases = [Path(runtime) / "cline-hooks"] if runtime else []
    bases.append(tool_dir("cline-hooks", "state") / RUN)
    key = install_key()
    return next(
        (base / key for base in bases if _is_private_dir(base) and _is_private_dir(base / key)),
        None,
    )


def install_key() -> str:
    """Return a short hash of the Python environment and the cline-hooks package path.

    Returns:
        The key.
    """
    parts = (sys.prefix, sys.implementation.cache_tag or "", str(Path(__file__).parent))
    return hashlib.sha256(b"\0".join(map(os.fsencode, parts))).hexdigest()[:_INSTALL_KEY_CHARS]


def _run_request(request: dict[str, Any]) -> int:
    """Run one hook request in this process, as `cline-hook` with no arguments does.

    Returns:
        The hook's exit status.
    """
    from cline_hooks import _main  # ruff: ignore[import-outside-top-level]
    from cline_hooks.settings import load_settings  # ruff: ignore[import-outside-top-level]
    from cline_hooks.state.paths import get_data_dir  # ruff: ignore[import-outside-top-level]

    load_settings.cache_clear()
    get_data_dir.cache_clear()
    started = time.perf_counter()
    sys.stdin = io.StringIO(request["stdin"])
    logging.root.handlers.clear()
    try:
        _main._configure_logging()  # ruff: ignore[private-member-access]
        _main._limit_resources()  # ruff: ignore[private-member-access]
        _main._run_hook()  # ruff: ignore[private-member-access]
    except SystemExit as error:
        code = _exit_code(error)
    except BaseException:
        traceback.print_exc()
        logger.exception("The hook raised")
        code = 1
    else:
        code = 0
    logger.info(timing_line(time.perf_counter() - started, _main.handler_seconds, "".join(_main.hook_name) or "-"))
    return code


def _answer(conn: socket.socket, server: _Server) -> None:
    """Read one request from `conn`, run it once the client answers the ack with `GO`, and send the reply.

    A request that needs newer code stops the server before the retry goes out, so a hangup cannot cancel the stop.
    """
    from cline_hooks._main import _MAX_PAYLOAD_CHARS  # ruff: ignore[import-outside-top-level]

    request = _read_request(conn, _MAX_PAYLOAD_CHARS + _ENVELOPE_BYTES)
    if request is None or request["v"] < MIN_V:
        conn.sendall(RETRY)
        return
    if request["v"] > V or fingerprint(*server.records) != server.fingerprint:
        logger.info("Stopping the hook server: a request needs newer code")
        os.kill(os.getppid(), signal.SIGTERM)
        conn.sendall(RETRY)
        return
    conn.sendall(ACK)
    if conn.recv(1) != GO:
        return
    try:
        os.chdir(request["cwd"])
    except OSError:
        _reply(conn, 0, "", "")
        return
    os.environ.clear()
    os.environ.update(request["env"])
    tempfile.tempdir = None
    _served_agent_pid.append(request["ppid"])
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        os.dup2(out.fileno(), 1)
        os.dup2(err.fileno(), 2)
        code = _run_request(request)
        sys.stdout.flush()
        sys.stderr.flush()
        outputs = []
        for file in (out, err):
            file.seek(0)
            outputs.append(file.read().decode(errors="replace"))
    if code and fingerprint(*server.records) != server.fingerprint:
        logger.info("Stopping the hook server: the code changed while a request ran")
        os.kill(os.getppid(), signal.SIGTERM)
        _retry_reply(conn)
        return
    _reply(conn, code, *outputs)


def _child(conn: socket.socket, inherited: list[int], server: _Server) -> NoReturn:
    """Answer one connection in a forked child, in its own process group, then exit."""
    signal.set_wakeup_fd(-1)
    for signum in (signal.SIGCHLD, signal.SIGTERM):
        signal.signal(signum, signal.SIG_DFL)
    for fd in inherited:
        with contextlib.suppress(OSError):
            os.close(fd)
    with contextlib.suppress(OSError):
        os.setpgid(0, 0)
    try:
        _answer(conn, server)
    except BaseException:
        logger.exception("The hook server child failed")
        os._exit(1)
    os._exit(0)


def _peer_uid(conn: socket.socket) -> int:
    """Return the uid of the process at the other end of `conn`.

    Returns:
        The uid.
    """
    _pid, uid, _gid = _PEER_CREDENTIALS.unpack(
        conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, _PEER_CREDENTIALS.size)
    )
    return int(uid)


def _listen(socket_path: Path) -> socket.socket:
    """Bind and listen on `socket_path` with mode 0600, replacing any stale socket.

    Returns:
        The listening socket.
    """
    with contextlib.suppress(FileNotFoundError):
        socket_path.unlink()
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    previous = os.umask(_SOCKET_UMASK)
    try:
        listener.bind(str(socket_path))
    finally:
        os.umask(previous)
    listener.listen(_BACKLOG)
    listener.settimeout(0)
    return listener


def stop() -> int:
    """Send SIGTERM to the running server, if any.

    Returns:
        The exit status: 0, or 1 where no folder passes the check.
    """
    directory = socket_dir()
    if directory is None:
        return 1
    lock_path = directory / "hook.lock"
    if not lock_path.exists():
        return 0
    fd = _acquire_lock(lock_path)
    if fd is not None:
        os.close(fd)
        return 0
    with contextlib.suppress(ValueError, ProcessLookupError, PermissionError):
        os.kill(int(lock_path.read_text().strip()), signal.SIGTERM)
    return 0


def serve() -> int:
    """Run the hook server until it stops: take the lock, listen, import the hook code, then serve.

    Returns:
        The exit status: 0, or 1 off Linux, where the spawning client runs another install, or where no folder
        passes the check.
    """
    if not sys.platform.startswith("linux"):
        return 1
    if os.environ.get(_INSTALL_KEY_ENV, install_key()) != install_key():
        logger.error("The spawning client runs another cline-hooks install")
        return 1
    directory = socket_dir()
    if directory is None:
        return 1
    lock_fd = _acquire_lock(directory / "hook.lock")
    if lock_fd is None:
        return 0
    os.ftruncate(lock_fd, 0)
    socket_path = directory / "hook.sock"
    try:
        listener = _listen(socket_path)
    except OSError:
        logger.exception("Could not listen on %s", socket_path)
        os.close(lock_fd)
        return 1
    os.write(lock_fd, f"{os.getpid()}\n".encode())
    server = _Server(
        listener,
        lock_fd,
        socket_path,
        Handlers(_peer_uid, _child, _CHILD_DEADLINE_SECONDS),
    )
    try:
        from cline_hooks import _main  # ruff: ignore[import-outside-top-level]

        _main._configure_logging()  # ruff: ignore[private-member-access]
        logger.info("Started the hook server pid=%d socket=%s", os.getpid(), socket_path)
        server.run()
    finally:
        server.shutdown()
    return 0


def _send(directory: Path, stdin: str) -> tuple[int, str, str]:
    """Send one event to the server and wait for its answer.

    Returns:
        The exit status, stdout and stderr.

    Raises:
        _NotStartedError: The server did not ack the request. An ack timeout also marks the server unavailable.
        _RetryError: The server answered `retry`.
    """
    try:
        body = json.dumps({
            "v": V,
            "cwd": str(Path.cwd()),
            "env": dict(os.environ),
            "stdin": stdin,
            "ppid": os.getppid(),
        }).encode()
    except OSError as error:
        raise _NotStartedError from error
    with _start(directory, install_key()) as conn:
        try:
            conn.settimeout(_ACK_SECONDS)
            conn.sendall(_LENGTH.pack(len(body)) + body)
            first = conn.recv(1)
            if first == ACK:
                conn.sendall(GO)
        except TimeoutError as error:
            _mark_unavailable(directory)
            raise _NotStartedError from error
        except OSError as error:
            raise _NotStartedError from error
        if first == RETRY:
            raise _RetryError
        if first != ACK:
            raise _NotStartedError
        conn.settimeout(None)
        return _read_reply(conn)


def send_event(stdin: str) -> tuple[int, str, str] | None:
    """Run one hook event through the server, connecting once more after `retry`.

    Returns:
        The exit status, stdout and stderr, or None where the event must run in the client process.
    """
    directory = socket_dir()
    if directory is None or _recently_unavailable(directory):
        return None
    for attempt in range(2):
        try:
            return _send(directory, stdin)
        except _RetryError:
            if attempt:
                return None
        except _NotStartedError:
            return None
    return None
