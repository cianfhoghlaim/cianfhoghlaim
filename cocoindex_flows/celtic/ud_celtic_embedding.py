"""Universal Dependencies Celtic Treebanks — CocoIndex v1 App.

Embeds the 13 UD Celtic treebanks into LanceDB via the shared ``EMBEDDER``.

LanceDB table: ``cianfhoghlaim.language.ud_celtic_chunks``.
Reads from:
- ``cianfhoghlaim.celtic.ud_celtic.sentences``
- ``cianfhoghlaim.celtic.ud_celtic.tokens``
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    coco,
    coco_lancedb,
    shared_lifespan,
)

try:
    from observability.run_lineage import resolve_stedding_root
except ModuleNotFoundError:
    import importlib.util as _ilu
    import sys as _sys
    from pathlib import Path as _Path

    _rl_path = _Path(__file__).resolve().parents[2] / "observability" / "run_lineage.py"
    _spec = _ilu.spec_from_file_location("_root_observability_run_lineage", _rl_path)
    assert _spec is not None and _spec.loader is not None
    _mod = _ilu.module_from_spec(_spec)
    _sys.modules[_spec.name] = _mod
    _spec.loader.exec_module(_mod)
    resolve_stedding_root = _mod.resolve_stedding_root

logger = structlog.get_logger(__name__)

TABLE_NAME = "cianfhoghlaim.language.ud_celtic_chunks"

UD_CELTIC_TREEBANKS = {
    # Modern Irish
    "UD_Irish-IDT": {"language": "ga", "variety": "standard"},
    "UD_Irish-Cadhan": {"language": "ga", "variety": "historical"},
    "UD_Irish-TwittIrish": {"language": "ga", "variety": "twitter"},
    # Scottish Gaelic
    "UD_Scottish_Gaelic-ARCOSG": {"language": "gd", "variety": "standard"},
    # Welsh
    "UD_Welsh-CCG": {"language": "cy", "variety": "standard"},
    # Breton
    "UD_Breton-KEB": {"language": "br", "variety": "standard"},
    # Manx
    "UD_Manx-Cadhan": {"language": "gv", "variety": "standard"},
    # Old Irish
    "UD_Old_Irish-DipSGG": {"language": "sga", "variety": "st_gall"},
    "UD_Old_Irish-DipWBG": {"language": "sga", "variety": "wuerzburg"},
    # Middle Irish
    "UD_Middle_Irish-CritMITB": {"language": "mga", "variety": "critical"},
    "UD_Middle_Irish-DipMITB": {"language": "mga", "variety": "diplomatic"},
    # Archaic Irish
    "UD_Archaic_Irish-OGAM": {"language": "pgl", "variety": "ogham"},
}

UD_CELTIC_DUCKLAKE_TABLES = {
    "sentences": "cianfhoghlaim.celtic.ud_celtic.sentences",
    "tokens": "cianfhoghlaim.celtic.ud_celtic.tokens",
}


def _read_ducklake_table(table: str) -> list[dict[str, Any]]:
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError:
        return []
    db_path = os.environ.get(
        "DUCKDB_PATH",
        str(resolve_stedding_root() / "lakehouse" / "tuatha_workbench.duckdb"),
    )
    if not os.path.exists(db_path):
        return []
    try:
        con = duckdb.connect(db_path, read_only=True)
        try:
            rows = con.execute(f"SELECT * FROM {table}").fetchall()
            columns = [d[0] for d in con.description]
            return [dict(zip(columns, r, strict=False)) for r in rows]
        finally:
            con.close()
    except Exception:
        return []


@dataclass
class UDCelticChunk:
    """One chunked + embedded UD Celtic sentence."""

    chunk_id: str
    sent_id: str
    treebank: str
    language: str
    text: str
    embedding: Annotated[NDArray, EMBEDDER]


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
                UDCelticChunk, primary_key=["chunk_id"]
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        for row in _read_ducklake_table(UD_CELTIC_DUCKLAKE_TABLES["sentences"]):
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
    target = await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            UDCelticChunk, primary_key=["chunk_id"]
        ),
    )
    logger.info("ud_celtic_chunks_mounted", table=TABLE_NAME, dim=EMBED_DIM)
    return target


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
