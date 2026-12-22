"""The wire format between the hook server and its clients."""

from __future__ import annotations

import json
import struct
import sys
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import socket

ACK = b"A"
RETRY = b"R"
GO = b"G"

_LENGTH = struct.Struct(">I")


def _read_exact(conn: socket.socket, size: int) -> bytes | None:
    """Read exactly `size` bytes.

    Returns:
        The bytes, or None where the peer closed first.
    """
    chunks = bytearray()
    while len(chunks) < size:
        chunk = conn.recv(min(size - len(chunks), 1024 * 1024))
        if not chunk:
            return None
        chunks += chunk
    return bytes(chunks)


def _read_request(conn: socket.socket, max_bytes: int) -> dict[str, Any] | None:
    """Read one length-prefixed JSON request of at most `max_bytes`.

    Returns:
        The request, or None where it is too large, cut short or malformed.
    """
    header = _read_exact(conn, _LENGTH.size)
    if header is None:
        return None
    (size,) = _LENGTH.unpack(header)
    body = _read_exact(conn, size) if size <= max_bytes else None
    if body is None:
        return None
    try:
        request = json.loads(body)
    except ValueError:
        return None
    valid = (
        isinstance(request, dict)
        and isinstance(request.get("v"), int)
        and isinstance(request.get("cwd"), str)
        and isinstance(request.get("env"), dict)
        and all(isinstance(key, str) and isinstance(value, str) for key, value in request["env"].items())
        and isinstance(request.get("stdin"), str)
        and isinstance(request.get("ppid"), int)
    )
    return request if valid else None


def _reply(conn: socket.socket, code: int, stdout: str, stderr: str, *, flags: int = 0) -> None:
    body = json.dumps({"code": code, "stdout": stdout, "stderr": stderr}).encode()
    conn.sendall(_LENGTH.pack(len(body)) + body, flags)


def _retry_reply(conn: socket.socket) -> None:
    """Tell the client, after the ack, to run the event again on fresh code."""
    body = json.dumps({"retry": True}).encode()
    conn.sendall(_LENGTH.pack(len(body)) + body)


def _exit_code(error: SystemExit) -> int:
    """Return the exit status Python gives a process that raised `error`, printing a message code to stderr.

    Returns:
        The exit status.
    """
    if error.code is None:
        return 0
    if isinstance(error.code, int):
        return error.code
    print(error.code, file=sys.stderr)  # ruff: ignore[print]
    return 1
