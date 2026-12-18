from __future__ import annotations

import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys

import pytest

from cline_hooks.server import install_key
from tests.test_client import (
    Client,
    _outcome,
    _stdin,
    client as client,
)

pytestmark = [
    pytest.mark.skipif(sys.platform != "linux", reason="the hook server runs on Linux only"),
    pytest.mark.skipif(shutil.which("cargo") is None, reason="the stub needs cargo to build"),
]

CARGO = Path(shutil.which("cargo") or "cargo")
_STUB_DIR = Path(__file__).parents[2] / "stub"


@pytest.fixture(scope="session")
def stub_binary(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("stub-target")
    subprocess.run(
        [
            str(CARGO),
            "build",
            "--release",
            "--manifest-path",
            str(_STUB_DIR / "Cargo.toml"),
            "--target-dir",
            str(target),
        ],
        env={**os.environ, "HOME": pwd.getpwuid(os.getuid()).pw_dir},
        check=True,
        timeout=600,
    )
    return target / "release" / "fai-hooks-stub"


def _run_stub(binary: Path, client: Client, stdin: str, cwd: Path, **env: str) -> subprocess.CompletedProcess[str]:
    return client.run_command((str(binary),), stdin, cwd, {"CLINE_HOOKS_INSTALL_KEY": install_key(), **env})


@pytest.mark.parametrize("event", ["PreToolUse", "Stop"])
def test_the_stub_answers_an_event_as_the_python_entry_point_does(
    stub_binary: Path, client: Client, tmp_path: Path, event: str
) -> None:
    stdin = _stdin(event)
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))
    client.start()

    served = _run_stub(stub_binary, client, stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "served"))

    assert _outcome(served) == _outcome(expected)


def test_the_stub_hands_an_event_to_the_fallback_where_no_server_listens(
    stub_binary: Path, client: Client, tmp_path: Path
) -> None:
    fallback = tmp_path / "fallback.sh"
    fallback.write_text('#!/bin/sh\ncat > "$0.stdin"\necho blocked >&2\nexit 2\n', encoding="utf-8")
    fallback.chmod(0o755)

    result = _run_stub(stub_binary, client, '{"event": 1}\n', tmp_path, CLINE_HOOKS_FALLBACK=str(fallback))

    assert (result.returncode, result.stderr) == (2, "blocked\n")
    assert Path(f"{fallback}.stdin").read_text(encoding="utf-8") == '{"event": 1}\n'


def _serve_only_entry_point(tmp_path: Path) -> Path:
    entry = tmp_path / "fai-hooks"
    entry.write_text(
        f'#!/bin/sh\n[ "$1" = serve ] || exit 99\nexec {sys.executable} -m cline_hooks "$@"\n', encoding="utf-8"
    )
    entry.chmod(0o755)
    return entry


@pytest.mark.parametrize("event", ["PreToolUse", "Stop"])
def test_the_stub_spawns_the_server_where_none_runs_and_the_server_answers(
    stub_binary: Path, client: Client, tmp_path: Path, event: str
) -> None:
    stdin = _stdin(event)
    expected = client.in_process(stdin, tmp_path, CLINE_HOOKS_DATA_DIR=str(tmp_path / "in-process"))
    entry = _serve_only_entry_point(tmp_path)

    served = _run_stub(
        stub_binary,
        client,
        stdin,
        tmp_path,
        CLINE_HOOKS_DATA_DIR=str(tmp_path / "served"),
        CLINE_HOOKS_FALLBACK=str(entry),
    )

    assert client.socket_path.exists()
    assert _outcome(served) == _outcome(expected)


def test_a_recent_unavailable_mark_sends_the_stub_to_the_fallback_without_a_spawn(
    stub_binary: Path, client: Client, tmp_path: Path
) -> None:
    mark = client.socket_path.parent / "server-unavailable"
    mark.parent.mkdir(parents=True, mode=0o700)
    mark.touch()
    fallback = tmp_path / "fallback.sh"
    fallback.write_text("#!/bin/sh\nexit 3\n", encoding="utf-8")
    fallback.chmod(0o755)

    result = _run_stub(stub_binary, client, '{"event": 1}\n', tmp_path, CLINE_HOOKS_FALLBACK=str(fallback))

    assert result.returncode == 3
    assert not client.socket_path.exists()


def test_a_server_that_cannot_start_marks_it_unavailable_and_the_stub_runs_the_fallback(
    stub_binary: Path, client: Client, tmp_path: Path
) -> None:
    fallback = tmp_path / "fallback.sh"
    fallback.write_text('#!/bin/sh\n[ "$1" = serve ] && exit 1\nexit 3\n', encoding="utf-8")
    fallback.chmod(0o755)
    client.socket_path.parent.mkdir(parents=True, mode=0o700)

    result = _run_stub(stub_binary, client, '{"event": 1}\n', tmp_path, CLINE_HOOKS_FALLBACK=str(fallback))

    assert result.returncode == 3
    assert (client.socket_path.parent / "server-unavailable").exists()
