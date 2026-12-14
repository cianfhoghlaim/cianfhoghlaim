"""Croilar Zone-A Public Credentials CocoIndex 1.4 Embedding App (Epic-12 / Wave 2).

Indexes strictly **Zone-A public** files from ``cian_mac_an_déisigh_uí_liatháin/``
into the LanceDB table ``cv_credentials_chunks`` with both a vector index
(``embedding``) and a full-text search index (``chunk_text``).

Defence-in-depth zero-egress guarantees:
1. ``PatternFilePathMatcher`` excludes all Zone-B sensitive paths at walk time
   (``identity/disability/**``, ``identity/vetting/**``, ``identity/politics/**``,
   ``identity/lineage/*passports*``, ``identity/lineage/*birthcert*``,
   ``teaching/school_placement/plickers_data/**``).
2. ``process_cv_credential_file`` (``@coco.fn(memo=True)``) calls
   ``is_zone_a_public(rel_path)`` from ``dlt_sources.cv.split_credentials`` before
   reading any byte and immediately returns ``0`` for any non-Zone-A file.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import numpy as np
import structlog
from numpy.typing import NDArray

from dlt_sources.cv.split_credentials import (
    DEFAULT_CORPUS_DIR_NAME,
    PrivacyZone,
    _zone_a_titles,
    is_zone_a_public,
)

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE as _SHARED_COCO_AVAILABLE,
)
from .._shared._lifespan import (
    EMBED_DIM as _SHARED_EMBED_DIM,
)
from .._shared._lifespan import (
    EMBED_MODEL as _SHARED_EMBED_MODEL,
)
from .._shared._lifespan import (
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,  # noqa: F401 — registers the canonical CocoIndex v1 lifespan once
)
from .._shared._lifespan import (
    LANCEDB_URI as _SHARED_LANCEDB_URI,
)
from .._shared.live import COMMON_EXCLUDES, RESCAN_INTERVAL, live_walk

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )

    COCOINDEX_AVAILABLE = bool(_SHARED_COCO_AVAILABLE)
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]


# =============================================================================
# Configuration
# =============================================================================

APP_NAME = "CvCredentialsIndex"
LANCEDB_TABLE = "cv_credentials_chunks"
LANCEDB_URI = os.getenv("LANCEDB_URI", _SHARED_LANCEDB_URI)
EMBED_MODEL = os.getenv("CIANFHOGHLAIM_EMBED_MODEL", _SHARED_EMBED_MODEL)
EMBED_DIM = int(os.getenv("CIANFHOGHLAIM_EMBED_DIM", str(_SHARED_EMBED_DIM)))
REFRESH_INTERVAL = datetime.timedelta(
    seconds=int(
        os.getenv("CV_CREDENTIALS_RESCAN_SECS", str(int(RESCAN_INTERVAL.total_seconds())))
    )
)

# Zone-B sensitive paths excluded at filesystem walk time (defence-in-depth).
ZONE_B_WALK_EXCLUDES: tuple[str, ...] = (
    *COMMON_EXCLUDES,
    "identity/disability/**",
    "identity/vetting/**",
    "identity/politics/**",
    "identity/lineage/*passports*",
    "identity/lineage/*birthcert*",
    "teaching/school_placement/plickers_data/**",
)

ZONE_A_WALK_INCLUDES: tuple[str, ...] = (
    "README.md",
    "FAMILY_HISTORY.md",
    "achievement/*",
    "teaching/teaching_registration.pdf",
    "teaching/bcs_pgce_*",
    "identity/lineage/references/clippings/*.md",
    "identity/lineage/neil_deacy_*",
    "identity/lineage/uncle_eamonn_*",
)


def _resolve_default_corpus_root() -> pathlib.Path:
    """Resolve the default ``cian_mac_an_déisigh_uí_liatháin/`` corpus directory."""
    env = os.getenv("CROILAR_CREDENTIAL_CORPUS_DIR")
    if env:
        return pathlib.Path(env).expanduser().resolve()
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    return repo_root / DEFAULT_CORPUS_DIR_NAME


DEFAULT_CORPUS_ROOT = _resolve_default_corpus_root()


# =============================================================================
# Data model
# =============================================================================


@dataclass
class CvCredentialChunk:
    """One embedded Zone-A public credential chunk stored in LanceDB."""

    __coco_memo_type_id__ = "cianfhoghlaim.cv.CvCredentialChunk/v1"

    id: str
    relative_path: str
    category: str
    privacy_zone: str
    evidence_hash: str
    title_en: str
    title_ga: str
    issuer: str
    chunk_index: int
    chunk_text: str
    embedding: (
        Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]
    )


def _chunk_markdown_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    """Deterministic fallback chunker for Zone-A markdown/metadata text."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = max(start + 1, end - overlap)
    return [c for c in chunks if c]


