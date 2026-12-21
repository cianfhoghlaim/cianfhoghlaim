"""Bunchloch Research Agent — Local Academic Collection Research with ADK (`agents.adk.research.bunchloch_research_agent`).

Wired end-to-end against canonical Cianfhoghlaim Lakehouse infrastructure:
  - Vector search: `open_lance_store()` + 768-d `EmbeddingGemma2Embedder` (`cianfhoghlaim_extracted_chunks`, `personal_archive_artefacts`)
  - SQL & code search: `lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True)`
  - Graph search: `get_default_memory_layer()` (Cognee / Graphiti / LanceDB / FalkorDB / Memgraph cascade)
"""
from __future__ import annotations

import datetime
import logging
from typing import Any

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import FunctionTool
from pydantic import BaseModel, Field

from agents.core.memory import get_default_memory_layer
from agents.core.registry import AGENT_REGISTRY
from agents.core.wiring import wire_agent
from cianfhoghlaim.dlt_common import lakehouse_connection, open_lance_store

from ..config import config
from ..litellm_agent import litellm_model

logger = logging.getLogger(__name__)


class SourceReference(BaseModel):
    """Reference to a source document."""

    file_name: str = Field(description="Source document filename")
    subject: str = Field(description="Subject area")
    course_code: str | None = Field(default=None, description="Course code if applicable")
    relevance: str = Field(description="Why this source is relevant")


class ResearchFinding(BaseModel):
    """A research finding from the analysis."""

    topic: str = Field(description="Topic of the finding")
    content: str = Field(description="Finding content")
    sources: list[SourceReference] = Field(
        default_factory=list,
        description="Supporting sources",
    )


class BunchlochResearchReport(BaseModel):
    """Complete bunchloch research report."""

    query: str = Field(description="Original research query")
    summary: str = Field(description="Executive summary of findings")
    findings: list[ResearchFinding] = Field(
        default_factory=list,
        description="Detailed findings",
    )
    learning_path: list[str] = Field(
        default_factory=list,
        description="Suggested learning path based on prerequisites",
    )
    sources_consulted: int = Field(
        default=0,
        description="Number of sources consulted",
    )
    subjects_covered: list[str] = Field(
        default_factory=list,
        description="Subject areas covered in research",
    )


def _embed_768(query: str) -> list[float] | None:
    try:
        from cocoindex_flows._shared.embedder import EmbeddingGemma2Embedder

        vec = EmbeddingGemma2Embedder().embed(query)
        return [float(x) for x in vec]
    except Exception:
        return None


def _extract_relevant_snippet(content: str, query: str, context_lines: int = 3) -> str:
    lines = content.split("\n")
    query_lower = query.lower()
    for i, line in enumerate(lines):
        if query_lower in line.lower():
            start = max(0, i - context_lines)
            end = min(len(lines), i + context_lines + 1)
            return "\n".join(lines[start:end])
    return content[:300]


