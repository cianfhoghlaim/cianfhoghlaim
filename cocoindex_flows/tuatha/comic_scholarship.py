"""CocoIndex 1.4 App: media.comic_scholarship — Comic Scholarship & Tuatha MMO LanceDB indexer.

Enforces `provenance.shippable is False` (`provenance_shippable is False`) so
copyrighted pixels or shippable assets are never written to LanceDB.
Mounts `media.comic_scholarship_captures` with hybrid vector + FTS indices and
hydrates from DuckLake comic scholarship tables.
"""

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

LANCEDB_TABLE = "media.comic_scholarship_captures"
DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.media.comic_scholarship_captures",
    "media_comics.comic_captures",
)


@dataclass
class ComicScholarshipRow:
    __coco_memo_type_id__ = "cianfhoghlaim.media.ComicScholarshipRow/v1"

    capture_id: str
    capture_sha256: str
    reading_session_id: str
    series_slug: str
    series_title: str
    publisher: str
    penciler: str
    colorist: str
    dominant_hex_json: str
    record_json: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def validate_capture_for_embedding(record: dict[str, Any]) -> bool:
    """Return True iff the record satisfies the strict `shippable = False` invariant."""
    if "provenance" in record and isinstance(record["provenance"], dict):
        if record["provenance"].get("shippable") is not False:
            return False
    elif record.get("provenance_shippable") is not False:
        return False

    return all(
        forbidden not in record
        for forbidden in ("image_bytes", "raw_png", "image_b64", "panel_pixels", "thumb_blob")
    )


def build_scholarship_embedding_text(record: dict[str, Any]) -> str:
    """Build deterministic multi-facet text payload for shared `EMBEDDER` (`google/embeddinggemma-2`, 768-d)."""
    payload = {
        "series_title": record.get("series_title"),
        "story_arc": record.get("story_arc"),
        "publisher": record.get("publisher"),
        "creators": {
            "writer": record.get("writer"),
            "penciler": record.get("penciler"),
            "inker": record.get("inker"),
            "colorist": record.get("colorist"),
        },
        "art_and_color": {
            "page_format": record.get("page_format"),
            "line_and_inking_style": record.get("line_and_inking_style"),
            "lighting_and_color_mood": record.get("lighting_and_color_mood"),
            "dominant_hex": record.get("dominant_hex_json"),
            "contrast_strategy": record.get("contrast_strategy"),
            "palette_art_note": record.get("palette_art_note"),
        },
        "narrative_and_mythology": record.get("narrative_and_mythology_notes"),
        "comparative_study": {
            "theme": record.get("comparative_theme"),
            "cultural_context": record.get("comparative_cultural_context"),
            "genre": record.get("comparative_genre"),
        },
        "tuatha_mmo_design_notes": record.get("tuatha_mmo_design_notes"),
    }
    return json.dumps(payload, sort_keys=True)


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_comic_capture(
        capture_row: dict[str, Any],
        target_table: Any,
    ) -> bool:
        if not validate_capture_for_embedding(capture_row):
            logger.warning(
                "media_intel_shippable_violation: Dropping comic capture %s.",
                capture_row.get("capture_id", "<unknown>"),
            )
            return False
        capture_id = str(
            capture_row.get("capture_id")
            or capture_row.get("capture_sha256")
            or capture_row.get("series_slug", "")
        )
        if not capture_id:
            return False
        text_to_embed = build_scholarship_embedding_text(capture_row)
        vec = await coco.use_context(EMBEDDER).embed(text_to_embed, prompt_name="Document")
        target_table.declare_row(
            row=ComicScholarshipRow(
                capture_id=capture_id,
                capture_sha256=str(capture_row.get("capture_sha256", "")),
                reading_session_id=str(capture_row.get("reading_session_id", "")),
                series_slug=str(capture_row.get("series_slug", "")),
                series_title=str(capture_row.get("series_title", "")),
                publisher=str(capture_row.get("publisher", "")),
                penciler=str(capture_row.get("penciler", "")),
                colorist=str(capture_row.get("colorist", "")),
                dominant_hex_json=str(capture_row.get("dominant_hex_json", "[]")),
                record_json=json.dumps(capture_row, sort_keys=True),
                embedding=vec,
            )
        )
        return True

    @coco.fn
    async def app_main() -> None:
        target = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                ComicScholarshipRow,
                primary_key=["capture_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="record_json")

        for row in read_ducklake_rows(DUCKLAKE_TABLES):
            await process_comic_capture(row, target)

    app = coco.App(
        coco.AppConfig(name="comic_scholarship_embedding"),
        app_main,
    )
else:
    app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKLAKE_TABLES",
    "LANCEDB_TABLE",
    "ComicScholarshipRow",
    "app",
    "build_scholarship_embedding_text",
    "shared_lifespan",
    "validate_capture_for_embedding",
]
