"""Backward-compatibility re-export shim for `agents.services.gateway`."""
from __future__ import annotations

from agents.services.gateway import *  # noqa: F403
from agents.services.gateway import __all__ as _gateway_all

__all__ = list(_gateway_all)
