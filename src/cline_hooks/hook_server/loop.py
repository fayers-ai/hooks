"""The accept loop of the hook server."""

from __future__ import annotations

import contextlib
import logging
import os
import select
import signal
import socket
import threading
import time
from typing import TYPE_CHECKING, NamedTuple, NoReturn

from cline_hooks.hook_server.fp import fingerprint, fingerprint_files
from cline_hooks.hook_server.wire import RETRY, _reply

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

logger = logging.getLogger("hooks.server")

_IDLE_EXIT_SECONDS = 30 * 60


class Handlers(NamedTuple):
    """What the accept loop calls for each connection."""

    peer_uid: Callable[[socket.socket], int]
    child: Callable[[socket.socket, list[int], _Server], NoReturn]
    child_deadline_seconds: float


class _Server:
    """The single-threaded accept loop, which forks one child per connection and tracks it until reaped."""

    def __init__(self, listener: socket.socket, lock_fd: int, socket_path: Path, handlers: Handlers) -> None:
        self.handlers = handlers
        self.listener: socket.socket | None = listener
        self.lock_fd: int | None = lock_fd
        self.socket_path = socket_path
        self.children: dict[int, tuple[socket.socket, float]] = {}
        self.stopping = False
        self.idle_since = time.monotonic()
        self.wake_read, self.wake_write = os.pipe2(os.O_NONBLOCK | os.O_CLOEXEC)
        signal.set_wakeup_fd(self.wake_write)
        signal.signal(signal.SIGCHLD, lambda *_: None)
        signal.signal(signal.SIGTERM, self._on_term)

    def shutdown(self) -> None:
        """Stop accepting and release the lock, so a new server can start while the children finish."""
        if self.listener is not None:
            self.listener.close()
            self.listener = None
            with contextlib.suppress(FileNotFoundError):
                self.socket_path.unlink()
        if self.lock_fd is not None:
            os.ftruncate(self.lock_fd, 0)
            os.close(self.lock_fd)
            self.lock_fd = None

    def run(self) -> None:
        """Serve until stopped, idle for 30 minutes or stale, then wait for the running children."""
        self.records = fingerprint_files()
        self.fingerprint = fingerprint(*self.records)
        while True:
            if self.stopping:
                self.shutdown()
            now = time.monotonic()
            if self.listener is not None and not self.children and now - self.idle_since >= _IDLE_EXIT_SECONDS:
                logger.info("Stopping the hook server after %d idle seconds", _IDLE_EXIT_SECONDS)
                self.shutdown()
            if self.listener is None and not self.children:
                return
            self._step(now)

    def _on_term(self, _signum: int, _frame: object) -> None:
        self.stopping = True

    def _step(self, now: float) -> None:
        """Wait for a connection, a hangup, a signal or the next deadline, then handle what happened."""
        poller = select.poll()
        poller.register(self.wake_read, select.POLLIN)
        if self.listener is not None:
            poller.register(self.listener, select.POLLIN)
        connections = {conn.fileno(): pid for pid, (conn, _deadline) in self.children.items()}
        for fd in connections:
            poller.register(fd, 0)
        deadlines = [deadline for _conn, deadline in self.children.values()]
        if self.listener is not None and not self.children:
            deadlines.append(self.idle_since + _IDLE_EXIT_SECONDS)
        timeout = max(0.0, min(deadlines) - now) if deadlines else None
        events = poller.poll(None if timeout is None else timeout * 1000)
        for fd, event in events:
            if fd == self.wake_read:
                with contextlib.suppress(BlockingIOError):
                    os.read(self.wake_read, 4096)
            elif self.listener is not None and fd == self.listener.fileno():
                self._accept()
            elif fd in connections and event & (select.POLLHUP | select.POLLERR):
                self._kill(connections[fd])
        now = time.monotonic()
        for pid, (_conn, deadline) in list(self.children.items()):
            if now >= deadline:
                self._kill(pid)
        self._reap()

    def _accept(self) -> None:
        if self.listener is None:
            return
        try:
            conn, _address = self.listener.accept()
        except (BlockingIOError, InterruptedError):
            return
        self.idle_since = time.monotonic()
        if self.handlers.peer_uid(conn) != os.getuid():
            conn.close()
            return
        if threading.active_count() != 1:
            logger.warning("Stopping the hook server: it runs more than one thread")
            with contextlib.suppress(OSError):
                conn.sendall(RETRY)
            conn.close()
            self.shutdown()
            return
        inherited = [self.wake_read, self.wake_write, self.listener.fileno()]
        inherited += [child_conn.fileno() for child_conn, _deadline in self.children.values()]
        if self.lock_fd is not None:
            inherited.append(self.lock_fd)
        pid = os.fork()
        if pid == 0:
            self.handlers.child(conn, inherited, self)
        with contextlib.suppress(OSError):
            os.setpgid(pid, pid)
        self.children[pid] = (conn, time.monotonic() + self.handlers.child_deadline_seconds)

    def _kill(self, pid: int) -> None:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(pid, signal.SIGKILL)

    def _reap(self) -> None:
        while self.children:
            try:
                pid, status = os.waitpid(-1, os.WNOHANG)
            except ChildProcessError:
                pid = 0
            if pid == 0:
                return
            conn, _deadline = self.children.pop(pid, (None, 0.0))
            if conn is not None:
                if os.WIFSIGNALED(status):
                    killed = f"killed by signal {os.WTERMSIG(status)} ({signal.strsignal(os.WTERMSIG(status))})"
                    logger.warning("The hook server child %d was %s", pid, killed)
                    with contextlib.suppress(OSError):
                        _reply(
                            conn, 1, "", f"The hook server's hook process was {killed}.\n", flags=socket.MSG_DONTWAIT
                        )
                conn.close()
            self.idle_since = time.monotonic()
