"""ciancheiltis.agents.teanga.ncca_syllabus_lookup_agent — Bilingual NCCA syllabus LO lookup."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.ncca_syllabus_lookup import ncca_syllabus_lookup

config = TeangaConfig.from_env()


ncca_syllabus_lookup_agent = LlmAgent(
    name="ncca_syllabus_lookup_agent",
    model=config.litellm.resolve_model("text_llm", "ncca"),
    description=(
        "NCCA syllabus LO lookup agent. Looks up Learning Outcomes (LOs) "
        "in the NCCA Leaving Certificate syllabus across all core NCCA "
        "subjects with full bilingual EN+GA titles and descriptions."
    ),
    instruction=(
        "You are the NCCA syllabus lookup agent. When the user provides a "
        "subject + LO code or topic query, use the ncca_syllabus_lookup tool "
        "to return the LO code, bilingual EN+GA title and description, level, "
        "and cross-references."
    ),
    tools=[ncca_syllabus_lookup],
)


async def run_ncca_lookup(
    subject: str,
    lo_code: str = "",
    topic: str = "",
    level: str = "higher",
) -> dict[str, Any]:
    """Look up a bilingual NCCA Leaving Certificate LO."""
    return await ncca_syllabus_lookup(subject, lo_code, topic, level)


__all__ = ["ncca_syllabus_lookup_agent", "run_ncca_lookup"]
