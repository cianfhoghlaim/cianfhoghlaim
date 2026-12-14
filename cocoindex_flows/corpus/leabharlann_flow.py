"""CocoIndex 1.4 App for the read-only `/Users/cianmacandeisigh/dev/leabharlann/` 6-corpus library.

R1–R4 + R6 conformant CocoIndex 1.4 flow:
- Strictly READ-ONLY on `/Users/cianmacandeisigh/dev/leabharlann/` (resolved via
  `cianfhoghlaim.dlt_common.leabharlann_policy.resolve_leabharlann_root()`).
- Enforces zero-egress privacy tiering: `airgapped_vault` files
  (`gemini_deep_research/{law,medical}` & `aigne/neurogenesis` clinical PDFs) are
  excluded from the general `leabharlann_chunks` table.
- Uses `live_walk` (1.4 per-file debounce), `@coco.fn(memo=True)` + `coco.mount_each`,
  `__coco_memo_type_id__`, `coco.timeout`, `coco.stats_group`, and LanceDB vector + FTS.
"""

from __future__ import annotations

import asyncio
import datetime
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import numpy as np
import structlog
from numpy.typing import NDArray

from cianfhoghlaim.dlt_common.leabharlann_policy import (
    classify_leabharlann_path,
    resolve_leabharlann_root,
)

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,  # noqa: F401
)
from .._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

if COCOINDEX_AVAILABLE:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher  # type: ignore[import-not-found]
else:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]


@dataclass(frozen=True)
class LeabharlannCorpus:
    slug: str
    label_ga: str
    label_en: str
    primary_languages: tuple[str, ...]
    source_format_priority: tuple[str, ...]
    notes: str


LEABHARLANN_CORPORA: tuple[LeabharlannCorpus, ...] = (
    LeabharlannCorpus(
        slug="gemini_deep_research",
        label_ga="Taighde domhain Gemini",
        label_en="Gemini deep-research outputs",
        primary_languages=("en",),
        source_format_priority=("pdf", "md", "docx", "txt"),
        notes="Technology, culture/lineage, politics (law/medical air-gapped out of general table).",
    ),
    LeabharlannCorpus(
        slug="zotero",
        label_ga="Zotero",
        label_en="Zotero academic library",
        primary_languages=("en", "ga", "cy", "gd"),
        source_format_priority=("pdf", "txt", "tsv"),
        notes="168 academic papers (Irish LLMs, HTR, Deep Lake, backtranslation).",
    ),
    LeabharlannCorpus(
        slug="ollscoil_na_gaillimhe",
        label_ga="Ollscoil na Gaillimhe",
        label_en="University of Galway coursework",
        primary_languages=("en", "ga"),
        source_format_priority=("pdf", "docx", "ipynb", "md", "py", "java"),
        notes="1,911 tertiary artefacts (education, mata, software_development, irish, past).",
    ),
    LeabharlannCorpus(
        slug="gaeilge",
        label_ga="Gaeilge",
        label_en="Irish-language & Belfast Gaelic heritage",
        primary_languages=("ga", "en"),
        source_format_priority=("pdf", "md"),
        notes="Fuaimeanna na Gaeilge, Turas East/West Belfast materials, Atlas Bunscoile.",
    ),
    LeabharlannCorpus(
        slug="aigne",
        label_ga="Aigne",
        label_en="Pedagogy & cognitive reflection (clinical/neurogenesis air-gapped)",
        primary_languages=("en",),
        source_format_priority=("pdf", "md"),
        notes="Teacher-researcher critical reflection & attention science.",
    ),
    LeabharlannCorpus(
        slug="mata",
        label_ga="Mata",
        label_en="Mathematics & data engineering textbooks",
        primary_languages=("en", "ga"),
        source_format_priority=("pdf", "csv"),
        notes="DuckDB in Action, DDIA, Fluent Python, PML, MML, ISLP, LADR, Strang.",
    ),
)

DEFAULT_LEABHARLANN_ROOT = resolve_leabharlann_root()
LANCEDB_TABLE = "leabharlann_chunks"


def discover_documents(
    corpus: LeabharlannCorpus, root: Path | None = None, *, include_airgapped: bool = False
) -> list[Path]:
    """Read-only walk of a single leabharlann corpus respecting the privacy policy."""
    base = (root or DEFAULT_LEABHARLANN_ROOT).resolve()
    subdir = base / corpus.slug
    if not subdir.is_dir():
        return []
    docs: list[Path] = []
    for ext in corpus.source_format_priority:
        for p in sorted(subdir.rglob(f"*.{ext}")):
            if not p.is_file():
                continue
            cls = classify_leabharlann_path(p, base)
            if cls.tier == "airgapped_vault" and not include_airgapped:
                continue
            docs.append(p)
    return docs


