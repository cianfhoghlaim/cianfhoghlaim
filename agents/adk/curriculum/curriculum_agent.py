"""Curriculum Agent (`agents.adk.curriculum.curriculum_agent`).

Wired end-to-end to canonical LanceDB (`open_lance_store()` + 768-d `EmbeddingGemma2Embedder`)
and DuckLake (`lakehouse_connection()`) via `agents.tools.curriculum`.
Exports both `CurriculumAgent` (class) and `curriculum_agent` (ADK `LlmAgent`) + `wire`.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from agents.tools.curriculum import (
    compare_curricula,
    find_similar_content,
    get_curriculum_subjects,
    get_learning_outcomes,
    search_curriculum,
)
from agents.wiring import get_wiring, wire_agent
from cianfhoghlaim.model_registry import MODEL_REGISTRY

from ..litellm_agent import make_litellm_agent


@dataclass
class CurriculumAgentConfig:
    """Configuration for `CurriculumAgent` resolved through `MODEL_REGISTRY`."""

    lancedb_path: str = "./data/lancedb"
    duckdb_path: str = "./stedding/lakehouse/local_lake.duckdb"
    embedding_model: str = field(
        default_factory=lambda: MODEL_REGISTRY.resolve("embedder", "default")
    )
    max_search_results: int = 10
    context_window: int = 3000


class CurriculumSearchTool:
    """Synchronous/async bridge around canonical `agents.tools.curriculum`."""

    def __init__(self, cfg: CurriculumAgentConfig | None = None) -> None:
        self.config = cfg or CurriculumAgentConfig()

    def search(
        self,
        query: str,
        nation: str | None = None,
        subject: str | None = None,
        level: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        from agents.tools._sync import run_async

        hits = run_async(
            search_curriculum(
                query=query,
                nation=nation,
                subject=subject,
                levels=[level] if level else None,
                limit=limit,
            )
        )
        return [
            {
                "id": h.learning_outcome_code or f"{h.nation}_{idx}",
                "title": f"{h.subject} ({h.nation})",
                "content": h.text,
                "nation": h.nation,
                "subject": h.subject,
                "level": level or "secondary",
                "language": h.language,
                "score": h.score,
            }
            for idx, h in enumerate(hits, start=1)
        ]

    def get_learning_outcomes(
        self,
        subject: str,
        strand: str | None = None,
        level: str = "leaving_cert",
    ) -> list[dict[str, Any]]:
        from agents.tools._sync import run_async

        rows = run_async(
            get_learning_outcomes(nation="ireland", subject=subject, stage=level)
        )
        if strand:
            rows = [r for r in rows if strand.lower() in str(r.get("text", "")).lower()]
        return rows


class CurriculumAgent:
    """Orchestrator-compatible CurriculumAgent backed by live LanceDB & DuckLake."""

    def __init__(self, cfg: CurriculumAgentConfig | None = None) -> None:
        self.config = cfg or CurriculumAgentConfig()
        self.search_tool = CurriculumSearchTool(self.config)
        self._llm: Any = None

    def _get_llm(self) -> Any:
        if self._llm is None:
            try:
                from google import genai

                self._llm = genai.Client()
            except Exception:
                self._llm = None
        return self._llm

    @staticmethod
    def _default_model() -> str:
        return MODEL_REGISTRY.resolve("text_llm", "default")

    @staticmethod
    def _extract_filters(query: str) -> dict[str, str | None]:
        filters: dict[str, str | None] = {"nation": None, "subject": None, "level": None}
        q = query.lower()
        for nat, kws in (
            ("ireland", ("ireland", "irish", "ncca", "leaving cert", "junior cycle")),
            ("scotland", ("scotland", "scottish", "sqa", "cfe")),
            ("wales", ("wales", "welsh", "cfw", "wjec")),
            ("northern_ireland", ("northern ireland", "ccea")),
            ("england", ("england", "english", "gcse", "a-level", "dfe")),
        ):
            if any(k in q for k in kws):
                filters["nation"] = nat
                break

        for lvl, kws in (
            ("junior_cycle", ("junior cycle", "junior cert")),
            ("leaving_cert", ("leaving cert", "senior cycle")),
            ("primary", ("primary", "aistear")),
            ("gcse", ("gcse",)),
            ("a_level", ("a level", "a-level")),
        ):
            if any(k in q for k in kws):
                filters["level"] = lvl
                break

        for subj in (
            "gaeilge",
            "irish",
            "mathematics",
            "applied_mathematics",
            "chemistry",
            "biology",
            "physics",
            "computer_science",
            "english",
            "history",
            "geography",
            "science",
        ):
            if subj.replace("_", " ") in q or subj in q:
                filters["subject"] = subj
                break
        return filters

    async def process(self, context: Any) -> Any:
        from ..orchestrators.root_agent import AgentDomain, AgentResponse

        query = context.query
        filters = self._extract_filters(query)
        if getattr(context, "nation", None):
            filters["nation"] = context.nation

        hits = await search_curriculum(
            query=query,
            nation=filters["nation"],
            subject=filters["subject"],
            levels=[filters["level"]] if filters["level"] else None,
            limit=self.config.max_search_results,
        )
        if not hits:
            return AgentResponse(
                content="No matching curriculum outcomes found in LanceDB/DuckLake. Specify a subject, stage, or nation.",
                domain=AgentDomain.CURRICULUM,
                follow_up_queries=[
                    "What subjects are available in Leaving Certificate?",
                    "Compare LC Mathematics with GCSE Mathematics",
                ],
            )

        lines = ["Grounded curriculum matches from Cianfhoghlaim Lakehouse:\n"]
        sources: list[dict[str, Any]] = []
        for idx, h in enumerate(hits[:5], start=1):
            code_suffix = f" [{h.learning_outcome_code}]" if h.learning_outcome_code else ""
            lines.append(f"{idx}. **{h.subject}** ({h.nation}, {h.language}){code_suffix}: {h.text[:240]}")
            sources.append({"title": f"{h.subject} ({h.nation})", "nation": h.nation, "code": h.learning_outcome_code})

        llm = self._get_llm()
        content = "\n".join(lines)
        if llm is not None:
            try:
                resp = await asyncio.to_thread(
                    llm.models.generate_content,
                    model=self._default_model(),
                    contents=f"Using these British Isles curriculum sources:\n{content}\n\nAnswer: {query}",
                )
                if getattr(resp, "text", None):
                    content = str(resp.text)
            except Exception:
                pass

        return AgentResponse(
            content=content,
            domain=AgentDomain.CURRICULUM,
            sources=sources,
            metadata={"filters": filters, "result_count": len(hits)},
        )

    async def stream(self, context: Any):
        response = await self.process(context)
        yield response.content


def create_curriculum_agent(cfg: CurriculumAgentConfig | None = None) -> CurriculumAgent:
    return CurriculumAgent(cfg)


curriculum_agent = make_litellm_agent(
    name="curriculum_agent",
    description="British Isles 8-subnation curriculum search & learning-outcome specialist.",
    model_alias=None,
    temperature=0.3,
    instruction=(
        "You are the Cianfhoghlaim Curriculum Agent covering Ireland (NCCA/SEC), "
        "England (DfE/AQA/OCR/Edexcel), Scotland (CfE/SQA), Wales (CfW/WJEC), "
        "Northern Ireland (CCEA), and Crown Dependencies. Use your LanceDB and DuckLake "
        "tools to cite official learning outcome codes and support bilingual EN + GA queries."
    ),
    tools=[
        search_curriculum,
        get_learning_outcomes,
        get_curriculum_subjects,
        find_similar_content,
        compare_curricula,
    ],
)

wire = wire_agent(get_wiring("curriculum_agent"))

__all__ = [
    "CurriculumAgent",
    "CurriculumAgentConfig",
    "CurriculumSearchTool",
    "create_curriculum_agent",
    "curriculum_agent",
    "wire",
]
