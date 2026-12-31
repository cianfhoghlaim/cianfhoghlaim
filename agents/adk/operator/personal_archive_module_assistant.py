"""UoG Personal Archive Module Assistant ADK Agent (`agents.adk.operator.personal_archive_module_assistant`).

Covers the 10 user-facing Pydantic v2 extraction + LanceDB 768-d semantic-search tools for
`leabharlann/ollscoil_na_gaillimhe/` (BA Maths & Education, HDip Software Design, Diploma in Irish C1).
"""
from __future__ import annotations

import datetime
import logging
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.planners import BuiltInPlanner
from google.adk.tools import FunctionTool
from google.genai import types as genai_types
from pydantic import BaseModel, Field

from cianfhoghlaim.dlt_common import open_lance_store

from ..litellm_agent import litellm_model

logger = logging.getLogger(__name__)


def _search_lance_table(table_candidates: tuple[str, ...], query: str, limit: int = 5) -> dict[str, Any]:
    """Query a LanceDB table using 768-d `EmbeddingGemma2Embedder` with substring fallback."""
    hits: list[dict[str, Any]] = []
    try:
        db = open_lance_store()
        names = set(db.table_names())
        vec: list[float] | None = None
        try:
            from cocoindex_flows._shared.embedder import EmbeddingGemma2Embedder

            vec = [float(x) for x in EmbeddingGemma2Embedder().embed(query)]
        except Exception:
            vec = None

        for tbl_name in (*table_candidates, "cianfhoghlaim_extracted_chunks"):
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
                hits.append(
                    {
                        "id": str(r.get("artefact_id") or r.get("question_id") or r.get("topic_id") or r.get("chunk_id") or f"{tbl_name}-{idx}"),
                        "module_code": str(r.get("module_code") or r.get("course_code") or ""),
                        "title": str(r.get("title") or r.get("file_name") or tbl_name),
                        "content": str(r.get("chunk_text") or r.get("content") or r.get("text") or "")[:400],
                        "score": round(float(1.0 / (1.0 + float(r.get("_distance", idx * 0.1)))), 4),
                        "table": tbl_name,
                    }
                )
            if hits:
                break
    except Exception as exc:
        logger.debug("personal_archive LanceDB search fallback: %s", exc)
    return {"hits": hits[:limit], "query": query, "limit": limit}


async def extract_personal_archive_artefact(file_path: str, embedded_text: str) -> dict[str, str]:
    """Extract a typed `UoGPersonalArchiveArtefact` from a PDF via Pydantic v2."""
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return {"status": "skipped_no_structured_client", "file_path": file_path}
    try:
        result = await _structured_b.ExtractUoGPersonalArchiveArtefact(
            file_path=file_path,
            embedded_text=embedded_text,
        )
        return {"status": "ok", "artefact_id": str(getattr(result, "artefact_id", file_path))}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


