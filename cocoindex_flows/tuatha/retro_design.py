"""CocoIndex 1.4 App: media.retro_design — retro gameplay design pattern catalog.

Enforces CRRA 2000 / S.I. No. 567/2021 Regulation 4 (`shippable is False`, zero `thumb_blob`).
Mounts `cianfhoghlaim.media.retro_design_patterns` with hybrid vector + FTS indices.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

LANCEDB_TABLE = "cianfhoghlaim.media.retro_design_patterns"
PRIMARY_KEY_COLUMNS: tuple[str, str, str] = ("platform", "game_id", "scene_id")
DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.media.retro_design_patterns",
    "media_games.retro_design_patterns",
)

RETRO_SCREENSHOTS_ROOT: pathlib.Path = pathlib.Path(
    os.environ.get(
        "BI_EP_RETRO_SCREENSHOTS_ROOT",
        pathlib.Path.cwd() / "stedding" / "ingest_queue" / "retro",
    )
)


@dataclass(frozen=True)
class RetroPatternRow:
    __coco_memo_type_id__ = "cianfhoghlaim.media.RetroPatternRow/v1"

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
    embedding: Annotated[NDArray[Any], EMBEDDER]

    def __post_init__(self) -> None:
        if self.shippable is not False:
            raise ValueError(
                f"RetroPatternRow ({self.game_id}/{self.scene_id}) must have shippable=False"
            )


def _pattern_id(platform: str, game_id: str, scene_id: str, screenshot_sha256: str) -> str:
    h = hashlib.sha256()
    h.update(f"{platform}|{game_id}|{scene_id}|{screenshot_sha256}".encode())
    return h.hexdigest()[:16]


def _build_embedding_text(row: RetroPatternRow) -> str:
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
        embedding=[],  # type: ignore[arg-type]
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

    @coco.fn(memo=True)
    async def process_retro_row(row: dict[str, Any], target_table: Any) -> None:
        if row.get("shippable", False) is not False:
            return
        platform = str(row.get("platform") or "gba")
        game_id = str(row.get("game_id") or "unknown")
        scene_id = str(row.get("scene_id") or "0")
        sha = str(row.get("source_screenshot_sha256") or "")
        pid = _pattern_id(platform, game_id, scene_id, sha)
        notes = str(row.get("design_notes") or "")
        title = str(row.get("title") or game_id)
        vec = await coco.use_context(EMBEDDER).embed(
            f"{platform} {game_id} {scene_id} | {title} | {notes}",
            prompt_name="Document",
        )
        target_table.declare_row(
            row=RetroPatternRow(
                pattern_id=pid,
                game_id=game_id,
                scene_id=scene_id,
                platform=platform,
                genre=str(row.get("genre") or "rpg"),
                title=title,
                design_notes=notes,
                palette_dominant_hex=list(row.get("palette_dominant_hex") or []),
                palette_accent_hex=list(row.get("palette_accent_hex") or []),
                palette_emissive_hex=list(row.get("palette_emissive_hex") or []),
                power_events_json=str(row.get("power_events_json") or "[]"),
                visual_grammar_json=str(row.get("visual_grammar_json") or "{}"),
                source_rom_sha256=str(row.get("source_rom_sha256") or ""),
                source_screenshot_sha256=sha,
                source_save_state_path=str(row.get("source_save_state_path") or ""),
                source_macro_script=str(row.get("source_macro_script") or ""),
                source_captured_at=str(row.get("source_captured_at") or ""),
                ingested_at=datetime.datetime.now(datetime.UTC).isoformat(),
                irish_copyright_basis="SI_567_2021_Reg4_TDM_NonExpressive",
                shippable=False,
                embedding=vec,
            )
        )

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
        target_table.declare_fts_index(column="design_notes")

        for row in read_ducklake_rows(DUCKLAKE_TABLES):
            await process_retro_row(row, target_table)

    return coco.App(
        coco.AppConfig(name="cianfhoghlaim_media_retro_design_embedding"),
        retro_design_app_main,
    )


retro_design_app = _make_app()
app = retro_design_app

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKLAKE_TABLES",
    "LANCEDB_TABLE",
    "PRIMARY_KEY_COLUMNS",
    "RETRO_SCREENSHOTS_ROOT",
    "RetroPatternRow",
    "app",
    "ingest_retro_pattern",
    "retro_design_app",
    "shared_lifespan",
]
