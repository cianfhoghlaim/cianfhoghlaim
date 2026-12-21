"""Retro Gameplay Design Pattern ADK Agent (`agents.adk.media.retro_pattern_agent`).

Strictly description-only (`shippable = False`) homage design-pattern extraction.
"""
from __future__ import annotations

import logging

from google.adk.agents import LlmAgent

from ..litellm_agent import litellm_model
from ..tools.comic_stack_tools import (
    project_comic_capture_to_tuatha,
    query_comic_scholarship_lakehouse,
)
from ..tools.retro_capture import (
    capture_screenshot,
    list_roms,
    restore_save_state,
    run_macro,
)
from ..tools.retro_pattern_extractor import (
    extract_retro_pattern,
    sam3_segment,
)
from ..tools.retro_pattern_helpers import ingest_pattern_simple

logger = logging.getLogger(__name__)

RETRO_PATTERN_INSTRUCTION = """
You are the **retro_pattern_agent** for the Cianfhoghlaim monorepo.

Catalogue strictly description-only (`shippable = False`) gameplay design patterns
using `list_roms`, `capture_screenshot`, `sam3_segment`, `extract_retro_pattern`,
and `ingest_pattern_simple`. Never store or redistribute copyrighted pixels or assets.
"""


def build_retro_pattern_agent() -> LlmAgent:
    """Construct the canonical `retro_pattern_agent`."""
    return LlmAgent(
        name="retro_pattern_agent",
        model=litellm_model(),
        description="Catalogues description-only retro gameplay design patterns for the Tuatha MMO.",
        instruction=RETRO_PATTERN_INSTRUCTION,
        tools=[
            list_roms,
            capture_screenshot,
            restore_save_state,
            run_macro,
            sam3_segment,
            extract_retro_pattern,
            ingest_pattern_simple,
            query_comic_scholarship_lakehouse,
            project_comic_capture_to_tuatha,
        ],
    )


retro_pattern_agent = build_retro_pattern_agent()

__all__ = ["RETRO_PATTERN_INSTRUCTION", "build_retro_pattern_agent", "retro_pattern_agent"]
