"""Culture Heritage Claims CocoIndex 1.4 App — embeds `CultureHeritageClaim` JSONL & DuckLake records."""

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

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,
)
from .._shared.ducklake_source import read_ducklake_rows, resolve_leabharlann_dir
from .._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]
    COCOINDEX_AVAILABLE = False

LANCEDB_TABLE = "culture_heritage_chunks"
DEFAULT_CULTURE_HERITAGE_ROOT = pathlib.Path(
    os.getenv(
        "CULTURE_HERITAGE_ROOT",
        str(resolve_leabharlann_dir() / "gemini_deep_research" / "culture"),
    )
)
DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.cultural_heritage.culture_claims",
    "cultural_heritage.culture_claims",
)


@dataclass
class CultureHeritageClaimChunk:
    """One embedded chunk of a Pydantic v2-extracted `CultureHeritageClaim`."""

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
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _make_app() -> Any:
    if not COCOINDEX_AVAILABLE:
        return None

    @coco.fn(memo=True)
    async def process_claim_record(claim: dict[str, Any], table: Any) -> None:
        claim_text = str(claim.get("claim_text") or "").strip()
        if not claim_text:
            return
        embedder = coco.use_context(EMBEDDER)
        embedding = await embedder.embed(claim_text, prompt_name="Document")
        id_gen = IdGenerator()  # type: ignore[misc]
        pdf_sha = str(claim.get("pdf_sha256") or "ducklake")
        claim_idx = int(claim.get("claim_index", 0) or 0)
        chunk_id = await id_gen.next_id(f"culture_heritage_claim:{pdf_sha}_{claim_idx}")
        table.declare_row(
            row=CultureHeritageClaimChunk(
                id=chunk_id,
                pdf_sha256=pdf_sha,
                pdf_filename=str(claim.get("pdf_filename") or ""),
                claim_index=claim_idx,
                claim_text=claim_text,
                people_mentioned=list(claim.get("people_mentioned") or []),
                places_mentioned=list(claim.get("places_mentioned") or []),
                dates=list(claim.get("dates") or []),
                evidence_quality=str(claim.get("evidence_quality") or "unknown"),
                wikipedia_links=list(claim.get("wikipedia_links") or []),
                confidence=float(claim.get("confidence", 0.0) or 0.0),
                embedding=embedding,
            )
        )

    @coco.fn(memo=True)
    async def process_culture_heritage_jsonl(
        jsonl_file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget[CultureHeritageClaimChunk],  # type: ignore[valid-type]
    ) -> int:
        raw_text = await jsonl_file.read_text()
        rows: list[dict[str, Any]] = []
        for line in raw_text.splitlines():
            cleaned = line.strip()
            if cleaned:
                rows.append(json.loads(cleaned))
        if not rows:
            return 0
        await asyncio.gather(*(process_claim_record(r, table) for r in rows))
        return len(rows)

    @coco.fn
    async def culture_heritage_embedding_app_main(source_root: pathlib.Path) -> None:
        table = await lancedb.mount_table_target(
            LANCE_DB,
            LANCEDB_TABLE,
            await lancedb.TableSchema.from_class(
                CultureHeritageClaimChunk,
                primary_key=["id"],
            ),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="claim_text")

        for row in read_ducklake_rows(DUCKLAKE_TABLES):
            await process_claim_record(row, table)

        if source_root.is_dir():
            files = live_walk(
                source_root,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.jsonl"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(process_culture_heritage_jsonl, files.items(), table)

    return coco.App(
        coco.AppConfig(name="culture_heritage_embedding"),
        culture_heritage_embedding_app_main,
        source_root=DEFAULT_CULTURE_HERITAGE_ROOT,
    )


culture_heritage_embedding_app = _make_app()
app = culture_heritage_embedding_app


def main() -> int:
    if not COCOINDEX_AVAILABLE:
        logger.error("cocoindex_not_installed", app="culture_heritage_embedding")
        return 1
    import subprocess

    result = subprocess.run(
        ["cocoindex", "update", "--app", "culture_heritage_embedding"],
        check=False,
    )
    return result.returncode


CULTURAL_HERITAGE_TABLE = LANCEDB_TABLE
CulturalHeritageChunk = CultureHeritageClaimChunk
cultural_heritage_embedding_app = culture_heritage_embedding_app

__all__ = [
    "COCOINDEX_AVAILABLE",
    "CULTURAL_HERITAGE_TABLE",
    "DEFAULT_CULTURE_HERITAGE_ROOT",
    "DUCKLAKE_TABLES",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "CulturalHeritageChunk",
    "CultureHeritageClaimChunk",
    "app",
    "cultural_heritage_embedding_app",
    "culture_heritage_embedding_app",
    "main",
    "shared_lifespan",
]


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
