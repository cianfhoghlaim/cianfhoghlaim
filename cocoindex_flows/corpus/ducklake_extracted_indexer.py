"""DuckLake `extracted_documents` -> LanceDB Hybrid Vector + BM25 Indexer (Domain 3 -> Domain 4 Bridge).

Reads extracted PDF Markdown rows from `lake.<domain_schema>.extracted_documents`
(populated by `meaisinfhoghlaim.document_factory.ducklake_extractor`), chunks them,
embeds chunks via the canonical `EmbeddingGemma2Embedder` (`role="document"` with
graceful local `BAAI/bge-m3` fallback), writes to `open_lance_store()` (`data/lancedb`),
and creates a native LanceDB BM25 full-text search index for hybrid RRF retrieval.
"""
from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime
from typing import Any

from cianfhoghlaim.dlt_common import lakehouse_connection, open_lance_store
from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

logger = logging.getLogger(__name__)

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
    n = len(cleaned)
    while start < n:
        end = min(start + chunk_size, n)
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def index_extracted_documents_to_lancedb(
    *,
    domain_schema: str = "cianfhoghlaim",
    source_table: str = "extracted_documents",
    lance_table: str = "cianfhoghlaim_extracted_chunks",
    iso_slug: str | None = None,
    max_chunks_per_doc: int = 30,
) -> dict[str, Any]:
    """Index `lake.<domain_schema>.<source_table>` into LanceDB with dense vectors + BM25 FTS."""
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
    for doc_id, jurisdiction, slug, subject, filename, s3_uri, md_text in rows:
        chunks = _chunk_text(md_text or "")[:max_chunks_per_doc]
        for idx, chunk in enumerate(chunks):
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
        return {"docs_read": len(rows), "chunks_indexed": 0, "lance_table": lance_table}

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
        "vector_dims": len(vectors[0]),
        "embedder_loaded": getattr(embedder, "_loaded_model_id", embedder.model_id),
        "lance_table": lance_table,
    }


def search_extracted_chunks(
    query: str,
    *,
    lance_table: str = "cianfhoghlaim_extracted_chunks",
    limit: int = 5,
    iso_slug: str | None = None,
) -> list[dict[str, Any]]:
    """Run vector + FTS search over `cianfhoghlaim_extracted_chunks` via `open_lance_store()`."""
    db = open_lance_store()
    listing = db.list_tables()
    existing = set(getattr(listing, "tables", listing))
    if lance_table not in existing:
        return []
    tbl = db.open_table(lance_table)
    embedder = _get_embedder()
    q_vec = embedder.embed(query, role="query")
    search_q = tbl.search(q_vec, vector_column_name="vector")
    if iso_slug:
        safe_slug = iso_slug.replace("'", "")
        search_q = search_q.where(f"iso_slug = '{safe_slug}'")
    hits = search_q.limit(limit).to_list()
    return [
        {
            "chunk_id": h.get("chunk_id"),
            "jurisdiction": h.get("jurisdiction"),
            "iso_slug": h.get("iso_slug"),
            "filename": h.get("filename"),
            "s3_uri": h.get("s3_uri"),
            "distance": float(h.get("_distance", 0.0)),
            "text": (h.get("text") or "")[:300],
        }
        for h in hits
    ]


__all__ = [
    "index_extracted_documents_to_lancedb",
    "search_extracted_chunks",
]
