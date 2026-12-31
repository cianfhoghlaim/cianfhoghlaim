"""CocoIndex 1.4 App: media.descriptors — 7-axis MediaDescriptor LanceDB flow.

Reads Pydantic v2-extracted 7-axis MediaDescriptor rows from DuckLake
(`tuatha_curriculum_media_bridge.tuatha_media_syllabus_alignments` / `cianfhoghlaim.media.descriptors`),
embeds their non-expressive visual grammar via `EMBEDDER` (`google/embeddinggemma-2`, 768-d),
and mounts `media_descriptors_lance` with hybrid vector + FTS indices.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from numpy.typing import NDArray

from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan
from .._shared.ducklake_source import read_ducklake_rows

TABLE_NAME = "media_descriptors_lance"
DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.media.descriptors",
    "tuatha_curriculum_media_bridge.tuatha_media_syllabus_alignments",
)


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


@coco.fn(memo=True)
async def process_descriptor_row(
    row: dict[str, Any],
    table: lancedb.TableTarget[MediaDescriptorRecord],
) -> None:
    acquisition_id = str(row.get("acquisition_id") or row.get("alignment_id") or row.get("id") or "")
    if not acquisition_id:
        return
    work = str(row.get("work") or row.get("media_title") or "unknown")
    medium = str(row.get("medium") or row.get("media_class") or "prose")
    text_blob = json.dumps(
        {
            "work": work,
            "medium": medium,
            "power_event": row.get("power_event_json") or row.get("power_event", ""),
            "visual_grammar": row.get("visual_grammar_json") or row.get("visual_grammar", ""),
            "palette": row.get("palette_json") or row.get("palette", ""),
            "narrative_beat": row.get("narrative_beat_json") or row.get("syllabus_alignment", ""),
        },
        sort_keys=True,
    )
    vec = await coco.use_context(EMBEDDER).embed(text_blob, prompt_name="Document")
    table.declare_row(
        row=MediaDescriptorRecord(
            work=work,
            medium=medium,
            language=str(row.get("language") or "en"),
            source_url=str(row.get("source_url") or ""),
            source_timestamp=str(row.get("source_timestamp") or ""),
            power_event_json=str(row.get("power_event_json") or "{}"),
            visual_grammar_json=str(row.get("visual_grammar_json") or "{}"),
            palette_json=str(row.get("palette_json") or "{}"),
            vfx_vocabulary_json=str(row.get("vfx_vocabulary_json") or "{}"),
            narrative_beat_json=str(row.get("narrative_beat_json") or "{}"),
            transferability_json=str(row.get("transferability_json") or "{}"),
            provenance_json=str(row.get("provenance_json") or '{"shippable": false}'),
            acquisition_id=acquisition_id,
            firecrawl_plan=str(row.get("firecrawl_plan") or "crawl4ai_local"),
            embedding=vec,
        )
    )


@coco.fn
async def app_main() -> None:
    """Mount the 7-axis MediaDescriptor LanceDB table and hydrate from DuckLake."""
    table = await lancedb.mount_table_target(
        LANCE_DB,
        TABLE_NAME,
        await lancedb.TableSchema.from_class(
            MediaDescriptorRecord,
            primary_key=["acquisition_id"],
        ),
    )
    table.declare_vector_index(column="embedding", metric="cosine", index_type="hnsw_pq")
    table.declare_fts_index(column="work")

    for row in read_ducklake_rows(DUCKLAKE_TABLES):
        await process_descriptor_row(row, table)


media_descriptors_app = coco.App(
    coco.AppConfig(name="media_descriptors"),
    app_main,
)
media_descriptors = media_descriptors_app
app = media_descriptors_app

__all__ = [
    "DUCKLAKE_TABLES",
    "TABLE_NAME",
    "MediaDescriptorRecord",
    "app",
    "app_main",
    "media_descriptors",
    "media_descriptors_app",
    "process_descriptor_row",
    "shared_lifespan",
]
