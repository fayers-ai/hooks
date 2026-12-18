"""Hooks takes the stop fields from the core frontend's `parse_event`."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import TYPE_CHECKING

from fai_core.definitions.ai.frontends.kiro import Kiro

from cline_hooks.core.hook.models import HookInputStop
from cline_hooks.core.payload import parse_standard_payload
from cline_hooks.core.protocol import RawPayload
from cline_hooks.frontends.kiro.protocol import KiroProtocol

if TYPE_CHECKING:
    import fai_core
    import pytest

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_stop_message_comes_from_core(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = (FIXTURES / "Stop" / "kiro.json").read_text(encoding="utf-8")
    parse_event = Kiro.parse_event

    def from_core(self: Kiro, data: dict[str, object]) -> fai_core.HookEvent:
        event = parse_event(self, data)
        return dataclasses.replace(event, fields={**event.fields, "last_assistant_message": "from core"})

    monkeypatch.setattr(Kiro, "parse_event", from_core)
    hook = parse_standard_payload(RawPayload(raw=raw, data=json.loads(raw), env={}), KiroProtocol)
    assert isinstance(hook, HookInputStop)
    assert hook.stop is not None
    assert hook.stop.lastAssistantMessage == "from core"
