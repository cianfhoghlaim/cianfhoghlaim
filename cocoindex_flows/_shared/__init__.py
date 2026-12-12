"""Shared CocoIndex v1 lifespan, embedder, and helper modules."""

from __future__ import annotations

from ._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    RESOLVED_FILE_REGISTRY,
    RESOLVED_REGISTRY,
    lifespan,
    shared_lifespan,
    shared_lifespan_ctx,
)

__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBEDDER",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_URI",
    "LANCE_DB",
    "RESOLVED_FILE_REGISTRY",
    "RESOLVED_REGISTRY",
    "lifespan",
    "shared_lifespan",
    "shared_lifespan_ctx",
]
