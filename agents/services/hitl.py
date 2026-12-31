"""Human-in-the-Loop RAG Agent (`agents.services.hitl`).

Wired end-to-end to live LanceDB/DuckLake retrieval (`agents.tools.curriculum.search_curriculum`)
and Pydantic v2 learning-outcome extraction (`structured_client`), emitting AG-UI `STATE_SNAPSHOT` events.
"""
from __future__ import annotations

import hashlib
import logging
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from cianfhoghlaim.model_registry import MODEL_REGISTRY

from .hitl_state import (
    ApprovalContext,
    ExamAnswer,
    LearningOutcome,
    OideachasHITLState,
    RetrievedChunk,
    SearchQuery,
    create_content_curation_state,
    create_exam_validation_state,
    create_translation_review_state,
)

logger = logging.getLogger(__name__)

try:
    from ag_ui.core import EventType, StateSnapshotEvent
    from pydantic_ai import Agent, RunContext, ToolReturn
    from pydantic_ai.ag_ui import StateDeps

    HAS_PYDANTIC_AI = True
except ImportError:
    HAS_PYDANTIC_AI = False

OIDEACHAIS_SYSTEM_PROMPT = """You are an AI assistant for the Cianfhoghlaim British Isles & Celtic Education Platform.

Workflow rules:
1. Search live DuckLake + LanceDB curriculum sources via `search_curriculum`.
2. STOP and await teacher/reviewer approval before synthesizing or curating outcomes.
3. Extract learning outcomes or validate marking-scheme alignment only from approved chunks.
4. Preserve bilingual English + Irish (Gaeilge) terminology."""


