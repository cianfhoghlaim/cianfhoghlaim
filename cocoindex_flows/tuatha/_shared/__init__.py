"""Shared CocoIndex v1 lifespan & ContextKeys for tuatha_media_intel ingestors.

Re-exports the canonical ``LANCE_DB``, ``EMBEDDER``, ``EMBED_MODEL``,
``EMBED_DIM``, ``LANCEDB_URI``, and ``shared_lifespan`` from
``cocoindex_flows._shared._lifespan`` without re-declaring duplicate
``ContextKey``s or overriding ``@coco.lifespan``.
"""

from __future__ import annotations

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    RESOLVED_FILE_REGISTRY,
    shared_lifespan,
    shared_lifespan_ctx,
)

S3_LANCE_URI = LANCEDB_URI

__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBEDDER",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_URI",
    "LANCE_DB",
    "RESOLVED_FILE_REGISTRY",
    "S3_LANCE_URI",
    "shared_lifespan",
    "shared_lifespan_ctx",
]
