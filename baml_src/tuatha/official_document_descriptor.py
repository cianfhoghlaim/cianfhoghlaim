"""Backwards-compatible re-export shim for `ExtractOfficialDocumentDescriptor` via `baml_client`."""
from __future__ import annotations

from . import ExtractOfficialDocumentDescriptor, OfficialDocumentDescriptor

__all__ = ["ExtractOfficialDocumentDescriptor", "OfficialDocumentDescriptor"]
