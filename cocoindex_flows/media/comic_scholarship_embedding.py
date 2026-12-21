"""CocoIndex v1 App: comic_scholarship_embedding — Comic Scholarship & Tuatha MMO LanceDB indexer.

Conforms strictly to R1-R4 rules for CocoIndex v1 Apps:
  - R1: imports `shared_lifespan`, `EMBEDDER`, and `LANCE_DB` from `.._shared._lifespan`
  - R2: declares zero new `ContextKey` instances
  - R3: declares `app = coco.App(coco.AppConfig(name="comic_scholarship_embedding", ...))` at module scope
  - R4: uses `@coco.fn` processors

Enforces `provenance.shippable is False` (`provenance_shippable is False`) so
copyrighted pixels or shippable assets are never written to LanceDB.
Hydrates two LanceDB tables:
  1. `media.comic_scholarship_captures` — standalone comic study, creator style,
     colorist palette, narrative/mythology, and series discovery index.
  2. `media.media_power_descriptors` — cross-media Tuatha MMO 7-axis design
     pattern table shared with Hades, Avatar, X-Men, and Wheel of Time.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from .._shared._lifespan import (
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)

logger = logging.getLogger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]

    COCOINDEX_AVAILABLE = True
except ImportError as e:
    logger.warning("cocoindex_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]


def validate_capture_for_embedding(record: dict[str, Any]) -> bool:
    """Return True iff the record satisfies the strict `shippable = False` invariant."""
    if "provenance" in record and isinstance(record["provenance"], dict):
        if record["provenance"].get("shippable") is not False:
            return False
    elif record.get("provenance_shippable") is not False:
        return False

    for forbidden in ("image_bytes", "raw_png", "image_b64", "panel_pixels"):
        if forbidden in record:
            return False
    return True


def build_scholarship_embedding_text(record: dict[str, Any]) -> str:
    """Build deterministic multi-facet text payload for shared EMBEDDER (`google/embeddinggemma-2`, 768-d) embedding."""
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
    # R4: @coco.fn decorated embedding processor
    @coco.fn
    async def embed_comic_capture_study(
        capture_row: dict[str, Any] | None = None,
        tuatha_descriptor: dict[str, Any] | None = None,
    ) -> bool:
        """Embed a ComicCaptureRow into `media.comic_scholarship_captures` and optionally `media.media_power_descriptors`."""
        if capture_row is None:
            return False
        if not validate_capture_for_embedding(capture_row):
            logger.warning(
                "media_intel_shippable_violation: Dropping comic capture %s (shippable must be False).",
                capture_row.get("capture_id", "<unknown>"),
            )
            return False

        embedder = coco.use_context(EMBEDDER)
        db = coco.use_context(LANCE_DB)

        text_to_embed = build_scholarship_embedding_text(capture_row)
        vector = await embedder.embed(text_to_embed)

        captures_table = await db.open_table(
            "media.comic_scholarship_captures",
            create_if_not_exists=True,
        )
        await captures_table.add(
            [
                {
                    "capture_sha256": str(capture_row.get("capture_sha256", "")),
                    "capture_id": str(capture_row.get("capture_id", "")),
                    "reading_session_id": str(capture_row.get("reading_session_id", "")),
                    "series_slug": str(capture_row.get("series_slug", "")),
                    "series_title": str(capture_row.get("series_title", "")),
                    "publisher": str(capture_row.get("publisher", "")),
                    "penciler": str(capture_row.get("penciler", "")),
                    "colorist": str(capture_row.get("colorist", "")),
                    "dominant_hex_json": str(capture_row.get("dominant_hex_json", "[]")),
                    "record_json": json.dumps(capture_row, sort_keys=True),
                    "embedding": vector,
                }
            ],
            mode="append",
        )

        if tuatha_descriptor is not None:
            if not validate_capture_for_embedding(tuatha_descriptor):
                logger.warning(
                    "media_intel_shippable_violation: Dropping Tuatha comic descriptor %s.",
                    tuatha_descriptor.get("descriptor_id", "<unknown>"),
                )
            else:
                power_table = await db.open_table(
                    "media.media_power_descriptors",
                    create_if_not_exists=True,
                )
                power_vec = await embedder.embed(json.dumps(tuatha_descriptor, sort_keys=True))
                media_key = str(
                    tuatha_descriptor.get("descriptor_id")
                    or capture_row.get("capture_id")
                    or capture_row.get("series_slug", "comic_capture")
                )
                prov = tuatha_descriptor.get("provenance") if isinstance(tuatha_descriptor, dict) else {}
                basis = (
                    str(prov.get("irish_copyright_basis", "SI_567_2021_Reg4_TDM_NonExpressive"))
                    if isinstance(prov, dict)
                    else "SI_567_2021_Reg4_TDM_NonExpressive"
                )
                power_payload = {
                    "media_class": "comic",
                    "media_key": media_key,
                    "descriptor_json": json.dumps(tuatha_descriptor, sort_keys=True),
                    "irish_copyright_basis": basis,
                    "shippable": False,
                    "embedding": power_vec,
                }
                if hasattr(power_table, "merge_insert"):
                    await (
                        power_table.merge_insert(["media_class", "media_key"])
                        .when_matched_update_all()
                        .when_not_matched_insert_all()
                        .execute([power_payload])
                    )
                else:
                    await power_table.add([power_payload], mode="overwrite")
        return True

    # R3: module-scope App declaration (CocoIndex 1.3.1+ signature)
    app = coco.App(
        coco.AppConfig(name="comic_scholarship_embedding"),
        embed_comic_capture_study,
    )
else:
    app = None  # type: ignore[assignment]

__all__ = [
    "app",
    "build_scholarship_embedding_text",
    "shared_lifespan",
    "validate_capture_for_embedding",
]
