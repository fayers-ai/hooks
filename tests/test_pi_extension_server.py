from __future__ import annotations

import json
import shutil
import sys
from typing import TYPE_CHECKING

import pytest

from cline_hooks.server import install_key
from cline_hooks.state.files.config_file import config_file
from tests.test_pi_extension import TEMPLATE, _run_harness
from tests.test_server import Server

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

pytestmark = [
    pytest.mark.skipif(sys.platform != "linux", reason="the hook server runs on Linux only"),
    pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed"),
]

_SPAWNED = {"updated_input": {"spawned": True}}
_RUN_REQUEST = """
import json, os, sys
from cline_hooks import server
def _run_request(request):
    event = json.loads(request["stdin"])
    if event["hook_event_name"] != "tool_call":
        return 0
    {body}
server._run_request = _run_request
"""
_SERVED = """served = {"served": event["tool_name"], "frontend": request["env"]["CLINE_HOOKS_FRONTEND"]}
    print(json.dumps({"updated_input": served}))
    return 0"""
_BLOCKED = """print("served block", file=sys.stderr)
    return 2"""
_DIES = "os._exit(1)"


@pytest.fixture
def server(server_root: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Server]:
    running = Server(server_root)
    monkeypatch.setenv("CLINE_HOOKS_SERVER", "1")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(running.runtime))
    yield running
    running.stop()


def _run(tmp_path: Path) -> tuple[dict[str, object], bool]:
    """Runs the harness's tool call through the extension, with the install key of this Python environment.

    Returns:
        The harness result, and whether the event also ran through the spawned binary.
    """
    spawned = tmp_path / "spawned"
    client = tmp_path / "cline-hooks" / "server.ts"
    client.parent.mkdir()
    source = (TEMPLATE.parent / "cline-hooks" / "server.ts").read_text(encoding="utf-8")
    client.write_text(source.replace('"__CLINE_HOOK_INSTALL_KEY__"', json.dumps(install_key())), encoding="utf-8")
    cases = f"*'\"hook_event_name\":\"tool_call\"'*) touch '{spawned}'; printf '%s' '{json.dumps(_SPAWNED)}';;"
    return _run_harness(tmp_path, cases, {"task": "do it"}), spawned.exists()


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (_SERVED, {"input": {"served": "delegate_agent", "frontend": "pi"}, "blocked": False}),
        (_BLOCKED, {"input": {"task": "do it"}, "blocked": True}),
        (_DIES, {"input": {"task": "do it"}, "blocked": False}),
    ],
    ids=["served", "blocked", "dies-after-the-ack"],
)
def test_a_started_event_is_answered_by_the_server_and_never_spawned(
    server: Server, tmp_path: Path, body: str, expected: dict[str, object]
) -> None:
    server.start(prelude=_RUN_REQUEST.format(body=body))
    result, spawned = _run(tmp_path)
    assert {key: result[key] for key in expected} == expected
    assert not spawned


@pytest.mark.parametrize(
    ("switch", "served"),
    [(None, True), ("0", False)],
    ids=["setting-without-the-variable", "the-variable-wins"],
)
def test_the_server_setting_in_config_toml_sends_events_to_the_server(
    server: Server, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, switch: str | None, served: bool
) -> None:
    if switch is None:
        monkeypatch.delenv("CLINE_HOOKS_SERVER")
    else:
        monkeypatch.setenv("CLINE_HOOKS_SERVER", switch)
    config_file().parent.mkdir(parents=True)
    config_file().write_text("server = true\n", encoding="utf-8")
    server.start(prelude=_RUN_REQUEST.format(body=_SERVED))
    _, spawned = _run(tmp_path)
    assert spawned is not served


_RETRY = "from cline_hooks import server\nserver.MIN_V = 3\n"


@pytest.mark.parametrize("prelude", [None, _RETRY], ids=["absent", "retry"])
def test_an_event_the_server_did_not_start_is_spawned(server: Server, tmp_path: Path, prelude: str | None) -> None:
    if prelude is not None:
        server.start(prelude=prelude)
    result, spawned = _run(tmp_path)
    assert result["input"] == _SPAWNED["updated_input"]
    assert spawned
