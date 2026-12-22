from __future__ import annotations

import pytest

from cline_hooks.handlers.guards.ai_tells import find_ai_tells


@pytest.mark.parametrize(
    ("text", "tells"),
    [
        ("This is a footgun.", ["footgun"]),
        ("The load-bearing check stays.", ["load-bearing"]),
        ("Let's delve into the parser and make it Seamless.", ["delve", "Seamless"]),
        ("We are leveraging the cache, so we leverage it again.", ["leveraging", "leverage"]),
        ("This will elevate the docs.", ["elevate"]),
        (
            "A testament to a pivotal, meticulous tapestry in the realm of tests.",
            [
                "testament",
                "pivotal",
                "meticulous",
                "tapestry",
                "realm",
            ],
        ),
    ],
)
def test_ai_tell_words_are_found(text: str, tells: list[str]) -> None:
    assert sorted(find_ai_tells(text)) == sorted(tells)


@pytest.mark.parametrize(
    "text",
    [
        "Unlock the mutex before returning.",
        "The process runs with elevated privileges.",
        "Financial leverage is a noun here.",
        "The realms_file setting and footguns_count field are identifiers.",
    ],
)
def test_ordinary_technical_words_are_not_ai_tells(text: str) -> None:
    assert find_ai_tells(text) == []
