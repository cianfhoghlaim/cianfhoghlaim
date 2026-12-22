"""DuckLake `extracted_documents` -> LanceDB Hybrid Vector + BM25 Indexer & CocoIndex 1.4 App.

Bridges Domain 3 (`lake.cianfhoghlaim.extracted_documents`) -> Domain 4 (`cianfhoghlaim_extracted_chunks`):
1. Exposes `ducklake_extracted_app` (`app`), an R1-R4 conformant CocoIndex 1.4 App mounting
   `cianfhoghlaim_extracted_chunks` with `declare_vector_index` + `declare_fts_index`.
2. Exposes `index_extracted_documents_to_lancedb(...)` and `search_extracted_chunks(...)`
   (upgraded with hybrid vector + BM25 RRF search via `EmbeddingGemma2Embedder`, 768-d default).
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Any

from numpy.typing import NDArray

from cianfhoghlaim.dlt_common import lakehouse_connection, open_lance_store

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    coco,
    coco_lancedb,
    shared_lifespan,
)
from .._shared.ducklake_source import read_ducklake_rows
from .._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

logger = logging.getLogger(__name__)

LANCEDB_TABLE = "cianfhoghlaim_extracted_chunks"
_EMBEDDER: EmbeddingGemma2Embedder | None = None


def _get_embedder() -> EmbeddingGemma2Embedder:
    global _EMBEDDER
    if _EMBEDDER is None:
        _EMBEDDER = EmbeddingGemma2Embedder(EmbedderConfig())
    return _EMBEDDER


def _chunk_text(text: str, *, chunk_size: int = 1500, overlap: int = 250) -> list[str]:
    cleaned = text.strip()
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    total_len = len(cleaned)
    while start < total_len:
        end = min(start + chunk_size, total_len)
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= total_len:
            break
        start = max(end - overlap, start + 1)
    return chunks


@dataclass
class ExtractedDocumentChunk:
    """Canonical CocoIndex 1.4 row for `cianfhoghlaim_extracted_chunks`."""

    __coco_memo_type_id__ = "cianfhoghlaim.corpus.ExtractedDocumentChunk/v1"

    chunk_id: str
    document_id: str
    jurisdiction: str
    iso_slug: str
    subject: str
    filename: str
    s3_uri: str
    chunk_index: int
    text: str
    indexed_at: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_extracted_doc(
        row: dict[str, Any],
        target: Any,
        filter_fn: Any = None,
    ) -> int:
        doc_id = str(row.get("document_id") or "")
        md_text = str(row.get("markdown_text") or "")
        if not doc_id or not md_text.strip():
            return 0
        chunks = _chunk_text(md_text)[:30]
        embedder = coco.use_context(EMBEDDER)
        now_iso = datetime.now(UTC).isoformat()
        indexed = 0
        for idx, chunk in enumerate(chunks):
            if filter_fn is not None and not bool(filter_fn(chunk)):
                continue
            cid = hashlib.sha256(f"{doc_id}:{idx}:{chunk[:64]}".encode()).hexdigest()[:24]
            vec = await embedder.embed(chunk, prompt_name="Document")
            target.declare_row(
                row=ExtractedDocumentChunk(
                    chunk_id=cid,
                    document_id=doc_id,
                    jurisdiction=str(row.get("jurisdiction") or ""),
                    iso_slug=str(row.get("iso_slug") or ""),
                    subject=str(row.get("subject") or ""),
                    filename=str(row.get("filename") or ""),
                    s3_uri=str(row.get("s3_uri") or ""),
                    chunk_index=idx,
                    text=chunk,
                    indexed_at=now_iso,
                    embedding=vec,
                )
            )
            indexed += 1
        return indexed

    @coco.fn
    async def ducklake_extracted_app_main() -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await coco_lancedb.TableSchema.from_class(
                ExtractedDocumentChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")

        for row in read_ducklake_rows("cianfhoghlaim.extracted_documents"):
            await process_extracted_doc(row, target)

    ducklake_extracted_app = coco.App(
        coco.AppConfig(name="ducklake_extracted_embedding"),
        ducklake_extracted_app_main,
    )
    app = ducklake_extracted_app
else:  # pragma: no cover
    ducklake_extracted_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]


def index_extracted_documents_to_lancedb(
    *,
    domain_schema: str = "cianfhoghlaim",
    source_table: str = "extracted_documents",
    lance_table: str = LANCEDB_TABLE,
    iso_slug: str | None = None,
    max_chunks_per_doc: int = 30,
    filter_fn: Any = None,
) -> dict[str, Any]:
    """Index `lake.<domain_schema>.<source_table>` into LanceDB with dense vectors + BM25 FTS.

    Optional ``filter_fn(chunk_text) -> bool`` supports upstream System-1 gates such as
    ``is_substantive_content`` / ``not has_ocr_mojibake_or_dropped_fada`` without changing
    default behavior when omitted.
    """
    where_clause = "WHERE iso_slug = ?" if iso_slug else ""
    params = [iso_slug] if iso_slug else []
    with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
        rows = con.execute(
            f"""
            SELECT document_id, jurisdiction, iso_slug, subject, filename, s3_uri, markdown_text
            FROM lake.{domain_schema}.{source_table}
            {where_clause}
            ORDER BY iso_slug, filename
            """,
            params,
        ).fetchall()

    chunk_records: list[dict[str, Any]] = []
    chunks_skipped = 0
    for doc_id, jurisdiction, slug, subject, filename, s3_uri, md_text in rows:
        chunks = _chunk_text(md_text or "")[:max_chunks_per_doc]
        for idx, chunk in enumerate(chunks):
            if filter_fn is not None and not bool(filter_fn(chunk)):
                chunks_skipped += 1
                continue
            cid = hashlib.sha256(f"{doc_id}:{idx}:{chunk[:64]}".encode()).hexdigest()[:24]
            chunk_records.append(
                {
                    "chunk_id": cid,
                    "document_id": str(doc_id),
                    "jurisdiction": str(jurisdiction),
                    "iso_slug": str(slug),
                    "subject": str(subject or ""),
                    "filename": str(filename),
                    "s3_uri": str(s3_uri or ""),
                    "chunk_index": idx,
                    "text": chunk,
                    "indexed_at": datetime.now(UTC).isoformat(),
                }
            )

    if not chunk_records:
        return {
            "docs_read": len(rows),
            "chunks_indexed": 0,
            "chunks_skipped_by_system1": chunks_skipped,
            "lance_table": lance_table,
        }

    embedder = _get_embedder()
    vectors = embedder.embed_batch([r["text"] for r in chunk_records], role="document")
    for rec, vec in zip(chunk_records, vectors, strict=True):
        rec["vector"] = vec

    db = open_lance_store()
    tbl = db.create_table(lance_table, data=chunk_records, mode="overwrite")
    tbl.create_fts_index("text", replace=True)

    return {
        "docs_read": len(rows),
        "chunks_indexed": len(chunk_records),
        "chunks_skipped_by_system1": chunks_skipped,
        "vector_dims": len(vectors[0]),
        "embedder_loaded": getattr(embedder, "_loaded_model_id", embedder.model_id),
        "lance_table": lance_table,
    }


def search_extracted_chunks(
    query: str,
    *,
    lance_table: str = LANCEDB_TABLE,
    limit: int = 5,
    iso_slug: str | None = None,
) -> list[dict[str, Any]]:
    """Run hybrid vector + BM25 RRF search (with dense fallback) over `cianfhoghlaim_extracted_chunks`."""
    db = open_lance_store()
    listing = db.list_tables()
    existing = set(getattr(listing, "tables", listing))
    if lance_table not in existing:
        return []
    tbl = db.open_table(lance_table)
    embedder = _get_embedder()
    q_vec = embedder.embed(query, role="query")
    schema_names = set(getattr(tbl.schema, "names", ()))
    vec_col = "vector" if "vector" in schema_names else "embedding"
    where_expr = f"iso_slug = '{iso_slug.replace(chr(39), '')}'" if iso_slug else None

    hits: list[dict[str, Any]]
    try:
        from lancedb.rerankers import RRFReranker

        hybrid_q = tbl.search(query_type="hybrid", vector_column_name=vec_col).vector(q_vec).text(
            query
        )
        if where_expr:
            hybrid_q = hybrid_q.where(where_expr)
        hits = hybrid_q.rerank(RRFReranker()).limit(limit).to_list()
    except Exception:
        dense_q = tbl.search(q_vec, vector_column_name=vec_col)
        if where_expr:
            dense_q = dense_q.where(where_expr)
        hits = dense_q.limit(limit).to_list()

    return [
        {
            "chunk_id": h.get("chunk_id"),
            "jurisdiction": h.get("jurisdiction"),
            "iso_slug": h.get("iso_slug"),
            "subject": h.get("subject"),
            "filename": h.get("filename"),
            "s3_uri": h.get("s3_uri"),
            "distance": float(h.get("_distance", 0.0) or 0.0),
            "score": float(h.get("_relevance_score", 1.0 - float(h.get("_distance", 0.0) or 0.0))),
            "text": (h.get("text") or "")[:300],
        }
        for h in hits
    ]


__all__ = [
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE",
    "ExtractedDocumentChunk",
    "app",
    "ducklake_extracted_app",
    "index_extracted_documents_to_lancedb",
    "search_extracted_chunks",
    "shared_lifespan",
]