# =============================================================================
# CocoIndex 1.4 App
# =============================================================================


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_cv_credential_file(file: FileLike, target_table: Any) -> int:
        """Process a single Zone-A public credential file into ``cv_credentials_chunks``.

        Strictly filters out any file that does not pass ``is_zone_a_public(rel_path)``.
        """
        rel_path = str(file.file_path.path).replace("\\", "/").lstrip("/")
        if not is_zone_a_public(rel_path):
            logger.debug("skipping_non_zone_a_credential", relative_path=rel_path)
            return 0

        raw_bytes = await file.read_bytes()
        evidence_hash = hashlib.sha256(raw_bytes).hexdigest()
        category, title_en, title_ga, issuer = _zone_a_titles(rel_path)

        # Markdown / text files are chunked directly; binary PDFs/images emit a
        # structured bilingual metadata descriptor anchored by evidence_hash.
        if rel_path.lower().endswith((".md", ".txt")):
            text = raw_bytes.decode("utf-8", errors="replace")
            splitter = RecursiveSplitter()
            raw_chunks = [
                c.text
                for c in splitter.split(
                    text,
                    chunk_size=1200,
                    chunk_overlap=150,
                    language="markdown",
                )
            ]
            chunks = [c.strip() for c in raw_chunks if c and c.strip()] or _chunk_markdown_text(text)
        else:
            chunks = [
                f"{title_en} | {title_ga} | Issuer: {issuer} | "
                f"Category: {category} | Path: {rel_path} | SHA-256: {evidence_hash}"
            ]

        embedder = coco.use_context(EMBEDDER)
        written = 0
        for idx, chunk_text in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{rel_path}:{evidence_hash}:{idx}".encode("utf-8")
            ).hexdigest()
            vector = await embedder.embed(chunk_text)
            target_table.declare_row(
                row=CvCredentialChunk(
                    id=chunk_id,
                    relative_path=rel_path,
                    category=category,
                    privacy_zone=PrivacyZone.ZONE_A_PUBLIC.value,
                    evidence_hash=evidence_hash,
                    title_en=title_en,
                    title_ga=title_ga,
                    issuer=issuer,
                    chunk_index=idx,
                    chunk_text=chunk_text,
                    embedding=vector,
                )
            )
            written += 1
        return written


def _make_app() -> Any:
    """Construct the ``CvCredentialsIndex`` CocoIndex 1.4 App."""
    if not COCOINDEX_AVAILABLE:
        return None

    @coco.fn
    async def cv_credentials_app_main(corpus_root: pathlib.Path) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                CvCredentialChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="chunk_text")

        files = live_walk(
            corpus_root,
            path_matcher=PatternFilePathMatcher(
                included_patterns=list(ZONE_A_WALK_INCLUDES),
                excluded_patterns=list(ZONE_B_WALK_EXCLUDES),
            ),
            live=True,
            rescan_interval=REFRESH_INTERVAL,
        )
        with coco.stats_group("cv_credentials_chunks"):
            await coco.mount_each(process_cv_credential_file, files.items(), target_table)

    return coco.App(
        coco.AppConfig(name=APP_NAME),
        cv_credentials_app_main,
        corpus_root=DEFAULT_CORPUS_ROOT,
    )


cv_credentials_app = _make_app()


__all__ = [
    "APP_NAME",
    "COCOINDEX_AVAILABLE",
    "CvCredentialChunk",
    "DEFAULT_CORPUS_ROOT",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "ZONE_A_WALK_INCLUDES",
    "ZONE_B_WALK_EXCLUDES",
    "cv_credentials_app",
]
