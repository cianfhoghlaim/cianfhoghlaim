"""Shared AG-UI 1.0 protocol models and streaming middleware bridge."""
from __future__ import annotations

try:
    from .protocol import *  # noqa: F401,F403
except ImportError:
    pass
