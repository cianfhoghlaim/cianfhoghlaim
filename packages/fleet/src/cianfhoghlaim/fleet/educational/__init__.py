"""fleet.educational — the 5 Google DeepMind ADK educational agents for meaisínfhoghlaim.

The 5 agents form the canonical educational agent surface:
- OCR-Router — picks the best OCR backend per PDF
- HTR-FineTuner — fine-tunes Gemma 4 (26B-A4B / E4B) on Dúchas transcriptions
- Schema-Extractor — Pydantic v2 structured field extraction from OCR text
- Eval-Orchestrator — RAGAS eval across the OCR/VLM models
- Alignment-Worker — bilingual EU IR-EN + NCCA alignment pipeline

Each agent is dispatched via Google DeepMind ADK (`adk-web` :8020), Paseo (`:6767`), and AG-UI 1.0 SSE endpoints.
"""
from __future__ import annotations

from .alignment_worker import alignment_worker_agent, run_alignment
from .eval_orchestrator import eval_orchestrator_agent, run_eval
from .htr_fine_tuner import htr_fine_tuner_agent, run_htr_finetune
from .ocr_router import ocr_router_agent, run_ocr_router
from .schema_extractor import run_schema_extract, schema_extractor_agent

AGENT_REGISTRY = {
    "ocr_router": ocr_router_agent,
    "htr_fine_tuner": htr_fine_tuner_agent,
    "schema_extractor": schema_extractor_agent,
    "eval_orchestrator": eval_orchestrator_agent,
    "alignment_worker": alignment_worker_agent,
}

RUNNERS = {
    "ocr_router": run_ocr_router,
    "htr_fine_tuner": run_htr_finetune,
    "schema_extractor": run_schema_extract,
    "eval_orchestrator": run_eval,
    "alignment_worker": run_alignment,
}

__all__ = [
    "AGENT_REGISTRY",
    "RUNNERS",
    "alignment_worker_agent",
    "eval_orchestrator_agent",
    "htr_fine_tuner_agent",
    "ocr_router_agent",
    "run_alignment",
    "run_eval",
    "run_htr_finetune",
    "run_ocr_router",
    "run_schema_extract",
    "schema_extractor_agent",
]
