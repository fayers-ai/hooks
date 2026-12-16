"""Which frontends exist: import every frontend package, then order what registered.

Nothing here names a frontend - adding one is adding a package under
`cline_hooks.frontends`.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import TYPE_CHECKING

import fai_core

from cline_hooks.core.frontend import REGISTERED_FRONTENDS, FrontendSpec
import cline_hooks.frontends

if TYPE_CHECKING:
    from collections.abc import Callable

    from fai_core import Definition

    from cline_hooks.core.protocol import Protocol


def _discover(
    discover: Callable[[], tuple[type[Definition], ...]] = fai_core.discover,
) -> tuple[FrontendSpec, ...]:
    """Import the hooks package of every core frontend that supports hooks.

    Args:
        discover: Returns every core definition, overlays included.

    Returns:
        The registered spec of each such frontend, ordered by name for stability.

    Raises:
        RuntimeError: If a core frontend supports hooks and nothing here registers it.
    """
    names = sorted(
        d.name for d in discover() if issubclass(d, fai_core.Frontend) and d.has(fai_core.FrontendCapability.HOOKS)
    )
    for name in names:
        package = name.replace("-", "_")
        if package in {module.name for module in pkgutil.iter_modules(cline_hooks.frontends.__path__)}:
            importlib.import_module(f"{cline_hooks.frontends.__name__}.{package}")
        if name not in REGISTERED_FRONTENDS:
            msg = f"core frontend {name!r} supports hooks but no hooks frontend registers it"
            raise RuntimeError(msg)
    return tuple(REGISTERED_FRONTENDS[name] for name in names)


def _default_frontend() -> FrontendSpec:
    """Return the frontend that handles payloads nothing detects.

    Returns:
        The single spec declaring `default=True`.

    Raises:
        RuntimeError: If the frontends do not declare exactly one default.
    """
    defaults = [spec for spec in FRONTENDS if spec.default]
    if len(defaults) != 1:
        msg = f"expected exactly one default frontend, found {len(defaults)}"
        raise RuntimeError(msg)
    return defaults[0]


FRONTENDS: tuple[FrontendSpec, ...] = _discover()
FRONTENDS_BY_NAME: dict[str, FrontendSpec] = {spec.name: spec for spec in FRONTENDS}

DETECTION_ORDER: tuple[FrontendSpec, ...] = tuple(
    sorted(FRONTENDS, key=lambda spec: (-spec.detect_priority, spec.name))
)
DEFAULT_FRONTEND: FrontendSpec = _default_frontend()
DEFAULT_PROTOCOL: type[Protocol] = DEFAULT_FRONTEND.protocol
