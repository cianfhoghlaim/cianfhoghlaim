"""CocoIndex 1.4 App: media.power_descriptors — non-shippable cross-media power descriptors.

Enforces Republic of Ireland CRRA 2000 / S.I. No. 567/2021 Regulation 4 compliance:
1. Strictly verifies `provenance.shippable is False` and zero `thumb_blob` fields.
2. Embeds non-expressive design patterns via shared `EMBEDDER` (`google/embeddinggemma-2`, 768-d).
3. Mounts `media.media_power_descriptors` with hybrid vector + FTS indices.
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

LANCEDB_TABLE = "media.media_power_descriptors"
PRIMARY_KEY_COLUMNS: tuple[str, str] = ("media_class", "media_key")
DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.media.power_descriptors",
    "tuatha_curriculum_media_bridge.power_descriptors",
)


@dataclass(frozen=True)
class MediaPowerDescriptorRow:
    """Typed row upserted by primary key `(media_class, media_key)`."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.MediaPowerDescriptorRow/v1"

    media_class: str
    media_key: str
    descriptor_json: str
    irish_copyright_basis: str
    shippable: bool
    embedding: Annotated[NDArray[Any], EMBEDDER]


def validate_power_descriptor_non_shippable(
    descriptor_dict: dict[str, Any],
    media_key: str = "",
) -> dict[str, Any]:
    """Enforce CRRA 2000 / S.I. 567/2021 `shippable is False` & zero pixel fields."""
    if "thumb_blob" in descriptor_dict:
        raise ValueError(
            f"media_intel_pixel_violation: descriptor {media_key!r} contains forbidden 'thumb_blob'"
        )
    prov = descriptor_dict.get("provenance")
    if not isinstance(prov, dict) or prov.get("shippable") is not False:
        raise ValueError(
            f"media_intel_shippable_violation: descriptor {media_key!r} must have "
            f"provenance.shippable === False (got {prov!r})"
        )
    if prov.get("shippable_art_path") is not None:
        raise ValueError(
            f"media_intel_art_path_violation: descriptor {media_key!r} must have "
            "provenance.shippable_art_path === None"
        )
    return prov


def build_power_embedding_text(descriptor_dict: dict[str, Any]) -> str:
    """Serialize non-expressive design-pattern axes for vector embedding."""
    return json.dumps(
        {
            "power_event": descriptor_dict.get("power_event"),
            "visual_grammar": descriptor_dict.get("visual_grammar"),
            "palette": descriptor_dict.get("palette"),
            "progression_stage": descriptor_dict.get("progression_stage"),
            "hickman_data_page": descriptor_dict.get("hickman_data_page"),
            "comparative_lens": descriptor_dict.get("comparative_lens"),
        },
        sort_keys=True,
    )


async def embed_power_descriptor(
    descriptor_dict: dict[str, Any],
    media_class: str,
    media_key: str,
    *,
    db_conn: Any | None = None,
    embedder_instance: Any | None = None,
) -> MediaPowerDescriptorRow:
    """Validate `shippable is False`, embed, and upsert by `(media_class, media_key)`."""
    prov = validate_power_descriptor_non_shippable(descriptor_dict, media_key=media_key)
    text_to_embed = build_power_embedding_text(descriptor_dict)

    resolved_embedder = embedder_instance
    if resolved_embedder is None and COCOINDEX_AVAILABLE and coco is not None:
        resolved_embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]

    embedding = (
        await resolved_embedder.embed(text_to_embed)
        if resolved_embedder is not None
        else []
    )

    row = MediaPowerDescriptorRow(
        media_class=media_class,
        media_key=media_key,
        descriptor_json=json.dumps(descriptor_dict, sort_keys=True),
        irish_copyright_basis=str(
            prov.get("irish_copyright_basis", "SI_567_2021_Reg4_TDM_NonExpressive")
        ),
        shippable=False,
        embedding=embedding,  # type: ignore[arg-type]
    )

    resolved_db = db_conn
    if resolved_db is None and COCOINDEX_AVAILABLE and coco is not None:
        resolved_db = coco.use_context(LANCE_DB)  # type: ignore[arg-type]

    if resolved_db is not None:
        table = await resolved_db.open_table(LANCEDB_TABLE, create_if_not_exists=True)
        payload = {
            "media_class": row.media_class,
            "media_key": row.media_key,
            "descriptor_json": row.descriptor_json,
            "irish_copyright_basis": row.irish_copyright_basis,
            "shippable": False,
            "embedding": row.embedding,
        }
        if hasattr(table, "merge_insert"):
            await (
                table.merge_insert(list(PRIMARY_KEY_COLUMNS))
                .when_matched_update_all()
                .when_not_matched_insert_all()
                .execute([payload])
            )
        else:
            await table.add([payload], mode="overwrite")

    return row


def _make_app() -> Any:
    if not COCOINDEX_AVAILABLE or coco is None or lancedb is None:
        return None

    @coco.fn(memo=True)
    async def process_power_descriptor_row(
        descriptor_dict: dict[str, Any],
        media_class: str,
        media_key: str,
        target_table: Any,
    ) -> None:
        prov = validate_power_descriptor_non_shippable(descriptor_dict, media_key=media_key)
        text_to_embed = build_power_embedding_text(descriptor_dict)
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        vec = await embedder.embed(text_to_embed, prompt_name="Document")
        row = MediaPowerDescriptorRow(
            media_class=media_class,
            media_key=media_key,
            descriptor_json=json.dumps(descriptor_dict, sort_keys=True),
            irish_copyright_basis=str(
                prov.get("irish_copyright_basis", "SI_567_2021_Reg4_TDM_NonExpressive")
            ),
            shippable=False,
            embedding=vec,
        )
        target_table.declare_row(row=row)

    @coco.fn
    async def media_power_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                MediaPowerDescriptorRow,
                primary_key=list(PRIMARY_KEY_COLUMNS),
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="descriptor_json")

        for raw_row in read_ducklake_rows(DUCKLAKE_TABLES):
            m_class = str(raw_row.get("media_class") or "general")
            m_key = str(raw_row.get("media_key") or raw_row.get("id") or "")
            raw_desc = raw_row.get("descriptor_json")
            desc = (
                json.loads(raw_desc)
                if isinstance(raw_desc, str) and raw_desc.startswith("{")
                else raw_row
            )
            if m_key and isinstance(desc, dict):
                await process_power_descriptor_row(desc, m_class, m_key, target_table)

    return coco.App(
        coco.AppConfig(name="media_power_embedding"),
        media_power_app_main,
    )


app = _make_app()

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKLAKE_TABLES",
    "LANCEDB_TABLE",
    "PRIMARY_KEY_COLUMNS",
    "MediaPowerDescriptorRow",
    "app",
    "build_power_embedding_text",
    "embed_power_descriptor",
    "shared_lifespan",
    "validate_power_descriptor_non_shippable",
]