async def extract_assignment_questions(artefact_id: str, assignment_text: str) -> dict[str, str | int]:
    """Extract typed `UoGQuestion[]` from an assignment via Pydantic v2."""
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return {"status": "skipped_no_structured_client", "artefact_id": artefact_id}
    try:
        result = await _structured_b.ExtractUoGAssignmentQuestions(
            artefact_id=artefact_id,
            assignment_text=assignment_text,
        )
        return {
            "status": "ok",
            "artefact_id": artefact_id,
            "question_count": len(getattr(result, "questions", [])),
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


async def extract_topic_list(artefact_id: str, lecture_text: str) -> dict[str, str | int]:
    """Extract typed `UoGTopic[]` from lecture notes via Pydantic v2."""
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return {"status": "skipped_no_structured_client", "artefact_id": artefact_id}
    try:
        result = await _structured_b.ExtractUoGTopicList(
            artefact_id=artefact_id,
            lecture_text=lecture_text,
        )
        return {
            "status": "ok",
            "artefact_id": artefact_id,
            "topic_count": len(getattr(result, "topics", [])),
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


async def extract_lecture_reading_list(artefact_id: str, lecture_text: str) -> dict[str, str | int]:
    """Extract typed `UoGReadingItem[]` reading list via Pydantic v2."""
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return {"status": "skipped_no_structured_client", "artefact_id": artefact_id}
    try:
        result = await _structured_b.ExtractUoGReadingItem(
            artefact_id=artefact_id,
            lecture_text=lecture_text,
        )
        return {
            "status": "ok",
            "artefact_id": artefact_id,
            "reading_item_count": len(getattr(result, "reading_items", [])),
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


async def extract_code_cell(artefact_id: str, cell_text: str) -> dict[str, str]:
    """Extract a typed `UoGCodeCell` from a code snippet via Pydantic v2."""
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return {"status": "skipped_no_structured_client", "artefact_id": artefact_id}
    try:
        result = await _structured_b.ExtractUoGCodeCell(
            artefact_id=artefact_id,
            cell_text=cell_text,
        )
        return {"status": "ok", "cell_id": str(getattr(result, "cell_id", artefact_id))}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


async def extract_student_transcript(transcript_pdf_text: str) -> dict[str, str | int]:
    """Extract typed `StudentTranscriptRow[]` from a transcript PDF via Pydantic v2."""
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return {"status": "skipped_no_structured_client"}
    try:
        result = await _structured_b.ExtractStudentTranscriptRow(
            transcript_pdf_text=transcript_pdf_text,
        )
        return {"status": "ok", "transcript_row_count": len(getattr(result, "rows", []))}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


async def build_module_summary(module_code: str) -> dict[str, str]:
    """Build typed `UoGModuleSummary` for `module_code` via Pydantic v2."""
    try:
        from schemas_src import extractors as _structured_b
    except ImportError:
        return {"status": "skipped_no_structured_client", "module_code": module_code}
    try:
        result = await _structured_b.BuildUoGModuleSummary(module_code=module_code)
        return {
            "status": "ok",
            "module_code": module_code,
            "summary_id": str(getattr(result, "summary_id", module_code)),
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


async def semantic_search_artefacts(query: str, limit: int = 5) -> dict[str, object]:
    """768-d EmbeddingGemma2 semantic search over `personal_archive_artefacts` in LanceDB."""
    return _search_lance_table(("personal_archive_artefacts",), query, limit=limit)


async def semantic_search_questions(query: str, limit: int = 5) -> dict[str, object]:
    """768-d EmbeddingGemma2 F-granularity semantic search over `personal_archive_questions` in LanceDB."""
    return _search_lance_table(("personal_archive_questions",), query, limit=limit)


async def semantic_search_topics(query: str, limit: int = 5) -> dict[str, object]:
    """768-d EmbeddingGemma2 semantic search over `personal_archive_topics` in LanceDB."""
    return _search_lance_table(("personal_archive_topics",), query, limit=limit)


TOOL_EXTRACT_ARTEFACT = FunctionTool(extract_personal_archive_artefact)
TOOL_EXTRACT_QUESTIONS = FunctionTool(extract_assignment_questions)
TOOL_EXTRACT_TOPIC_LIST = FunctionTool(extract_topic_list)
TOOL_EXTRACT_READING_LIST = FunctionTool(extract_lecture_reading_list)
TOOL_EXTRACT_CODE_CELL = FunctionTool(extract_code_cell)
TOOL_EXTRACT_TRANSCRIPT = FunctionTool(extract_student_transcript)
TOOL_BUILD_MODULE_SUMMARY = FunctionTool(build_module_summary)
TOOL_SEARCH_ARTEFACTS = FunctionTool(semantic_search_artefacts)
TOOL_SEARCH_QUESTIONS = FunctionTool(semantic_search_questions)
TOOL_SEARCH_TOPICS = FunctionTool(semantic_search_topics)


class PersonalArchiveModuleSummary(BaseModel):
    """Structured output for the personal-archive assistant."""

    module_code: str
    artefact_count: int
    question_count: int
    topic_count: int
    transcript_grade: str | None = None
    matched_transcript_rows: list[str] = Field(default_factory=list)


class PersonalArchiveSearchResult(BaseModel):
    """Structured output for a semantic-search query."""

    query: str
    hits: list[dict[str, Any]]
    confidence: float = 0.0


personal_archive_module_assistant = LlmAgent(
    name="personal_archive_module_assistant",
    model=litellm_model(),
    description=(
        "Per-subject assistant for the UoG personal-archive pipeline. "
        "Talks over the 3 UoG courses' artefacts + transcript using "
        "Pydantic v2 extraction + CocoIndex 768-d EmbeddingGemma2 semantic search."
    ),
    planner=BuiltInPlanner(thinking_config=genai_types.ThinkingConfig(include_thoughts=True)),
    instruction=(
        "You are the personal-archive assistant for the user's three UoG programmes "
        "(BA Maths & Education MA4xx, HDip Software Design CS4xx incl. CS4423, Diploma in Irish C1 GA2xx). "
        "Use the 10 Pydantic v2 extraction + 768-d LanceDB semantic search tools to answer module, "
        f"question, topic, and transcript queries. Current date: {datetime.datetime.now(tz=datetime.UTC).strftime('%Y-%m-%d')}. "
        "CRITICAL ZONE-B PRIVACY RULE: Student transcripts and personal archive files under "
        "`stedding/` are zero-egress vault content — NEVER send them to external cloud LLMs; "
        "route sensitive transcript/personal queries to Tier-3 Local Gemma 4 (:8888)."
    ),
    tools=[
        TOOL_EXTRACT_ARTEFACT,
        TOOL_EXTRACT_QUESTIONS,
        TOOL_EXTRACT_TOPIC_LIST,
        TOOL_EXTRACT_READING_LIST,
        TOOL_EXTRACT_CODE_CELL,
        TOOL_EXTRACT_TRANSCRIPT,
        TOOL_BUILD_MODULE_SUMMARY,
        TOOL_SEARCH_ARTEFACTS,
        TOOL_SEARCH_QUESTIONS,
        TOOL_SEARCH_TOPICS,
    ],
    output_key="personal_archive_summary",
)

personal_archive_extraction_specialist = LlmAgent(
    name="personal_archive_extraction_specialist",
    model=litellm_model(),
    description="Specialised in the 6 Pydantic v2 extractions for the personal archive.",
    instruction="Specialise in the 6 Pydantic v2 personal-archive extractors and return typed counts + IDs.",
    tools=[
        TOOL_EXTRACT_ARTEFACT,
        TOOL_EXTRACT_QUESTIONS,
        TOOL_EXTRACT_TOPIC_LIST,
        TOOL_EXTRACT_READING_LIST,
        TOOL_EXTRACT_CODE_CELL,
        TOOL_EXTRACT_TRANSCRIPT,
    ],
    output_key="personal_archive_extraction",
)

personal_archive_semantic_search_specialist = LlmAgent(
    name="personal_archive_semantic_search_specialist",
    model=litellm_model(),
    description="Specialised in 768-d EmbeddingGemma2 semantic search over personal-archive LanceDB tables.",
    instruction="Specialise in semantic search across `personal_archive_artefacts`, `personal_archive_questions`, and `personal_archive_topics`.",
    tools=[TOOL_SEARCH_ARTEFACTS, TOOL_SEARCH_QUESTIONS, TOOL_SEARCH_TOPICS],
    output_key="personal_archive_search",
)

personal_archive_module_dossier_specialist = LlmAgent(
    name="personal_archive_module_dossier_specialist",
    model=litellm_model(),
    description="Builds the per-module dossier (artefacts + questions + topics + transcript).",
    instruction="Build the per-module dossier combining `build_module_summary`, `extract_student_transcript`, and `semantic_search_questions`.",
    tools=[TOOL_BUILD_MODULE_SUMMARY, TOOL_EXTRACT_TRANSCRIPT, TOOL_SEARCH_QUESTIONS],
    output_key="personal_archive_dossier",
)

__all__ = [
    "PersonalArchiveModuleSummary",
    "PersonalArchiveSearchResult",
    "build_module_summary",
    "extract_assignment_questions",
    "extract_code_cell",
    "extract_lecture_reading_list",
    "extract_personal_archive_artefact",
    "extract_student_transcript",
    "extract_topic_list",
    "personal_archive_extraction_specialist",
    "personal_archive_module_assistant",
    "personal_archive_module_dossier_specialist",
    "personal_archive_semantic_search_specialist",
    "semantic_search_artefacts",
    "semantic_search_questions",
    "semantic_search_topics",
]
