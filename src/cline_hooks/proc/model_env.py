"""The environment variable that marks a nested model call, in a module `__main__` can import cheaply."""

from __future__ import annotations

# Set in the environment of the `model_command` child, so a hook run by the nested assistant exits at once.
RECURSION_ENV = "CLINE_HOOKS_MODEL_CALL"
