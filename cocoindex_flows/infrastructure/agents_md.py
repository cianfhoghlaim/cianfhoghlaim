"""
AGENTS.md CocoIndex v1 App — the canonical AGENTS.md discovery surface.

Indexes the root `AGENTS.md` + the 5 per-area AGENTS.md files (oideachais,
meaisinfhoghlaim, tuatha, croilar, bonneagar) into a new `agents_md`
LanceDB table. Chunked at 2048 tokens with 256-token overlap; embedded
with shared `EMBEDDER` (`google/embeddinggemma-2`, 768-d default). Companion Dagster asset: `agents_md_index`.

This is one of the 4 v1 Apps added in the
`2026-06-30-agent-platform-cluster-hermes-cocoindex` change. Brings
the v1 App count from 13 → 17.

Source: `localfs.walk_dir(include_patterns=["**/AGENTS.md"], depth=3)`
— only the per-area AGENTS.md files, not the 100+ nested `agents.md`
instances in `node_modules`.

Query helper: `await search_agents_md(query, area=None, limit=10)`.
"""
from __future__ import annotations

import asyncio
import datetime
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import numpy as np
import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,  # noqa: F401
)
from .._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

# CocoIndex is optional — degrade gracefully if not installed.
try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb, localfs  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]

    if COCOINDEX_AVAILABLE:
        from .._shared._lifespan import LANCE_DB  # type: ignore[assignment]
    else:
        LANCE_DB = None  # type: ignore[assignment]
