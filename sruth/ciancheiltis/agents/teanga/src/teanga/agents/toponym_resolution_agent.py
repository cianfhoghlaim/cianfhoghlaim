"""ciancheiltis.agents.teanga.toponym_resolution_agent — Irish & Celtic place-name resolution."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.toponym_resolver import toponym_resolve

config = TeangaConfig.from_env()


toponym_resolution_agent = LlmAgent(
    name="toponym_resolution_agent",
    model=config.litellm.resolve_model("text_llm", "toponym"),
    description=(
        "Irish & Celtic toponym resolution agent. Resolves place names via "
        "Logainm and Celtic gazetteers, returning canonical vernacular form, "
        "English equivalent, county/region, GPS coordinates, and etymology."
    ),
    instruction=(
        "You are the Celtic toponym resolution agent. When the user provides "
        "a place name, look it up via the toponym_resolve tool and return the "
        "canonical vernacular form, English equivalent, county, GPS coordinates, "
        "and historical context."
    ),
    tools=[toponym_resolve],
)


async def run_toponym(name: str, jurisdiction: str = "ireland") -> dict[str, Any]:
    """Resolve a place name."""
    return await toponym_resolve(name, jurisdiction)


__all__ = ["toponym_resolution_agent", "run_toponym"]
