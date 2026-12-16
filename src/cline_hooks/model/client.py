"""The model-call request, reply and the `complete_model` entry point, which never raises."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Protocol

from cline_hooks.settings import load_settings

logger = logging.getLogger("hooks.model")
_NOT_CONFIGURED = "no model configured"


@dataclass(frozen=True)
class ModelRequest:
    """One model call.

    Attributes:
        system: The instructions for the model.
        prompt: The text to act on.
        model: The model name, substituted for `{model}` in the command. Empty or None uses the `model` setting.
        timeout: Seconds to wait. None uses the `model_timeout_seconds` setting.
    """

    system: str
    prompt: str
    model: str | None = None
    timeout: float | None = None


@dataclass(frozen=True)
class ModelReply:
    """The outcome of one model call.

    Attributes:
        ok: True when the model answered.
        text: The answer, empty on failure.
        reason: Why the call failed, empty on success.
        elapsed: Seconds the call took.
    """

    ok: bool
    text: str = ""
    reason: str = ""
    elapsed: float = 0.0


class ModelBackend(Protocol):
    """Something that answers a `ModelRequest`."""

    def complete(self, request: ModelRequest, *, timeout: float) -> ModelReply:
        """Answer the request within `timeout` seconds."""
        ...


def complete_model(request: ModelRequest, *, backend: ModelBackend | None = None) -> ModelReply:
    """Call the model, failing open.

    Args:
        request: The call to make.
        backend: The backend to use. None builds the command backend from the settings.

    Returns:
        The reply. A failure of any kind is a reply with `ok` False and the reason, never an exception.
    """
    reply = _call(request, backend)
    if not reply.ok:
        log = logger.debug if reply.reason == _NOT_CONFIGURED else logger.warning
        log("model call failed: %s", reply.reason)
    return reply


def _call(request: ModelRequest, backend: ModelBackend | None) -> ModelReply:
    """Make the call.

    Returns:
        The reply, failed where the call raised.
    """
    try:
        if backend is None:
            from cline_hooks.model.backends import command_backend  # ruff: ignore[import-outside-top-level]

            backend = command_backend(request)
            if backend is None:
                return ModelReply(ok=False, reason=_NOT_CONFIGURED)
        timeout = request.timeout if request.timeout is not None else load_settings().model_timeout_seconds
        return backend.complete(request, timeout=timeout)
    except Exception as error:  # ruff: ignore[catch-exception-or-base-exception]
        return ModelReply(ok=False, reason=str(error) or type(error).__name__)
