"""Celtic Corpus Agent (`agents.adk.domain.corpus_agent`).

Wired end-to-end to `agents.tools.corpus` (`open_lance_store()` + 768-d
`EmbeddingGemma2Embedder` + DuckLake `lakehouse_connection()`).
Exports both `CorpusAgent` (orchestrator class) and `corpus_agent` (ADK `LlmAgent`).
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from agents.tools.corpus import (
    CorpusStats,
    SearchResult,
    search_corpus_lancedb,
    search_teanglann,
)
from agents.tools.corpus import (
    get_corpus_stats as _tool_get_corpus_stats,
)
from agents.wiring import get_wiring, wire_agent

from ..litellm_agent import make_litellm_agent


class CorpusSearchRequest(BaseModel):
    """A search request for Celtic corpora."""

    query: str = Field(description="Search query")
    languages: list[str] | None = Field(default=None, description="Filter by languages")
    sources: list[str] | None = Field(default=None, description="Filter by sources")
    limit: int = Field(default=10, description="Maximum results to return")
    semantic: bool = Field(default=True, description="Use semantic search")


async def search_corpus(
    query: str,
    languages: list[str] | None = None,
    sources: list[str] | None = None,
    limit: int = 10,
    semantic: bool = True,
) -> list[SearchResult]:
    """Search Celtic & British Isles corpora in LanceDB via 768-d `EmbeddingGemma2Embedder`."""
    _ = semantic
    return await search_corpus_lancedb(
        query=query,
        languages=languages,
        sources=sources,
        limit=limit,
    )


async def get_corpus_stats() -> CorpusStats:
    """Return live document and chunk counts from `open_lance_store()`."""
    return await _tool_get_corpus_stats()


async def get_document(doc_id: str, source: str = "lakehouse") -> dict[str, Any]:
    """Retrieve a specific corpus chunk/document by ID from LanceDB or DuckLake."""
    try:
        from cianfhoghlaim.dlt_common import open_lance_store

        db = open_lance_store()
        listing = db.list_tables()
        for tbl_name in getattr(listing, "tables", listing):
            tbl = db.open_table(tbl_name)
            for row in tbl.to_arrow().to_pylist():
                if str(row.get("chunk_id") or row.get("document_id") or "") == doc_id:
                    return {
                        "id": doc_id,
                        "source": tbl_name,
                        "text": str(row.get("text") or row.get("content") or ""),
                        "metadata": {
                            "title": row.get("title") or row.get("filename"),
                            "jurisdiction": row.get("jurisdiction") or row.get("iso_slug"),
                        },
                    }
    except Exception:
        pass
    return {"id": doc_id, "source": source, "text": "", "metadata": {"found": False}}


async def lookup_dictionary(
    term: str,
    language: str = "ga",
    dictionary: str | None = None,
) -> dict[str, Any]:
    """Look up a headword in DuckLake / Téarma lexicographic tables."""
    entries = await search_teanglann(word=term, language=language)
    return {
        "term": term,
        "language": language,
        "dictionary": dictionary or "tearma_ducklake",
        "definitions": [
            {
                "pos": e.part_of_speech or "term",
                "definition_ga": e.definition_ga,
                "definition_en": e.definition_en,
                "examples": e.examples,
            }
            for e in entries
        ],
        "etymology": entries[0].etymology if entries else None,
        "cognates": entries[0].related_words if entries else [],
    }


class CorpusAgent:
    """Orchestrator-compatible wrapper for `RootAgent`."""

    async def process(self, context: Any) -> Any:
        from ..orchestrators.root_agent import AgentDomain, AgentResponse

        hits = await search_corpus(query=context.query, limit=5)
        if not hits:
            content = f"No corpus passages matched '{context.query}'."
        else:
            lines = [f"Found {len(hits)} corpus passages:\n"]
            for idx, h in enumerate(hits, start=1):
                lines.append(f"{idx}. [{h.source} / {h.language}] {h.text[:220]}")
            content = "\n".join(lines)
        return AgentResponse(
            content=content,
            domain=AgentDomain.CORPUS,
            sources=[{"source": h.source, "url": h.url} for h in hits],
        )


corpus_agent = make_litellm_agent(
    name="corpus_agent",
    description="Celtic corpus search specialist across Dúchas, Gaois, Canúint, UD, eDIL, and Téarma.",
    model_alias=None,
    temperature=0.3,
    instruction=(
        "You are the Cianfhoghlaim Celtic Corpus Agent. Search Dúchas folklore, "
        "Gaois/Téarma terminology, Canúint dialect archives, and Lakehouse chunks, "
        "always citing collection provenance and linguistic features."
    ),
    tools=[search_corpus, get_corpus_stats, get_document, lookup_dictionary],
    output_key="corpus_results",
)

wire = wire_agent(get_wiring("corpus_agent"))

__all__ = [
    "CorpusAgent",
    "CorpusSearchRequest",
    "CorpusStats",
    "SearchResult",
    "corpus_agent",
    "get_corpus_stats",
    "get_document",
    "lookup_dictionary",
    "search_corpus",
    "wire",
]
