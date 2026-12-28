"""Recursive Formative Codebase Pedagogy CocoIndex 1.4 App (`DevFormativeIndex`).

Reads sanitized transferable learning outcomes from DuckDB (`stedding/dev_telemetry/dev_analytics.duckdb`
or attached DuckLake `cianfhoghlaim.dev_analytics.formative_learning_outcomes`) and mounts the
`dev_formative_chunks` LanceDB table with vector + BM25 FTS indexes for hybrid RRF recall.

R1-R4 + R6 conformant:
- Imports `shared_lifespan`, `EMBEDDER`, `LANCE_DB` from `_shared._lifespan`
- Zero unapproved ContextKeys
- Module-scope `app = coco.App(...)`
- Stable `__coco_memo_type_id__`, `coco.timeout`, and `coco.stats_group("dev_formative")`
"""

from __future__ import annotations

import asyncio
import datetime
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import numpy as np
import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,  # noqa: F401 — registers canonical lifespan
)
from .._shared.cocoindex_query_api import async_hybrid_search_lance_table
from .._shared.ducklake_source import read_ducklake_rows

if COCOINDEX_AVAILABLE:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
else:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

logger = structlog.get_logger(__name__)

LANCEDB_TABLE = "dev_formative_chunks"
REFRESH_INTERVAL_SECS = int(os.getenv("DEV_FORMATIVE_REFRESH_SECS", "1800"))
DEFAULT_DUCKDB_PATH = Path(
    os.getenv(
        "DEV_ANALYTICS_DUCKDB_PATH",
        str(Path(__file__).resolve().parents[2] / "stedding" / "dev_telemetry" / "dev_pedagogy_tracker.duckdb"),
    )
)


@dataclass
class DevFormativeChunk:
    """One embedded sanitized learning outcome linked to a repository directory scope."""

    __coco_memo_type_id__ = "cianfhoghlaim.local.DevFormativeChunk/v1"

    outcome_id: str
    directory_scope: str
    primm_stage: str
    evidence_rung: str
    chunk_text: str
    evidence_commit_sha: str
    embedding: Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


def _load_outcomes_sync(duckdb_path: str) -> dict[str, dict[str, Any]]:
    explicit = Path(duckdb_path) if duckdb_path and Path(duckdb_path).exists() else None
    rows = read_ducklake_rows(
        ("dev_analytics.formative_learning_outcomes", "cianfhoghlaim.dev_analytics.formative_learning_outcomes"),
        duckdb_path=explicit,
    )
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        oid = str(row.get("outcome_id") or "")
        if oid:
            out[oid] = row
    return out


if COCOINDEX_AVAILABLE and coco is not None:

    @coco.fn(memo=True)
    async def process_outcome(
        row: dict[str, Any],
        table: lancedb.TableTarget[DevFormativeChunk],  # type: ignore[valid-type]
    ) -> None:
        text = (
            f"[{row.get('directory_scope', '')}] ({row.get('primm_stage', '')} / "
            f"{row.get('evidence_rung', '')}) "
            f"Pitfall: {row.get('pitfall_observed', '')} "
            f"Corrective pattern: {row.get('corrective_pattern', '')}"
        ).strip()
        if not text:
            return
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        with coco.timeout(datetime.timedelta(seconds=45)):
            vec = await embedder.embed(text)
        table.declare_row(
            row=DevFormativeChunk(
                outcome_id=str(row.get("outcome_id") or ""),
                directory_scope=str(row.get("directory_scope") or ""),
                primm_stage=str(row.get("primm_stage") or ""),
                evidence_rung=str(row.get("evidence_rung") or ""),
                chunk_text=text,
                evidence_commit_sha=str(row.get("evidence_commit_sha") or ""),
                embedding=vec,
            )
        )

    @coco.fn
    async def _poll_outcomes(
        duckdb_path: str,
        table: lancedb.TableTarget[DevFormativeChunk],  # type: ignore[valid-type]
    ) -> None:
        items = await asyncio.to_thread(_load_outcomes_sync, duckdb_path)
        with coco.stats_group("dev_formative"):
            await coco.mount_each(process_outcome, items.items(), table)

    @coco.fn
    async def dev_formative_app_main(duckdb_path: str) -> None:
        table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                DevFormativeChunk,
                primary_key=["outcome_id"],
            ),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="chunk_text")

        refresher = coco.auto_refresh(
            _poll_outcomes,
            interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
        )
        await coco.mount(refresher, duckdb_path, table)

    app = coco.App(
        coco.AppConfig(name="DevFormativeIndex"),
        dev_formative_app_main,
        duckdb_path=str(DEFAULT_DUCKDB_PATH),
    )
else:  # pragma: no cover
    app = None  # type: ignore[assignment]


async def search_dev_formative_lessons(query: str, *, limit: int = 8) -> list[dict[str, Any]]:
    """Hybrid RRF search over sanitized formative engineering learning outcomes."""
    return await async_hybrid_search_lance_table(
        LANCEDB_TABLE,
        query,
        limit=limit,
        text_column="chunk_text",
    )


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_DUCKDB_PATH",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "DevFormativeChunk",
    "app",
    "search_dev_formative_lessons",
    "shared_lifespan",
]
