"""Universal Dependencies Celtic Treebanks — CocoIndex 1.4 App."""

from __future__ import annotations

from dataclasses import dataclass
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
from .._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

TABLE_NAME = "cianfhoghlaim.language.ud_celtic_chunks"

UD_CELTIC_TREEBANKS = {
    "UD_Irish-IDT": {"language": "ga", "variety": "standard"},
    "UD_Irish-Cadhan": {"language": "ga", "variety": "historical"},
    "UD_Irish-TwittIrish": {"language": "ga", "variety": "twitter"},
    "UD_Scottish_Gaelic-ARCOSG": {"language": "gd", "variety": "standard"},
    "UD_Welsh-CCG": {"language": "cy", "variety": "standard"},
    "UD_Breton-KEB": {"language": "br", "variety": "standard"},
    "UD_Manx-Cadhan": {"language": "gv", "variety": "standard"},
    "UD_Old_Irish-DipSGG": {"language": "sga", "variety": "st_gall"},
    "UD_Old_Irish-DipWBG": {"language": "sga", "variety": "wuerzburg"},
    "UD_Middle_Irish-CritMITB": {"language": "mga", "variety": "critical"},
    "UD_Middle_Irish-DipMITB": {"language": "mga", "variety": "diplomatic"},
    "UD_Archaic_Irish-OGAM": {"language": "pgl", "variety": "ogham"},
}

UD_CELTIC_DUCKLAKE_TABLES = {
    "sentences": (
        "cianfhoghlaim.celtic.ud_celtic.sentences",
        "universal_dependencies.sentences",
    ),
    "tokens": (
        "cianfhoghlaim.celtic.ud_celtic.tokens",
        "universal_dependencies.tokens",
    ),
}


@dataclass
class UDCelticChunk:
    """One chunked + embedded UD Celtic sentence."""

    __coco_memo_type_id__ = "cianfhoghlaim.languages.UDCelticChunk/v1"

    chunk_id: str
    sent_id: str
    treebank: str
    language: str
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_ud_sentence(
        row: dict[str, Any],
        target: Any | None = None,
    ) -> UDCelticChunk | None:
        if not row:
            return None
        sent_id = str(row.get("sent_id", ""))
        treebank = str(row.get("treebank", ""))
        text = str(row.get("text", ""))
        if not text.strip():
            return None
        embedder = coco.use_context(EMBEDDER)
        vector = await embedder.embed(text, prompt_name="Document")
        chunk = UDCelticChunk(
            chunk_id=f"ud_celtic:{sent_id}",
            sent_id=sent_id,
            treebank=treebank,
            language=UD_CELTIC_TREEBANKS.get(treebank, {}).get("language", "ga"),
            text=text,
            embedding=vector,
        )
        if target is not None:
            target.declare_row(row=chunk)
        return chunk

    @coco.fn
    async def app_main() -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=TABLE_NAME,
            table_schema=await coco_lancedb.TableSchema.from_class(
                UDCelticChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        for row in read_ducklake_rows(UD_CELTIC_DUCKLAKE_TABLES["sentences"]):
            await process_ud_sentence(row, target)

    app = coco.App(
        coco.AppConfig(name="UDCelticEmbeddingApp"),
        app_main,
    )
    UDCelticEmbeddingApp = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    UDCelticEmbeddingApp = None  # type: ignore[assignment]


async def mount_ud_celtic_chunks_table() -> Any:
    if not COCOINDEX_AVAILABLE:
        return None
    return await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            UDCelticChunk,
            primary_key=["chunk_id"],
        ),
    )


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "TABLE_NAME",
    "UD_CELTIC_DUCKLAKE_TABLES",
    "UD_CELTIC_TREEBANKS",
    "UDCelticChunk",
    "UDCelticEmbeddingApp",
    "app",
    "mount_ud_celtic_chunks_table",
    "process_ud_sentence",
    "shared_lifespan",
]
