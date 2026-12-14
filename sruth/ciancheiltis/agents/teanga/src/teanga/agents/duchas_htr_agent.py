"""ciancheiltis.agents.teanga.duchas_htr_agent — HTR for Dúchas.ie manuscript transcriptions."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TeangaConfig
from ..tools.duchas_htr import duchas_htr_transcribe

config = TeangaConfig.from_env()


duchas_htr_agent = LlmAgent(
    name="duchas_htr_agent",
    model=config.litellm.resolve_model("ocr_vision", "htr"),
    description=(
        "Dúchas.ie HTR agent. Performs handwritten text recognition (HTR) "
        "on Dúchas.ie IIIF manuscript page images via TeangaConfig using "
        "Google AI Ultra Gemini and Unsloth Gemma 4 (gemma-4-26b-a4b / "
        "gemma-4-e4b). Produces TEI-XML transcriptions aligned to page "
        "bounding boxes, with confidence scores per word."
    ),
    instruction=(
        "You are the Dúchas HTR agent. When the user provides Dúchas.ie "
        "IIIF page URLs and volume number, transcribe the handwritten "
        "text on each page using the duchas_htr_transcribe tool. Return "
        "TEI-XML + per-word confidence."
    ),
    tools=[duchas_htr_transcribe],
)


async def run_duchas_htr(
    page_urls: list[str],
    volume_number: int = 1,
    lang: str = "ga",
) -> list[dict[str, Any]]:
    """Transcribe Dúchas.ie pages via HTR."""
    return await duchas_htr_transcribe(page_urls, volume_number, lang)


__all__ = ["duchas_htr_agent", "run_duchas_htr"]
