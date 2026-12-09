"""Introspection of the extension points plugins publish."""

from __future__ import annotations

from dataclasses import dataclass
import inspect
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from cline_hooks.core.plugin import HooksPlugin


def _format_param(param: inspect.Parameter) -> str:
    """Render a parameter as it appears in source, without its annotation.

    Args:
        param: The parameter to render.

    Returns:
        The parameter name, prefixed with `*`/`**` for variadic parameters.
    """
    prefixes: dict[object, str] = {inspect.Parameter.VAR_POSITIONAL: "*", inspect.Parameter.VAR_KEYWORD: "**"}
    return prefixes.get(param.kind, "") + param.name


@dataclass(frozen=True)
class ExtensionPointInfo:
    """One introspected extension point published by a plugin.

    Attributes:
        name: The hookspec method name.
        owner: The class name of the plugin that publishes it.
        params: The parameter list rendered as written in source, excluding self.
        purpose: The method's docstring summary line.
        return_type: The method's return type annotation as written in source.
    """

    name: str
    owner: str
    params: str
    purpose: str
    return_type: str


def list_extension_points(plugins: Sequence[HooksPlugin]) -> list[ExtensionPointInfo]:
    """List the extension points the given plugins publish.

    Args:
        plugins: The plugins to inspect, in listing order.

    Returns:
        One ExtensionPointInfo per hookspec method, in definition order within each plugin.
    """
    infos: list[ExtensionPointInfo] = []
    for plugin in plugins:
        if plugin.hookspecs is None:
            continue
        for name, member in vars(plugin.hookspecs).items():
            if not inspect.isfunction(member) or not hasattr(member, "cline_hooks_spec"):
                continue
            sig = inspect.signature(member)
            params = ", ".join(_format_param(param) for key, param in sig.parameters.items() if key != "self")
            purpose = (inspect.getdoc(member) or "").partition("\n")[0]
            infos.append(ExtensionPointInfo(name, type(plugin).__name__, params, purpose, str(sig.return_annotation)))
    return infos
