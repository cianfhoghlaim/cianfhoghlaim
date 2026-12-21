"""Backward-compatibility re-export shim for `agents.services.translation`."""
from __future__ import annotations

from agents.services.translation import *  # noqa: F403
from agents.services.translation import __all__ as _translation_all

__all__ = list(_translation_all)
