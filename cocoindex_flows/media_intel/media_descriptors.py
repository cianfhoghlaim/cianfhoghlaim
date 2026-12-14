"""media_intel CocoIndex v1 App: media_descriptors.

The primary storage surface for the 7-axis MediaDescriptor
records emitted by the 5 per-medium BAML extractor functions
in `baml_src/media/`. Mounts the `media_descriptors_lance`
LanceDB table. R1-R4 conformant per the
`dagster-5-layer-component-architecture` spec.

Reference: openspec/changes/2026-08-23-tuatha-media-intel-gameplay-capture-research-v1/
            design.md § 1 (the 7-axis descriptor schema)
            spec.md § media-intel-corpus Requirement 2
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from numpy.typing import NDArray

from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan

TABLE_NAME = "media_descriptors_lance"


@dataclass
class MediaDescriptorRecord:
    __coco_memo_type_id__ = "cianfhoghlaim.media_intel.MediaDescriptorRecord/v1"

    work: str
    medium: str
    language: str
    source_url: str
    source_timestamp: str
    power_event_json: str
    visual_grammar_json: str
    palette_json: str
    vfx_vocabulary_json: str
    narrative_beat_json: str
    transferability_json: str
    provenance_json: str
    acquisition_id: str
    firecrawl_plan: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


@coco.fn
async def app_main() -> None:
    """Mount the 7-axis MediaDescriptor LanceDB table and indexes."""
    table = await lancedb.mount_table_target(
        LANCE_DB,
        TABLE_NAME,
        await lancedb.TableSchema.from_class(
            MediaDescriptorRecord, primary_key=["acquisition_id"]
        ),
    )
    table.declare_vector_index(
        column="embedding",
        metric="cosine",
        index_type="hnsw_pq",
    )
    table.declare_fts_index(column="work")


media_descriptors = coco.App(
    coco.AppConfig(name="media_descriptors"),
    app_main,
)
app = media_descriptors

__all__ = [
    "TABLE_NAME",
    "MediaDescriptorRecord",
    "app",
    "app_main",
    "media_descriptors",
    "shared_lifespan",
]
