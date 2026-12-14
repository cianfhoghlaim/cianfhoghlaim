"""
Culture Heritage v1 CocoIndex embedding App.

CocoIndex v1 App that embeds BAML-extracted `CultureHeritageClaim` chunks
from the 6 personal-heritage Gemini Deep Research PDFs at
`leabharlann/gemini_deep_research/culture/` into LanceDB table
`culture_heritage_chunks`.

Canonical v1 patterns enforced (REFACTORING.md item 12):

- `coco.App(coco.AppConfig(name=...), app_main, source_root=...)` at
  module scope.
- `@coco.fn(memo=True)` for processing functions.
- Shared `@coco.lifespan` providing `EMBEDDER` + `LANCE_DB` context keys
  from `cianfhoghlaim/cocoindex_flows/_shared/_lifespan.py`.
- `live_walk(source_root, path_matcher=PatternFilePathMatcher(...))` for
  the JSONL input.
- `lancedb.mount_table_target(LANCE_DB, ...)` for the output target.
- `IdGenerator()` for stable IDs derived from `(pdf_sha256, claim_index)`.

Reference: openspec/changes/ingest-culture-heritage/proposal.md
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import sys
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

logger = structlog.get_logger(__name__)

# CocoIndex is optional — degrade gracefully if not installed.
try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
    from cocoindex.resources.id import (  # type: ignore[import-not-found]
        IdGenerator,
    )

    COCOINDEX_AVAILABLE = True
except ImportError:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]
    COCOINDEX_AVAILABLE = False


# The shared CocoIndex v1 lifespan (REFACTORING.md item 12) — imported
# from the canonical home so every v1 App shares the same
# EMBEDDER + LANCE_DB + RESOLVED_FILE_REGISTRY context keys.
from .._shared._lifespan import (  # noqa: E402, F401
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,
    shared_lifespan_ctx,
)
from .._shared.live import COMMON_EXCLUDES, live_walk  # noqa: E402

# ============================================================================
# Configuration
# ============================================================================


DEFAULT_CULTURE_HERITAGE_ROOT = pathlib.Path(
    os.getenv(
        "CULTURE_HERITAGE_ROOT",
        str(
            pathlib.Path(__file__).resolve().parents[5]
            / "leabharlann"
            / "gemini_deep_research"
            / "culture"
        ),
    )
)


# 100-row minimum upsert batch — required by the embedding-pipeline skill.
EMBED_MIN_BATCH_SIZE = 100

# HNSW-DROP-THRESHOLD: drop and rebuild the HNSW index if more than
# 50 vectors change between update runs.
HNSW_DROP_THRESHOLD = 50


# ============================================================================
# Data model
# ============================================================================


@dataclass
class CultureHeritageClaimChunk:
    """One embedded chunk of a BAML-extracted CultureHeritageClaim."""

    __coco_memo_type_id__ = "cianfhoghlaim.portfolio.CultureHeritageClaimChunk/v1"

    id: int
    pdf_sha256: str
    pdf_filename: str
    claim_index: int
    claim_text: str
    people_mentioned: list[str]
    places_mentioned: list[str]
    dates: list[str]
    evidence_quality: str
    wikipedia_links: list[str]
    confidence: float
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


# ============================================================================
# CocoIndex v1 App — canonical pattern
# ============================================================================


def _make_app() -> Any:
    """Construct the culture_heritage_embedding v1 App. Returns None when
    cocoindex is missing or the optional dependency chain is incomplete.
    """
    if not COCOINDEX_AVAILABLE:
        return None

    @coco.fn(memo=True)
    async def process_culture_heritage_jsonl(  # type: ignore[no-redef]
        jsonl_file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget[CultureHeritageClaimChunk],  # type: ignore[valid-type]
    ) -> int:
        """Read one BAML-extracted JSONL of CultureHeritageClaim rows,
        embed each, and upsert into the LanceDB table target.

        The JSONL format is the output of `baml/processing/culture_extraction.baml`'s
        `ExtractCultureHeritageClaims` function: one claim per line, each
        line is JSON with the same fields as `CultureHeritageClaimChunk`.
        """
        raw_text = await jsonl_file.read_text()
        rows: list[dict[str, Any]] = []
        text_to_embed: list[str] = []
        for line in raw_text.splitlines():
            line = line.strip()
            if not line:
                continue
            claim = json.loads(line)
            text_to_embed.append(claim["claim_text"])
            rows.append(claim)

        if not rows:
            logger.info(
                "culture_heritage_empty_file",
                path=str(jsonl_file.file_path),
            )
            return 0

        embedder = coco.use_context(EMBEDDER)  # type: ignore[union-attr]
        embeddings = await asyncio.gather(
            *(embedder.embed(t) for t in text_to_embed)
        )

        id_gen = IdGenerator()  # type: ignore[misc]
        for claim, embedding in zip(rows, embeddings, strict=True):
            chunk_id = await id_gen.next_id(
                f"culture_heritage_claim:{claim['pdf_sha256']}_{claim['claim_index']}"
            )
            table.declare_row(
                row=CultureHeritageClaimChunk(
                    id=chunk_id,
                    pdf_sha256=claim["pdf_sha256"],
                    pdf_filename=claim["pdf_filename"],
                    claim_index=claim["claim_index"],
                    claim_text=claim["claim_text"],
                    people_mentioned=claim.get("people_mentioned", []),
                    places_mentioned=claim.get("places_mentioned", []),
                    dates=claim.get("dates", []),
                    evidence_quality=claim.get("evidence_quality", "unknown"),
                    wikipedia_links=claim.get("wikipedia_links", []),
                    confidence=claim.get("confidence", 0.0),
                    embedding=embedding,
                )
            )

        logger.info(
            "culture_heritage_processed",
            path=str(jsonl_file.file_path),
            rows=len(rows),
        )
        return len(rows)

    @coco.fn
    async def culture_heritage_embedding_app_main(  # type: ignore[no-redef]
        source_root: pathlib.Path,
    ) -> None:
        """App entry point: walk the source directory, mount the LanceDB
        target, and process every JSONL file.
        """
        table = await lancedb.mount_table_target(  # type: ignore[union-attr]
            LANCE_DB,
            "culture_heritage_chunks",
            await lancedb.TableSchema.from_class(  # type: ignore[union-attr]
                CultureHeritageClaimChunk,
                primary_key=["id"],
            ),
        )
        table.declare_vector_index(column="embedding")  # R4
        table.declare_fts_index(column="claim_text")
        files = live_walk(
            source_root,
            path_matcher=PatternFilePathMatcher(
                included_patterns=["**/*.jsonl"],
                excluded_patterns=list(COMMON_EXCLUDES),
            ),
        )
        await coco.mount_each(process_culture_heritage_jsonl, files.items(), table)

    return coco.App(  # type: ignore[union-attr]
        coco.AppConfig(name="culture_heritage_embedding"),  # type: ignore[union-attr]
        culture_heritage_embedding_app_main,
        source_root=DEFAULT_CULTURE_HERITAGE_ROOT,
    )


culture_heritage_embedding_app = _make_app()


# ============================================================================
# CLI entry point — `python -m cianfhoghlaim.cocoindex_flows.culture_heritage_embedding update`
# ============================================================================


def main() -> int:
    """Run `cocoindex update` against the culture_heritage_embedding App.

    The Dagster asset `culture_heritage_embed` invokes this via subprocess.
    """
    if not COCOINDEX_AVAILABLE:
        logger.error("cocoindex_not_installed", app="culture_heritage_embedding")
        return 1
    import subprocess

    result = subprocess.run(
        [
            "cocoindex",
            "update",
            "--app",
            "culture_heritage_embedding",
        ],
        check=False,
    )
    return result.returncode


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
