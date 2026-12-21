"""Schema-Extractor — BAML structured field extraction via canonical Primary chain."""
from __future__ import annotations

from typing import Any

from google.adk.agents import LlmAgent

from ..config import TuathaConfig
from ..tools.ocr_gemma4_26b import ocr_gemma4_26b

config = TuathaConfig.from_env()

schema_extractor_agent = LlmAgent(
    name="schema_extractor_agent",
    model=config.litellm.resolve_model("text_llm", "default"),
    description="Extracts typed British Isles curriculum & exam structures via BAML Primary (Gemini -> Vertex -> Gemma 4).",
    instruction="Extract canonical subnation_slug (ie, eng, ni, sct, wls, im, je, gg), phase, subject, and learning outcomes via BAML.",
    tools=[ocr_gemma4_26b],
)

async def run_schema_extract(
    pdf_path: str | None = None,
    text: str | None = None,
    baml_function: str = "ExtractUnifiedCurriculumDocument",
    **baml_kwargs: Any,
) -> dict[str, Any]:
    if text is None:
        if pdf_path is None:
            raise ValueError("Either pdf_path or text must be provided")
        ocr_result = await ocr_gemma4_26b(pdf_path)
        text = ocr_result["text"]
    try:
        from baml_client import b
        fn = getattr(b, baml_function, None)
        if fn is not None:
            extracted = await fn(text=text, **baml_kwargs)
            payload = extracted.model_dump() if hasattr(extracted, 'model_dump') else extracted
            return {"baml_function": baml_function, "status": "ok", "extracted": payload}
    except Exception as exc:
        return {"baml_function": baml_function, "status": "fallback", "error": str(exc), "text_length": len(text)}
    return {"baml_function": baml_function, "status": "unwired_fn", "text_length": len(text)}

__all__ = ["run_schema_extract", "schema_extractor_agent"]
