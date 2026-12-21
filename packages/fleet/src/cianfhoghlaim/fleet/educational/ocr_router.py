"""OCR-Router — routes curriculum PDFs through Gemini / Unsloth Gemma 4 26B-A4B Vision & Docling."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TuathaConfig
from ..tools.ocr_docling import ocr_docling
from ..tools.ocr_gemma4_26b import ocr_gemma4_26b
from ..tools.ocr_gemma4_e4b import ocr_gemma4_e4b
from ..tools.ocr_unstract import ocr_unstract

config = TuathaConfig.from_env()

ocr_router_agent = LlmAgent(
    name="ocr_router_agent",
    model=config.litellm.resolve_model("text_llm", "default"),
    description="Routes British Isles curriculum & exam PDFs through Docling, Unstract, and Unsloth Gemma 4 (26B-A4B & E4B) Vision.",
    instruction=(
        "Choose ocr_docling for structured born-digital PDFs, ocr_gemma4_26b for dense scanned/handwritten "
        "manuscripts and mathematical/chemical diagrams, ocr_gemma4_e4b for fast lightweight VLM OCR, "
        "and ocr_unstract for schema-guided extraction."
    ),
    tools=[ocr_docling, ocr_gemma4_26b, ocr_gemma4_e4b, ocr_unstract],
)

async def run_ocr_router(pdf_path: str) -> dict[str, Any]:
    try:
        result = await ocr_docling(pdf_path)
        return {"backend": "ocr_docling", **result}
    except Exception:
        result = await ocr_gemma4_26b(pdf_path)
        return {"backend": "ocr_gemma4_26b (unsloth_gemma4)", **result}

__all__ = ["ocr_router_agent", "run_ocr_router"]
