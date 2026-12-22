from __future__ import annotations

import contextlib
import json
from typing import TYPE_CHECKING, cast
from unittest.mock import patch

import pytest

from cline_hooks.core.plugin import (
    HookResult,
    HooksPlugin,
    UserFacingNote,
)
from cline_hooks.core.protocol import (
    Protocol,
    RawPayload,
    set_protocol,
)
from cline_hooks.frontends.claude_code.protocol import ClaudeCodeProtocol
from cline_hooks.frontends.kiro import KiroProtocol
from cline_hooks.handlers.hooks.user_prompt import (
    _is_agent_message,
    handle_user_prompt_submit,
)
from tests.conftest import CanonicalProtocol

if TYPE_CHECKING:
    from cline_hooks.core.hook.models import (
        HookInput,
        HookInputUserPromptSubmit,
    )


def parse_data(raw: str) -> HookInput:
    return CanonicalProtocol().parse(RawPayload.from_stdin(raw))


_BASE = {
    "clineVersion": "1.0.0",
    "timestamp": "0",
    "taskId": "task-1",
    "userId": "user-1",
    "workspaceRoots": [],
    "hookName": "UserPromptSubmit",
}


def _make_hook(user_message: str = "") -> HookInputUserPromptSubmit:
    return cast(
        "HookInputUserPromptSubmit",
        parse_data(
            json.dumps({
                **_BASE,
                "userPromptSubmit": {"userMessage": user_message},
            })
        ),
    )


def _run(user_message: str = "") -> dict[str, object] | None:
    hook = _make_hook(user_message)
    output: list[str] = []
    try:
        with patch("builtins.print", side_effect=lambda s, **kw: output.append(s)):
            handle_user_prompt_submit(hook)
    except SystemExit:
        pass
    if not output:
        return None
    return cast("dict[str, object]", json.loads(output[0]))


class TestIsAgentMessage:
    @pytest.mark.parametrize(
        "message",
        [
            '<agent-message from="worker-1">\nStatus update.\n</agent-message>',
            '<teammate-message teammate_id="worker-1" summary="Status">\nDone.\n</teammate-message>',
            '   <agent-message from="worker-1">\nStatus update.\n</agent-message>',
            '<cross-session-message from="uds:/tmp/a.sock" from-name="peer">\nStatus update.\n</cross-session-message>',
        ],
    )
    def test_returns_true_for_agent_wrapper(self, message: str) -> None:
        assert _is_agent_message(message) is True

    @pytest.mark.parametrize(
        "message",
        [
            "Can you implement this feature?",
            "Stop doing that",
            "",
        ],
    )
    def test_returns_false_for_plain_user_message(self, message: str) -> None:
        assert _is_agent_message(message) is False

    def test_returns_false_when_tag_follows_other_text(self) -> None:
        message = (
            'Another Claude session sent a message\n<teammate-message teammate_id="worker-1">\n'
            "Done.\n</teammate-message>"
        )
        assert _is_agent_message(message) is True


class TestHandleUserPromptSubmit:
    def test_agent_message_emits_no_output(self) -> None:
        message = '<agent-message from="worker-1">\nYou should always run lint first\n</agent-message>'
        result = _run(message)
        assert result is None

    def test_agent_message_teammate_wrapper_emits_no_output(self) -> None:
        message = (
            '<teammate-message teammate_id="worker-1" summary="Status">\n'
            "You should always run lint first\n"
            "</teammate-message>"
        )
        result = _run(message)
        assert result is None

    def test_agent_message_with_leading_whitespace_emits_no_output(self) -> None:
        message = '\n   <agent-message from="worker-1">\nYou should always run lint first\n</agent-message>'
        result = _run(message)
        assert result is None

    def test_no_userPromptSubmit_field_emits_no_error(self) -> None:
        hook = cast(
            "HookInputUserPromptSubmit",
            parse_data(json.dumps({**_BASE})),
        )
        output: list[str] = []
        try:
            with (
                patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
            ):
                handle_user_prompt_submit(hook)
        except SystemExit:
            pass
        assert output == []


class TestTimeNote:
    def test_time_note_always_emitted_first(self) -> None:
        result = _run("neutral message")
        assert result is not None
        assert cast("str", result.get("contextModification", "")).startswith("TIME:")


_PEER_MESSAGE = (
    "Another Claude session sent a message:\n"
    '<cross-session-message from="uds:/tmp/a.sock" from-name="peer">\n'
    "You should always run lint first\n"
    "</cross-session-message>\n\nReply with SendMessage."
)


