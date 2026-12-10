from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from cline_hooks.quality.file_length import (
    BASE_ENV,
    CHANGE_ALLOWANCE,
    changed_sources,
    grown_limit,
    growth_warnings,
    long_files,
    main,
)

if TYPE_CHECKING:
    import git

LIMIT = 10


def write(repo: git.Repo, name: str, lines: int, prefix: str = "x = 1") -> None:
    path = Path(str(repo.working_tree_dir)) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{prefix}\n" for _ in range(lines)))


def commit(repo: git.Repo) -> str:
    repo.git.add("-A")
    repo.git.commit("-m", "base")
    return repo.head.commit.hexsha


def check(repo: git.Repo, base: str) -> list[str]:
    root = Path(str(repo.working_tree_dir))
    return long_files(root, changed_sources(root, base), base, LIMIT)


class TestLongFiles:
    def test_a_new_file_over_the_limit_is_flagged(self, repo: git.Repo) -> None:
        base = repo.head.commit.hexsha
        write(repo, "src/new.py", LIMIT + 1)
        assert check(repo, base) == [f"src/new.py: file has {LIMIT + 1} lines, over the limit of {LIMIT}, and is new"]

    def test_a_new_file_at_the_limit_passes(self, repo: git.Repo) -> None:
        base = repo.head.commit.hexsha
        write(repo, "src/new.ts", LIMIT)
        assert check(repo, base) == []

    @pytest.mark.parametrize(
        "name",
        [
            "tests/big.py",
            "src/__tests__/big.ts",
            "src/test_big.py",
            "src/big_test.py",
            "src/big.test.ts",
            "src/big.spec.js",
        ],
    )
    def test_test_files_are_skipped(self, repo: git.Repo, name: str) -> None:
        base = repo.head.commit.hexsha
        write(repo, name, LIMIT * 3)
        assert check(repo, base) == []

    def test_a_generated_file_is_skipped(self, repo: git.Repo) -> None:
        write(repo, ".gitattributes", 1, "src/gen.js linguist-generated")
        base = commit(repo)
        write(repo, "src/gen.js", LIMIT * 3)
        assert check(repo, base) == []

    def test_a_generated_file_with_a_non_ascii_name_is_skipped(self, repo: git.Repo) -> None:
        write(repo, ".gitattributes", 1, "src/g\u00e9n.js linguist-generated")
        base = commit(repo)
        write(repo, "src/g\u00e9n.js", LIMIT * 3)
        assert check(repo, base) == []

    def test_an_existing_file_may_grow_within_the_allowance(self, repo: git.Repo) -> None:
        write(repo, "src/old.ts", LIMIT + 1)
        base = commit(repo)
        write(repo, "src/old.ts", grown_limit(LIMIT))
        assert check(repo, base) == []

    def test_an_existing_file_past_the_buffer_may_grow_by_the_change_allowance(self, repo: git.Repo) -> None:
        start = grown_limit(LIMIT) + 5
        write(repo, "src/old.ts", start)
        base = commit(repo)
        write(repo, "src/old.ts", start + CHANGE_ALLOWANCE)
        assert check(repo, base) == []

    def test_an_existing_file_that_grows_past_the_change_allowance_is_flagged(self, repo: git.Repo) -> None:
        start = grown_limit(LIMIT) + 5
        write(repo, "src/old.ts", start)
        base = commit(repo)
        end = start + CHANGE_ALLOWANCE + 1
        write(repo, "src/old.ts", end)
        assert check(repo, base) == [
            (
                f"src/old.ts: file has {end} lines, over {grown_limit(LIMIT)}, the limit of {LIMIT}"
                f" plus 10% for an existing file, and the change grew it from {start} to {end} lines,"
                f" more than the {CHANGE_ALLOWANCE} a change may add"
            )
        ]

    def test_a_python_file_counts_the_change_allowance_in_statements(self, repo: git.Repo) -> None:
        start = grown_limit(LIMIT) + 5
        write(repo, "src/old.py", start)
        base = commit(repo)
        write(repo, "src/old.py", start + CHANGE_ALLOWANCE)
        assert check(repo, base) == []
        write(repo, "src/old.py", start + CHANGE_ALLOWANCE + 1)
        assert len(check(repo, base)) == 1

    def test_growing_an_over_limit_file_warns(self, repo: git.Repo) -> None:
        write(repo, "src/old.ts", LIMIT + 1)
        base = commit(repo)
        write(repo, "src/old.ts", LIMIT + 2)
        root = Path(str(repo.working_tree_dir))
        assert growth_warnings(root, changed_sources(root, base), base, LIMIT) == [
            (
                f"src/old.ts: file has {LIMIT + 2} lines, over the limit of {LIMIT}, and the change grew it"
                f" from {LIMIT + 1} to {LIMIT + 2} lines"
            )
        ]

    def test_shrinking_or_a_file_within_the_limit_does_not_warn(self, repo: git.Repo) -> None:
        write(repo, "src/long.ts", LIMIT + 3)
        write(repo, "src/short.ts", LIMIT - 2)
        base = commit(repo)
        write(repo, "src/long.ts", LIMIT + 2)
        write(repo, "src/short.ts", LIMIT - 1)
        root = Path(str(repo.working_tree_dir))
        assert growth_warnings(root, changed_sources(root, base), base, LIMIT) == []

    def test_a_python_file_that_gains_only_imports_passes(self, repo: git.Repo) -> None:
        write(repo, "src/old.py", grown_limit(LIMIT) + 1)
        base = commit(repo)
        path = Path(str(repo.working_tree_dir)) / "src/old.py"
        path.write_text("import os\n" * 5 + path.read_text())
        assert check(repo, base) == []

    def test_a_renamed_file_is_measured_against_its_old_path(self, repo: git.Repo) -> None:
        write(repo, "src/old.ts", grown_limit(LIMIT) + 1)
        base = commit(repo)
        repo.git.mv("src/old.ts", "src/moved.ts")
        assert check(repo, base) == []

    def test_an_unstaged_rename_is_measured_against_its_old_path(self, repo: git.Repo) -> None:
        write(repo, "src/old.ts", grown_limit(LIMIT) + 1)
        base = commit(repo)
        root = Path(str(repo.working_tree_dir))
        (root / "src/old.ts").rename(root / "src/moved.ts")
        assert long_files(root, ["src/moved.ts"], base, LIMIT) == []


