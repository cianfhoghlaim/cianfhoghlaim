"""CocoIndex 1.4 App handle for `ulster_scots` vernacular (`languages.vernacular_factory`)."""
# not-a-flow: factory re-export from languages.vernacular_factory

from __future__ import annotations

__canonical_module__ = "cocoindex_flows.languages.vernacular_factory"

from .vernacular_factory import (
    VERNACULAR_CONFIG,
    VernacularConfig,
    search_vernacular,
    shared_lifespan,
    vernacular_ulster_scots_embedding,
)

ulster_scots_embedding_app = vernacular_ulster_scots_embedding
app = vernacular_ulster_scots_embedding

__all__ = [
    "VERNACULAR_CONFIG",
    "VernacularConfig",
    "app",
    "search_vernacular",
    "shared_lifespan",
    "ulster_scots_embedding_app",
    "vernacular_ulster_scots_embedding",
]