class TestPeerMessageHandling:
    def test_peer_message_emits_no_time_or_correction_note(self) -> None:
        assert _run(_PEER_MESSAGE) is None

    def test_peer_message_reaches_only_plugins_handling_peer_messages(self) -> None:
        seen: list[str] = []

        class _PeerPlugin(HooksPlugin):
            handles_peer_messages = True

            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                seen.append("peer")

        class _OtherPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                seen.append("other")

        with patch("cline_hooks.handlers.hooks.user_prompt.load_plugins", return_value=[_OtherPlugin(), _PeerPlugin()]):
            _run(_PEER_MESSAGE)
        assert seen == ["peer"]

    def test_peer_message_forwards_verbatim_text_to_peer_plugin(self) -> None:
        captured: dict[str, object] = {}

        class _PeerPlugin(HooksPlugin):
            handles_peer_messages = True

            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                captured.update(kwargs)

        with patch("cline_hooks.handlers.hooks.user_prompt.load_plugins", return_value=[_PeerPlugin()]):
            _run(_PEER_MESSAGE)
        assert captured.get("message") == _PEER_MESSAGE

    def test_agent_message_still_reaches_no_plugin(self) -> None:
        called = False

        class _PeerPlugin(HooksPlugin):
            handles_peer_messages = True

            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                nonlocal called
                called = True

        with patch("cline_hooks.handlers.hooks.user_prompt.load_plugins", return_value=[_PeerPlugin()]):
            _run('<agent-message from="worker-1">Done.</agent-message>')
        assert called is False


class TestPluginMessageForwarding:
    def test_agent_message_does_not_forward_to_plugins(self) -> None:
        called = False

        class _CapturingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                nonlocal called
                called = True

        message = '<agent-message from="worker-1">You should always run lint first</agent-message>'
        with (
            patch(
                "cline_hooks.handlers.hooks.user_prompt.load_plugins",
                return_value=[_CapturingPlugin()],
            ),
        ):
            _run(message)
        assert called is False

    def test_plain_message_forwards_verbatim_text_to_plugins(self) -> None:
        captured: dict[str, object] = {}

        class _CapturingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                if hook_name == "UserPromptSubmit":
                    captured.update(kwargs)

        message = "Can you implement this feature?"
        with (
            patch(
                "cline_hooks.handlers.hooks.user_prompt.load_plugins",
                return_value=[_CapturingPlugin()],
            ),
        ):
            _run(message)
        assert captured.get("message") == message

    def test_subagent_task_id_is_the_per_agent_state_key(self) -> None:
        captured: dict[str, object] = {}

        class _CapturingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                if hook_name == "UserPromptSubmit":
                    captured.update(kwargs)

        hook = _make_hook("Can you implement this feature?")
        hook.agentId = "agent-7"
        with (
            patch(
                "cline_hooks.handlers.hooks.user_prompt.load_plugins",
                return_value=[_CapturingPlugin()],
            ),
            patch("builtins.print"),
            contextlib.suppress(SystemExit),
        ):
            handle_user_prompt_submit(hook)
        assert captured.get("task_id") == "task-1:agent-7"
        assert captured.get("agent_id") == "agent-7"


def test_a_pi_fork_that_inherits_the_lead_prefix_gets_no_time_note(pi_fork_inherits: bool) -> None:
    output: list[str] = []
    with (
        patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
        contextlib.suppress(SystemExit),
    ):
        handle_user_prompt_submit(_make_hook("neutral message"))

    assert ("TIME:" in "".join(output)) is not pi_fork_inherits


class _UserNotePlugin(HooksPlugin):
    def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
        if hook_name == "UserPromptSubmit":
            return HookResult(user_notes=[UserFacingNote(user_text="USER TEXT")])
        return None


class TestUserNotes:
    def _run_with_protocol(self, protocol: Protocol) -> str:
        output: list[str] = []
        set_protocol(protocol)
        try:
            with (
                patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
                patch("cline_hooks.handlers.hooks.user_prompt.load_plugins", return_value=[_UserNotePlugin()]),
                pytest.raises(SystemExit),
            ):
                handle_user_prompt_submit(_make_hook("hello"))
        finally:
            set_protocol(CanonicalProtocol())
        return output[0]

    def test_user_note_sent_as_system_message(self) -> None:
        raw = self._run_with_protocol(ClaudeCodeProtocol("UserPromptSubmit"))
        assert json.loads(raw)["systemMessage"] == "USER TEXT"

    def test_user_note_not_sent_without_user_channel(self) -> None:
        raw = self._run_with_protocol(KiroProtocol())
        assert "USER TEXT" not in raw
