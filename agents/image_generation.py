"""Backward-compatibility re-export shim for `agents.services.image_generation`."""
from __future__ import annotations

from agents.services.image_generation import *  # noqa: F403
from agents.services.image_generation import __all__ as _img_all

__all__ = list(_img_all)
