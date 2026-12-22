from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.config import get_push_block_markers

if TYPE_CHECKING:
    from collections.abc import Callable


class TestGetPushBlockMarkers:
    def test_defaults_to_empty(self, write_config: Callable[[str], None]) -> None:
        write_config("")
        assert get_push_block_markers() == ()

    def test_reads_the_config_file(self, write_config: Callable[[str], None]) -> None:
        write_config('push_block_markers = ["foo", "bar"]')
        assert get_push_block_markers() == ("foo", "bar")

    def test_strips_whitespace_and_drops_empty_entries(self, write_config: Callable[[str], None]) -> None:
        write_config('push_block_markers = [" foo ", "", "bar"]')
        assert get_push_block_markers() == ("foo", "bar")
