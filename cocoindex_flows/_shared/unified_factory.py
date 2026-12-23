"""Unified parameterized CocoIndex 1.4 App factory (DuckLake + Live Corpus -> LanceDB + EmbeddingGemma 2).

Collapses duplicated jurisdiction / subject / corpus factories into one config-driven
CocoIndex 1.4 factory supporting:
- DuckLake table ingestion (`ducklake_tables` via `read_ducklake_rows`) AND local corpus
  `live_walk` (`debounce=250ms`, `debounce_max_wait=5s`, `rescan_interval=3600s`)
- Metaxy-style record-and-field provenance diffing (`_shared.provenance`) so unchanged
  rows are never re-embedded on GPU/VLM
- Semantic chunking via `RecursiveSplitter` (with deterministic fallback)
- Batched `google/embeddinggemma-2` (768-d Matryoshka, `bfloat16` / CPU `float32` guard,
  `prompt_name="Document"`) embedding with safe fallback to single `embed()`
- Optional `blob_uri` multimodal attachment references aligned with `_shared.lance_blob_v2`
- Dual vector (`declare_vector_index`) + BM25 FTS (`declare_fts_index`) indices for hybrid RRF search.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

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
from cocoindex_flows._shared.lance_blob_v2 import LanceBlobV2ColumnConfig
from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk
from cocoindex_flows._shared.provenance import (
    compute_content_hash,
    compute_dataset_digest,
    compute_field_provenance_hash,
    diff_pending_records,
)

SensitivityTier = Literal["public", "internal", "vault"]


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
    schema_version: str = "v2"
    dataset_digest_tag: str = ""
    sensitivity_tier: SensitivityTier = "public"
    enable_provenance_diff: bool = True
    blob_columns: tuple[LanceBlobV2ColumnConfig, ...] = ()


@dataclass
class CorpusChunkRow:
    """Canonical PyArrow/LanceDB chunk schema for unified CocoIndex 1.4 Apps.

    Note: ``__coco_memo_type_id__`` bumped from ``/v1`` to ``/v2`` to include
    record/field provenance hashes, dataset version digest, and optional
    out-of-line multimodal ``blob_uri`` references (see ``_shared/lance_blob_v2.py``).
    """

    __coco_memo_type_id__ = "cianfhoghlaim.factory.CorpusChunkRow/v2"

    chunk_id: str
    source_uri: str
    jurisdiction: str
    subject: str
    language: str
    doc_kind: str
    text: str
    embedder_id: str
    embedding: Annotated[NDArray[Any], EMBEDDER]
    content_hash: str = ""
    field_provenance_hash: str = ""
    dataset_version: str = ""
    blob_uri: str = ""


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


def _extract_blob_uri(row: Mapping[str, Any]) -> str:
    """Extract an optional out-of-line Lance Blob V2 / S3 URI from a source row."""
    for key in ("blob_uri", "s3_blob_uri", "page_image_uri", "audio_uri", "frame_uri", "media_uri"):
        val = row.get(key)
        if val:
            return str(val)
    return ""


async def embed_batch(
    embedder: Any,
    texts: Sequence[str],
    *,
    prompt_name: str = "Document",
    role: str = "document",
) -> list[Any]:
    """Embed a batch of texts using ``embed_batch`` when available, falling back to ``embed``.

    Handles both synchronous and async embedder implementations cleanly so CocoIndex
    1.4 GPU-batched ``_CocoEmbeddingGemma2Embedder`` and mock/legacy embedders work
    through one code path.
    """
    import inspect

    items = list(texts)
    if not items:
        return []

    batch_fn = getattr(embedder, "embed_batch", None)
    if callable(batch_fn):
        try:
            result = batch_fn(items, role=role)
        except TypeError:
            result = batch_fn(items)
        if inspect.isawaitable(result):
            result = await result
        return list(result)

    vectors: list[Any] = []
    for text in items:
        try:
            vec = embedder.embed(text, prompt_name=prompt_name)
        except TypeError:
            vec = embedder.embed(text)
        if inspect.isawaitable(vec):
            vec = await vec
        vectors.append(vec)
    return vectors


def build_corpus_app(
    spec: FlowSpec,
    *,
    existing_hashes: Mapping[str, str] | None = None,
) -> Any:
    """Build a CocoIndex 1.4 `coco.App` reading from DuckLake and/or `live_walk` local files."""
    if not COCOINDEX_AVAILABLE:
        return None

    from cocoindex.resources.file import FileLike, PatternFilePathMatcher

    prior_hashes: Mapping[str, str] = existing_hashes or {}

    @coco.fn(memo=True)
    async def process_text_payload(
        source_uri: str,
        raw_text: str,
        table: Any,
        blob_uri: str = "",
        dataset_version: str = "",
    ) -> int:
        chunks = _chunk_text(raw_text, chunk_size=spec.chunk_size, overlap=spec.chunk_overlap)
        if not chunks:
            return 0

        chunk_records: list[dict[str, str]] = []
        for idx, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{spec.table_name}:{source_uri}:{idx}:{chunk[:64]}".encode()
            ).hexdigest()
            c_hash = compute_content_hash(chunk)
            p_hash = compute_field_provenance_hash(
                c_hash,
                schema_version=spec.schema_version,
                model_id=spec.embedder_id,
                extra_salt=blob_uri,
            )
            chunk_records.append(
                {
                    "chunk_id": chunk_id,
                    "text": chunk,
                    "content_hash": c_hash,
                    "field_provenance_hash": p_hash,
                }
            )

        if spec.enable_provenance_diff and prior_hashes:
            pending, _skipped = diff_pending_records(
                chunk_records,
                prior_hashes,
                key_fn=lambda r: r["chunk_id"],
                hash_fn=lambda r: r["field_provenance_hash"],
            )
        else:
            pending = chunk_records

        if not pending:
            return 0

        embedder = coco.use_context(EMBEDDER)
        vectors = await embed_batch(
            embedder,
            [rec["text"] for rec in pending],
            prompt_name="Document",
            role="document",
        )
        effective_version = dataset_version or spec.dataset_digest_tag or compute_dataset_digest(
            rec["field_provenance_hash"] for rec in pending
        )

        for rec, vector in zip(pending, vectors, strict=True):
            table.declare_row(
                row=CorpusChunkRow(
                    chunk_id=rec["chunk_id"],
                    source_uri=source_uri,
                    jurisdiction=spec.jurisdiction,
                    subject=spec.subject,
                    language=spec.language,
                    doc_kind=spec.doc_kind,
                    text=rec["text"],
                    embedder_id=spec.embedder_id,
                    embedding=vector,
                    content_hash=rec["content_hash"],
                    field_provenance_hash=rec["field_provenance_hash"],
                    dataset_version=effective_version,
                    blob_uri=blob_uri,
                )
            )
        return len(pending)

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
            raw_rows = read_ducklake_rows(spec.ducklake_tables)
            extracted_rows: list[tuple[str, str, str, str]] = []
            for row in raw_rows:
                text_body, source_uri = _extract_row_text(row, spec.text_columns)
                if not text_body:
                    continue
                blob_uri = _extract_blob_uri(row)
                row_hash = compute_field_provenance_hash(
                    compute_content_hash(text_body),
                    schema_version=spec.schema_version,
                    model_id=spec.embedder_id,
                    extra_salt=blob_uri,
                )
                extracted_rows.append((source_uri, text_body, blob_uri, row_hash))

            if spec.enable_provenance_diff and prior_hashes:
                pending_rows, _skipped = diff_pending_records(
                    extracted_rows,
                    prior_hashes,
                    key_fn=lambda item: item[0],
                    hash_fn=lambda item: item[3],
                )
            else:
                pending_rows = extracted_rows

            dataset_version = spec.dataset_digest_tag or compute_dataset_digest(
                item[3] for item in pending_rows
            )
            for source_uri, text_body, blob_uri, _row_hash in pending_rows:
                await process_text_payload(
                    source_uri,
                    text_body,
                    target,
                    blob_uri=blob_uri,
                    dataset_version=dataset_version,
                )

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


__all__ = [
    "CorpusChunkRow",
    "FlowSpec",
    "SensitivityTier",
    "build_corpus_app",
    "embed_batch",
]
