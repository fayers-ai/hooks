from __future__ import annotations

import subprocess
import sys
from typing import TYPE_CHECKING

import pytest

from cline_hooks.server import install_key
from cline_hooks.state.files.config_file import config_file
from tests.test_server import FIXTURES_DIR, Server, wait_for

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the hook server runs on Linux only")

_TIMEOUT_SECONDS = 30


class Client(Server):
    """A home and runtime folder for `cline-hook` runs with the hook server switch on."""

    def hook(self, stdin: str, cwd: Path, **env: str) -> subprocess.CompletedProcess[str]:
        """Run `cline-hook` with the switch on, plus `env`, where an empty value unsets the variable."""
        return self.run_command((sys.executable, "-m", "cline_hooks"), stdin, cwd, env)

    def run_command(
        self, command: tuple[str, ...], stdin: str, cwd: Path, env: dict[str, str]
    ) -> subprocess.CompletedProcess[str]:
        """Run `command` with the switch on, plus `env`, where an empty value unsets the variable."""
        merged = {**self.env, "CLINE_HOOKS_SERVER": "1", **env}
        return subprocess.run(
            command,
            input=stdin,
            env={key: value for key, value in merged.items() if value},
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )

    def in_process(self, stdin: str, cwd: Path, **env: str) -> subprocess.CompletedProcess[str]:
        return self.hook(stdin, cwd, CLINE_HOOKS_SERVER="0", **env)


@pytest.fixture
def client(server_root: Path) -> Iterator[Client]:
    running = Client(server_root)
    yield running
    running.run("--stop")
    lock = running.runtime / "cline-hooks" / install_key() / "hook.lock"
    wait_for(lambda: not lock.exists() or not lock.read_text().strip())


def _outcome(result: subprocess.CompletedProcess[str]) -> tuple[int, str, str]:
    return result.returncode, result.stdout, result.stderr


def _stdin(event: str) -> str:
    return (FIXTURES_DIR / event / "claude-code.json").read_text(encoding="utf-8")


@pytest.mark.parametrize("event", ["PreToolUse", "Stop"])
def test_an_event_spawns_the_server_and_answers_as_in_process(client: Client, tmp_path: Path, event: str) -> None:
    stdin = _stdin(event)
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))

    served = client.hook(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "served"))

    assert _outcome(served) == _outcome(expected)
    wait_for(client.socket_path.exists)


def test_a_stdlib_named_file_in_the_cwd_does_not_stop_the_spawned_server(client: Client, tmp_path: Path) -> None:
    work = tmp_path / "work"
    work.mkdir()
    (work / "types.py").write_text("raise ImportError('shadowed')\n", encoding="utf-8")

    subprocess.run(
        [sys.executable, "-P", "-m", "cline_hooks"],
        input=_stdin("Stop"),
        env={**client.env, "CLINE_HOOKS_SERVER": "1"},
        cwd=work,
        capture_output=True,
        text=True,
        timeout=_TIMEOUT_SECONDS,
        check=False,
    )

    wait_for(client.socket_path.exists)
    assert not (client.runtime / "cline-hooks" / install_key() / "server-unavailable").exists()


def test_a_spawned_server_binds_in_the_state_folder_of_the_client(
    client: Client, tmp_path: Path, server_root: Path
) -> None:
    env = {**client.env, "LLM_PROMPTS_HOME": str(server_root / "h")}
    del env["XDG_RUNTIME_DIR"]
    try:
        client.hook(_stdin("Stop"), tmp_path, XDG_RUNTIME_DIR="", LLM_PROMPTS_HOME=env["LLM_PROMPTS_HOME"])

        assert (server_root / "h" / "cline-hooks" / "state" / "run" / install_key() / "hook.sock").exists()
    finally:
        subprocess.run([sys.executable, "-m", "cline_hooks", "serve", "--stop"], env=env, check=False)


def test_a_served_event_never_imports_the_hook_code(client: Client, tmp_path: Path) -> None:
    client.start()

    result = subprocess.run(
        [sys.executable, "-X", "importtime", "-m", "cline_hooks"],
        input=_stdin("PreToolUse"),
        env={**client.env, "CLINE_HOOKS_SERVER": "1"},
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 0
    assert "cline_hooks.server" in result.stderr
    assert "cline_hooks._main" not in result.stderr


def test_a_server_that_answers_retry_twice_runs_the_event_in_process(client: Client, tmp_path: Path) -> None:
    stdin = _stdin("Stop")
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))
    client.start(
        prelude="""
        from cline_hooks import server
        def _answer(conn, _server):
            conn.sendall(server.RETRY)
            return 0
        server._answer = _answer
        """
    )

    result = client.hook(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "fallback"))

    assert _outcome(result) == _outcome(expected)


def test_a_server_that_answers_retry_after_the_ack_gets_the_event_run_again(client: Client, tmp_path: Path) -> None:
    stdin = _stdin("Stop")
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))
    marker = tmp_path / "second-request"
    client.start(
        prelude=f"""
        from cline_hooks import server
        MARKER = {str(marker)!r}
        original = server._answer
        import os
        def _answer(conn, _server):
            if os.path.exists(MARKER + ".first"):
                open(MARKER, "w").close()
                return original(conn, _server)
            open(MARKER + ".first", "w").close()
            conn.sendall(server.ACK)
            server._retry_reply(conn)
            return None
        server._answer = _answer
        """
    )

    result = client.hook(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "served"))

    assert _outcome(result) == _outcome(expected)
    assert marker.exists()


