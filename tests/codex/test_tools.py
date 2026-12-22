from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import pytest

from cline_hooks.core.hook.models import HookInputPostToolUse, HookInputPreToolUse
from cline_hooks.core.protocol import RawPayload
from cline_hooks.core.vocabulary import CanonicalTool
from cline_hooks.frontends.codex.protocol import CodexProtocol
from cline_hooks.handlers.context.changed_paths import changed_paths

if TYPE_CHECKING:
    from pathlib import Path

    from cline_hooks.core.hook.models import PreToolUseFields

_PATCH = """*** Begin Patch
*** Add File: new.txt
+hello
*** Update File: src/a.py
*** Move to: src/b.py
@@
-old
+new
*** Delete File: gone.txt
*** End Patch"""


def _pre_tool_use(tool: str, tool_input: dict[str, Any]) -> PreToolUseFields:
    data = {
        "hook_event_name": "PreToolUse",
        "session_id": "s1",
        "turn_id": "t1",
        "tool_name": tool,
        "tool_input": tool_input,
    }
    hook = CodexProtocol().parse(RawPayload(raw=json.dumps(data), data=data, env={}))
    assert isinstance(hook, HookInputPreToolUse)
    assert hook.preToolUse is not None
    return hook.preToolUse


@pytest.mark.parametrize(
    ("native", "canonical"),
    [
        ("Bash", CanonicalTool.SHELL),
        ("exec_command", CanonicalTool.SHELL),
        ("apply_patch", CanonicalTool.EDIT),
        ("spawn_agent", CanonicalTool.SPAWN_AGENT),
        ("request_user_input", CanonicalTool.ASK_USER),
    ],
)
def test_maps_codex_tool_names(native: str, canonical: CanonicalTool) -> None:
    assert _pre_tool_use(native, {}).toolName == canonical


def test_apply_patch_post_tool_use_changes_every_touched_path(tmp_path: Path) -> None:
    data = {
        "hook_event_name": "PostToolUse",
        "session_id": "s1",
        "turn_id": "t1",
        "tool_name": "apply_patch",
        "tool_input": {"command": _PATCH},
        "tool_response": {"success": True},
    }
    hook = CodexProtocol().parse(RawPayload(raw=json.dumps(data), data=data, env={}))
    assert isinstance(hook, HookInputPostToolUse)
    assert hook.postToolUse is not None
    found = changed_paths(hook.postToolUse, str(tmp_path))
    names = ["new.txt", "src/a.py", "src/b.py", "gone.txt"]
    assert found == sorted(str(tmp_path.resolve() / n) for n in names)