async def vector_search(
    query: str,
    subject: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Semantic search across bunchloch & extracted academic chunks in LanceDB (768-d)."""
    results: list[dict[str, Any]] = []
    try:
        db = open_lance_store()
        names = set(db.table_names())
        vec = _embed_768(query)
        for tbl_name in ("personal_archive_artefacts", "cianfhoghlaim_extracted_chunks", "ni_roi_secondary_chunks"):
            if tbl_name not in names:
                continue
            tbl = db.open_table(tbl_name)
            cols = set(tbl.schema.names)
            rows: list[dict[str, Any]] = []
            if vec is not None and ("vector" in cols or "embedding" in cols):
                vec_col = "vector" if "vector" in cols else "embedding"
                try:
                    rows = tbl.search(vec, vector_column_name=vec_col).limit(limit).to_list()
                except Exception:
                    rows = []
            if not rows:
                df = tbl.to_pandas()
                mask = df.astype(str).apply(
                    lambda col: col.str.contains(query, case=False, na=False)
                ).any(axis=1)
                rows = df[mask].head(limit).to_dict(orient="records")
            for idx, r in enumerate(rows):
                row_subj = str(r.get("subject") or r.get("module_code") or "general")
                if subject and subject.lower() not in row_subj.lower():
                    continue
                results.append(
                    {
                        "file_name": str(r.get("file_name") or r.get("title") or r.get("doc_id") or f"{tbl_name}-{idx}"),
                        "subject": row_subj,
                        "course_code": r.get("course_code") or r.get("module_code"),
                        "text": str(r.get("chunk_text") or r.get("content") or r.get("text") or "")[:500],
                        "score": round(float(1.0 / (1.0 + float(r.get("_distance", idx * 0.1)))), 3),
                    }
                )
            if len(results) >= limit:
                break
    except Exception as exc:
        logger.debug("bunchloch vector_search fallback: %s", exc)
    return results[:limit]


async def code_search(
    query: str,
    language: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search academic code cells & extracted documents in DuckLake."""
    out: list[dict[str, Any]] = []
    try:
        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as conn:
            for sql, params in (
                (
                    "SELECT document_id, jurisdiction, filename, markdown_text "
                    "FROM lake.cianfhoghlaim.extracted_documents "
                    "WHERE markdown_text ILIKE '%' || ? || '%' OR filename ILIKE '%' || ? || '%' "
                    "LIMIT ?",
                    [query, query, limit],
                ),
            ):
                try:
                    rows = conn.execute(sql, params).fetchall()
                    for r in rows:
                        out.append(
                            {
                                "file_name": str(r[2] or r[0]),
                                "language": language or "python",
                                "subject": str(r[1] or "comp_science"),
                                "snippet": _extract_relevant_snippet(str(r[3] or ""), query),
                                "line_count": len(str(r[3] or "").splitlines()),
                            }
                        )
                except Exception:
                    continue
    except Exception as exc:
        logger.debug("bunchloch code_search fallback: %s", exc)
    return out[:limit]


async def graph_search(
    query: str,
    entity_type: str | None = None,
) -> list[dict[str, Any]]:
    """Search the unified MemoryLayer cascade (Cognee / Graphiti / LanceDB / FalkorDB / Memgraph)."""
    try:
        mem = get_default_memory_layer()
        hits = await mem.search(query, top_k=10)
        return [
            {
                "entity": query,
                "type": entity_type or mem.kind,
                "relationship": "RELATED_TO",
                "related_to": str(h)[:200],
            }
            for h in hits
        ]
    except Exception as exc:
        return [{"error": str(exc), "note": "Memory graph search unavailable"}]


async def get_topic_context(
    topic: str,
    subject: str | None = None,
) -> dict[str, Any]:
    """Get comprehensive context for a topic from LanceDB + DuckLake."""
    hits = await vector_search(topic, subject=subject, limit=10)
    return {
        "topic": topic,
        "documents_found": len(hits),
        "documents": [
            {
                "file_name": h.get("file_name", ""),
                "subject": h.get("subject", ""),
                "course_code": h.get("course_code"),
            }
            for h in hits
        ],
    }


async def get_learning_path(
    topic: str,
    course_code: str | None = None,
) -> dict[str, Any]:
    """Get suggested learning path for a topic based on course prerequisite chains."""
    course_prerequisites = {
        "CT870": ["CT511", "CT545"],
        "CT545": ["CT511"],
        "CT511": [],
        "CS4423": ["MA180", "CS4400"],
        "GA201": ["GA101"],
        "GA101": [],
        "GF107": ["GA101"],
    }
    if course_code and course_code in course_prerequisites:
        path = [*course_prerequisites[course_code], course_code]
    else:
        path = [topic]
    return {
        "topic": topic,
        "course_code": course_code,
        "learning_path": path,
        "note": "Based on course prerequisite chains from bunchloch & UoG collection",
    }


vector_search_tool = FunctionTool(func=vector_search)
code_search_tool = FunctionTool(func=code_search)
graph_search_tool = FunctionTool(func=graph_search)
topic_context_tool = FunctionTool(func=get_topic_context)
learning_path_tool = FunctionTool(func=get_learning_path)

_TODAY = datetime.datetime.now(tz=datetime.UTC).strftime("%Y-%m-%d")

hunter_agent = LlmAgent(
    name="bunchloch_hunter",
    model=litellm_model(config.worker_model),
    description="Discovers relevant sources from bunchloch academic collection.",
    instruction=(
        "You are the Hunter agent finding relevant research sources across Computer Science "
        "(CT511-CT870, CS4423), Irish Language (GA101-GF107), Mathematics, and Education "
        f"using `vector_search`, `code_search`, and `graph_search`. Current date: {_TODAY}."
    ),
    tools=[vector_search_tool, code_search_tool, graph_search_tool],
    output_key="hunter_results",
)

gatherer_agent = LlmAgent(
    name="bunchloch_gatherer",
    model=litellm_model(config.worker_model),
    description="Extracts structured information and learning paths.",
    instruction=(
        "You are the Gatherer agent organizing Hunter findings with `get_topic_context` "
        f"and `get_learning_path`. Current date: {_TODAY}."
    ),
    tools=[topic_context_tool, learning_path_tool, vector_search_tool],
    output_key="gatherer_results",
)

analyst_agent = LlmAgent(
    name="bunchloch_analyst",
    model=litellm_model(config.coordinator_model),
    description="Synthesizes findings into comprehensive research reports.",
    instruction=(
        "You are the Analyst agent synthesizing Hunter and Gatherer findings into a cited "
        f"report with learning path recommendations. Current date: {_TODAY}."
    ),
    tools=[graph_search_tool],
    output_key="research_report",
)

bunchloch_research_agent = SequentialAgent(
    name="bunchloch_research_agent",
    description="Research agent for bunchloch academic collection (Hunter -> Gatherer -> Analyst).",
    sub_agents=[hunter_agent, gatherer_agent, analyst_agent],
)

wire = wire_agent(AGENT_REGISTRY["bunchloch_research_agent"])

__all__ = [
    "BunchlochResearchReport",
    "ResearchFinding",
    "SourceReference",
    "analyst_agent",
    "bunchloch_research_agent",
    "code_search",
    "gatherer_agent",
    "get_learning_path",
    "get_topic_context",
    "graph_search",
    "hunter_agent",
    "vector_search",
    "wire",
]
