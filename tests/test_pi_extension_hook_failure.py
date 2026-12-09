from __future__ import annotations

import json
from pathlib import Path

from tests import test_pi_extension as harness

pytestmark = harness.pytestmark

PROBLEM = "cline-hook failed before this {} call (exit 1: AttributeError: boom), so its guards did not check it. "
HOOK = "*'\"tool_call\"'*) echo 'AttributeError: boom' >&2; exit 1;;"
REPAIRS = [
    "fix-recover --all",
    "cline-hook install pi",
    "uv tool install --force cline-hooks",
    'uv tool install "git+https://github.com/fayers-ai/hooks.git"',
]
SHELL = ["git push", *REPAIRS, "cline-hook install pi && git push"]
CALLS = [*(("bash", cmd) for cmd in SHELL), ("codemode", "")]
EVENTS = ("tool_call", "tool_result")


def test_a_failed_hook_blocks_any_call_but_a_repair(tmp_path: Path) -> None:
    steps = [harness._step(event, cmd or tool, tool, input={"command": cmd}) for tool, cmd in CALLS for event in EVENTS]
    (steps_file := Path(tmp_path, "steps.json")).write_text(json.dumps(steps), encoding="utf-8")
    recover = ("fix-recover", "cline-hooks-recover")
    results = harness._run_harness(tmp_path, HOOK, {}, str(steps_file), recover_scripts=recover)["results"]
    reason = f"{PROBLEM}It did not run. {harness.REINSTALL}"
    bash, codemode = ({"block": True, "reason": reason.format(tool)} for tool in ("bash", "codemode"))
    assert results == [bash, None, *[None] * 2 * len(REPAIRS), bash, None, codemode, None]
