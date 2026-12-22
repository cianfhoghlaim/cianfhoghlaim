"""Backwards-compatible re-export shim for `ExtractProseDescriptor` via `baml_client`."""
from __future__ import annotations

from . import ExtractProseDescriptor, ProseDescriptor

__all__ = ["ExtractProseDescriptor", "ProseDescriptor"]
