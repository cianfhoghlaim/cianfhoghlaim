"""CocoIndex 1.4 App handle for `ni_irish` vernacular (`languages.vernacular_factory`)."""
# not-a-flow: factory re-export from languages.vernacular_factory

from __future__ import annotations

__canonical_module__ = "cocoindex_flows.languages.vernacular_factory"

from .vernacular_factory import (
    VERNACULAR_CONFIG,
    VernacularConfig,
    search_vernacular,
    shared_lifespan,
    vernacular_ni_irish_embedding,
)

ni_irish_embedding_app = vernacular_ni_irish_embedding
app = vernacular_ni_irish_embedding

__all__ = [
    "VERNACULAR_CONFIG",
    "VernacularConfig",
    "app",
    "ni_irish_embedding_app",
    "search_vernacular",
    "shared_lifespan",
    "vernacular_ni_irish_embedding",
]
