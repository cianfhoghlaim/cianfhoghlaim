"""Unified parameterized CocoIndex v1 App factory (LanceDB / Lance Namespace + EmbeddingGemma 2).

Collapses the duplicated four-stage / jurisdiction / subject factories across
``biep_parity/``, ``british_isles/``, ``subjects/``, and ``sruth/gemini_hackathon/_factory/``
into one config-driven CocoIndex v1 factory using:
- ``coco_lancedb.TableSchema.from_class(...)`` + ``coco_lancedb.mount_table_target(...)``
- Vector + FTS hybrid indices (queryable via DuckDB ``ATTACH ... (TYPE LANCE)`` + ``lance_fts()``)
- ``google/embeddinggemma-2`` (768-d Matryoshka, ``bfloat16``) with ``BAAI/bge-m3`` fallback.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    coco,
    coco_lancedb,
    shared_lifespan,  # noqa: F401
)


@dataclass(frozen=True)
class FlowSpec:
    """Declarative configuration for a LanceDB-backed CocoIndex v1 indexing App."""

    app_name: str
    table_name: str
    source_dir: str
    jurisdiction: str = "ireland"
    subject: str = "general"
    language: str = "en"
    doc_kind: str = "syllabus"
    embedder_id: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    lance_uri: str = LANCEDB_URI
    chunk_size: int = 1200
    chunk_overlap: int = 150


@dataclass
class CorpusChunkRow:
    """Canonical PyArrow/LanceDB chunk schema for unified CocoIndex v1 Apps."""

    chunk_id: str
    source_uri: str
    jurisdiction: str
    subject: str
    language: str
    doc_kind: str
    text: str
    embedder_id: str
    embedding: Annotated[NDArray, EMBEDDER]


def _chunk_text(text: str, *, chunk_size: int, overlap: int) -> list[str]:
    if not text:
        return []
    step = max(1, chunk_size - overlap)
    return [text[i : i + chunk_size] for i in range(0, len(text), step)]


def build_corpus_app(spec: FlowSpec) -> Any:
    """Build a CocoIndex v1 ``coco.App`` for the given ``FlowSpec``.

    Returns ``None`` when ``cocoindex`` is not installed in the active environment.
    """
    if not COCOINDEX_AVAILABLE:
        return None

    @coco.fn(memo=True)
    async def process_file(file_path: str, table: Any) -> int:
        path = Path(file_path)
        if not path.is_file():
            return 0
        raw = path.read_text(encoding="utf-8", errors="replace")
        chunks = _chunk_text(raw, chunk_size=spec.chunk_size, overlap=spec.chunk_overlap)
        if not chunks:
            return 0
        embedder = coco.use_context(EMBEDDER)
        count = 0
        for idx, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(f"{spec.table_name}:{file_path}:{idx}".encode()).hexdigest()
            vector = await embedder.embed(chunk, prompt_name="Document")
            table.declare_row(
                row=CorpusChunkRow(
                    chunk_id=chunk_id,
                    source_uri=str(path),
                    jurisdiction=spec.jurisdiction,
                    subject=spec.subject,
                    language=spec.language,
                    doc_kind=spec.doc_kind,
                    text=chunk,
                    embedder_id=spec.embedder_id,
                    embedding=vector,
                )
            )
            count += 1
        return count

    @coco.fn
    async def app_main() -> None:
        schema = await coco_lancedb.TableSchema.from_class(
            CorpusChunkRow, primary_key=["chunk_id"]
        )
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=spec.table_name,
            table_schema=schema,
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")

        root = Path(spec.source_dir)
        if not root.is_dir():
            return
        for path in sorted(root.rglob("*.md")):
            await process_file(str(path), target)

    return coco.App(
        coco.AppConfig(name=spec.app_name),
        app_main,
    )


__all__ = ["CorpusChunkRow", "FlowSpec", "build_corpus_app"]