def test_a_child_that_dies_after_the_ack_allows_with_a_warning(client: Client, tmp_path: Path) -> None:
    client.start(
        prelude="""
        import os
        from cline_hooks import server
        server._run_request = lambda _request: os._exit(1)
        """
    )

    result = client.hook(_stdin("Stop"), tmp_path)

    assert (result.returncode, result.stdout) == (0, "")
    assert "sent no answer" in result.stderr


def test_a_recent_unavailable_mark_runs_in_process_without_a_spawn(client: Client, tmp_path: Path) -> None:
    stdin = _stdin("Stop")
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))
    directory = client.runtime / "cline-hooks" / install_key()
    directory.parent.mkdir(mode=0o700)
    directory.mkdir(mode=0o700)
    (directory / "server-unavailable").touch()

    result = client.hook(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "fallback"))

    assert _outcome(result) == _outcome(expected)
    assert not client.socket_path.exists()


@pytest.mark.parametrize("switch", ["", "0"])
def test_the_switch_off_never_spawns_the_server(client: Client, tmp_path: Path, switch: str) -> None:
    client.hook(_stdin("Stop"), tmp_path, CLINE_HOOKS_SERVER=switch)

    assert not client.socket_path.exists()


def test_a_server_that_does_not_ack_runs_the_event_in_process_and_is_marked_unavailable(
    client: Client, tmp_path: Path
) -> None:
    stdin = _stdin("Stop")
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))
    client.start(
        prelude="""
        import time
        from cline_hooks import server
        server._answer = lambda _conn, _server: time.sleep(60)
        """
    )

    script = (
        "import runpy, sys\nfrom cline_hooks import server\nserver._ACK_SECONDS = 0.5\n"
        "sys.argv = ['cline-hook']\nrunpy.run_module('cline_hooks', run_name='__main__')\n"
    )

    result = subprocess.run(
        [sys.executable, "-c", script],
        input=stdin,
        env={**client.env, "CLINE_HOOKS_SERVER": "1", "CLINE_HOOKS_DATA_DIR": str(tmp_path / "fallback")},
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=_TIMEOUT_SECONDS,
        check=False,
    )

    assert _outcome(result) == _outcome(expected)
    assert (client.runtime / "cline-hooks" / install_key() / "server-unavailable").exists()


def test_a_server_that_fails_to_start_runs_the_event_in_process_and_is_marked_unavailable(
    client: Client, tmp_path: Path
) -> None:
    stdin = _stdin("Stop")
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))
    client.socket_path.parent.parent.mkdir(mode=0o700)
    client.socket_path.parent.mkdir(mode=0o700)
    (client.socket_path / "blocker").mkdir(parents=True)

    result = client.hook(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "fallback"))

    assert _outcome(result) == _outcome(expected)
    assert (client.runtime / "cline-hooks" / install_key() / "server-unavailable").exists()


def test_a_server_that_imports_another_install_exits_and_the_event_runs_in_process(client: Client) -> None:
    other = "0" * 12
    script = (
        "import runpy, sys\nimport cline_hooks.server\nimport cline_hooks.hook_server.client as client\n"
        f"cline_hooks.server.install_key = lambda: {other!r}\n"
        "client._CONNECT_SECONDS = 60\n"
        "sys.argv = ['cline-hook']\nrunpy.run_module('cline_hooks', run_name='__main__')\n"
    )

    subprocess.run(
        [sys.executable, "-c", script],
        input=_stdin("Stop"),
        env={**client.env, "CLINE_HOOKS_SERVER": "1"},
        capture_output=True,
        text=True,
        timeout=_TIMEOUT_SECONDS,
        check=False,
    )

    assert (client.runtime / "cline-hooks" / other / "server-unavailable").exists()
    assert not client.socket_path.exists()


def test_a_deleted_working_directory_runs_the_event_in_process(client: Client, tmp_path: Path) -> None:
    gone = tmp_path / "gone"
    script = (
        "import os, runpy, sys\n"
        f"os.mkdir({str(gone)!r})\nos.chdir({str(gone)!r})\nos.rmdir({str(gone)!r})\n"
        "sys.argv = ['cline-hook']\nrunpy.run_module('cline_hooks', run_name='__main__')\n"
    )

    def run(switch: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-c", script],
            input=_stdin("Stop"),
            env={**client.env, "CLINE_HOOKS_SERVER": switch},
            capture_output=True,
            text=True,
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )

    expected = run("0")

    assert _outcome(run("1")) == _outcome(expected)


def test_a_spawned_server_binds_in_the_xdg_state_folder_of_the_client(client: Client, tmp_path: Path) -> None:
    state_home = client.root / "s"
    env = {key: value for key, value in client.env.items() if key not in {"XDG_RUNTIME_DIR", "LLM_PROMPTS_HOME"}}
    env["XDG_STATE_HOME"] = str(state_home)
    try:
        client.hook(_stdin("Stop"), tmp_path, XDG_RUNTIME_DIR="", LLM_PROMPTS_HOME="", XDG_STATE_HOME=str(state_home))

        wait_for((state_home / "cline-hooks" / "run" / install_key() / "hook.sock").exists)
    finally:
        subprocess.run([sys.executable, "-m", "cline_hooks", "serve", "--stop"], env=env, check=False)


def test_the_server_setting_in_the_config_file_sends_the_event_to_the_server(
    client: Client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLM_PROMPTS_HOME", client.env["LLM_PROMPTS_HOME"])
    config = config_file()
    config.parent.mkdir(parents=True)
    config.write_text("server = true\n", encoding="utf-8")

    client.hook(_stdin("Stop"), tmp_path, CLINE_HOOKS_SERVER="", CLINE_HOOKS_DATA_DIR=str(tmp_path / "served"))

    wait_for(client.socket_path.exists)
