"""media_intel CocoIndex v1 App: cross_medium_compare.

The multihop search that surfaces the *consistent visual
grammar* across the 5 source classes. The canonical question
the App answers: "which element's visual grammar is most
consistent across WoT prose + ATLA animation + Hickman
comics?"

Reference: openspec/changes/2026-08-23-tuatha-media-intel-gameplay-capture-research-v1/
            design.md § 1 (the 7-axis descriptor schema)
            spec.md § media-intel-corpus Requirement 6
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from numpy.typing import NDArray

from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan

TABLE_NAME = "media_descriptors_cross_medium_lance"


@dataclass
class CrossMediumRecord:
    __coco_memo_type_id__ = "cianfhoghlaim.media_intel.CrossMediumRecord/v1"

    element: str                 # earth | air | water | fire | spirit
    comic_similarity: float      # average similarity across Hickman descriptors
    prose_similarity: float      # average similarity across WoT descriptors
    animation_similarity: float  # average similarity across ATLA descriptors
    game_similarity: float       # average similarity across game descriptors
    official_similarity: float   # average similarity across NCCA + Wikipedia descriptors
    total_consistency: float     # the consistency score (variance across the 5 media classes)
    descriptor_count: int        # the number of descriptors that contributed
    embedding: Annotated[NDArray[Any], EMBEDDER]


@coco.fn
async def app_main() -> None:
    """Mount the cross-medium consistency LanceDB table and vector index."""
    table = await lancedb.mount_table_target(
        LANCE_DB,
        TABLE_NAME,
        await lancedb.TableSchema.from_class(
            CrossMediumRecord, primary_key=["element"]
        ),
    )
    table.declare_vector_index(
        column="embedding",
        metric="cosine",
        index_type="hnsw_pq",
    )


cross_medium_compare = coco.App(
    coco.AppConfig(name="cross_medium_compare"),
    app_main,
)
app = cross_medium_compare

__all__ = [
    "TABLE_NAME",
    "CrossMediumRecord",
    "app",
    "app_main",
    "cross_medium_compare",
    "shared_lifespan",
]
