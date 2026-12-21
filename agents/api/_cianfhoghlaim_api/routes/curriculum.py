"""Curriculum API Routes (`agents.api._cianfhoghlaim_api.routes.curriculum`).

Wired end-to-end against canonical Cianfhoghlaim Lakehouse (`open_lance_store` +
768-d `EmbeddingGemma2Embedder` + `lakehouse_connection` DuckLake tables).
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel

from agents.tools.curriculum import (
    compare_curricula,
    get_curriculum_subjects,
    get_learning_outcomes,
    search_curriculum,
)
from cianfhoghlaim.dlt_common import lakehouse_connection, open_lance_store

logger = logging.getLogger(__name__)

router = APIRouter(tags=["curriculum"])


class CurriculumPage(BaseModel):
    """Curriculum page response."""

    id: str
    url: str | None = None
    title: str
    content: str
    source: str | None = None
    language: str = "en"
    subject: str | None = None
    level: str | None = None
    crawled_at: datetime | None = None


class LearningOutcome(BaseModel):
    """Learning outcome response."""

    id: str
    subject: str
    strand: str | None = None
    strand_unit: str | None = None
    outcome_text: str
    outcome_text_ga: str | None = None
    level: str | None = None
    class_group: str | None = None


class ComparisonResult(BaseModel):
    """Curriculum comparison result."""

    source_nation: str
    target_nation: str
    source_outcome: str
    target_outcome: str
    similarity_score: float
    alignment_type: str


@router.get("/api/curriculum/pages", response_model=list[CurriculumPage])
async def list_curriculum_pages(
    subject: str | None = Query(None, description="Filter by subject"),
    level: str | None = Query(None, description="Filter by level"),
    language: str | None = Query(None, description="Filter by language (en, ga)"),
    limit: int = Query(20, ge=1, le=100),
) -> list[CurriculumPage]:
    """List curriculum pages from LanceDB + DuckLake."""
    hits = await search_curriculum(
        query=subject or level or "curriculum learning outcomes",
        subject=subject,
        language=language,
        levels=[level] if level else None,
        limit=limit,
    )
    return [
        CurriculumPage(
            id=h.learning_outcome_code or f"page-{idx}",
            url=None,
            title=f"{h.subject} ({h.nation})",
            content=h.text[:500],
            source=h.nation,
            language=h.language,
            subject=h.subject,
            level=level or "secondary",
        )
        for idx, h in enumerate(hits)
    ]


@router.get("/api/curriculum/outcomes", response_model=list[LearningOutcome])
async def list_learning_outcomes(
    subject: str | None = Query(None, description="Filter by subject"),
    level: str | None = Query(None, description="Filter by level"),
    strand: str | None = Query(None, description="Filter by strand"),
    limit: int = Query(50, ge=1, le=200),
) -> list[LearningOutcome]:
    """List structured learning outcomes from LanceDB/DuckLake."""
    rows = await get_learning_outcomes(
        nation="ireland",
        subject=subject or "mathematics",
        stage=level,
    )
    if strand:
        rows = [r for r in rows if strand.lower() in str(r.get("text", "")).lower()]
    return [
        LearningOutcome(
            id=str(r.get("code") or f"LO-{idx}"),
            subject=subject or str(r.get("strand") or "curriculum"),
            strand=str(r.get("strand") or ""),
            outcome_text=str(r.get("text") or ""),
            outcome_text_ga=str(r.get("text") or "") if r.get("language") == "ga" else None,
            level=str(r.get("stage") or level or "secondary"),
        )
        for idx, r in enumerate(rows[:limit])
    ]


@router.get("/api/curriculum/subjects")
async def list_subjects(
    level: str = Query("leaving_cert"),
    nation: str = Query("ireland"),
) -> list[dict[str, Any]]:
    """List available subjects from DuckLake `lake.education.subjects`."""
    return await get_curriculum_subjects(level=level, nation=nation)


@router.get("/api/curriculum/stats")
async def curriculum_stats() -> dict[str, Any]:
    """Get curriculum statistics across DuckLake and LanceDB."""
    lance_tables: list[str] = []
    chunk_count = 0
    try:
        db = open_lance_store()
        listing = db.list_tables()
        lance_tables = list(getattr(listing, "tables", listing))
        for tname in ("cianfhoghlaim_extracted_chunks", "ni_roi_secondary_chunks"):
            if tname in lance_tables:
                chunk_count += db.open_table(tname).count_rows()
    except Exception:
        pass

    subject_count = 0
    try:
        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            row = conn.execute("SELECT COUNT(*) FROM lake.education.subjects").fetchone()
            subject_count = int(row[0]) if row else 0
    except Exception:
        pass

    return {
        "lakehouse_active": True,
        "indexed_chunks": chunk_count,
        "lance_tables": lance_tables,
        "ducklake_subjects": subject_count,
        "nations": ["ie", "eng", "sct", "wls", "ni", "im", "je", "gg"],
        "languages": ["en", "ga", "gd", "cy", "gv", "kw", "br"],
    }


@router.get("/api/curriculum/comparison")
async def comparison_metrics(
    topic: str = Query("algebra"),
) -> dict[str, Any]:
    """Cross-nation curriculum comparison grounded in LanceDB/DuckLake."""
    cmp = await compare_curricula(topic=topic)
    return cmp.model_dump()


@router.get("/api/health")
async def curriculum_health() -> dict[str, Any]:
    """Health check for curriculum Lakehouse endpoints."""
    db_status = "healthy"
    try:
        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            conn.execute("SELECT 1").fetchone()
    except Exception as exc:
        db_status = f"error: {exc}"

    vector_status = "healthy"
    try:
        open_lance_store()
    except Exception as exc:
        vector_status = f"error: {exc}"

    return {
        "status": "healthy" if db_status == "healthy" and vector_status == "healthy" else "degraded",
        "database": db_status,
        "vector_search": vector_status,
        "ag_ui": "enabled",
    }


@router.get("/api/curriculum/search/semantic")
async def semantic_search(
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, ge=1, le=50),
    nation: str | None = Query(None),
    subject: str | None = Query(None),
    level: str | None = Query(None),
) -> dict[str, Any]:
    """768-d EmbeddingGemma2 semantic search over curriculum chunks."""
    hits = await search_curriculum(
        query=q,
        nation=nation,
        subject=subject,
        levels=[level] if level else None,
        limit=limit,
    )
    return {
        "query": q,
        "count": len(hits),
        "results": [h.model_dump() for h in hits],
    }


@router.get("/api/curriculum/search/similar/{outcome_id}")
async def find_similar(
    outcome_id: str,
    limit: int = Query(5, ge=1, le=20),
) -> dict[str, Any]:
    """Find curriculum chunks similar to `outcome_id`."""
    hits = await search_curriculum(query=outcome_id, limit=limit)
    return {
        "outcome_id": outcome_id,
        "count": len(hits),
        "results": [h.model_dump() for h in hits],
    }
