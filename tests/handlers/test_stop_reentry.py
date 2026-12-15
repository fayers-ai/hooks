"""A frontend that never sends `stop_hook_active` still gets one block per turn."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from cline_hooks.core.hook.models import HookInputStop, HookInputUserPromptSubmit, StopFields, UserPromptSubmitFields
from cline_hooks.core.plugin import HookResult, HooksPlugin
from cline_hooks.handlers.hooks.stop import handle_stop
from cline_hooks.handlers.hooks.user_prompt import handle_user_prompt_submit


class _AlwaysFinds(HooksPlugin):
    def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
        return HookResult(notes=["a finding"]) if hook_name == "Stop" else None


def _stop(task_id: str = "s1", *, active: bool = False) -> HookInputStop:
    return HookInputStop(
        taskId=task_id,
        workspaceRoots=["/workspace"],
        hookName="Stop",
        stop=StopFields(stopHookActive=active, lastAssistantMessage="done"),
    )


def _run_stop(hook: HookInputStop, plugin: HooksPlugin) -> bool:
    """Run Stop with the plugin loaded.

    Returns:
        True when the hook blocked, False when it allowed.
    """
    printed: list[str] = []
    with (
        patch("cline_hooks.handlers.hooks.stop.load_plugins", return_value=[plugin]),
        patch("builtins.print", side_effect=lambda s, **kw: printed.append(str(s))),
        patch("sys.stderr.write", side_effect=printed.append),
        pytest.raises(SystemExit),
    ):
        handle_stop(hook)
    return "a finding" in "".join(printed)


def _prompt(task_id: str = "s1") -> None:
    hook = HookInputUserPromptSubmit(
        taskId=task_id,
        workspaceRoots=["/workspace"],
        hookName="UserPromptSubmit",
        userPromptSubmit=UserPromptSubmitFields(userMessage="hi"),
    )
    with patch("cline_hooks.handlers.hooks.user_prompt.load_plugins", return_value=[]), pytest.raises(SystemExit):
        handle_user_prompt_submit(hook)


def test_a_second_stop_without_stop_hook_active_is_allowed_after_a_block() -> None:
    plugin = _AlwaysFinds()

    assert _run_stop(_stop(), plugin) is True
    assert _run_stop(_stop(), plugin) is False


def test_the_guard_resets_after_the_allowed_stop() -> None:
    plugin = _AlwaysFinds()
    _run_stop(_stop(), plugin)
    _run_stop(_stop(), plugin)

    assert _run_stop(_stop(), plugin) is True


def test_a_new_prompt_clears_the_guard() -> None:
    plugin = _AlwaysFinds()
    _run_stop(_stop(), plugin)
    _prompt()

    assert _run_stop(_stop(), plugin) is True


def test_another_session_is_not_affected() -> None:
    plugin = _AlwaysFinds()
    _run_stop(_stop("s1"), plugin)

    assert _run_stop(_stop("s2"), plugin) is True