def _assign_chunk_indices(chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
    doc_counters: dict[str, int] = defaultdict(int)
    for chunk in chunks:
        doc_counters[chunk.document_id] += 1
        chunk.chunk_index = doc_counters[chunk.document_id]
    return chunks


if HAS_PYDANTIC_AI:

    def create_cianfhoghlaim_hitl_agent() -> Agent:
        """Create the Cianfhoghlaim HITL RAG agent wired to LanceDB/DuckLake and Pydantic v2."""
        default_model = MODEL_REGISTRY.resolve("text_llm", "fast")
        agent = Agent(
            default_model,
            deps_type=StateDeps[OideachasHITLState],
            system_prompt=OIDEACHAIS_SYSTEM_PROMPT,
        )

        @agent.tool
        async def search_curriculum(
            ctx: RunContext[StateDeps[OideachasHITLState]],
            query: str,
        ) -> ToolReturn:
            """Search live LanceDB + DuckLake curriculum chunks and emit STATE_SNAPSHOT."""
            state = ctx.deps.state
            config = state.search_config
            state.is_searching = True
            state.error_message = None

            search_record = SearchQuery(
                query=query,
                timestamp=datetime.now(UTC).isoformat(),
                match_count=config.max_results,
                search_type=config.search_type,
                filters={
                    "subjects": config.include_subjects,
                    "levels": config.include_levels,
                    "language": config.language,
                },
            )
            state.current_query = search_record

            try:
                from agents.tools.curriculum import search_curriculum as lakehouse_search

                lang_filter = None if config.language == "both" else config.language
                hits = await lakehouse_search(
                    query=query,
                    subjects=config.include_subjects or None,
                    levels=config.include_levels or None,
                    language=lang_filter,
                    limit=config.max_results,
                )

                chunks: list[RetrievedChunk] = []
                for idx, h in enumerate(hits, start=1):
                    if h.score < config.similarity_threshold:
                        continue
                    cid = h.learning_outcome_code or hashlib.sha256(
                        f"{h.nation}:{h.subject}:{idx}:{h.text[:48]}".encode()
                    ).hexdigest()[:16]
                    chunks.append(
                        RetrievedChunk(
                            chunk_id=cid,
                            document_id=f"{h.nation}_{h.subject}",
                            content=h.text,
                            similarity=min(max(h.score, 0.0), 1.0),
                            document_title=f"{h.subject} ({h.nation})",
                            document_source=f"lakehouse://{h.nation}/{h.subject}",
                            subject=h.subject,
                            language=h.language,
                        )
                    )

                state.retrieved_chunks = _assign_chunk_indices(chunks)
                state.is_searching = False
                state.awaiting_approval = len(chunks) > 0
                state.approved_chunk_ids = []
                state.search_history = ([*state.search_history, search_record])[-10:]

                if chunks:
                    sources = [
                        f"- Chunk {c.chunk_index} of {c.document_title} ({c.similarity:.0%})"
                        for c in chunks[:5]
                    ]
                    message = (
                        f"Found {len(chunks)} sources for '{query}'.\n"
                        "They are displayed in the UI for your review.\n" + "\n".join(sources)
                    )
                else:
                    message = f"No relevant sources found for '{query}'."

                return ToolReturn(
                    return_value=message,
                    metadata=[
                        StateSnapshotEvent(
                            type=EventType.STATE_SNAPSHOT,
                            snapshot=state.model_dump(),
                        )
                    ],
                )
            except Exception as exc:
                state.is_searching = False
                state.error_message = str(exc)
                return ToolReturn(
                    return_value=f"Search failed: {exc}",
                    metadata=[
                        StateSnapshotEvent(
                            type=EventType.STATE_SNAPSHOT,
                            snapshot=state.model_dump(),
                        )
                    ],
                )

        @agent.tool
        async def get_current_state(
            ctx: RunContext[StateDeps[OideachasHITLState]],
        ) -> ToolReturn:
            """Summarize current UI approval state."""
            state = ctx.deps.state
            approved_ids = set(state.approved_chunk_ids)
            lines = [
                "## Current State",
                f"**Workflow:** {state.approval_context.value}",
                f"**Retrieved:** {len(state.retrieved_chunks)} chunks",
                f"**Approved:** {len(approved_ids)} chunk(s)",
            ]
            return ToolReturn(return_value="\n".join(lines), metadata=[])

        @agent.tool
        async def extract_learning_outcomes(
            ctx: RunContext[StateDeps[OideachasHITLState]],
        ) -> ToolReturn:
            """Extract structured learning outcomes from approved chunks via Pydantic v2 (with deterministic fallback)."""
            state = ctx.deps.state
            if not state.approved_chunk_ids:
                return ToolReturn(
                    return_value="No sources approved yet. Please approve sources first.",
                    metadata=[],
                )

            state.is_extracting = True
            state.approval_context = ApprovalContext.CONTENT_CURATION
            approved_chunks = [
                c for c in state.retrieved_chunks if c.chunk_id in state.approved_chunk_ids
            ]

            outcomes: list[LearningOutcome] = []
            for idx, chunk in enumerate(approved_chunks, start=1):
                extracted_en = chunk.content.strip()[:280]
                extracted_ga: str | None = None
                try:
                    from schemas_src import extractors as structured_async

                    res = await structured_async.ExtractBilingualLearningOutcome(
                        en_text=chunk.content,
                        ga_text="",
                    )
                    extracted_en = getattr(res, "en_text", None) or getattr(res, "text_en", extracted_en)
                    extracted_ga = getattr(res, "ga_text", None) or getattr(res, "text_ga", None)
                except Exception:
                    pass

                outcomes.append(
                    LearningOutcome(
                        outcome_id=f"LO-{idx:03d}-{chunk.chunk_id[:8]}",
                        text_en=str(extracted_en),
                        text_ga=extracted_ga,
                        subject=chunk.subject or "general",
                        strand=chunk.strand or "core",
                        level=chunk.level or "leaving_cert",
                        source_chunk_id=chunk.chunk_id,
                    )
                )

            state.learning_outcomes = outcomes
            state.is_extracting = False
            state.awaiting_approval = len(outcomes) > 0
            return ToolReturn(
                return_value=f"Extracted {len(outcomes)} learning outcomes. Please review and approve.",
                metadata=[
                    StateSnapshotEvent(
                        type=EventType.STATE_SNAPSHOT,
                        snapshot=state.model_dump(),
                    )
                ],
            )

        @agent.tool
        async def validate_exam_answer(
            ctx: RunContext[StateDeps[OideachasHITLState]],
            question_id: str,
            answer_text: str,
        ) -> ToolReturn:
            """Validate an exam answer against approved marking-scheme chunks."""
            state = ctx.deps.state
            state.approval_context = ApprovalContext.EXAM_VALIDATION
            approved_chunks = [
                c for c in state.retrieved_chunks if c.chunk_id in state.approved_chunk_ids
            ]
            scheme_text = "\n".join(c.content[:300] for c in approved_chunks) or None
            from agents.core.observability import RAGASScorer

            scorer = RAGASScorer("hitl_exam_validator", "exam_validation")
            score = scorer.score(
                question_id,
                answer_text,
                contexts=[c.content for c in approved_chunks] if approved_chunks else None,
            )
            exam_answer = ExamAnswer(
                question_id=question_id,
                question_text=approved_chunks[0].document_title if approved_chunks else question_id,
                answer_text=answer_text,
                marking_scheme=scheme_text,
                alignment_score=score,
                source_chunks=list(state.approved_chunk_ids),
            )
            state.exam_answers.append(exam_answer)
            state.awaiting_approval = True
            return ToolReturn(
                return_value=f"Answer submitted for validation (alignment={score:.0%}).",
                metadata=[
                    StateSnapshotEvent(
                        type=EventType.STATE_SNAPSHOT,
                        snapshot=state.model_dump(),
                    )
                ],
            )

        @agent.tool
        async def synthesize_answer(
            ctx: RunContext[StateDeps[OideachasHITLState]],
        ) -> ToolReturn:
            """Synthesize grounded context strictly from approved chunks."""
            state = ctx.deps.state
            approved_chunks = [
                c for c in state.retrieved_chunks if c.chunk_id in state.approved_chunk_ids
            ]
            if not approved_chunks:
                return ToolReturn(
                    return_value="No sources approved. Please approve sources first.",
                    metadata=[],
                )
            state.is_synthesizing = True
            state.awaiting_approval = False
            context = "\n\n---\n\n".join(
                f"[Source: {c.document_title}]\n{c.content}" for c in approved_chunks
            )
            state.is_synthesizing = False
            return ToolReturn(
                return_value=f"Using {len(approved_chunks)} approved sources:\n\n{context}",
                metadata=[
                    StateSnapshotEvent(
                        type=EventType.STATE_SNAPSHOT,
                        snapshot=state.model_dump(),
                    )
                ],
            )

        return agent


def create_content_curation_agent() -> Any:
    if not HAS_PYDANTIC_AI:
        raise ImportError("pydantic_ai required for HITL agent")
    return create_cianfhoghlaim_hitl_agent()


def create_exam_validation_agent() -> Any:
    if not HAS_PYDANTIC_AI:
        raise ImportError("pydantic_ai required for HITL agent")
    return create_cianfhoghlaim_hitl_agent()


def create_hitl_app(
    context: ApprovalContext = ApprovalContext.GENERAL,
    model: str | None = None,
) -> Any:
    if not HAS_PYDANTIC_AI:
        raise ImportError("pydantic_ai and ag-ui required")
    _ = model or MODEL_REGISTRY.resolve("text_llm", "fast")
    if context == ApprovalContext.CONTENT_CURATION:
        initial_state = create_content_curation_state()
    elif context == ApprovalContext.EXAM_VALIDATION:
        initial_state = create_exam_validation_state()
    elif context == ApprovalContext.TRANSLATION_REVIEW:
        initial_state = create_translation_review_state()
    else:
        initial_state = OideachasHITLState()
    agent = create_cianfhoghlaim_hitl_agent()
    return agent.to_ag_ui(deps=StateDeps(initial_state))


__all__ = [
    "HAS_PYDANTIC_AI",
    "OIDEACHAIS_SYSTEM_PROMPT",
    "create_content_curation_agent",
    "create_exam_validation_agent",
    "create_hitl_app",
] + (["create_cianfhoghlaim_hitl_agent"] if HAS_PYDANTIC_AI else [])