except ImportError as e:
    logger.warning("agents_md_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    localfs = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    LANCE_DB = None  # type: ignore[assignment]


# =============================================================================
# Configuration
# =============================================================================


LANCEDB_TABLE = "agents_md"
CHUNK_SIZE = 2048
CHUNK_OVERLAP = 256
REFRESH_INTERVAL_SECS = 300  # 5 min

# Default source root: the monorepo root
DEFAULT_REPO_ROOT = pathlib.Path(
    os.getenv(
        "AGENTS_MD_REPO_ROOT",
        str(pathlib.Path(__file__).resolve().parents[2]),
    )
)

# The 6 canonical AGENTS.md files (root + 5 per-area)
CANONICAL_AREAS = ["cianfhoghlaim", "meaisinfhoghlaim", "tuatha", "croilar", "bonneagar"]


# =============================================================================
# Data model
# =============================================================================


@dataclass
class AgentsMdRecord:
    """One row per 2048-char chunk of an AGENTS.md file."""

    __coco_memo_type_id__ = "cianfhoghlaim.infrastructure.AgentsMdRecord/v1"

    id: int
    area: str  # "cianfhoghlaim" | "meaisinfhoghlaim" | "tuatha" | "croilar" | "bonneagar" | "root"
    file_path: str
    chunk_index: int
    text: str
    routing_tables: str  # serialized JSON of the 4 markdown table blocks
    embedding: Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


# =============================================================================
# CocoIndex v1 App
# =============================================================================


_splitter = RecursiveSplitter() if COCOINDEX_AVAILABLE else None  # type: ignore[misc]


def _detect_area(file_path: str) -> str:
    """Detect which of the 6 canonical areas the AGENTS.md file belongs to."""
    p = pathlib.Path(file_path)
    if p.name == "AGENTS.md" and p.parent == DEFAULT_REPO_ROOT:
        return "root"
    for area in CANONICAL_AREAS:
        if p.name == "AGENTS.md" and area in p.parts:
            return area
    return "root"


def _extract_routing_tables(content: str) -> str:
    """Extract the 4 routing-table blocks from the AGENTS.md file as JSON."""
    import json

    tables: list[dict[str, str]] = []
    current_heading = ""
    in_table = False
    current_table: list[str] = []
    for line in content.split("\n"):
        if line.startswith("#"):
            if current_table and current_heading:
                tables.append({"heading": current_heading, "table": "\n".join(current_table)})
                current_table = []
            current_heading = line.lstrip("#").strip()
            in_table = False
        elif line.startswith("|") and line.endswith("|"):
            in_table = True
            current_table.append(line)
        elif in_table and not line.strip():
            if current_table and current_heading:
                tables.append({"heading": current_heading, "table": "\n".join(current_table)})
                current_table = []
            in_table = False
    if current_table and current_heading:
        tables.append({"heading": current_heading, "table": "\n".join(current_table)})
    return json.dumps(tables)


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_agents_md_file(
        file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget,  # type: ignore[valid-type]
    ) -> int:
        """Parse one AGENTS.md file, chunk, batch-embed, and declare LanceDB rows."""
        text = await file.read_text()
        if not text.strip():
            return 0
        file_path = file.file_path.path.as_posix()
        area = _detect_area(file_path)
        routing_tables = _extract_routing_tables(text)
        chunks = _splitter.split(  # type: ignore[union-attr]
            text,
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            language="markdown",
        )
        if not chunks:
            return 0
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        with coco.timeout(datetime.timedelta(seconds=30)):
            embeddings = await asyncio.gather(*(embedder.embed(c.text) for c in chunks))
        id_gen = IdGenerator()
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
            table.declare_row(
                row=AgentsMdRecord(
                    id=await id_gen.next_id(f"{area}::{i}::{chunk.text[:80]}"),
                    area=area,
                    file_path=file_path,
                    chunk_index=i,
                    text=chunk.text,
                    routing_tables=routing_tables,
                    embedding=embedding,
                )
            )
        return len(chunks)

    @coco.fn
    async def agents_md_app_main(repo_root: pathlib.Path) -> None:
        """Index the canonical AGENTS.md files into the agents_md LanceDB table."""
        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(AgentsMdRecord, primary_key=["id"]),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        files = live_walk(
            repo_root,
            path_matcher=PatternFilePathMatcher(
                included_patterns=[
                    "AGENTS.md",
                    "**/cianfhoghlaim/AGENTS.md",
                    "**/meaisinfhoghlaim/AGENTS.md",
                    "**/tuatha/AGENTS.md",
                    "**/croilar/AGENTS.md",
                    "**/bonneagar/AGENTS.md",
                ],
                excluded_patterns=[*COMMON_EXCLUDES, "**/stedding", "**/stedding/**"],
            ),
            live=True,
            rescan_interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
        )
        with coco.stats_group("agents_md"):
            await coco.mount_each(process_agents_md_file, files.items(), target_table)

    agents_md_app = coco.App(
        coco.AppConfig(name="AgentsMd"),
        agents_md_app_main,
        repo_root=DEFAULT_REPO_ROOT,
    )
else:
    agents_md_app = None  # type: ignore[assignment]


# =============================================================================
# Query helpers (the public API)
# =============================================================================


async def search_agents_md(
    query: str,
    area: str | None = None,
    limit: int = 10,
) -> list[AgentsMdRecord]:
    """Search the agents_md LanceDB table for the top-N matches.

    Parameters
    ----------
    query : str
        The natural-language query (e.g. "how do I add a new
        Docker Compose stack").
    area : str | None
        Filter to one of the 6 canonical areas
        ("cianfhoghlaim" | "meaisinfhoghlaim" | "tuatha" | "croilar"
        | "bonneagar" | "root"); default None = no filter.
    limit : int
        Number of results to return (default: 10).

    Returns
    -------
    list[AgentsMdRecord]
        Ranked matches, sorted by BGE-m3 cosine similarity.
    """
    if not COCOINDEX_AVAILABLE:
        logger.warning("search_agents_md: CocoIndex not available; returning empty list")
        return []

    from .._shared._lifespan import EMBEDDER  # type: ignore[assignment]
    from .._shared._lifespan import LANCE_DB as _LANCE_DB  # type: ignore[assignment]

    query_embedding = await EMBEDDER.embed(query)  # type: ignore[union-attr]

    where = ""
    if area is not None:
        where = f"area = '{area}'"

    results: list[AgentsMdRecord] = []
    async for record in _LANCE_DB.search(  # type: ignore[attr-defined]
        LANCEDB_TABLE,
        query_embedding=query_embedding,
        limit=limit,
        where=where,
    ):
        results.append(record)
    return results
