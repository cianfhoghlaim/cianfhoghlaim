"""Semantic Search API Routes (`agents.api._cianfhoghlaim_api.routes.search`).

Unified hybrid search across LanceDB (`open_lance_store()` + 768-d `EmbeddingGemma2Embedder`)
and DuckLake (`lakehouse_connection`) across curriculum, folklore, terminology, and pronunciation.
"""
from __future__ import annotations

from enum import StrEnum
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from agents.tools.corpus import search_corpus_async
from agents.tools.curriculum import search_curriculum as tool_search_curriculum
from agents.tools.translation import search_terminology_async
from cianfhoghlaim.dlt_common import open_lance_store

router = APIRouter(prefix="/search", tags=["search"])


class SearchDomain(StrEnum):
    """Available search domains."""

    CURRICULUM = "curriculum"
    FOLKLORE = "folklore"
    TERMINOLOGY = "terminology"
    PRONUNCIATION = "pronunciation"
    ALL = "all"


class LanguageFilter(StrEnum):
    """Language filter options."""

    EN = "en"
    GA = "ga"
    GD = "gd"
    CY = "cy"
    GV = "gv"
    KW = "kw"
    BR = "br"
    ALL = "all"


class NationFilter(StrEnum):
    """Nation filter options."""

    IRELAND = "ireland"
    ENGLAND = "england"
    SCOTLAND = "scotland"
    WALES = "wales"
    NORTHERN_IRELAND = "northern_ireland"
    ISLE_OF_MAN = "isle_of_man"
    ALL = "all"


class SearchRequest(BaseModel):
    """Search request body."""

    query: str = Field(..., min_length=2, max_length=1000, description="Search query text")
    domain: SearchDomain = Field(default=SearchDomain.ALL, description="Domain to search")
    language: LanguageFilter = Field(default=LanguageFilter.ALL, description="Filter by language")
    nation: NationFilter = Field(default=NationFilter.ALL, description="Filter by nation")
    limit: int = Field(default=20, ge=1, le=100, description="Maximum results to return")
    offset: int = Field(default=0, ge=0, description="Results offset for pagination")
    include_translations: bool = Field(default=False, description="Include translated versions")


class SearchResult(BaseModel):
    """Individual search result."""

    id: str
    title: str | None = None
    content: str
    domain: str
    language: str | None = None
    nation: str | None = None
    source: str | None = None
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    """Search response."""

    query: str
    domain: str
    total_results: int
    results: list[SearchResult]
    facets: dict[str, dict[str, int]] = Field(default_factory=dict)


class SimilarRequest(BaseModel):
    """Similar content request."""

    source_id: str = Field(..., description="Source document ID")
    domain: SearchDomain = Field(default=SearchDomain.ALL)
    limit: int = Field(default=10, ge=1, le=50)


