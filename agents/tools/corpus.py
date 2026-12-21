"""Unified Celtic Corpus Search Tools (`agents.tools.corpus`).

Consolidates `corpus_search.py` (ADK functions) and `corpus_tools.py`
(Agno `CorpusSearchTools` Toolkit) on top of canonical `open_lance_store()`
(768-d `EmbeddingGemma2Embedder`) and `lakehouse_connection()` (DuckLake
`duchas_folklore`, `tearma_terminology`, `logainm_placenames`, `ainm_biographies`,
and `extracted_documents`).
"""
from __future__ import annotations

import json
import logging
from typing import Any, Literal

from pydantic import BaseModel, Field

from ._sync import run_async

logger = logging.getLogger(__name__)

try:
    from agno.tools import Toolkit
except ImportError:

    class Toolkit:  # type: ignore[no-redef]
        def __init__(self, name: str = "toolkit", **_kwargs: Any) -> None:
            self.name = name

        def register(self, _fn: Any) -> None:
            pass


class SearchResult(BaseModel):
    """A single corpus search result."""

    text: str = Field(description="Matching text content")
    source: str = Field(description="Source collection (duchas, canuint, ud, gaois, lakehouse)")
    language: str = Field(description="Language code")
    score: float = Field(description="Relevance score (0-1)")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    url: str | None = Field(default=None, description="Source URL if available")


class CorpusStats(BaseModel):
    """Statistics about the Celtic corpus across LanceDB and DuckLake."""

    total_documents: int
    by_language: dict[str, int]
    by_source: dict[str, int]
    total_tokens: int


class DictionaryEntry(BaseModel):
    """A dictionary or terminology lookup result."""

    headword: str = Field(description="Dictionary headword")
    language: str = Field(description="Language code")
    part_of_speech: str | None = Field(default=None, description="Part of speech")
    definition_ga: str | None = Field(default=None, description="Irish definition")
    definition_en: str | None = Field(default=None, description="English definition")
    examples: list[str] = Field(default_factory=list, description="Example sentences")
    etymology: str | None = Field(default=None, description="Etymology if available")
    related_words: list[str] = Field(default_factory=list, description="Related words")


def _detect_lang(text: str) -> str:
    return "ga" if any(ch in text for ch in "áéíóúÁÉÍÓÚ") else "en"


def _embed_query_768(query: str) -> list[float]:
    from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

    return EmbeddingGemma2Embedder(EmbedderConfig()).embed(query, role="query")


def _extract_lance_text(row: dict[str, Any]) -> str:
    """Extract canonical text payload from CocoIndex 1.4 or legacy LanceDB rows."""
    return str(
        row.get("text")
        or row.get("chunk_text")
        or row.get("embedded_text")
        or row.get("standardized_text")
        or row.get("content")
        or ""
    ).strip()


async def search_corpus_lancedb(
    query: str,
    languages: list[str] | None = None,
    sources: list[str] | None = None,
    limit: int = 10,
    min_score: float = 0.25,
) -> list[SearchResult]:
    """Search Celtic & British Isles corpora via `open_lance_store()` + 768-d EmbeddingGemma 2."""
    results_out: list[SearchResult] = []
    try:
        from cianfhoghlaim.dlt_common import open_lance_store

        db = open_lance_store()
        listing = db.list_tables()
        existing = set(getattr(listing, "tables", listing))
        candidate_tables = [
            t
            for t in (
                "cianfhoghlaim.language.duchas_chunks",
                "cianfhoghlaim.language.gaois_chunks",
                "cianfhoghlaim.language.canuint_chunks",
                "cianfhoghlaim.celtic.ud_chunks",
                "cianfhoghlaim.language.ud_celtic_chunks",
                "cianfhoghlaim.language.heritage_chunks",
                "cianfhoghlaim.language.hidden_heritages_chunks",
                "hidden_heritages_chunks",
                "cianfhoghlaim.heritage.celtic_mythology_chunks",
                "celtic_mythology_chunks",
                "cianfhoghlaim.celtic.curriculum_chunks",
                "cianfhoghlaim.corpus.extracted_chunks",
                "celtic_texts",
                "duchas_cbes",
                "cianfhoghlaim_extracted_chunks",
                "ni_roi_secondary_chunks",
            )
            if t in existing
        ]
        q_vec: list[float] | None = None
        for tbl_name in candidate_tables:
            if len(results_out) >= limit:
                break
            tbl = db.open_table(tbl_name)
            cols = set(tbl.schema.names)
            vec_col = "vector" if "vector" in cols else ("embedding" if "embedding" in cols else None)
            if vec_col is not None:
                if q_vec is None:
                    q_vec = _embed_query_768(query)
                rows = (
                    tbl.search(q_vec, vector_column_name=vec_col)
                    .limit(max(limit * 3, 15))
                    .to_list()
                )
            else:
                q_terms = [w.lower() for w in query.split() if len(w) > 2]
                all_rows = tbl.to_arrow().to_pylist()
                rows = [
                    r
                    for r in all_rows
                    if any(t in _extract_lance_text(r).lower() for t in q_terms)
                ][: limit * 2]

            for r in rows:
                text = _extract_lance_text(r)
                if not text:
                    continue
                lang = str(r.get("language") or _detect_lang(text))
                if languages and lang not in languages:
                    continue
                src = str(
                    r.get("source")
                    or ("duchas" if "duchas" in tbl_name else r.get("jurisdiction") or tbl_name)
                )
                if sources and src not in sources and not any(s in src.lower() for s in sources):
                    continue
                dist = float(r.get("_distance", 0.3))
                score = round(1.0 / (1.0 + max(dist, 0.0)), 4)
                if score < min_score:
                    continue
                results_out.append(
                    SearchResult(
                        text=text[:600],
                        source=src,
                        language=lang,
                        score=score,
                        metadata={
                            "doc_id": r.get("document_id") or r.get("doc_id") or r.get("chunk_id"),
                            "title": r.get("title") or r.get("filename"),
                            "table": tbl_name,
                        },
                        url=r.get("url") or r.get("source_url") or r.get("s3_uri"),
                    )
                )
                if len(results_out) >= limit:
                    break
    except Exception as exc:
        logger.warning("search_corpus_lancedb error: %s", exc)
    return results_out[:limit]


