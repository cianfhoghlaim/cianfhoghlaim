"""CocoIndex 1.4 App: media.cross_medium_compare — 5-medium visual grammar consistency index."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from numpy.typing import NDArray

from .._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan
from .._shared.ducklake_source import read_ducklake_rows

TABLE_NAME = "media_descriptors_cross_medium_lance"
DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.media.cross_medium_consistency",
    "tuatha_curriculum_media_bridge.cross_medium_consistency",
)


@dataclass
class CrossMediumRecord:
    __coco_memo_type_id__ = "cianfhoghlaim.media_intel.CrossMediumRecord/v1"

    element: str
    comic_similarity: float
    prose_similarity: float
    animation_similarity: float
    game_similarity: float
    official_similarity: float
    total_consistency: float
    descriptor_count: int
    summary_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


@coco.fn(memo=True)
async def process_cross_medium_row(
    row: dict[str, Any],
    table: lancedb.TableTarget[CrossMediumRecord],
) -> None:
    element = str(row.get("element") or "").strip().lower()
    if not element:
        return
    summary = str(
        row.get("summary_text")
        or (
            f"Element {element}: comic={row.get('comic_similarity', 0.0)}, "
            f"prose={row.get('prose_similarity', 0.0)}, "
            f"animation={row.get('animation_similarity', 0.0)}, "
            f"game={row.get('game_similarity', 0.0)}, "
            f"consistency={row.get('total_consistency', 0.0)}"
        )
    )
    vec = await coco.use_context(EMBEDDER).embed(summary, prompt_name="Document")
    table.declare_row(
        row=CrossMediumRecord(
            element=element,
            comic_similarity=float(row.get("comic_similarity", 0.0) or 0.0),
            prose_similarity=float(row.get("prose_similarity", 0.0) or 0.0),
            animation_similarity=float(row.get("animation_similarity", 0.0) or 0.0),
            game_similarity=float(row.get("game_similarity", 0.0) or 0.0),
            official_similarity=float(row.get("official_similarity", 0.0) or 0.0),
            total_consistency=float(row.get("total_consistency", 0.0) or 0.0),
            descriptor_count=int(row.get("descriptor_count", 0) or 0),
            summary_text=summary,
            embedding=vec,
        )
    )


@coco.fn
async def app_main() -> None:
    """Mount the cross-medium consistency LanceDB table with vector + FTS indices."""
    table = await lancedb.mount_table_target(
        LANCE_DB,
        TABLE_NAME,
        await lancedb.TableSchema.from_class(
            CrossMediumRecord,
            primary_key=["element"],
        ),
    )
    table.declare_vector_index(column="embedding", metric="cosine", index_type="hnsw_pq")
    table.declare_fts_index(column="summary_text")

    for row in read_ducklake_rows(DUCKLAKE_TABLES):
        await process_cross_medium_row(row, table)


cross_medium_compare_app = coco.App(
    coco.AppConfig(name="cross_medium_compare"),
    app_main,
)
cross_medium_compare = cross_medium_compare_app
app = cross_medium_compare_app

__all__ = [
    "DUCKLAKE_TABLES",
    "TABLE_NAME",
    "CrossMediumRecord",
    "app",
    "app_main",
    "cross_medium_compare",
    "cross_medium_compare_app",
    "process_cross_medium_row",
    "shared_lifespan",
]