class SemanticSearcher:
    """768-d `EmbeddingGemma2Embedder` + `open_lance_store()` + Lakehouse tool searcher."""

    def __init__(self, lancedb_uri: str | None = None) -> None:
        self.lancedb_uri = lancedb_uri

    async def search_async(
        self,
        query: str,
        domain: SearchDomain = SearchDomain.ALL,
        language: str | None = None,
        nation: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        all_results: list[dict[str, Any]] = []
        fetch_cap = limit + offset

        if domain in {SearchDomain.CURRICULUM, SearchDomain.ALL}:
            curr_hits = await tool_search_curriculum(
                query=query,
                nation=nation,
                language=language,
                limit=fetch_cap,
            )
            for idx, h in enumerate(curr_hits):
                all_results.append(
                    {
                        "id": h.learning_outcome_code or f"curr-{idx}",
                        "title": h.subject,
                        "content": h.text[:500],
                        "domain": "curriculum",
                        "language": h.language,
                        "nation": h.nation,
                        "source": "lakehouse_curriculum",
                        "score": float(h.score),
                        "metadata": {"subject": h.subject},
                    }
                )

        if domain in {SearchDomain.FOLKLORE, SearchDomain.PRONUNCIATION, SearchDomain.ALL}:
            corpus_type = "folklore" if domain == SearchDomain.FOLKLORE else None
            corp_hits = await search_corpus_async(
                query=query,
                language=language,
                corpus_type=corpus_type,
                limit=fetch_cap,
            )
            for idx, r in enumerate(corp_hits):
                all_results.append(
                    {
                        "id": str(r.get("id") or f"corpus-{idx}"),
                        "title": r.get("title"),
                        "content": str(r.get("content") or "")[:500],
                        "domain": "folklore" if domain == SearchDomain.FOLKLORE else str(r.get("corpus") or "folklore"),
                        "language": r.get("language"),
                        "nation": nation or "ireland",
                        "source": str(r.get("source") or "duchas"),
                        "score": float(r.get("score") or 0.75),
                        "metadata": {k: v for k, v in r.items() if k not in {"id", "title", "content", "score"}},
                    }
                )

        if domain in {SearchDomain.TERMINOLOGY, SearchDomain.ALL}:
            term_hits = await search_terminology_async(term=query, limit=fetch_cap)
            for idx, t in enumerate(term_hits):
                en = str(t.get("en") or "")
                ga = str(t.get("ga") or "")
                all_results.append(
                    {
                        "id": f"term-{idx}-{ga or en}",
                        "title": f"{en} <-> {ga}".strip(" <->"),
                        "content": f"GA: {ga} | EN: {en} ({t.get('domain', 'general')})",
                        "domain": "terminology",
                        "language": language or "ga",
                        "nation": "ireland",
                        "source": str(t.get("source") or "tearma"),
                        "score": 0.9,
                        "metadata": dict(t),
                    }
                )

        all_results.sort(key=lambda x: x["score"], reverse=True)
        total = len(all_results)
        return all_results[offset : offset + limit], total

    def find_similar(
        self,
        source_id: str,
        domain: SearchDomain = SearchDomain.ALL,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        _ = domain
        try:
            db = open_lance_store(self.lancedb_uri)
            listing = db.list_tables()
            existing = set(getattr(listing, "tables", listing))
            if "cianfhoghlaim_extracted_chunks" not in existing:
                return []
            tbl = db.open_table("cianfhoghlaim_extracted_chunks")
            rows = tbl.to_arrow().to_pylist()
            source_doc = next(
                (r for r in rows if str(r.get("chunk_id") or r.get("id") or "") == source_id),
                None,
            )
            if not source_doc or "vector" not in source_doc:
                return []
            hits = tbl.search(source_doc["vector"], vector_column_name="vector").limit(limit + 1).to_list()
            out: list[dict[str, Any]] = []
            for r in hits:
                rid = str(r.get("chunk_id") or r.get("id") or "")
                if rid == source_id:
                    continue
                dist = float(r.get("_distance", 0.0))
                out.append(
                    {
                        "id": rid,
                        "title": r.get("filename") or r.get("title"),
                        "content": str(r.get("text") or r.get("content") or "")[:500],
                        "domain": "curriculum",
                        "score": round(1.0 / (1.0 + max(dist, 0.0)), 4),
                    }
                )
            return out[:limit]
        except Exception:
            return []


_searcher: SemanticSearcher | None = None


def get_searcher() -> SemanticSearcher:
    global _searcher
    if _searcher is None:
        _searcher = SemanticSearcher()
    return _searcher


@router.post("/curriculum", response_model=SearchResponse)
async def search_curriculum(request: SearchRequest) -> SearchResponse:
    results, total = await get_searcher().search_async(
        query=request.query,
        domain=SearchDomain.CURRICULUM,
        language=request.language.value if request.language != LanguageFilter.ALL else None,
        nation=request.nation.value if request.nation != NationFilter.ALL else None,
        limit=request.limit,
        offset=request.offset,
    )
    return SearchResponse(
        query=request.query,
        domain="curriculum",
        total_results=total,
        results=[SearchResult(**r) for r in results],
    )


@router.post("/folklore", response_model=SearchResponse)
async def search_folklore(request: SearchRequest) -> SearchResponse:
    results, total = await get_searcher().search_async(
        query=request.query,
        domain=SearchDomain.FOLKLORE,
        language=request.language.value if request.language != LanguageFilter.ALL else None,
        limit=request.limit,
        offset=request.offset,
    )
    return SearchResponse(
        query=request.query,
        domain="folklore",
        total_results=total,
        results=[SearchResult(**r) for r in results],
    )


@router.post("/terminology", response_model=SearchResponse)
async def search_terminology(request: SearchRequest) -> SearchResponse:
    results, total = await get_searcher().search_async(
        query=request.query,
        domain=SearchDomain.TERMINOLOGY,
        limit=request.limit,
        offset=request.offset,
    )
    return SearchResponse(
        query=request.query,
        domain="terminology",
        total_results=total,
        results=[SearchResult(**r) for r in results],
    )


@router.post("/unified", response_model=SearchResponse)
async def search_unified(request: SearchRequest) -> SearchResponse:
    results, total = await get_searcher().search_async(
        query=request.query,
        domain=SearchDomain.ALL,
        language=request.language.value if request.language != LanguageFilter.ALL else None,
        nation=request.nation.value if request.nation != NationFilter.ALL else None,
        limit=request.limit,
        offset=request.offset,
    )
    facets: dict[str, dict[str, int]] = {"domain": {}, "language": {}, "nation": {}}
    for r in results:
        d = r.get("domain", "unknown")
        facets["domain"][d] = facets["domain"].get(d, 0) + 1
        lang = r.get("language") or "unknown"
        facets["language"][lang] = facets["language"].get(lang, 0) + 1
        nat = r.get("nation") or "unknown"
        facets["nation"][nat] = facets["nation"].get(nat, 0) + 1
    return SearchResponse(
        query=request.query,
        domain="all",
        total_results=total,
        results=[SearchResult(**r) for r in results],
        facets=facets,
    )


@router.get("/similar/{source_id}")
async def find_similar(
    source_id: str,
    domain: SearchDomain = SearchDomain.ALL,
    limit: int = Query(default=10, ge=1, le=50),
) -> list[SearchResult]:
    results = get_searcher().find_similar(source_id=source_id, domain=domain, limit=limit)
    if not results:
        raise HTTPException(status_code=404, detail=f"Source document not found: {source_id}")
    return [SearchResult(**r) for r in results]
