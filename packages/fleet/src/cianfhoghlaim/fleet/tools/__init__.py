"""cianfhoghlaim.fleet.tools — canonical Gemma 4 + Docling + Unstract tool registry.

Primary OCR tools:
  - `ocr_gemma4_26b`: Unsloth Studio Gemma 4 26B-A4B MoE (`UNSLOTH_BASE_URL` -> LiteLLM fallback)
  - `ocr_gemma4_e4b`: Unsloth Studio Gemma 4 E4B fast local VLM (`UNSLOTH_BASE_URL` -> LiteLLM fallback)
  - `ocr_docling`:    IBM Docling DocTags XML layout extraction
  - `ocr_unstract`:   Schema-driven Unstract workflow extraction

Legacy `ocr_qwen3_vl_8b` is deprecated and aliased to `ocr_gemma4_e4b`.
"""

from __future__ import annotations

import warnings
from typing import Any

from cianfhoghlaim.model_registry import MODEL_REGISTRY

from .ocr_docling import ocr_docling
from .ocr_gemma4_26b import ocr_gemma4_26b
from .ocr_gemma4_e4b import ocr_gemma4_e4b
from .ocr_qwen3_vl_8b import ocr_qwen3_vl_8b
from .ocr_unstract import ocr_unstract

PRIMARY_OCR_TOOLS: tuple[str, ...] = (
    "ocr_gemma4_26b",
    "ocr_gemma4_e4b",
    "ocr_docling",
    "ocr_unstract",
)

DEPRECATED_TOOL_ALIASES: dict[str, str] = {
    "ocr_qwen3_vl_8b": "ocr_gemma4_e4b",
}

TOOL_REGISTRY: dict[str, dict[str, Any]] = {
    # Primary OCR backends (Unsloth Studio Gemma 4 + Docling + Unstract)
    "ocr_gemma4_26b": {
        "module": "cianfhoghlaim.fleet.tools.ocr_gemma4_26b",
        "function": "ocr_gemma4_26b",
        "backend": "unsloth_studio -> litellm",
        "model": MODEL_REGISTRY.resolve("text_llm", "fallback"),
        "description": "Primary OCR/VLM via Gemma 4 26B-A4B MoE on Unsloth Studio (:8888/v1) with LiteLLM fallback",
        "inputs": {"file_path": str, "languages": list[str] | None},
        "outputs": {"text": str, "regions": list[dict]},
    },
    "ocr_gemma4_e4b": {
        "module": "cianfhoghlaim.fleet.tools.ocr_gemma4_e4b",
        "function": "ocr_gemma4_e4b",
        "backend": "unsloth_studio -> litellm",
        "model": MODEL_REGISTRY.resolve("text_llm", "fallback_light"),
        "description": "Fast lightweight OCR/VLM via Gemma 4 E4B on Unsloth Studio (:8888/v1) with LiteLLM fallback",
        "inputs": {"file_path": str, "languages": list[str] | None},
        "outputs": {"text": str, "regions": list[dict]},
    },
    "ocr_docling": {
        "module": "cianfhoghlaim.fleet.tools.ocr_docling",
        "function": "ocr_docling",
        "backend": "http://docling-serve:5001",
        "description": "Docling DocTags XML output for layout-aware extraction",
        "inputs": {"file_path": str},
        "outputs": {"text": str, "doctags_xml": str},
    },
    "ocr_unstract": {
        "module": "cianfhoghlaim.fleet.tools.ocr_unstract",
        "function": "ocr_unstract",
        "backend": "http://unstract:8002",
        "description": "Schema-driven extraction via Unstract",
        "inputs": {"file_path": str, "schema": dict | None},
        "outputs": {"extracted": dict, "confidence": float},
    },
    # HTR fine-tuning
    "htr_finetune_unsloth_local": {
        "module": "cianfhoghlaim.fleet.tools.htr_finetune_unsloth_local",
        "function": "htr_finetune_unsloth_local",
        "backend": "unsloth + modal_h100",
        "model": "unsloth/gemma-4-26B-A4B-it",
        "description": "Gemma 4 HTR fine-tune via Unsloth + Modal H100 (QLoRA r=8 default)",
        "inputs": {
            "base_model": str,
            "dataset_path": str,
            "lora_r": int,
            "epochs": int,
            "backend": str,
        },
        "outputs": {"adapter_path": str, "metrics": dict, "hub_url": str},
    },
    # Bilingual alignment
    "bilingual_align": {
        "module": "cianfhoghlaim.fleet.tools.bilingual_align",
        "function": "bilingual_align",
        "backend": "fast_align + eflomal",
        "description": "EU IR-EN + NCCA bilingual alignment for Gemma 4 E4B/26B fine-tune",
        "inputs": {"source_text": str, "target_text": str, "lang_pair": str},
        "outputs": {"alignment": list[dict], "score": float},
    },
    # Agentic interactions
    "web_form_fill": {
        "module": "cianfhoghlaim.fleet.tools.web_form_fill",
        "function": "web_form_fill",
        "backend": "playwright-mcp",
        "description": "Auto-fill web forms via Playwright browser automation",
        "inputs": {"url": str, "fields": dict},
        "outputs": {"screenshot": str, "submitted": bool},
    },
    "bash_execute": {
        "module": "cianfhoghlaim.fleet.tools.bash_execute",
        "function": "bash_execute",
        "backend": "local_sandbox",
        "description": "Execute shell commands in /tmp/agent-sandbox/",
        "inputs": {"command": str, "cwd": str | None, "timeout": int},
        "outputs": {"stdout": str, "stderr": str, "exit_code": int},
    },
    "eval_orchestrator": {
        "module": "cianfhoghlaim.fleet.tools.eval_orchestrator",
        "function": "eval_orchestrator",
        "backend": "ragas",
        "description": "RAGAS 0.4 eval orchestrator (faithfulness + CER + WER + chrF)",
        "inputs": {"model_key": str, "pdf_path": str, "ground_truth": str | None},
        "outputs": {"faithfulness": float, "cer": float, "wer": float, "chrf": float},
    },
}


def get_tool(name: str) -> dict[str, Any]:
    """Get the canonical tool spec by name (resolving deprecated aliases)."""
    if name in DEPRECATED_TOOL_ALIASES:
        target = DEPRECATED_TOOL_ALIASES[name]
        warnings.warn(
            f"Tool {name!r} is deprecated; use {target!r} instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return TOOL_REGISTRY[target]
    if name not in TOOL_REGISTRY:
        raise KeyError(f"Unknown tool: {name}. Available: {list(TOOL_REGISTRY.keys())}")
    return TOOL_REGISTRY[name]


def list_tools(*, include_deprecated: bool = False) -> list[str]:
    """List canonical tool names (excluding deprecated aliases by default)."""
    tools = list(TOOL_REGISTRY.keys())
    if include_deprecated:
        tools.extend(DEPRECATED_TOOL_ALIASES.keys())
    return tools


__all__ = [
    "DEPRECATED_TOOL_ALIASES",
    "PRIMARY_OCR_TOOLS",
    "TOOL_REGISTRY",
    "get_tool",
    "list_tools",
    "ocr_docling",
    "ocr_gemma4_26b",
    "ocr_gemma4_e4b",
    "ocr_qwen3_vl_8b",
    "ocr_unstract",
]
