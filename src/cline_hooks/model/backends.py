"""The command backend: a model call through the assistant's own command line, which holds the login."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass
import os
import signal
import subprocess
import time

from cline_hooks.model.client import ModelReply, ModelRequest
from cline_hooks.proc.model_env import RECURSION_ENV
from cline_hooks.settings import load_settings

_STDERR_TAIL_CHARS = 300


@dataclass(frozen=True)
class CommandBackend:
    """Runs `command`, writes the system text and prompt on its stdin and reads the reply from its stdout.

    Attributes:
        command: The argv, where `{model}` in an argument is replaced by the model name.
        model: The model name.
    """

    command: tuple[str, ...]
    model: str = ""

    def complete(self, request: ModelRequest, *, timeout: float) -> ModelReply:
        """Run the command.

        Returns:
            The reply, failed where the command is missing, times out, exits non-zero or prints nothing.
        """
        argv = [argument.replace("{model}", self.model) for argument in self.command]
        started = time.monotonic()
        try:
            process = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env={**os.environ, RECURSION_ENV: "1"},
                start_new_session=True,
            )
        except FileNotFoundError:
            return ModelReply(ok=False, reason="backend not found")
        try:
            stdout, stderr = process.communicate(f"{request.system}\n\n{request.prompt}\n", timeout=timeout)
        except subprocess.TimeoutExpired:
            # The command may have started children, so kill its whole process group.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            return ModelReply(ok=False, reason=f"timeout after {timeout:g}s", elapsed=time.monotonic() - started)
        elapsed = time.monotonic() - started
        if process.returncode != 0:
            tail = stderr.strip()[-_STDERR_TAIL_CHARS:]
            return ModelReply(ok=False, reason=f"exit {process.returncode}: {tail}", elapsed=elapsed)
        if not (text := stdout.strip()):
            return ModelReply(ok=False, reason="empty reply", elapsed=elapsed)
        return ModelReply(ok=True, text=text, elapsed=elapsed)


def command_backend(request: ModelRequest) -> CommandBackend | None:
    """Return the backend the settings describe, or None where `model_command` is empty."""
    settings = load_settings()
    if not settings.model_command:
        return None
    return CommandBackend(settings.model_command, request.model or settings.model)
