"""CocoIndex 1.4 App: media.wheel_of_time — per-chapter WoT power schemas."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Annotated, Any

from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared.ducklake_source import read_ducklake_rows

logger = logging.getLogger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

TABLE_NAME = "media.wheel_of_time_chapters"
DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.media.wheel_of_time_chapters",
    "media_text.wheel_of_time_chapters",
)


@dataclass
class WotChapterRow:
    __coco_memo_type_id__ = "cianfhoghlaim.media.WotChapterRow/v1"

    book_index: int
    chapter_number: int
    chapter_json: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_wot_chapter(
        chapter_dict: dict[str, Any],
        table: Any,
    ) -> None:
        prov = chapter_dict.get("provenance", {})
        if isinstance(prov, dict) and prov.get("shippable") is not False:
            logger.warning(
                "media_intel_shippable_violation: Dropping WoT chapter %s-%s.",
                chapter_dict.get("book_index"),
                chapter_dict.get("chapter_number"),
            )
            return
        book_index = int(chapter_dict.get("book_index", 0) or 0)
        chapter_number = int(chapter_dict.get("chapter_number", 0) or 0)
        text_to_embed = json.dumps(
            {
                "summary": chapter_dict.get("summary"),
                "power_events": chapter_dict.get("power_events"),
                "characters": chapter_dict.get("characters"),
            },
            sort_keys=True,
        )
        embedding = await coco.use_context(EMBEDDER).embed(
            text_to_embed,
            prompt_name="Document",
        )
        table.declare_row(
            row=WotChapterRow(
                book_index=book_index,
                chapter_number=chapter_number,
                chapter_json=json.dumps(chapter_dict, sort_keys=True),
                embedding=embedding,
            )
        )

    @coco.fn
    async def app_main() -> None:
        table = await lancedb.mount_table_target(
            LANCE_DB,
            TABLE_NAME,
            await lancedb.TableSchema.from_class(
                WotChapterRow,
                primary_key=["book_index", "chapter_number"],
            ),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="chapter_json")

        for row in read_ducklake_rows(DUCKLAKE_TABLES):
            await process_wot_chapter(row, table)

    embed_wot_chapter = process_wot_chapter
    app = coco.App(
        coco.AppConfig(name="wheel_of_time_embedding"),
        app_main,
    )
else:
    embed_wot_chapter = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKLAKE_TABLES",
    "TABLE_NAME",
    "WotChapterRow",
    "app",
    "embed_wot_chapter",
    "shared_lifespan",
]
