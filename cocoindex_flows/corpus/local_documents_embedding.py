"""Local documents by subject — CocoIndex v1 App.

Embeds local PDF documents (per subject: comp_science, gaeilge, mata, oideachas)
into LanceDB via the shared ``EMBEDDER``.

LanceDB table: ``cianfhoghlaim.language.local_documents_chunks``.
Reads from: ``cianfhoghlaim.celtic.local_documents.{subject}_documents``.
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

logger = structlog.get_logger(__name__)

TABLE_NAME = "cianfhoghlaim.language.local_documents_chunks"

LOCAL_DOCUMENTS_DUCKLAKE_TABLES = {
    "comp_science": "cianfhoghlaim.celtic.local_documents.comp_science_documents",
    "gaeilge": "cianfhoghlaim.celtic.local_documents.gaeilge_documents",
    "mata": "cianfhoghlaim.celtic.local_documents.mata_documents",
    "oideachas": "cianfhoghlaim.celtic.local_documents.oideachas_documents",
}


def _read_ducklake_table(table: str) -> list[dict[str, Any]]:
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError:
        return []
    db_path = os.environ.get("DUCKDB_PATH", "/tmp/cianfhoghlaim.duckdb")
    if not os.path.exists(db_path):
        return []
    try:
        con = duckdb.connect(db_path, read_only=True)
        rows = con.execute(f"SELECT * FROM {table}").fetchall()
        columns = [d[0] for d in con.description]
        return [dict(zip(columns, r, strict=False)) for r in rows]
    except Exception:
        return []


@dataclass
class LocalDocumentChunk:
    """One chunked + embedded local document row."""

    chunk_id: str
    file_name: str
    file_path: str
    subject: str
    extension: str
    size_bytes: int
    content_text: str
    embedding: Annotated[NDArray, EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_local_document(
        row: dict[str, Any],
        subject: str,
        target: Any | None = None,
    ) -> LocalDocumentChunk | None:
        if not row:
            return None
        file_path = str(row.get("file_path", ""))
        content_text = str(row.get("content_text", ""))[:5000]
        embedder = coco.use_context(EMBEDDER)
        vector = await embedder.embed(content_text, prompt_name="Document")
        chunk = LocalDocumentChunk(
            chunk_id=f"local_documents:{subject}:{file_path}",
            file_name=str(row.get("file_name", "")),
            file_path=file_path,
            subject=subject,
            extension=str(row.get("extension", "")),
            size_bytes=int(row.get("size_bytes", 0)),
            content_text=content_text,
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
                LocalDocumentChunk, primary_key=["chunk_id"]
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="content_text")
        for subject, table in LOCAL_DOCUMENTS_DUCKLAKE_TABLES.items():
            for row in _read_ducklake_table(table):
                await process_local_document(row, subject, target)

    app = coco.App(
        coco.AppConfig(name="LocalDocumentsEmbeddingApp"),
        app_main,
    )
    LocalDocumentsEmbeddingApp = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    LocalDocumentsEmbeddingApp = None  # type: ignore[assignment]


async def mount_local_documents_chunks_table() -> Any:
    if not COCOINDEX_AVAILABLE:
        return None
    target = await coco_lancedb.mount_table_target(
        LANCE_DB,
        table_name=TABLE_NAME,
        table_schema=await coco_lancedb.TableSchema.from_class(
            LocalDocumentChunk, primary_key=["chunk_id"]
        ),
    )
    logger.info("local_documents_chunks_mounted", table=TABLE_NAME, dim=EMBED_DIM)
    return target


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LOCAL_DOCUMENTS_DUCKLAKE_TABLES",
    "TABLE_NAME",
    "LocalDocumentChunk",
    "LocalDocumentsEmbeddingApp",
    "app",
    "mount_local_documents_chunks_table",
    "process_local_document",
    "shared_lifespan",
]