async def search_duchas_collection(
    query: str,
    collection: Literal["cbe", "cbes", "cbeg", "cbef"] = "cbes",
    county: str | None = None,
    school: str | None = None,
    limit: int = 10,
) -> list[SearchResult]:
    """Search the Dúchas.ie National Folklore Collection across DuckLake and LanceDB."""
    out: list[SearchResult] = []
    # 1. DuckLake `cultural_heritage_duchas_folklore.stories` / `duchas_folklore.stories` / legacy `cianfhoghlaim.duchas_folklore`
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
            q_like = f"%{query.strip()}%"
            for sql, params in (
                (
                    """
                    SELECT story_id, COALESCE(title, ''), transcript, county, school_name
                    FROM lake.cultural_heritage_duchas_folklore.stories
                    WHERE LOWER(transcript) LIKE LOWER(?) OR LOWER(COALESCE(title, '')) LIKE LOWER(?)
                    LIMIT ?
                    """,
                    [q_like, q_like, limit],
                ),
                (
                    """
                    SELECT story_id, COALESCE(title, ''), transcript, county, school_name
                    FROM lake.duchas_folklore.stories
                    WHERE LOWER(transcript) LIKE LOWER(?) OR LOWER(COALESCE(title, '')) LIKE LOWER(?)
                    LIMIT ?
                    """,
                    [q_like, q_like, limit],
                ),
                (
                    """
                    SELECT id, '', text, county, school
                    FROM lake.cianfhoghlaim.duchas_folklore
                    WHERE LOWER(text) LIKE LOWER(?)
                    LIMIT ?
                    """,
                    [q_like, limit],
                ),
            ):
                try:
                    rows = con.execute(sql, params).fetchall()
                except Exception:
                    continue
                for item_id, title, text, row_county, row_school in rows:
                    if county and county.lower() not in str(row_county or "").lower():
                        continue
                    if school and school.lower() not in str(row_school or "").lower():
                        continue
                    body = f"{title}: {text}" if title else str(text)
                    out.append(
                        SearchResult(
                            text=body[:600],
                            source="duchas",
                            language="ga",
                            score=0.85,
                            metadata={
                                "collection": collection,
                                "county": row_county,
                                "school": row_school,
                                "title": title or None,
                            },
                            url=f"https://www.duchas.ie/en/{collection}/{item_id}",
                        )
                    )
                if out:
                    break
    except Exception:
        pass

    if len(out) < limit:
        lance_hits = await search_corpus_lancedb(
            query=query,
            languages=["ga", "en"],
            limit=limit - len(out),
        )
        out.extend(lance_hits)
    return out[:limit]


async def search_teanglann(
    word: str,
    language: str = "ga",
    include_examples: bool = True,
    include_etymology: bool = False,
) -> list[DictionaryEntry]:
    """Look up a headword in DuckLake lexicographic tables (`tearma_terminology` / `dictionary_entries`)."""
    _ = (include_examples, include_etymology)
    entries: list[DictionaryEntry] = []
    try:
        from cianfhoghlaim.dlt_common import lakehouse_connection

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
            for tbl_ref in (
                "lake.tearma_terminology.terms",
                "lake.cianfhoghlaim.terms",
                "lake.cianfhoghlaim.tearma_terminology",
            ):
                try:
                    for term_ga, term_en, domain in con.execute(
                        f"""
                        SELECT term_ga, term_en, domain
                        FROM {tbl_ref}
                        WHERE LOWER(term_ga) LIKE LOWER(?) OR LOWER(term_en) LIKE LOWER(?)
                        LIMIT 10
                        """,
                        [f"{word}%", f"{word}%"],
                    ).fetchall():
                        entries.append(
                            DictionaryEntry(
                                headword=str(term_ga or term_en or word),
                                language=language,
                                part_of_speech=str(domain or "term"),
                                definition_ga=str(term_ga) if term_ga else None,
                                definition_en=str(term_en) if term_en else None,
                            )
                        )
                    if entries:
                        break
                except Exception:
                    continue
    except Exception as exc:
        logger.debug("DuckLake search_teanglann fallback: %s", exc)

    if not entries:
        from .translation import lookup_tearma

        tearma_hits = await lookup_tearma(word)
        for t in tearma_hits[:10]:
            entries.append(
                DictionaryEntry(
                    headword=t.term_ga or t.term_en or word,
                    language=language,
                    part_of_speech=t.domain,
                    definition_ga=t.term_ga,
                    definition_en=t.term_en or t.definition,
                )
            )
    return entries


