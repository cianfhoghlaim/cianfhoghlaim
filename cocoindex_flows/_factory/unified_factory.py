"""Unified parameterized CocoIndex 1.4 App factory (DuckLake + Live Corpus -> LanceDB + EmbeddingGemma 2).

Collapses duplicated jurisdiction / subject / corpus factories into one config-driven
CocoIndex 1.4 factory supporting:
- DuckLake table ingestion (`ducklake_tables` via `read_ducklake_rows`) AND local corpus
  `live_walk` (`debounce=250ms`, `debounce_max_wait=5s`, `rescan_interval=3600s`)
- Semantic chunking via `RecursiveSplitter` (with deterministic fallback)
- `google/embeddinggemma-2` (768-d Matryoshka, `bfloat16` / CPU `float32` guard, `prompt_name="Document"`)
- Dual vector (`declare_vector_index`) + BM25 FTS (`declare_fts_index`) indices for hybrid RRF search.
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
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows
from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk


@dataclass(frozen=True)
class FlowSpec:
    """Declarative configuration for a LanceDB-backed CocoIndex 1.4 indexing App."""

    app_name: str
    table_name: str
    source_dir: str = ""
    ducklake_tables: tuple[str, ...] = ()
    text_columns: tuple[str, ...] = ("markdown_text", "content_text", "description", "text")
    included_patterns: tuple[str, ...] = ("**/*.md", "**/*.txt", "**/*.json")
    jurisdiction: str = "ireland"
    subject: str = "general"
    language: str = "en"
    doc_kind: str = "syllabus"
    embedder_id: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    lance_uri: str = LANCEDB_URI
    chunk_size: int = 1400
    chunk_overlap: int = 200


@dataclass
class CorpusChunkRow:
    """Canonical PyArrow/LanceDB chunk schema for unified CocoIndex 1.4 Apps."""

    __coco_memo_type_id__ = "cianfhoghlaim.factory.CorpusChunkRow/v1"

    chunk_id: str
    source_uri: str
    jurisdiction: str
    subject: str
    language: str
    doc_kind: str
    text: str
    embedder_id: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _chunk_text(text: str, *, chunk_size: int, overlap: int) -> list[str]:
    cleaned = text.strip()
    if not cleaned:
        return []
    if COCOINDEX_AVAILABLE:
        try:
            from cocoindex.ops.text import RecursiveSplitter

            pieces = RecursiveSplitter().split(
                cleaned,
                chunk_size=chunk_size,
                chunk_overlap=overlap,
                language="markdown",
            )
            extracted = [p.text.strip() for p in pieces if p.text.strip()]
            if extracted:
                return extracted
        except Exception:
            pass
    step = max(1, chunk_size - overlap)
    return [cleaned[i : i + chunk_size] for i in range(0, len(cleaned), step)]


def _extract_row_text(row: dict[str, Any], text_columns: tuple[str, ...]) -> tuple[str, str]:
    parts: list[str] = []
    for title_key in ("title", "course_title", "module_title", "framework_name", "filename"):
        val = row.get(title_key)
        if val:
            parts.append(str(val))
            break
    for col in text_columns:
        val = row.get(col)
        if isinstance(val, list):
            parts.append(" ".join(str(x) for x in val if x))
        elif val:
            parts.append(str(val))
    source_uri = str(
        row.get("source_url")
        or row.get("s3_uri")
        or row.get("url")
        or row.get("filename")
        or row.get("document_id")
        or "ducklake"
    )
    return "\n\n".join(p.strip() for p in parts if p and str(p).strip()), source_uri


def build_corpus_app(spec: FlowSpec) -> Any:
    """Build a CocoIndex 1.4 `coco.App` reading from DuckLake and/or `live_walk` local files."""
    if not COCOINDEX_AVAILABLE:
        return None

    from cocoindex.resources.file import FileLike, PatternFilePathMatcher

    @coco.fn(memo=True)
    async def process_text_payload(source_uri: str, raw_text: str, table: Any) -> int:
        chunks = _chunk_text(raw_text, chunk_size=spec.chunk_size, overlap=spec.chunk_overlap)
        if not chunks:
            return 0
        embedder = coco.use_context(EMBEDDER)
        count = 0
        for idx, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{spec.table_name}:{source_uri}:{idx}:{chunk[:64]}".encode()
            ).hexdigest()
            vector = await embedder.embed(chunk, prompt_name="Document")
            table.declare_row(
                row=CorpusChunkRow(
                    chunk_id=chunk_id,
                    source_uri=source_uri,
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

    @coco.fn(memo=True)
    async def process_file(file: FileLike, table: Any) -> int:
        raw = await file.read_text()
        return await process_text_payload(str(file.file_path), raw, table)

    @coco.fn
    async def app_main() -> None:
        schema = await coco_lancedb.TableSchema.from_class(
            CorpusChunkRow,
            primary_key=["chunk_id"],
        )
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=spec.table_name,
            table_schema=schema,
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")

        if spec.ducklake_tables:
            for row in read_ducklake_rows(spec.ducklake_tables):
                text_body, source_uri = _extract_row_text(row, spec.text_columns)
                if text_body:
                    await process_text_payload(source_uri, text_body, target)

        if spec.source_dir:
            root = Path(spec.source_dir)
            if root.is_dir():
                files = live_walk(
                    root,
                    path_matcher=PatternFilePathMatcher(
                        included_patterns=list(spec.included_patterns),
                        excluded_patterns=list(COMMON_EXCLUDES),
                    ),
                )
                await coco.mount_each(process_file, files.items(), target)

    app_main.__name__ = f"{spec.app_name}_main"

    return coco.App(
        coco.AppConfig(name=spec.app_name),
        app_main,
    )


__all__ = ["CorpusChunkRow", "FlowSpec", "build_corpus_app"]
