"""The fai-core frontend definitions parse each recorded hook payload like the hooks parsers do."""

from __future__ import annotations

import json
from pathlib import Path

from fai_core.definitions.ai.frontends.antigravity import Antigravity
from fai_core.definitions.ai.frontends.claude_code import ClaudeCode
from fai_core.definitions.ai.frontends.kiro import Kiro
from fai_core.definitions.ai.frontends.opencode import Opencode
from fai_core.definitions.ai.frontends.pi import Pi
import pytest

from cline_hooks.core.frontend import select_protocol
from cline_hooks.core.protocol import RawPayload

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"
_CORE = {cls.name: cls for cls in (Antigravity, ClaudeCode, Kiro, Opencode, Pi)}
_CASES = [(name, path) for name in sorted(_CORE) for path in sorted(FIXTURES_DIR.glob(f"*/{name}.json"))]
_COMMON = (
    ("hook_name", "hookName"),
    ("task_id", "taskId"),
    ("transcript_path", "transcriptPath"),
    ("agent_type", "agentType"),
    ("agent_id", "agentId"),
    ("headless", "headless"),
    ("anchor_id", "anchorId"),
)


@pytest.mark.parametrize(("name", "path"), _CASES, ids=[f"{n}-{p.parent.name}" for n, p in _CASES])
def test_core_parse_event_matches_hooks_parser(name: str, path: Path) -> None:
    raw = path.read_text(encoding="utf-8")
    payload = RawPayload(raw=raw, data=json.loads(raw), env={"CLAUDECODE": "1"} if name == ClaudeCode.name else {})
    expected = select_protocol(payload).from_payload(payload).parse(payload)
    event = _CORE[name]().parse_event(json.loads(raw))
    for core_attr, hooks_attr in _COMMON:
        assert str(getattr(event, core_attr)) == str(getattr(expected, hooks_attr)), core_attr
    assert event.workspace_roots == tuple(expected.workspaceRoots)
    assert event.context_anchors == (None if expected.contextAnchors is None else tuple(expected.contextAnchors))
