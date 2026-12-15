"""Tests for recover_scripts with incomplete distribution metadata."""

from types import SimpleNamespace
from unittest.mock import patch

from cline_hooks.core.plugin import recover_scripts


def test_recover_scripts_skips_a_distribution_without_a_name() -> None:
    eps = [SimpleNamespace(dist=SimpleNamespace(name=None))]
    with patch("importlib.metadata.entry_points", return_value=eps):
        assert recover_scripts() == ["cline-hooks-recover"]
