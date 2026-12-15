"""A turn watcher plugin, built on the model client, as Kiro and OpenCode run it at Stop."""

from __future__ import annotations

import json
from typing import cast
from unittest.mock import patch

import pytest

from cline_hooks.core.hook.models import HookInputStop, StopFields
from cline_hooks.core.plugin import HookResult, HooksPlugin, is_subagent
from cline_hooks.core.protocol import set_protocol
from cline_hooks.core.vocabulary import CanonicalHook
from cline_hooks.frontends.kiro import KiroProtocol
from cline_hooks.handlers.hooks.stop import handle_stop
from cline_hooks.model import ModelReply, ModelRequest, complete_model
from tests.conftest import CanonicalProtocol


class _FakeBackend:
    def __init__(self, reply: ModelReply) -> None:
        self.reply = reply
        self.calls: list[ModelRequest] = []

    def complete(self, request: ModelRequest, *, timeout: float) -> ModelReply:
        self.calls.append(request)
        return self.reply


class _Watcher(HooksPlugin):
    """Asks the model whether the turn's closing message is fine, and notes anything but `OK`."""

    def __init__(self, backend: _FakeBackend) -> None:
        self.backend = backend

    def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
        if hook_name != CanonicalHook.STOP or is_subagent(kwargs):
            return None
        request = ModelRequest(system="Reply OK or name the problem.", prompt=str(kwargs["last_assistant_message"]))
        reply = complete_model(request, backend=self.backend)
        if not reply.ok or reply.text == "OK":
            return None
        return HookResult(notes=[reply.text])


def _stop(*, agent_id: str = "") -> HookInputStop:
    hook = HookInputStop(
        taskId="task-1",
        workspaceRoots=["/workspace"],
        hookName="Stop",
        stop=StopFields(lastAssistantMessage="all done"),
    )
    hook.agentId = agent_id
    return hook


def _run(hook: HookInputStop, backend: _FakeBackend, protocol: object) -> tuple[object, str]:
    """Run the Stop hook with the watcher loaded.

    Returns:
        The exit code and the text the hook printed.
    """
    output: list[str] = []
    set_protocol(cast("KiroProtocol", protocol))
    try:
        with (
            patch("cline_hooks.handlers.hooks.stop.load_plugins", return_value=[_Watcher(backend)]),
            patch("builtins.print", side_effect=lambda s, **kw: output.append(str(s))),
            patch("sys.stderr.write", side_effect=output.append),
            pytest.raises(SystemExit) as stop,
        ):
            handle_stop(hook)
    finally:
        set_protocol(CanonicalProtocol())
    return stop.value.code, "".join(output)


def test_a_second_kiro_stop_after_a_finding_does_not_call_the_model_again() -> None:
    backend = _FakeBackend(ModelReply(ok=True, text="You skipped the tests."))

    first = _run(_stop(), backend, KiroProtocol())
    second = _run(_stop(), backend, KiroProtocol())

    assert first[0] == 0
    assert json.loads(first[1])["decision"] == "block"
    assert second == (0, "")
    assert len(backend.calls) == 1
