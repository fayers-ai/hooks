from __future__ import annotations

import logging
import os
from pathlib import Path
import sys
import time
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest

from cline_hooks.__main__ import main
from cline_hooks.model import ModelReply, ModelRequest, complete_model
from cline_hooks.model.backends import CommandBackend
from cline_hooks.proc.model_env import RECURSION_ENV

if TYPE_CHECKING:
    from collections.abc import Callable

_REQUEST = ModelRequest(system="be brief", prompt="hello")


class _Backend:
    def __init__(self, reply: ModelReply | Exception) -> None:
        self.reply = reply
        self.timeouts: list[float] = []

    def complete(self, request: ModelRequest, *, timeout: float) -> ModelReply:
        self.timeouts.append(timeout)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_a_backend_reply_is_returned_with_the_request_timeout() -> None:
    backend = _Backend(ModelReply(ok=True, text="fine"))

    reply = complete_model(ModelRequest(system="s", prompt="p", timeout=3.5), backend=backend)

    assert (reply.ok, reply.text, backend.timeouts) == (True, "fine", [3.5])


def test_a_backend_exception_becomes_a_failed_reply() -> None:
    reply = complete_model(_REQUEST, backend=_Backend(RuntimeError("boom")))

    assert (reply.ok, reply.reason) == (False, "boom")


def _python(script: str, *args: str) -> CommandBackend:
    return CommandBackend((sys.executable, "-c", script, *args), model="small")


_ECHO_STDIN = "import sys; print(sys.stdin.read())"


def test_the_command_reads_the_system_text_and_prompt_on_stdin() -> None:
    reply = complete_model(ModelRequest(system="be brief", prompt="hello"), backend=_python(_ECHO_STDIN))

    assert reply.ok
    assert "be brief" in reply.text
    assert "hello" in reply.text


def test_the_model_name_replaces_the_placeholder_in_the_arguments() -> None:
    reply = complete_model(_REQUEST, backend=_python("import sys; print(sys.argv[1])", "--model={model}"))

    assert reply.text == "--model=small"


def test_the_child_environment_marks_the_call_as_nested() -> None:
    reply = complete_model(_REQUEST, backend=_python(f"import os; print(os.environ[{RECURSION_ENV!r}])"))

    assert reply.text == "1"


def test_a_non_zero_exit_fails_with_the_exit_code_and_stderr() -> None:
    script = "import sys; sys.stderr.write('not logged in'); sys.exit(3)"

    reply = complete_model(_REQUEST, backend=_python(script))

    assert (reply.ok, reply.reason) == (False, "exit 3: not logged in")


def test_a_slow_command_fails_with_a_timeout() -> None:
    reply = complete_model(
        ModelRequest(system="s", prompt="p", timeout=0.2), backend=_python("import time; time.sleep(5)")
    )

    assert (reply.ok, reply.reason) == (False, "timeout after 0.2s")


def test_a_timeout_kills_a_grandchild_the_command_started(tmp_path: Path) -> None:
    pid_file = tmp_path / "grandchild.pid"
    script = (
        "import os, subprocess, sys, time\n"
        f"child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])\n"
        f"tmp = {str(pid_file) + '.tmp'!r}\n"
        "with open(tmp, 'w') as f:\n"
        "    f.write(str(child.pid))\n"
        f"os.replace(tmp, {str(pid_file)!r})\n"
        "time.sleep(30)\n"
    )

    reply = complete_model(ModelRequest(system="s", prompt="p", timeout=5), backend=_python(script))

    assert not reply.ok
    pid = int(pid_file.read_text())
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and _alive(pid):
        time.sleep(0.05)
    assert not _alive(pid)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    # A killed child of a dead parent can linger as a zombie until init reaps it.
    status = Path(f"/proc/{pid}/stat")
    return not (status.exists() and status.read_text(encoding="utf-8").split(") ")[-1].startswith("Z"))


def test_a_failed_backend_reply_is_logged_as_a_warning(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG, logger="hooks.model"):
        complete_model(_REQUEST, backend=_python("import sys; sys.exit(3)"))

    assert [(r.levelno, r.getMessage()) for r in caplog.records] == [(logging.WARNING, "model call failed: exit 3: ")]


def test_no_configured_model_is_logged_at_debug(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG, logger="hooks.model"):
        complete_model(_REQUEST)

    assert [r.levelno for r in caplog.records] == [logging.DEBUG]


def test_a_missing_binary_fails_without_raising() -> None:
    reply = complete_model(_REQUEST, backend=CommandBackend(("cline-hooks-no-such-binary",)))

    assert (reply.ok, reply.reason) == (False, "backend not found")


def test_an_empty_stdout_fails() -> None:
    reply = complete_model(_REQUEST, backend=_python("pass"))

    assert (reply.ok, reply.reason) == (False, "empty reply")


def test_without_a_model_command_the_call_is_not_configured() -> None:
    reply = complete_model(_REQUEST)

    assert (reply.ok, reply.reason) == (False, "no model configured")


def test_the_settings_choose_the_command_and_the_model(write_config: Callable[[str], None]) -> None:
    write_config(
        f'model_command = ["{sys.executable}", "-c", "import sys; print(sys.argv[1])", "{{model}}"]\nmodel = "big"\n'
    )

    assert complete_model(_REQUEST).text == "big"
    assert complete_model(ModelRequest(system="s", prompt="p", model="tiny")).text == "tiny"


def test_the_settings_timeout_applies_where_the_request_has_none(write_config: Callable[[str], None]) -> None:
    write_config(
        f'model_command = ["{sys.executable}", "-c", "import time; time.sleep(5)"]\nmodel_timeout_seconds = 0.2\n'
    )

    assert complete_model(_REQUEST).reason == "timeout after 0.2s"


def test_a_hook_run_by_a_nested_model_call_exits_at_once_without_output(capsys: pytest.CaptureFixture[str]) -> None:
    with (
        patch.dict("os.environ", {RECURSION_ENV: "1"}),
        patch("cline_hooks._main.main") as hook_main,
        pytest.raises(SystemExit) as stop,
    ):
        main()

    assert stop.value.code == 0
    assert capsys.readouterr() == ("", "")
    hook_main.assert_not_called()
