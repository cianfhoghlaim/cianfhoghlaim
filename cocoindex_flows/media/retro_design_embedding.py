"""CocoIndex v1.3 App: retro_design_embedding — the retro gameplay pattern catalog.

Per the 2026-10-03-cocoindex-retro-gameplay-v1 saga change and Republic of
Ireland CRRA 2000 / S.I. No. 567/2021 Regulation 4 compliance:

1. Receives `RetroGameplayPattern` description-only records.
2. Strictly enforces `shippable is False` and zero `thumb_blob` pixel storage.
3. Embeds `design_notes` + `game_id` + `scene_id` via the shared embedder.
4. Upserts into LanceDB `cianfhoghlaim.media.retro_design_patterns` keyed by
   primary key `(platform, game_id, scene_id)`.
5. Imports cleanly whether `cocoindex` is absent or v1.3 is installed.
"""
from __future__ import annotations

import datetime
import hashlib
import os
import pathlib
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated, Any

import structlog

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]

    COCOINDEX_AVAILABLE = True
except ImportError as e:
    logger.warning("cocoindex_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

from .._shared._lifespan import (  # noqa: E402
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
    shared_lifespan_ctx,
)

LANCEDB_TABLE = "cianfhoghlaim.media.retro_design_patterns"
PRIMARY_KEY_COLUMNS: tuple[str, str, str] = ("platform", "game_id", "scene_id")

RETRO_SCREENSHOTS_ROOT: pathlib.Path = pathlib.Path(
    os.environ.get(
        "BI_EP_RETRO_SCREENSHOTS_ROOT",
        pathlib.Path.cwd() / "stedding" / "ingest_queue" / "retro",
    )
)


@dataclass(frozen=True)
class RetroPatternRow:
    pattern_id: str
    game_id: str
    scene_id: str
    platform: str
    genre: str
    title: str
    design_notes: str
    palette_dominant_hex: list[str]
    palette_accent_hex: list[str]
    palette_emissive_hex: list[str]
    power_events_json: str
    visual_grammar_json: str
    source_rom_sha256: str
    source_screenshot_sha256: str
    source_save_state_path: str
    source_macro_script: str
    source_captured_at: str
    ingested_at: str
    irish_copyright_basis: str
    shippable: bool
    embedding: Annotated[Any, EMBEDDER]

    def __post_init__(self) -> None:
        if self.shippable is not False:
            raise ValueError(
                f"RetroPatternRow ({self.game_id}/{self.scene_id}) must have shippable=False"
            )


def _pattern_id(platform: str, game_id: str, scene_id: str, screenshot_sha256: str) -> str:
    """Deterministic ID for a pattern record."""
    h = hashlib.sha256()
    h.update(f"{platform}|{game_id}|{scene_id}|{screenshot_sha256}".encode())
    return h.hexdigest()[:16]


def _build_embedding_text(row: RetroPatternRow) -> str:
    """Build the embedding text from the structured pattern fields."""
    parts = [
        f"{row.platform} game {row.game_id} scene {row.scene_id}",
        row.title,
        row.genre,
        row.design_notes,
        " ".join(row.palette_dominant_hex),
        " ".join(row.palette_accent_hex),
    ]
    return " | ".join(p for p in parts if p)


async def ingest_retro_pattern(
    *,
    platform: str,
    game_id: str,
    scene_id: str,
    title: str,
    genre: str,
    design_notes: str,
    palette_dominant_hex: list[str],
    palette_accent_hex: list[str],
    palette_emissive_hex: list[str],
    power_events_json: str,
    visual_grammar_json: str,
    source_rom_sha256: str,
    source_screenshot_sha256: str,
    source_save_state_path: str = "",
    source_macro_script: str = "",
    source_captured_at: str = "",
    shippable: bool = False,
    irish_copyright_basis: str = "SI_567_2021_Reg4_TDM_NonExpressive",
    db_conn: Any | None = None,
    embedder_instance: Any | None = None,
) -> RetroPatternRow:
    """Validate `shippable is False`, embed, and upsert by `(platform, game_id, scene_id)`."""
    if shippable is not False:
        raise ValueError("retro_design_embedding: shippable must be strictly False")

    pattern_id = _pattern_id(platform, game_id, scene_id, source_screenshot_sha256)
    base_row = RetroPatternRow(
        pattern_id=pattern_id,
        game_id=game_id,
        scene_id=scene_id,
        platform=platform,
        genre=genre,
        title=title,
        design_notes=design_notes,
        palette_dominant_hex=palette_dominant_hex,
        palette_accent_hex=palette_accent_hex,
        palette_emissive_hex=palette_emissive_hex,
        power_events_json=power_events_json,
        visual_grammar_json=visual_grammar_json,
        source_rom_sha256=source_rom_sha256,
        source_screenshot_sha256=source_screenshot_sha256,
        source_save_state_path=source_save_state_path,
        source_macro_script=source_macro_script,
        source_captured_at=source_captured_at,
        ingested_at=datetime.datetime.now(datetime.UTC).isoformat(),
        irish_copyright_basis=irish_copyright_basis,
        shippable=False,
        embedding=[],
    )

    resolved_embedder = embedder_instance
    if resolved_embedder is None and COCOINDEX_AVAILABLE and coco is not None:
        resolved_embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]

    vec = (
        await resolved_embedder.embed(_build_embedding_text(base_row))
        if resolved_embedder is not None
        else []
    )
    final_row = RetroPatternRow(**{**base_row.__dict__, "embedding": vec})

    resolved_db = db_conn
    if resolved_db is None and COCOINDEX_AVAILABLE and coco is not None:
        resolved_db = coco.use_context(LANCE_DB)  # type: ignore[arg-type]

    if resolved_db is not None:
        table = await resolved_db.open_table(LANCEDB_TABLE, create_if_not_exists=True)
        payload = dict(final_row.__dict__)
        if hasattr(table, "merge_insert"):
            await (
                table.merge_insert(list(PRIMARY_KEY_COLUMNS))
                .when_matched_update_all()
                .when_not_matched_insert_all()
                .execute([payload])
            )
        else:
            await table.add([payload], mode="overwrite")

    return final_row


def _make_app() -> Any:
    if not COCOINDEX_AVAILABLE or coco is None or lancedb is None:
        return None

    @coco.fn
    async def retro_design_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                RetroPatternRow,
                primary_key=list(PRIMARY_KEY_COLUMNS),
            ),
        )
        target_table.declare_vector_index(column="embedding")

    return coco.App(
        coco.AppConfig(name="cianfhoghlaim_media_retro_design_embedding"),
        retro_design_app_main,
    )


retro_design_app = _make_app()
app = retro_design_app

__all__ = [
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE",
    "PRIMARY_KEY_COLUMNS",
    "RETRO_SCREENSHOTS_ROOT",
    "RetroPatternRow",
    "app",
    "ingest_retro_pattern",
    "retro_design_app",
    "shared_lifespan",
]
