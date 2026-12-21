"""Backwards-compatible shim consolidating `main_simple` into `agents.api.app`."""
from __future__ import annotations

from ..app import HealthResponse, app, create_app, lifespan, main

__all__ = ["HealthResponse", "app", "create_app", "lifespan", "main"]
