"""Hooks takes the hook name from the core frontend's `parse_event`."""

from __future__ import annotations

import json
from pathlib import Path

from cline_hooks.core.payload import parse_standard_payload
from cline_hooks.core.protocol import RawPayload
from cline_hooks.core.vocabulary import CanonicalHook
from cline_hooks.frontends.antigravity.protocol import AntigravityProtocol

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_hook_name_comes_from_core_not_the_payload_key() -> None:
    raw = (FIXTURES / "Stop" / "antigravity.json").read_text(encoding="utf-8")
    payload = RawPayload(raw=raw, data=json.loads(raw), env={})
    assert AntigravityProtocol.hook_event_key not in (payload.data or {})
    hook = parse_standard_payload(payload, AntigravityProtocol)
    assert hook.hookName == CanonicalHook.STOP