async def get_corpus_stats() -> CorpusStats:
    """Compute live document and chunk counts across `open_lance_store()` and DuckLake."""
    by_language: dict[str, int] = {}
    by_source: dict[str, int] = {}
    total_docs = 0
    total_tokens = 0

    try:
        from cianfhoghlaim.dlt_common import open_lance_store

        db = open_lance_store()
        listing = db.list_tables()
        for tbl_name in getattr(listing, "tables", listing):
            tbl = db.open_table(tbl_name)
            cnt = int(tbl.count_rows())
            total_docs += cnt
            by_source[tbl_name] = cnt
            sample = tbl.to_arrow().to_pylist()[:200]
            for r in sample:
                txt = _extract_lance_text(r)
                lang = _detect_lang(txt)
                by_language[lang] = by_language.get(lang, 0) + 1
                total_tokens += len(txt.split())
    except Exception as exc:
        logger.debug("get_corpus_stats LanceDB probe skipped: %s", exc)

    return CorpusStats(
        total_documents=total_docs,
        by_language=by_language,
        by_source=by_source,
        total_tokens=total_tokens,
    )


class CorpusSearchTools(Toolkit):
    """Agno toolkit for searching Irish/Celtic corpora via live LanceDB & DuckLake."""

    def __init__(self, default_limit: int = 20, **_ignored: Any) -> None:
        super().__init__(name="corpus_search")
        self.default_limit = default_limit
        self.register(self.search_duchas)
        self.register(self.search_canuint)
        self.register(self.search_gaois)
        self.register(self.search_dil)
        self.register(self.search_all_corpora)

    def search_duchas(
        self,
        query: str,
        collection: str | None = None,
        county: str | None = None,
        limit: int = 20,
    ) -> str:
        coll: Literal["cbe", "cbes", "cbeg", "cbef"] = (
            collection if collection in {"cbe", "cbes", "cbeg", "cbef"} else "cbes"  # type: ignore[assignment]
        )
        hits = run_async(
            search_duchas_collection(
                query=query,
                collection=coll,
                county=county,
                limit=limit or self.default_limit,
            )
        )
        return json.dumps([h.model_dump() for h in hits], indent=2, ensure_ascii=False)

    def search_canuint(
        self,
        query: str,
        dialect: str | None = None,
        limit: int = 20,
    ) -> str:
        q = f"{query} {dialect or ''}".strip()
        hits = run_async(search_corpus_lancedb(query=q, languages=["ga"], limit=limit))
        return json.dumps([h.model_dump() for h in hits], indent=2, ensure_ascii=False)

    def search_gaois(
        self,
        query: str,
        resource: str = "terminologia",
        limit: int = 20,
    ) -> str:
        _ = resource
        entries = run_async(search_teanglann(word=query))
        return json.dumps(
            [e.model_dump() for e in entries[:limit]],
            indent=2,
            ensure_ascii=False,
        )

    def search_dil(self, query: str, limit: int = 20) -> str:
        entries = run_async(search_teanglann(word=query, include_etymology=True))
        return json.dumps(
            [e.model_dump() for e in entries[:limit]],
            indent=2,
            ensure_ascii=False,
        )

    def search_all_corpora(self, query: str, limit: int = 10) -> str:
        hits = run_async(search_corpus_lancedb(query=query, limit=limit))
        return json.dumps([h.model_dump() for h in hits], indent=2, ensure_ascii=False)


async def search_corpus_async(
    query: str,
    *,
    language: str | None = None,
    corpus_type: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Async dict-returning corpus search helper for API routes and orchestrators."""
    _ = corpus_type
    langs = [language] if language and language != "all" else None
    hits = await search_corpus_lancedb(query=query, languages=langs, limit=limit)
    return [h.model_dump() for h in hits]


__all__ = [
    "CorpusSearchTools",
    "CorpusStats",
    "DictionaryEntry",
    "SearchResult",
    "get_corpus_stats",
    "search_corpus_async",
    "search_corpus_lancedb",
    "search_duchas_collection",
    "search_teanglann",
]
