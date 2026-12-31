"""Root PDFs v1 CocoIndex Embedding App.

Embeds the extracted content from the 5 NCCA root-level programme PDFs
into LanceDB. The 5 tables are:
  - cianfhoghlaim.lc.root.key_competencies.<lang>
  - cianfhoghlaim.lc.root.online_learning.<lang>
  - cianfhoghlaim.lc.root.certification.<lang>
  - cianfhoghlaim.lc.root.scr_advisory.<lang>
  - cianfhoghlaim.lc.root.programme_statement.<lang>

Follows the canonical v1 pattern from `leabharlann_embedding.py` and
`_lifespan.py`:
  - `@coco.fn` for processing functions
  - `@coco.lifespan` providing shared `EMBEDDER` + `LANCE_DB` context keys
  - `localfs.walk_dir(sourcedir, recursive=True, ...)` for input
  - `lancedb.mount_table_target(...)` for output
  - `IdGenerator()` for stable IDs
  - BGE-M3 multilingual 1024-dim embeddings

Per `openspec/changes/rewrite-cianfhoghlaim-leaving-cert-v2/specs/
ncca-leaving-cert-root-pdfs/spec.md` Requirement R3.
"""

from __future__ import annotations

import asyncio
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco
    from cocoindex.connectors import lancedb
    from cocoindex.ops.text import RecursiveSplitter
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher
    from cocoindex.resources.id import IdGenerator

    COCOINDEX_AVAILABLE = True
except ImportError as e:
    logger.warning("cocoindex_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = Any  # type: ignore[assignment,misc]
    PatternFilePathMatcher = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]


# The shared CocoIndex v1 lifespan (importing registers it)
from .._shared._lifespan import (  # noqa: E402, F401
    EMBEDDER,
    LANCE_DB,
    RESOLVED_FILE_REGISTRY,
    lifespan,
    shared_lifespan,
)
from .._shared.live import COMMON_EXCLUDES, live_walk  # noqa: E402

# The 5 NCCA root-level PDFs and their target tables
_ROOT_PDFS = (
    ("key_competencies", "NCCAKeyCompetency"),
    ("online_learning", "PedagogySet"),
    ("certification", "CertGuidance"),
    ("scr_advisory", "ExaminerCommentary"),
    ("programme_statement", "AimsExpectations"),
)

DEFAULT_ROOT_PDFS_DIR = pathlib.Path(
    os.getenv(
        "CIANFHOGHLAIM_LC_ROOT_PDFS_DIR",
        str(pathlib.Path.cwd() / "stedding" / "leaving_cert" / "root_pdfs"),
    )
)


@dataclass
class RootPdfChunk:
    """One chunked + embedded row from an NCCA root-level programme PDF."""

    __coco_memo_type_id__ = "cianfhoghlaim.lc.root.RootPdfChunk/v1"

    id: int
    table_slug: str
    structured_type: str
    source_path: str
    content: str
    extracted_at: str
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE else list[float]  # type: ignore[misc]


_SPLITTER = RecursiveSplitter() if COCOINDEX_AVAILABLE and RecursiveSplitter is not None else None


# The v1 App for the root PDFs
if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def _process_root_pdf(
        file: FileLike,  # type: ignore[valid-type]
        table_slug: str,
        structured_type: str,
        table: lancedb.TableTarget[RootPdfChunk],
    ) -> None:
        """Process one extracted root PDF file into LanceDB rows."""
        raw = await file.read()
        text = raw.decode("utf-8", errors="replace")
        if not text.strip():
            return
        chunks = _SPLITTER.split(text, chunk_size=1200, chunk_overlap=150, language="markdown")  # type: ignore[union-attr]
        if not chunks:
            return
        embedder = coco.use_context(EMBEDDER)
        vecs = await asyncio.gather(*(embedder.embed(c.text) for c in chunks))
        id_gen = IdGenerator()
        extracted_at = os.environ.get("CIANFHOGHLAIM_BUILD_TIME", "")
        source_path = str(file.file_path)
        for chunk, vec in zip(chunks, vecs, strict=True):
            row_id = await id_gen.next_id(f"{table_slug}:{source_path}:{chunk.text[:64]}")
            table.declare_row(
                row=RootPdfChunk(
                    id=row_id,
                    table_slug=table_slug,
                    structured_type=structured_type,
                    source_path=source_path,
                    content=chunk.text,
                    extracted_at=extracted_at,
                    embedding=vec,
                )
            )

    @coco.fn
    async def _root_pdfs_main(source_root: pathlib.Path) -> None:
        """Mount all 5 NCCA root PDF LanceDB tables and walk their source directories."""
        schema = await lancedb.TableSchema.from_class(RootPdfChunk, primary_key=["id"])
        for table_slug, structured_type in _ROOT_PDFS:
            with coco.stats_group(table_slug):
                target_table = await lancedb.mount_table_target(
                    LANCE_DB,
                    table_name=f"cianfhoghlaim.lc.root.{table_slug}",
                    table_schema=schema,
                )
                target_table.declare_vector_index(column="embedding")
                target_table.declare_fts_index(column="content")

                slug_dir = source_root / table_slug
                if not slug_dir.exists():
                    continue
                files = live_walk(
                    slug_dir,
                    path_matcher=PatternFilePathMatcher(
                        included_patterns=["**/*.md", "**/*.txt", "**/*.json", "**/*.pdf"],
                        excluded_patterns=list(COMMON_EXCLUDES),
                    ),
                )
                await coco.mount_each(
                    _process_root_pdf,
                    files.items(),
                    table_slug,
                    structured_type,
                    target_table,
                )

    app = coco.App(
        coco.AppConfig(name="root_pdfs_embedding"),
        _root_pdfs_main,
        source_root=DEFAULT_ROOT_PDFS_DIR,
    )
else:
    app = None
    logger.warning("root_pdfs_embedding_app_disabled: cocoindex_not_available")


async def update_all_root_pdfs_async() -> None:
    """Update all 5 root PDF tables in the CocoIndex v1 App."""
    if not COCOINDEX_AVAILABLE or app is None:
        logger.warning("root_pdfs_embedding_update_skipped: cocoindex_not_available")
        return

    logger.info("root_pdfs_embedding_update_started")
    try:
        await app.update()
        logger.info("root_pdfs_embedding_update_complete")
    except Exception as e:
        logger.error("root_pdfs_embedding_update_failed: %s", e)
        raise


def update_all_root_pdfs() -> None:
    """Synchronous entry point used by Dagster assets."""
    asyncio.run(update_all_root_pdfs_async())


if __name__ == "__main__":
    update_all_root_pdfs()
