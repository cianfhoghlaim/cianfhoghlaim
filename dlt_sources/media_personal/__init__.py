"""dlt_sources/media_personal — DLT sources.

Per the **2026-08-24-wave-1-dlt-sources-domain-restructure-v1** openspec
change, this package was migrated from its legacy jurisdiction-first
location. The `__init__.py` re-exports the local source modules.

Legacy import paths still work via re-export shims at the old locations.
"""
from __future__ import annotations

from . import (
    document_scans,
    library_export,
    vehicles,
)
from .document_scans import apple_photos_documents_source
from .library_export import apple_photos_source
from .vehicles import apple_photos_vehicles_source

__all__ = [
    "apple_photos_documents_source",
    "apple_photos_source",
    "apple_photos_vehicles_source",
    "document_scans",
    "library_export",
    "vehicles",
]
