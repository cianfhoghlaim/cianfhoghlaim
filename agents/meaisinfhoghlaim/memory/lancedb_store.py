"""LanceDB memory store over canonical `open_lance_store()` (`agents.meaisinfhoghlaim.memory.lancedb_store`).

Queries `cianfhoghlaim_extracted_chunks` / `docs_index` using the canonical 768-d
`EmbeddingGemma2Embedder` from `cocoindex_flows._shared.embedder`.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LanceDBHit:
    """One LanceDB search hit."""

    chunk_id: str
    doc_id: str
    package: str
    url: str
    chunk_text: str
    score: float


class LanceDBMemoryStore:
    """LanceDB vector search backend backed by `cianfhoghlaim.dlt_common.open_lance_store()`."""

    def __init__(self, *, table_name: str = "cianfhoghlaim_extracted_chunks") -> None:
        self.table_name = table_name

    def _get_table(self) -> Any:
        try:
            from cianfhoghlaim.dlt_common import open_lance_store

            db = open_lance_store()
            listing = db.list_tables()
            existing = set(getattr(listing, "tables", listing))
            for cand in (self.table_name, "cianfhoghlaim_extracted_chunks"):
                if cand in existing:
                    return db.open_table(cand)
            return None
        except Exception as exc:
            logger.debug("LanceDBMemoryStore._get_table unavailable: %s", exc)
            return None

    def search(self, query: str, *, k: int = 5) -> list[LanceDBHit]:
        """Search LanceDB for the top-k chunks using 768-d `EmbeddingGemma2Embedder`."""
        from .router import _embed_query

        tbl = self._get_table()
        if tbl is None:
            return []
        try:
            embedding = _embed_query(query)
            results = tbl.search(embedding, vector_column_name="vector").limit(k).to_list()
            return [
                LanceDBHit(
                    chunk_id=str(r.get("chunk_id", "")),
                    doc_id=str(r.get("doc_id") or r.get("document_id") or ""),
                    package=str(r.get("package") or r.get("jurisdiction") or r.get("iso_slug") or ""),
                    url=str(r.get("url") or r.get("s3_uri") or ""),
                    chunk_text=str(r.get("chunk_text") or r.get("text") or ""),
                    score=round(1.0 / (1.0 + max(float(r.get("_distance", 0.0)), 0.0)), 4),
                )
                for r in results
            ]
        except Exception as exc:
            logger.warning("LanceDBMemoryStore.search_failed: %s", exc)
            return []


__all__ = ["LanceDBHit", "LanceDBMemoryStore"]
