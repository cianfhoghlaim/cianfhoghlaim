"""Curriculum search tools for Tuatha MMO ADK agents (`agents.adk.tools.tuatha_curriculum_search`).

Delegates directly to the canonical Lakehouse-wired `agents.tools.curriculum`
(`open_lance_store()` + 768-d `EmbeddingGemma2Embedder` + `lakehouse_connection()`).
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from agents.tools.curriculum import (
    get_learning_outcomes as _canonical_get_outcomes,
)
from agents.tools.curriculum import (
    search_curriculum as _canonical_search_curriculum,
)


class CurriculumResult(BaseModel):
    """A curriculum search result."""

    id: str
    title: str
    content: str
    nation: str
    language: str
    level: str
    subject: str
    learning_outcomes: list[str] = Field(default_factory=list)
    score: float


class CurriculumSearchResults(BaseModel):
    """Results from curriculum search."""

    query: str
    results: list[CurriculumResult]
    total: int


class LearningOutcome(BaseModel):
    """A curriculum learning outcome."""

    id: str
    description: str
    subject: str
    level: str
    nation: str
    prerequisites: list[str] = Field(default_factory=list)
    related_topics: list[str] = Field(default_factory=list)


async def search_curriculum(
    query: str,
    nation: str | None = None,
    language: str | None = None,
    level: str | None = None,
    subject: str | None = None,
    limit: int = 10,
) -> CurriculumSearchResults:
    """Search Celtic & British Isles curriculum content via canonical Lakehouse tools."""
    hits = await _canonical_search_curriculum(
        query=query,
        nation=nation,
        subject=subject,
        language=language,
        levels=[level] if level else None,
        limit=limit,
    )
    results = [
        CurriculumResult(
            id=h.learning_outcome_code or f"curr-{idx}",
            title=f"{h.subject} ({h.nation})",
            content=h.text,
            nation=h.nation,
            language=h.language,
            level=level or "secondary",
            subject=h.subject,
            learning_outcomes=[h.learning_outcome_code] if h.learning_outcome_code else [],
            score=h.score,
        )
        for idx, h in enumerate(hits, start=1)
    ]
    return CurriculumSearchResults(query=query, results=results, total=len(results))


async def get_learning_outcomes(
    topic: str,
    nation: str | None = None,
    level: str | None = None,
) -> list[LearningOutcome]:
    """Retrieve curriculum learning outcomes for a topic from LanceDB/DuckLake."""
    rows = await _canonical_get_outcomes(
        nation=nation or "ireland",
        subject=topic,
        stage=level,
    )
    return [
        LearningOutcome(
            id=str(r.get("code") or f"lo-{idx}"),
            description=str(r.get("text") or ""),
            subject=str(r.get("strand") or topic),
            level=str(r.get("stage") or level or "secondary"),
            nation=nation or "ireland",
        )
        for idx, r in enumerate(rows, start=1)
    ]


CELTIC_SUBJECTS = {
    "ga": {
        "teanga": "Irish Language",
        "litríocht": "Irish Literature",
        "gramadach": "Grammar",
        "stair": "History",
        "béaloideas": "Folklore",
    },
    "gd": {
        "gàidhlig": "Scottish Gaelic",
        "litreachas": "Gaelic Literature",
        "gràmar": "Grammar",
        "eachdraidh": "History",
        "beul-aithris": "Oral Tradition",
    },
    "cy": {
        "cymraeg": "Welsh Language",
        "llenyddiaeth": "Welsh Literature",
        "gramadeg": "Grammar",
        "hanes": "History",
        "chwedloniaeth": "Mythology",
    },
}

EDUCATION_LEVELS = {
    "ireland": {
        "primary": [
            "junior_infants",
            "senior_infants",
            "1st_class",
            "2nd_class",
            "3rd_class",
            "4th_class",
            "5th_class",
            "6th_class",
        ],
        "secondary": [
            "1st_year",
            "2nd_year",
            "3rd_year",
            "transition_year",
            "5th_year",
            "6th_year",
        ],
        "higher": ["undergraduate", "postgraduate"],
    },
    "scotland": {
        "primary": ["p1", "p2", "p3", "p4", "p5", "p6", "p7"],
        "secondary": ["s1", "s2", "s3", "s4", "s5", "s6"],
        "higher": ["undergraduate", "postgraduate"],
    },
    "wales": {
        "primary": ["foundation", "ks1", "ks2"],
        "secondary": ["ks3", "ks4", "ks5"],
        "higher": ["undergraduate", "postgraduate"],
    },
}

__all__ = [
    "CELTIC_SUBJECTS",
    "EDUCATION_LEVELS",
    "CurriculumResult",
    "CurriculumSearchResults",
    "LearningOutcome",
    "get_learning_outcomes",
    "search_curriculum",
]