def extract_document_text(path: Path, max_chars: int = 120_000) -> str:
    """Fast, strictly read-only text extractor for PDF, DOCX, IPYNB, and text files."""
    suffix = path.suffix.lower()
    try:
        if suffix == ".pdf":
            import pymupdf

            with pymupdf.open(str(path)) as doc:
                parts: list[str] = []
                total = 0
                for page in doc:
                    txt = page.get_text("text")
                    if txt:
                        parts.append(txt)
                        total += len(txt)
                        if total >= max_chars:
                            break
                return "\n".join(parts)[:max_chars]
        if suffix == ".docx":
            import docx

            d = docx.Document(str(path))
            return "\n".join(p.text for p in d.paragraphs if p.text.strip())[:max_chars]
        if suffix == ".ipynb":
            nb = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            cells = [
                "".join(c.get("source", []))
                for c in nb.get("cells", [])
                if c.get("cell_type") in ("markdown", "code")
            ]
            return "\n\n".join(cells)[:max_chars]
        return path.read_text(encoding="utf-8", errors="replace")[:max_chars]
    except Exception as exc:
        logger.debug("leabharlann_extract_failed", path=str(path), error=str(exc))
        return ""


@dataclass
class LeabharlannChunk:
    """One chunked + embedded passage from the read-only leabharlann library."""

    __coco_memo_type_id__ = "cianfhoghlaim.leabharlann.LeabharlannChunk/v1"

    chunk_id: str
    corpus_slug: str
    rel_path: str
    filename: str
    tier: str
    target_quadrant: str
    chunk_index: int
    text: str
    embedding: Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


_splitter = RecursiveSplitter() if COCOINDEX_AVAILABLE else None  # type: ignore[misc]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_leabharlann_file(
        file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget,  # type: ignore[valid-type]
        root: Path,
    ) -> int:
        """Read-only memoized extraction + chunking + batched embedding for one leabharlann file."""
        file_path = file.file_path.path
        cls = classify_leabharlann_path(file_path, root)
        # Hard privacy gate: never index airgapped_vault into the shared table.
        if cls.tier == "airgapped_vault":
            return 0
        text = await asyncio.to_thread(extract_document_text, file_path)
        if not text.strip():
            return 0
        chunks = _splitter.split(  # type: ignore[union-attr]
            text, chunk_size=1200, chunk_overlap=150, language="markdown"
        )
        if not chunks:
            return 0
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        with coco.timeout(datetime.timedelta(seconds=90)):
            embeddings = await asyncio.gather(*(embedder.embed(c.text) for c in chunks))
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
            cid = hashlib.sha256(f"{cls.rel_path}::{i}::{chunk.text[:80]}".encode()).hexdigest()[:24]
            table.declare_row(
                row=LeabharlannChunk(
                    chunk_id=cid,
                    corpus_slug=cls.corpus,
                    rel_path=cls.rel_path,
                    filename=file_path.name,
                    tier=cls.tier,
                    target_quadrant=cls.target_quadrant,
                    chunk_index=i,
                    text=chunk.text,
                    embedding=embedding,
                )
            )
        return len(chunks)

    @coco.fn
    async def leabharlann_flow_app_main(root: Path) -> None:
        if not root.is_dir():
            logger.warning("leabharlann_root_missing", path=str(root))
            return
        table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                LeabharlannChunk, primary_key=["chunk_id"]
            ),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="text")

        for corpus in LEABHARLANN_CORPORA:
            corpus_dir = root / corpus.slug
            if not corpus_dir.is_dir():
                continue
            files = live_walk(
                corpus_dir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=[f"**/*.{ext}" for ext in corpus.source_format_priority],
                    excluded_patterns=[
                        *COMMON_EXCLUDES,
                        "**/law/**",
                        "**/medical/**",
                        "**/neurogenesis/**",
                    ],
                ),
                live=True,
            )
            with coco.stats_group(f"leabharlann:{corpus.slug}"):
                await coco.mount_each(process_leabharlann_file, files.items(), table, root)

    leabharlann_flow_app = coco.App(
        coco.AppConfig(name="LeabharlannFlow"),
        leabharlann_flow_app_main,
        root=DEFAULT_LEABHARLANN_ROOT,
    )
else:  # pragma: no cover
    leabharlann_flow_app = None  # type: ignore[assignment]


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_LEABHARLANN_ROOT",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "LEABHARLANN_CORPORA",
    "LeabharlannChunk",
    "LeabharlannCorpus",
    "discover_documents",
    "extract_document_text",
    "leabharlann_flow_app",
]
