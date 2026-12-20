"""The platform marker selects only the tests that call real OS behaviour."""

import subprocess
import sys

_EXPECTED = {
    "tests/test_state_jsonfile.py::TestUpdatedJson::test_concurrent_threads_do_not_lose_updates",
    "tests/test_state_jsonfile.py::TestUpdatedJson::test_concurrent_processes_do_not_lose_updates",
    "tests/test_state_jsonfile.py::TestUpdatedJson::test_times_out_naming_the_lock_file_while_another_holder_keeps_it",
    "tests/test_main.py::TestResourceLimits::test_a_child_started_with_lift_cpu_limit_runs_without_the_cpu_cap",
    "tests/test_main.py::TestResourceLimits::test_an_allocation_over_the_cap_fails",
}


def test_the_platform_marker_selects_only_the_real_os_tests() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-m", "platform", "--collect-only", "-q", "-p", "no:xdist"],
        capture_output=True,
        text=True,
        check=True,
    )
    collected = {line.split("[")[0] for line in completed.stdout.splitlines() if "::" in line}
    assert collected == _EXPECTED | {
        "tests/test_main.py::TestResourceLimits::test_a_child_with_a_large_virtual_reserve_starts_under_the_cap"
    }
