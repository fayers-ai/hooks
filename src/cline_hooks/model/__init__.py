"""A model call a hook plugin can make, through the login of the assistant's own command line."""

from __future__ import annotations

from cline_hooks.model.client import ModelBackend, ModelReply, ModelRequest, complete_model

__all__ = ["ModelBackend", "ModelReply", "ModelRequest", "complete_model"]
