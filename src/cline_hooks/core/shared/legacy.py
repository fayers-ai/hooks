"""Deprecation of names that stay importable for compatibility."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING
import warnings

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


class LegacyImportWarning(DeprecationWarning):
    """Use of a name that is kept only for compatibility. Hook runs ignore it."""


def warn_legacy(old: str, new: str = "") -> None:
    """Warn the caller of the caller that a name is deprecated.

    Args:
        old: The dotted name in use.
        new: The module to import it from now, or empty where nothing replaces it.
    """
    advice = f"Import it from {new} instead." if new else "It has no replacement."
    warnings.warn(f"{old} is deprecated. {advice}", LegacyImportWarning, stacklevel=3)


def legacy_getattr(
    module: str, homes: Mapping[str, str], values: Mapping[str, object] | None = None
) -> Callable[[str], object]:
    """Build a module `__getattr__` that gets each name from the module that holds it now.

    Args:
        module: The name of the module being given the `__getattr__`.
        homes: The module that holds each name now.
        values: The value of each name that is returned without importing its home.

    Returns:
        The `__getattr__` function.
    """

    def resolve(name: str) -> object:
        if name not in homes:
            msg = f"module {module!r} has no attribute {name!r}"
            raise AttributeError(msg)
        home = homes[name]
        if values and name in values:
            value = values[name]
        else:
            try:
                value = getattr(importlib.import_module(home), name)
            except ImportError as error:
                msg = f"{module}.{name} moved to {home}. Install llm-prompts to import it."
                raise ImportError(msg) from error
        warn_legacy(f"{module}.{name}", home)
        return value

    return resolve
