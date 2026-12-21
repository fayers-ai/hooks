from __future__ import annotations

import json
from pathlib import Path

from tests import test_pi_extension as harness

pytestmark = harness.pytestmark

PROBLEM = "fai-hooks failed before this {} call (exit 1: AttributeError: boom), so its guards did not check it. "
HOOK = "*'\"tool_call\"'*) echo 'AttributeError: boom' >&2; exit 1;;"
REPAIRS = [
    "fix-recover --all",
    "fai-hooks install pi",
    "cline-hook install pi",
    "uv tool install --force cline-hooks",
    'uv tool install "git+https://github.com/fayers-ai/hooks.git"',
]
SHELL = ["git push", *REPAIRS, "fai-hooks install pi && git push", "cline-hook install pi && git push"]
CALLS = [*(("bash", cmd) for cmd in SHELL), ("codemode", "")]
EVENTS = ("tool_call", "tool_result")


def test_a_failed_hook_blocks_any_call_but_a_repair(tmp_path: Path) -> None:
    steps = [harness._step(event, cmd or tool, tool, input={"command": cmd}) for tool, cmd in CALLS for event in EVENTS]
    (steps_file := Path(tmp_path, "steps.json")).write_text(json.dumps(steps), encoding="utf-8")
    recover = ("fix-recover", "cline-hooks-recover")
    results = harness._run_harness(tmp_path, HOOK, {}, str(steps_file), recover_scripts=recover)["results"]
    reason = f"{PROBLEM}It did not run. {harness.REINSTALL}"
    bash, codemode = ({"block": True, "reason": reason.format(tool)} for tool in ("bash", "codemode"))
    assert results == [bash, None, *[None] * 2 * len(REPAIRS), bash, None, bash, None, codemode, None]


def test_each_call_in_a_parallel_batch_gets_its_own_guard_decision(tmp_path: Path) -> None:
    release = tmp_path / "release"
    hold = f"while [ ! -e '{release}' ]; do sleep 0.01; done;"
    tool = '*\'"hook_event_name":"tool_call","tool_name":"{}"\'*)'
    cases = (
        f"{tool.format('hung')} sleep {harness.HUNG_HOOK_SECONDS} & wait; exit 0;;"
        f"{tool.format('failed')} {hold} echo 'AttributeError: boom' >&2; exit 1;;"
        f"{tool.format('denied')} {hold} echo denied >&2; exit 2;;"
        f"{tool.format('ok')} {hold} exit 0;;"
    )
    names = ["ok", "hung", "ok", "failed", "denied", "ok"]
    steps = [{**harness._step("tool_call", f"c{i}", name), "defer": True} for i, name in enumerate(names)]
    steps.append({"writeFile": str(release), "join": True})
    (steps_file := Path(tmp_path, "steps.json")).write_text(json.dumps(steps), encoding="utf-8")
    results = harness._run_harness(tmp_path, cases, {}, str(steps_file), hook_timeout_ms=harness.TEST_HOOK_TIMEOUT_MS)[
        "results"
    ]
    seconds = harness.TEST_HOOK_TIMEOUT_MS / 1000
    hung = f"fai-hooks failed before this hung call (timed out after {seconds}s), so its guards did not check it. "
    failed = PROBLEM.format("failed")
    assert results == [
        None,
        {"block": True, "reason": f"{hung}It did not run. {harness.REINSTALL}"},
        None,
        {"block": True, "reason": f"{failed}It did not run. {harness.REINSTALL}"},
        {"block": True, "reason": "denied"},
        None,
    ]
