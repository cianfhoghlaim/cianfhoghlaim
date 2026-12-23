"""Decoding Hidden Heritages (`hiddenheritages.ai`) — CocoIndex 1.4 App."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    coco,
    coco_lancedb,
    shared_lifespan,
)
from .._shared.caighdean_standardize import CaighdeanTransform
from .._shared.ducklake_source import read_ducklake_rows, resolve_stedding_dir

logger = structlog.get_logger(__name__)

HIDDEN_HERITAGES_CHUNKS_TABLE = "cianfhoghlaim.language.hidden_heritages_chunks"

HIDDEN_HERITAGES_DUCKLAKE_TABLES: tuple[str, ...] = (
    "hidden_heritages.tales",
    "cianfhoghlaim.cultural_heritage.hidden_heritages.tales",
    "tales",
)


def resolve_hidden_heritages_duckdb_path() -> Path:
    """Resolve DuckLake / local DuckDB file inside `stedding/lakehouse`."""
    explicit = os.getenv("HIDDEN_HERITAGES_DUCKDB_PATH") or os.getenv("DUCKDB_PATH")
    if explicit:
        return Path(explicit).expanduser().resolve()
    return resolve_stedding_dir() / "lakehouse" / "hidden_heritages.duckdb"


def read_hidden_heritages_tales(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Read ingested Hidden Heritages tales from DuckLake / `stedding/lakehouse`."""
    resolved = db_path if db_path is not None else resolve_hidden_heritages_duckdb_path()
    if db_path is not None and not resolved.exists():
        return []
    return read_ducklake_rows(
        HIDDEN_HERITAGES_DUCKLAKE_TABLES,
        db_path=resolved if resolved.exists() else None,
    )


@dataclass
class HiddenHeritagesChunk:
    """One embedded chunk of a Hidden Heritages (`ga` CBE / `gd` SSS) manuscript tale."""

    __coco_memo_type_id__ = "cianfhoghlaim.cultural_heritage.HiddenHeritagesChunk/v1"

    chunk_id: str
    tale_id: str
    collection: str
    language: str
    title: str
    atu_number: str
    collector: str
    informant: str
    townland: str
    county: str
    country: str
    diplomatic_text: str
    standardized_text: str
    image_url: str
    source_url: str
    htr_confidence: float
    embedding: Annotated[NDArray[Any], EMBEDDER]


_CAIGHDEAN = CaighdeanTransform(language="ga")


def build_chunk_payload(row: dict[str, Any]) -> dict[str, Any]:
    """Normalize a raw DuckLake `hidden_heritages.tales` row prior to embedding."""
    tale_id = str(row.get("tale_id") or "unknown")
    lang = str(row.get("language") or "ga")
    diplomatic = str(row.get("transcription") or row.get("diplomatic_text") or "")
    standardized = str(row.get("standardized_transcription") or "")
    if not standardized and diplomatic:
        standardized = (
            _CAIGHDEAN.transform(diplomatic).transformed if lang == "ga" else diplomatic
        )
    return {
        "chunk_id": f"hidden_heritages:{tale_id}",
        "tale_id": tale_id,
        "collection": str(row.get("collection") or "CBE"),
        "language": lang,
        "title": str(row.get("title") or ""),
        "atu_number": str(row.get("atu_number") or ""),
        "collector": str(row.get("collector") or ""),
        "informant": str(row.get("informant") or ""),
        "townland": str(row.get("townland") or ""),
        "county": str(row.get("county") or ""),
        "country": str(row.get("country") or ""),
        "diplomatic_text": diplomatic,
        "standardized_text": standardized,
        "image_url": str(row.get("image_url") or ""),
        "source_url": str(row.get("source_url") or ""),
        "htr_confidence": float(row.get("htr_confidence") or 0.0),
    }


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_hidden_heritages_tale(
        row: dict[str, Any],
        target: Any | None = None,
    ) -> HiddenHeritagesChunk | None:
        if not row:
            return None
        payload = build_chunk_payload(row)
        embed_input = (
            f"{payload['title']} [{payload['atu_number']}] "
            f"{payload['standardized_text'] or payload['diplomatic_text']}"
        ).strip()
        embedder = coco.use_context(EMBEDDER)
        vector = await embedder.embed(embed_input, prompt_name="Document")
        chunk = HiddenHeritagesChunk(**payload, embedding=vector)
        if target is not None:
            target.declare_row(row=chunk)
        return chunk

    @coco.fn
    async def hidden_heritages_embedding_app_main() -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=HIDDEN_HERITAGES_CHUNKS_TABLE,
            table_schema=await coco_lancedb.TableSchema.from_class(
                HiddenHeritagesChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="standardized_text")

        for row in read_hidden_heritages_tales():
            await process_hidden_heritages_tale(row, target)

    app = coco.App(
        coco.AppConfig(name="hidden_heritages_embedding"),
        hidden_heritages_embedding_app_main,
    )
    hidden_heritages_embedding_app = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    hidden_heritages_embedding_app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "HIDDEN_HERITAGES_CHUNKS_TABLE",
    "HIDDEN_HERITAGES_DUCKLAKE_TABLES",
    "HiddenHeritagesChunk",
    "app",
    "build_chunk_payload",
    "hidden_heritages_embedding_app",
    "read_hidden_heritages_tales",
    "resolve_hidden_heritages_duckdb_path",
    "shared_lifespan",
]