class TestMain:
    def test_main_fails_on_a_long_file_against_the_env_base(
        self, repo: git.Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.setenv(BASE_ENV, repo.head.commit.hexsha)
        monkeypatch.chdir(str(repo.working_tree_dir))
        write(repo, "src/new.py", LIMIT + 1)
        assert main([str(LIMIT)]) == 1
        err = capsys.readouterr().err
        assert "src/new.py: file has" in err
        assert "consider splitting the file into several files, or making a new module folder" in err

    def test_main_passes_a_small_growth_of_a_long_file_with_a_split_hint(
        self, repo: git.Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        start = grown_limit(LIMIT) + 5
        write(repo, "src/old.ts", start)
        monkeypatch.setenv(BASE_ENV, commit(repo))
        monkeypatch.chdir(str(repo.working_tree_dir))
        write(repo, "src/old.ts", start + 1)
        assert main([str(LIMIT)]) == 0
        err = capsys.readouterr().err
        assert "src/old.ts: file has" in err
        assert "consider splitting the file into several files, or making a new module folder" in err

    def test_main_passes_a_clean_change(self, repo: git.Repo, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv(BASE_ENV, repo.head.commit.hexsha)
        monkeypatch.chdir(str(repo.working_tree_dir))
        write(repo, "src/new.py", LIMIT)
        assert main([str(LIMIT)]) == 0

    def test_main_rejects_a_non_numeric_limit(
        self, repo: git.Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        monkeypatch.chdir(str(repo.working_tree_dir))
        assert main(["ten"]) == 2
        assert "usage: python -m cline_hooks.quality.file_length [limit]" in capsys.readouterr().err
