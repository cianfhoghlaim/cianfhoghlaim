"""Generalized Jurisdiction VLM vs Classical/Docker OCR Benchmark Harness.

Shared helper module for ``notebooks/colab/08_jurisdiction_vlm_vs_ocr_comparison.ipynb``
and local macOS / Colab evaluation workflows.

Design principles:
- **Zero fabricated VLM outputs**: When local weights (e.g. ``unsloth/gemma-4-26B-A4B-it-GGUF``)
  or Docker OCR services (``docling-serve :5001``, ``unstract :8000``, ``paddleocr :8891``)
  are not downloaded or running, runners return ``status="vlm_pending"`` (with ``scores``
  populated as ``None``) rather than crashing or pretending a model executed.
- **Strictly read-only** on all PDFs, ``stedding/``, and ``leabharlann/``.
- **Parameterized by ``jurisdiction``** (default ``"ie"``, cleanly extensible to
  ``"ni"``, ``"eng"``, ``"sct"``, ``"wls"``, ``"im"``, ``"je"``, ``"gg"``).
- **Model IDs aligned with ``MODEL_REGISTRY``** and
  ``docs/local-models/UNSLOTH_GEMMA4_MACBOOK_M4_MAX_GUIDE.md``.
"""

from __future__ import annotations

import html
import importlib.util
import math
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from .pdf_observability import (
    SUBNATION_SUBDIR_MAP,
    count_celtic_diacritics,
)

EngineTrack = Literal["classical_docker", "vlm_local", "vlm_cloud", "system1_router"]
BenchmarkStatus = Literal[
    "completed",
    "vlm_pending",
    "endpoint_offline",
    "missing_pdf",
    "missing_api_key",
    "error",
]

SCORING_RUBRIC_KEYS: tuple[str, ...] = (
    "table_fidelity",
    "equation_chemistry_notation",
    "irish_fada_preservation",
    "marking_scheme_structure",
    "diagram_map_apparatus_recall",
    "latency_efficiency",
    "ram_vram_efficiency",
)

SCORING_RUBRIC_LABELS: dict[str, str] = {
    "table_fidelity": "Table Fidelity",
    "equation_chemistry_notation": "Math / Chem",
    "irish_fada_preservation": "Fada / Celtic",
    "marking_scheme_structure": "Marking Scheme",
    "diagram_map_apparatus_recall": "Diagrams / Maps",
    "latency_efficiency": "Latency",
    "ram_vram_efficiency": "RAM / VRAM",
}

_LATEX_OR_CHEM_RE = re.compile(
    r"(\$\$?[^$]+\$\$?|\\[a-zA-Z]{2,}|[⇌∆∑∫√±≤≥×÷→←°µ]|H2O|CO2|NaCl|mol\s*L)"  # noqa: RUF001
)
_MARKING_MARKER_RE = re.compile(
    r"(\b\d+\s*(?:marks?|m|pts?)\b|\b(?:accept|allow|award|partial credit|scéim mharcála|marcanna)\b)",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ExtractionEngineSpec:
    """Metadata and runtime wiring for a Track-A (Docker/Classical) or Track-B (VLM) engine."""

    engine_id: str
    display_name: str
    track: EngineTrack
    provider_model_id: str
    registry_key: str
    default_endpoint: str | None
    health_path: str | None
    ram_vram_gb: float
    disk_gb: float
    license_or_tier: str
    strengths: tuple[str, ...]
    limitations: tuple[str, ...]
    is_local_zero_egress: bool
    env_key: str | None = None
    # Design-spec capability ratings (0.0-1.0) from model cards / architecture,
    # explicitly separate from live measured benchmark results.
    spec_capability_prior: dict[str, float] = field(default_factory=dict)


@dataclass(slots=True)
class ExtractionBenchmarkResult:
    """Structured result for one engine running against one jurisdiction PDF sample."""

    engine_id: str
    track: EngineTrack
    jurisdiction: str
    pdf_path: str
    subject: str
    doc_type: str
    archetype: str
    status: BenchmarkStatus
    latency_ms: float | None
    pages_processed: int
    char_count: int
    word_count: int
    fada_count: int
    latex_math_markers: int
    markdown_table_lines: int
    marking_scheme_markers: int
    raw_preview: str
    scores: dict[str, float | None]
    note: str
    model_version_or_probe: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class SubjectArchetypeProfile:
    """Pedagogical and extraction profile for a family of curriculum subjects."""

    archetype_id: str
    display_name: str
    example_subjects: dict[str, tuple[str, ...]]
    key_document_types: tuple[str, ...]
    extraction_challenges: tuple[str, ...]
    preferred_track_a: tuple[str, ...]
    preferred_track_b: tuple[str, ...]
    rubric_weights: dict[str, float]
    downstream_asset_types: tuple[str, ...]


@dataclass(slots=True)
class AssetDesignMapping:
    """Concrete blueprint linking extracted curriculum bundle artifacts to learning assets."""

    jurisdiction: str
    stage: str
    subject: str
    archetype_id: str
    syllabus_outcome: dict[str, Any]
    exam_question: dict[str, Any]
    marking_scheme: dict[str, Any]
    teacher_guideline: dict[str, Any]
    generated_assets: list[dict[str, Any]]
    provenance_status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


JURISDICTION_CONFIGS: dict[str, dict[str, Any]] = {
    "ie": {
        "name": "Republic of Ireland",
        "subdir": "republic_of_ireland",
        "exam_bodies": ("SEC (examinations.ie)", "NCCA (curriculumonline.ie)", "Oide (oide.ie)"),
        "stages": ("leaving_cert", "junior_cycle", "senior_cycle", "primary_aistear"),
        "primary_languages": ("en", "ga"),
        "vernacular_label": "Gaeilge (fadas + Seanchló)",
        "anchor_subjects": ("geography", "chemistry", "computer_science", "mathematics", "gaeilge"),
    },
    "ni": {
        "name": "Northern Ireland",
        "subdir": "northern_ireland",
        "exam_bodies": ("CCEA (ccea.org.uk)",),
        "stages": ("a_level", "gcse", "ks3"),
        "primary_languages": ("en", "ga"),
        "vernacular_label": "Gaeilge / Ulster Scots",
        "anchor_subjects": ("geography", "chemistry", "digital_technology", "mathematics", "gaeilge"),
    },
    "eng": {
        "name": "England",
        "subdir": "england",
        "exam_bodies": ("AQA", "Pearson Edexcel", "OCR", "Gov.uk DfE", "NCCE"),
        "stages": ("a_level", "gcse", "ks3", "ks4"),
        "primary_languages": ("en",),
        "vernacular_label": "English",
        "anchor_subjects": ("geography", "chemistry", "computer_science", "mathematics", "english_language"),
    },
    "sct": {
        "name": "Scotland",
        "subdir": "scotland",
        "exam_bodies": ("SQA (sqa.org.uk)", "Education Scotland"),
        "stages": ("advanced_higher", "higher", "national_5"),
        "primary_languages": ("en", "gd"),
        "vernacular_label": "Scottish Gaelic (Gàidhlig graves)",
        "anchor_subjects": ("geography", "chemistry", "computing_science", "mathematics", "gaelic"),
    },
    "wls": {
        "name": "Wales",
        "subdir": "wales",
        "exam_bodies": ("WJEC / CBAC", "Hwb / Curriculum for Wales"),
        "stages": ("a_level", "gcse", "progression_steps"),
        "primary_languages": ("en", "cy"),
        "vernacular_label": "Cymraeg (Welsh circumflexes)",
        "anchor_subjects": ("geography", "chemistry", "computer_science", "mathematics", "welsh"),
    },
    "im": {
        "name": "Isle of Man",
        "subdir": "isle_of_man",
        "exam_bodies": ("DESC Isle of Man", "IGCSE / WJEC / AQA"),
        "stages": ("a_level", "gcse", "ks3"),
        "primary_languages": ("en", "gv"),
        "vernacular_label": "Gaelg (Manx)",
        "anchor_subjects": ("geography", "chemistry", "computer_science", "mathematics", "manx"),
    },
    "je": {
        "name": "Jersey",
        "subdir": "jersey",
        "exam_bodies": ("Gov.je Education", "UK Awarding Bodies"),
        "stages": ("a_level", "gcse", "ks3"),
        "primary_languages": ("en", "nrf"),
        "vernacular_label": "Jèrriais / French",
        "anchor_subjects": ("geography", "chemistry", "computer_science", "mathematics", "french"),
    },
    "gg": {
        "name": "Guernsey",
        "subdir": "guernsey",
        "exam_bodies": ("States of Guernsey Education", "UK Awarding Bodies"),
        "stages": ("a_level", "gcse", "ks3"),
        "primary_languages": ("en", "nrf"),
        "vernacular_label": "Guernésiais / French",
        "anchor_subjects": ("geography", "chemistry", "computer_science", "mathematics", "french"),
    },
}


ENGINE_REGISTRY: dict[str, ExtractionEngineSpec] = {
    # Track A — Classical / Docker-Compose OCR & Layout Engines
    "pymupdf": ExtractionEngineSpec(
        engine_id="pymupdf",
        display_name="PyMuPDF (fitz native)",
        track="classical_docker",
        provider_model_id="pymupdf",
        registry_key="CLASSICAL_OCR.pymupdf",
        default_endpoint=None,
        health_path=None,
        ram_vram_gb=0.2,
        disk_gb=0.05,
        license_or_tier="AGPL / local CPU",
        strengths=(
            "Sub-10ms/page native text extraction",
            "Exact character & bbox fidelity on born-digital PDFs",
            "Zero network / zero GPU requirement",
        ),
        limitations=(
            "Returns empty text on scanned/raster PDFs",
            "Does not reconstruct multi-column tables or equations into LaTeX",
            "No understanding of diagrams, maps, or lab apparatus",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.25,
            "equation_chemistry_notation": 0.20,
            "irish_fada_preservation": 0.90,
            "marking_scheme_structure": 0.30,
            "diagram_map_apparatus_recall": 0.05,
            "latency_efficiency": 1.00,
            "ram_vram_efficiency": 1.00,
        },
    ),
    "pymupdf4llm": ExtractionEngineSpec(
        engine_id="pymupdf4llm",
        display_name="PyMuPDF4LLM (Markdown)",
        track="classical_docker",
        provider_model_id="pymupdf4llm",
        registry_key="CLASSICAL_OCR.pymupdf4llm",
        default_endpoint=None,
        health_path=None,
        ram_vram_gb=0.3,
        disk_gb=0.06,
        license_or_tier="AGPL / local CPU",
        strengths=(
            "Fast CPU Markdown headings & basic table detection",
            "Ideal first-pass baseline before escalating to VLM",
            "Preserves embedded Unicode fadas natively",
        ),
        limitations=(
            "Struggles with nested marking-scheme rubrics",
            "Loses superscripts/subscripts in chemistry & maths",
            "Blind to scanned pages, maps, and Sraith Pictiúr",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.55,
            "equation_chemistry_notation": 0.30,
            "irish_fada_preservation": 0.90,
            "marking_scheme_structure": 0.45,
            "diagram_map_apparatus_recall": 0.08,
            "latency_efficiency": 0.92,
            "ram_vram_efficiency": 0.98,
        },
    ),
    "docling-serve": ExtractionEngineSpec(
        engine_id="docling-serve",
        display_name="Docling Serve (:5001)",
        track="classical_docker",
        provider_model_id="ghcr.io/ds4sd/docling-serve:v0.4.0",
        registry_key="CLASSICAL_OCR.docling-serve",
        default_endpoint="http://127.0.0.1:5001",
        health_path="/health",
        ram_vram_gb=8.0,
        disk_gb=4.0,
        license_or_tier="MIT / Docker Compose (8G cap)",
        strengths=(
            "Strong DocTags / TableFormer layout reconstruction",
            "Clean reading order across multi-column syllabi",
            "First-class BAML `DoclingEnsembleClient` wiring",
        ),
        limitations=(
            "4 GB Docker image; capped at 8G RAM in compose.yaml",
            "No semantic interpretation of physics/geo diagrams",
            "Moderate CPU latency on 40+ page exam papers",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.82,
            "equation_chemistry_notation": 0.60,
            "irish_fada_preservation": 0.82,
            "marking_scheme_structure": 0.72,
            "diagram_map_apparatus_recall": 0.25,
            "latency_efficiency": 0.62,
            "ram_vram_efficiency": 0.65,
        },
    ),
    "paddleocr": ExtractionEngineSpec(
        engine_id="paddleocr",
        display_name="PaddleOCR (:8891)",
        track="classical_docker",
        provider_model_id="docker.io/paddlepaddle/paddleocr:latest",
        registry_key="CLASSICAL_OCR.paddleocr",
        default_endpoint="http://127.0.0.1:8891",
        health_path="/health",
        ram_vram_gb=2.5,
        disk_gb=2.5,
        license_or_tier="Apache-2.0 / Docker Compose",
        strengths=(
            "Low memory footprint for scanned text lines",
            "Good bounding-box precision for rotated labels",
            "Pairs well with layout crops before VLM",
        ),
        limitations=(
            "Irish fada / Seanchló edge errors without post-correction",
            "No end-to-end equation or marking-scheme semantics",
            "Docker Desktop lacks Metal GPU passthrough on macOS",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.58,
            "equation_chemistry_notation": 0.35,
            "irish_fada_preservation": 0.60,
            "marking_scheme_structure": 0.38,
            "diagram_map_apparatus_recall": 0.18,
            "latency_efficiency": 0.75,
            "ram_vram_efficiency": 0.86,
        },
    ),
    "unstract": ExtractionEngineSpec(
        engine_id="unstract",
        display_name="Unstract (:8000)",
        track="classical_docker",
        provider_model_id="docker.io/unstract/api:latest",
        registry_key="CLASSICAL_OCR.unstract",
        default_endpoint="http://127.0.0.1:8000",
        health_path="/health",
        ram_vram_gb=3.0,
        disk_gb=3.0,
        license_or_tier="AGPL / Docker Compose",
        strengths=(
            "Prompt Studio workflow orchestration for structured JSON",
            "Wired into `baml_src/clients/ocr_ensemble.baml`",
            "Good for repeatable administrative circular forms",
        ),
        limitations=(
            "Requires upstream LLM credentials inside Prompt Studio",
            "Slower end-to-end pipeline vs single-pass VLM",
            "Port note: `:8000` in BAML vs `:8002` in CLASSICAL_OCR",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.70,
            "equation_chemistry_notation": 0.45,
            "irish_fada_preservation": 0.76,
            "marking_scheme_structure": 0.70,
            "diagram_map_apparatus_recall": 0.30,
            "latency_efficiency": 0.48,
            "ram_vram_efficiency": 0.75,
        },
    ),
    # Track B — Modern Multimodal VLMs (Local Unsloth/GGUF + Specialized + Cloud AI Ultra)
    "gemma-4-26b-a4b": ExtractionEngineSpec(
        engine_id="gemma-4-26b-a4b",
        display_name="Gemma 4 26B-A4B MoE (Unsloth Studio :8888)",
        track="vlm_local",
        provider_model_id="unsloth/gemma-4-26B-A4B-it-GGUF",
        registry_key="MODEL_REGISTRY.gemma-4-26b-a4b",
        default_endpoint="http://127.0.0.1:8888",
        health_path="/v1/models",
        ram_vram_gb=22.0,
        disk_gb=16.0,
        license_or_tier="Gemma Terms / Native macOS Metal",
        strengths=(
            "MoE (~4B active params) = fast generation on M4 Max Metal",
            "Strong multimodal reasoning on maps, apparatus, & rubrics",
            "100% air-gapped zero-egress for Zone-B & local fallback",
        ),
        limitations=(
            "Solo heavy model (~20-24 GB unified RAM w/ mmproj @ 8k-32k)",
            "Requires ~16 GB free disk (external NVMe recommended)",
            "Not yet downloaded on bunchloch (marked vlm_pending)",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.90,
            "equation_chemistry_notation": 0.88,
            "irish_fada_preservation": 0.92,
            "marking_scheme_structure": 0.91,
            "diagram_map_apparatus_recall": 0.86,
            "latency_efficiency": 0.58,
            "ram_vram_efficiency": 0.42,
        },
    ),
    "gemma-4-e4b": ExtractionEngineSpec(
        engine_id="gemma-4-e4b",
        display_name="Gemma 4 E4B Multimodal (Unsloth Studio :8888)",
        track="vlm_local",
        provider_model_id="unsloth/gemma-4-E4B-it-GGUF",
        registry_key="MODEL_REGISTRY.gemma-4-e4b",
        default_endpoint="http://127.0.0.1:8888",
        health_path="/v1/models",
        ram_vram_gb=8.5,
        disk_gb=5.5,
        license_or_tier="Gemma Terms / Native macOS Metal",
        strengths=(
            "Lightweight (~7-10 GB RAM) — co-runs with Docling & embedder",
            "Fast page triage & visual diagram captioning",
            "Default offline vision client in `offline_registry.py`",
        ),
        limitations=(
            "Lower recall on dense multi-step HL calculus/organic schemes",
            "Only 395 MB partial download present on disk (Dec 18)",
            "Needs full GGUF + mmproj download before live runs",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.78,
            "equation_chemistry_notation": 0.72,
            "irish_fada_preservation": 0.84,
            "marking_scheme_structure": 0.79,
            "diagram_map_apparatus_recall": 0.74,
            "latency_efficiency": 0.78,
            "ram_vram_efficiency": 0.82,
        },
    ),
    "olmocr-2-7b-1025": ExtractionEngineSpec(
        engine_id="olmocr-2-7b-1025",
        display_name="olmOCR-2 7B-1025 (Document Specialist)",
        track="vlm_local",
        provider_model_id="allenai/olmOCR-2-7B-1025",
        registry_key="MODEL_REGISTRY.olmocr-2-7b-1025",
        default_endpoint="http://127.0.0.1:8005",
        health_path="/health",
        ram_vram_gb=18.0,
        disk_gb=16.0,
        license_or_tier="Apache-2.0 / Modal or Local",
        strengths=(
            "Purpose-trained for clean PDF-to-Markdown + LaTeX math",
            "High fidelity on dense academic tables & multi-column text",
            "Strong open-weight batch runner for Colab/Modal L4/A100",
        ),
        limitations=(
            "~16 GB weights fp16 (~18 GB bf16); swap with Gemma 4 26B",
            "Less general-purpose rubric reasoning than Gemma 4 / Gemini 4",
            "Not downloaded locally yet (marked vlm_pending)",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.93,
            "equation_chemistry_notation": 0.91,
            "irish_fada_preservation": 0.85,
            "marking_scheme_structure": 0.84,
            "diagram_map_apparatus_recall": 0.62,
            "latency_efficiency": 0.52,
            "ram_vram_efficiency": 0.48,
        },
    ),
    "gemini-4-neon-aistudio": ExtractionEngineSpec(
        engine_id="gemini-4-neon-aistudio",
        display_name="Gemini 4 Neon (Google AI Studio / BAML)",
        track="vlm_cloud",
        provider_model_id="gemini-4-neon-aistudio",
        registry_key="MODEL_REGISTRY.gemini-4-neon-aistudio",
        default_endpoint="https://generativelanguage.googleapis.com",
        health_path=None,
        ram_vram_gb=0.0,
        disk_gb=0.0,
        license_or_tier="Google AI Ultra Cloud (Zone-A public ONLY)",
        strengths=(
            "Gold-reference multimodal fidelity on PDFs, maps, & diagrams",
            "Native structured outputs via `baml_client` + PDF bytes",
            "Zero local RAM/disk pressure; ideal teacher for silver labels",
        ),
        limitations=(
            "Zone-A public data ONLY — never send stedding/ vaults",
            "Requires live `GEMINI_API_KEY` and API credit budget",
            "Network round-trip latency (~1.5-4s/page)",
        ),
        is_local_zero_egress=False,
        env_key="GEMINI_API_KEY",
        spec_capability_prior={
            "table_fidelity": 0.97,
            "equation_chemistry_notation": 0.96,
            "irish_fada_preservation": 0.97,
            "marking_scheme_structure": 0.96,
            "diagram_map_apparatus_recall": 0.95,
            "latency_efficiency": 0.72,
            "ram_vram_efficiency": 1.00,
        },
    ),
    # System-1 Decision Routers (pre-filter & OCR-vs-VLM routing; zero output-token cost)
    "jev-1.16.0": ExtractionEngineSpec(
        engine_id="jev-1.16.0",
        display_name="TypeSafe Jev 1.16.0 (LTSafe, Zone-A)",
        track="system1_router",
        provider_model_id="jev-1.16.0",
        registry_key="MODEL_REGISTRY.jev-1.16.0",
        default_endpoint="https://api.typesafe.ai/v1/systemone",
        health_path=None,
        ram_vram_gb=0.0,
        disk_gb=0.0,
        license_or_tier="TypeSafe API (Zone-A public ONLY; US servers today)",
        strengths=(
            "Best-in-class recall (96.7% Raindrop) and calibration for System-1 gating",
            "24-month LTSafe guarantee through Dec 2028; $0 output tokens",
            "Accepts clamped [280, 1568] px PNG/JPEG thumbnails for visual OCR routing",
        ),
        limitations=(
            "Zone-A public data ONLY — never send stedding/ payloads",
            "noul omits .confidence; requires tri-band gating (<=0.30 / >=0.70)",
            "No published Celtic ECE benchmark — fit per-language T_lang",
        ),
        is_local_zero_egress=False,
        env_key="TYPESAFE_API_KEY",
        spec_capability_prior={
            "table_fidelity": 0.72,
            "equation_chemistry_notation": 0.65,
            "irish_fada_preservation": 0.74,
            "marking_scheme_structure": 0.80,
            "diagram_map_apparatus_recall": 0.78,
            "latency_efficiency": 0.95,
            "ram_vram_efficiency": 1.00,
        },
    ),
    "gemini-decision-2": ExtractionEngineSpec(
        engine_id="gemini-decision-2",
        display_name="Google Gemini Decision 2 (v1beta, Zone-A)",
        track="system1_router",
        provider_model_id="gemini-decision-2",
        registry_key="MODEL_REGISTRY.gemini-decision-2",
        default_endpoint="https://generativelanguage.googleapis.com",
        health_path=None,
        ram_vram_gb=0.0,
        disk_gb=0.0,
        license_or_tier="Google AI paid tier (Zone-A public ONLY; v1beta)",
        strengths=(
            "Native PDF, image, audio, video, and text up to 262,144 tokens",
            "120-176 ms single-input latency; up to 1,000 questions/call ($0.10/1M in)",
            "Strongest cloud Celtic foundation coverage (ga, cy, gd, br)",
        ),
        limitations=(
            "Zone-A public data ONLY — use paid tier so prompts are not logged",
            "Spread-aware score confidence requires v1 threshold recalibration",
        ),
        is_local_zero_egress=False,
        env_key="GEMINI_API_KEY",
        spec_capability_prior={
            "table_fidelity": 0.80,
            "equation_chemistry_notation": 0.76,
            "irish_fada_preservation": 0.86,
            "marking_scheme_structure": 0.82,
            "diagram_map_apparatus_recall": 0.88,
            "latency_efficiency": 0.96,
            "ram_vram_efficiency": 1.00,
        },
    ),
    "pplx-decider-flash-v1.3": ExtractionEngineSpec(
        engine_id="pplx-decider-flash-v1.3",
        display_name="Perplexity Decider Flash v1.3 4B (Local /v1/systemone :8892)",
        track="system1_router",
        provider_model_id="perplexity-ai/pplx-decider-flash-v1.3",
        registry_key="MODEL_REGISTRY.pplx-decider-flash-v1.3",
        default_endpoint=os.environ.get("LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892").removesuffix("/v1/systemone"),
        health_path="/health",
        ram_vram_gb=8.5,
        disk_gb=8.5,
        license_or_tier="Apache-2.0 / Ollama v1 or Colab CUDA (distinct from :8891 PaddleOCR)",
        strengths=(
            "Air-gapped Zone-B capable local /v1/systemone multimodal triage",
            "Highest measured open multilingual score (86.50% across 8 languages)",
            "Fits comfortably on M4 Max 48 GB unified RAM",
        ),
        limitations=(
            "Still requires per-language Celtic T_lang calibration",
            "Bound to :8892 by default to avoid :8891 PaddleOCR port collision",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.70,
            "equation_chemistry_notation": 0.62,
            "irish_fada_preservation": 0.78,
            "marking_scheme_structure": 0.74,
            "diagram_map_apparatus_recall": 0.70,
            "latency_efficiency": 0.90,
            "ram_vram_efficiency": 0.82,
        },
    ),
    "clef-flash-9b": ExtractionEngineSpec(
        engine_id="clef-flash-9b",
        display_name="Cloudflare Clef-flash 9B (Colab CUDA)",
        track="system1_router",
        provider_model_id="Cloudflare/clef-flash",
        registry_key="MODEL_REGISTRY.clef-flash-9b",
        default_endpoint=None,
        health_path=None,
        ram_vram_gb=18.0,
        disk_gb=18.0,
        license_or_tier="Apache-2.0 / Colab CUDA GPU (or Workers AI)",
        strengths=(
            "38.8 ms vendor GPU median; Apache-2.0 open weights",
            "Supports text, JSON, images (up to 4), and video via /v1/systemone",
        ),
        limitations=(
            "Qwen3.5/3.8 DeltaNet lacks PyTorch MPS kernels on macOS — run on Colab CUDA",
            "English-heavy decision head; verify Celtic ECE before routing",
        ),
        is_local_zero_egress=True,
        spec_capability_prior={
            "table_fidelity": 0.68,
            "equation_chemistry_notation": 0.60,
            "irish_fada_preservation": 0.66,
            "marking_scheme_structure": 0.72,
            "diagram_map_apparatus_recall": 0.70,
            "latency_efficiency": 0.94,
            "ram_vram_efficiency": 0.50,
        },
    ),
}


SUBJECT_ARCHETYPES: dict[str, SubjectArchetypeProfile] = {
    "experiment_lab": SubjectArchetypeProfile(
        archetype_id="experiment_lab",
        display_name="Experiment & Lab Sciences",
        example_subjects={
            "ie": ("chemistry", "physics", "biology", "agricultural_science"),
            "ni": ("chemistry", "physics", "biology"),
            "eng": ("chemistry", "physics", "biology"),
            "sct": ("chemistry", "physics", "biology"),
            "wls": ("chemistry", "physics", "biology"),
        },
        key_document_types=("syllabus_spec", "exam_paper", "marking_scheme", "experiment_guide", "chief_examiner"),
        extraction_challenges=(
            "Balanced chemical equations, reaction arrows (⇌), state symbols, & organic structures",
            "Mandatory experiment apparatus diagrams (burette/pipette/titration setups)",
            "Multi-row data tables with units, uncertainties, and graph axes",
            "Marking-scheme alternative acceptable answers and unit-penalty rules",
        ),
        preferred_track_a=("pymupdf4llm", "docling-serve"),
        preferred_track_b=("gemma-4-26b-a4b", "olmocr-2-7b-1025", "gemini-4-neon-aistudio"),
        rubric_weights={
            "equation_chemistry_notation": 0.30,
            "diagram_map_apparatus_recall": 0.25,
            "table_fidelity": 0.20,
            "marking_scheme_structure": 0.15,
            "irish_fada_preservation": 0.05,
            "latency_efficiency": 0.03,
            "ram_vram_efficiency": 0.02,
        },
        downstream_asset_types=(
            "mandatory_experiment_checklist",
            "apparatus_svg_or_fibo_diagram",
            "stoichiometry_step_solver",
            "marking_scheme_pitfall_card",
        ),
    ),
    "practical_project": SubjectArchetypeProfile(
        archetype_id="practical_project",
        display_name="Practical, Code & Project Subjects",
        example_subjects={
            "ie": ("computer_science", "engineering", "design_and_communication_graphics", "home_economics", "technology"),
            "ni": ("digital_technology", "software_systems_development", "engineering"),
            "eng": ("computer_science", "design_and_technology", "food_preparation"),
            "sct": ("computing_science", "design_and_manufacture"),
            "wls": ("computer_science", "design_and_technology"),
        },
        key_document_types=("syllabus_spec", "practical_brief", "exam_paper", "marking_scheme", "teacher_guidelines"),
        extraction_challenges=(
            "Code blocks, pseudocode indentation, logic-gate schematics, & flowcharts",
            "Orthographic/isometric CAD projections and dimension lines (DCG/Engineering)",
            "Rubric band matrices for Applied Learning Tasks (ALTs) and project portfolios",
            "Exact constraint wording in SEC coursework briefs",
        ),
        preferred_track_a=("pymupdf4llm", "docling-serve"),
        preferred_track_b=("gemma-4-26b-a4b", "gemma-4-e4b", "gemini-4-neon-aistudio"),
        rubric_weights={
            "table_fidelity": 0.25,
            "marking_scheme_structure": 0.25,
            "diagram_map_apparatus_recall": 0.25,
            "equation_chemistry_notation": 0.10,
            "irish_fada_preservation": 0.05,
            "latency_efficiency": 0.05,
            "ram_vram_efficiency": 0.05,
        },
        downstream_asset_types=(
            "alt_project_milestone_rubric",
            "code_or_circuit_debugging_lab",
            "interactive_checklist_a2ui",
            "worked_design_brief_exemplar",
        ),
    ),
    "map_diagram": SubjectArchetypeProfile(
        archetype_id="map_diagram",
        display_name="Map, Graph & Mathematical Subjects",
        example_subjects={
            "ie": ("geography", "mathematics", "applied_mathematics", "economics"),
            "ni": ("geography", "mathematics", "further_mathematics"),
            "eng": ("geography", "mathematics", "further_mathematics"),
            "sct": ("geography", "mathematics"),
            "wls": ("geography", "mathematics"),
        },
        key_document_types=("syllabus_spec", "exam_paper", "marking_scheme", "chief_examiner", "sample_deferred"),
        extraction_challenges=(
            "OS maps, grid references, cross-sections, aerial photos, & choropleth legends",
            "Multi-line LaTeX proofs, integrals, matrices, & geometric constructions",
            "Structured Geography SRP (Significant Relevant Point) marking allocations",
            "Paired Question Booklet + Formulae & Tables references",
        ),
        preferred_track_a=("docling-serve", "pymupdf4llm"),
        preferred_track_b=("gemini-4-neon-aistudio", "gemma-4-26b-a4b", "olmocr-2-7b-1025"),
        rubric_weights={
            "diagram_map_apparatus_recall": 0.30,
            "equation_chemistry_notation": 0.25,
            "marking_scheme_structure": 0.20,
            "table_fidelity": 0.15,
            "irish_fada_preservation": 0.05,
            "latency_efficiency": 0.03,
            "ram_vram_efficiency": 0.02,
        },
        downstream_asset_types=(
            "srp_essay_scaffold_card",
            "worked_math_proof_stepper",
            "annotated_map_skill_task",
            "exam_question_rubric_pair",
        ),
    ),
    "bilingual_oral": SubjectArchetypeProfile(
        archetype_id="bilingual_oral",
        display_name="Bilingual, Vernacular & Oral Subjects",
        example_subjects={
            "ie": ("gaeilge", "french", "german", "spanish", "italian"),
            "ni": ("gaeilge", "french", "spanish"),
            "eng": ("french", "german", "spanish"),
            "sct": ("gaelic", "french", "spanish"),
            "wls": ("welsh", "french", "spanish"),
        },
        key_document_types=("syllabus_spec", "exam_paper", "marking_scheme", "teacher_guidelines", "chief_examiner"),
        extraction_challenges=(
            "Lossless Irish fada (á é í ó ú), Scottish Gaelic grave, & Welsh circumflex preservation",
            "Sraith Pictiúr 6-panel visual storyboards requiring panel-by-panel narration",
            "Oral/aural cue alignment (dialect tags: Connacht, Munster, Ulster)",
            "Bilingual EV/IV paper pairing for Irish-medium vs English-medium candidates",
        ),
        preferred_track_a=("pymupdf", "pymupdf4llm"),
        preferred_track_b=("gemma-4-26b-a4b", "gemma-4-e4b", "gemini-4-neon-aistudio"),
        rubric_weights={
            "irish_fada_preservation": 0.35,
            "diagram_map_apparatus_recall": 0.25,
            "marking_scheme_structure": 0.20,
            "table_fidelity": 0.10,
            "equation_chemistry_notation": 0.00,
            "latency_efficiency": 0.05,
            "ram_vram_efficiency": 0.05,
        },
        downstream_asset_types=(
            "sraith_pictiur_storyboard_prompts",
            "dialect_oral_roleplay_script",
            "fada_sensitive_cloze_drill",
            "bilingual_vocabulary_flashcards",
        ),
    ),
}


def resolve_jurisdiction_config(jurisdiction: str = "ie") -> dict[str, Any]:
    """Return canonical configuration for a British Isles jurisdiction code."""
    key = jurisdiction.lower().strip()
    if key == "roi":
        key = "ie"
    elif key == "en":
        key = "eng"
    elif key == "sc":
        key = "sct"
    elif key == "wl":
        key = "wls"
    if key not in JURISDICTION_CONFIGS:
        subdir = SUBNATION_SUBDIR_MAP.get(key, key)
        return {
            "code": key,
            "name": key.upper(),
            "subdir": subdir,
            "exam_bodies": (f"{key.upper()} Awarding Bodies",),
            "stages": ("leaving_cert", "junior_cycle"),
            "primary_languages": ("en",),
            "vernacular_label": "English",
            "anchor_subjects": ("geography", "chemistry", "computer_science", "mathematics"),
        }
    cfg = dict(JURISDICTION_CONFIGS[key])
    cfg["code"] = key
    return cfg


def probe_engine_health(engine_id: str, timeout_s: float = 0.8) -> dict[str, Any]:
    """Non-destructively probe whether an engine's local service, package, or API key is live."""
    spec = ENGINE_REGISTRY[engine_id]
    base: dict[str, Any] = {
        "engine_id": engine_id,
        "display_name": spec.display_name,
        "track": spec.track,
        "provider_model_id": spec.provider_model_id,
        "endpoint": spec.default_endpoint,
        "is_local_zero_egress": spec.is_local_zero_egress,
    }

    if spec.engine_id in ("pymupdf", "pymupdf4llm"):
        installed = importlib.util.find_spec(spec.engine_id) is not None
        return {
            **base,
            "reachable": installed,
            "status": "ready_local" if installed else "package_missing",
            "latency_ms": 0.0,
            "note": "In-process Python CPU library" if installed else f"pip install {spec.engine_id}",
        }

    if spec.track == "vlm_cloud":
        has_key = bool(spec.env_key and os.environ.get(spec.env_key))
        return {
            **base,
            "reachable": has_key,
            "status": "api_key_present" if has_key else "vlm_pending",
            "latency_ms": None,
            "note": (
                f"{spec.env_key} detected (cloud calls opt-in for Zone-A public PDFs only)"
                if has_key
                else f"{spec.env_key} not set in kernel environment — marked vlm_pending"
            ),
        }

    if not spec.default_endpoint or not spec.health_path:
        return {
            **base,
            "reachable": False,
            "status": "vlm_pending",
            "latency_ms": None,
            "note": "No HTTP health endpoint configured",
        }

    url = f"{spec.default_endpoint.rstrip('/')}{spec.health_path}"
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            body = resp.read(2048).decode("utf-8", errors="replace")
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return {
                **base,
                "reachable": 200 <= resp.status < 300,
                "status": "online" if 200 <= resp.status < 300 else f"http_{resp.status}",
                "http_status": resp.status,
                "latency_ms": elapsed_ms,
                "probe_preview": body[:240],
                "note": f"Reachable at {url} ({elapsed_ms:.1f} ms)",
            }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            **base,
            "reachable": False,
            "status": "vlm_pending" if spec.track == "vlm_local" else "endpoint_offline",
            "http_status": None,
            "latency_ms": elapsed_ms,
            "note": f"Offline ({type(exc).__name__}) at {url}",
        }


def probe_all_engines(timeout_s: float = 0.6) -> list[dict[str, Any]]:
    """Probe every engine in ``ENGINE_REGISTRY`` without crashing on offline services."""
    return [probe_engine_health(eid, timeout_s=timeout_s) for eid in ENGINE_REGISTRY]


def _empty_scores() -> dict[str, float | None]:
    return {k: None for k in SCORING_RUBRIC_KEYS}


def score_extraction_signals(
    text: str,
    *,
    engine_spec: ExtractionEngineSpec,
    latency_ms: float | None,
    pages_processed: int = 1,
    has_celtic_context: bool = False,
) -> dict[str, float | None]:
    """Compute transparent heuristic signal scores (0.0-1.0) on real extracted text.

    Visual diagram/map/apparatus recall cannot be honestly inferred from plain text
    alone without gold annotations, so it remains ``None`` for text-only engines.
    """
    if not text.strip():
        return _empty_scores()

    table_lines = sum(
        1 for ln in text.splitlines() if ln.strip().startswith("|") and ln.strip().endswith("|")
    )
    latex_hits = len(_LATEX_OR_CHEM_RE.findall(text))
    fadas = count_celtic_diacritics(text)
    mark_hits = len(_MARKING_MARKER_RE.findall(text))

    per_page_ms = (latency_ms / max(1, pages_processed)) if latency_ms is not None else None
    if per_page_ms is None:
        latency_score: float | None = None
    elif per_page_ms <= 25:
        latency_score = 1.0
    elif per_page_ms <= 250:
        latency_score = 0.85
    elif per_page_ms <= 1500:
        latency_score = 0.65
    elif per_page_ms <= 5000:
        latency_score = 0.45
    else:
        latency_score = 0.25

    ram_score = round(max(0.1, min(1.0, 1.0 - (engine_spec.ram_vram_gb / 36.0))), 2)

    # Signal-presence heuristics (explicitly NOT gold-standard accuracy percentages).
    fada_score: float | None = None
    if fadas > 0:
        fada_score = round(min(1.0, 0.70 + 0.03 * min(fadas, 10)), 2)
    elif has_celtic_context:
        fada_score = 0.15

    return {
        "table_fidelity": round(min(1.0, 0.20 + 0.08 * min(table_lines, 10)), 2) if table_lines else 0.15,
        "equation_chemistry_notation": round(min(1.0, 0.20 + 0.08 * min(latex_hits, 10)), 2) if latex_hits else 0.15,
        "irish_fada_preservation": fada_score,
        "marking_scheme_structure": round(min(1.0, 0.20 + 0.10 * min(mark_hits, 8)), 2) if mark_hits else 0.20,
        "diagram_map_apparatus_recall": None,  # Requires visual VLM + gold-label evaluation
        "latency_efficiency": latency_score,
        "ram_vram_efficiency": ram_score,
    }


def run_pymupdf_baseline(
    pdf_path: str | os.PathLike[str],
    *,
    engine_id: Literal["pymupdf", "pymupdf4llm"] = "pymupdf",
    jurisdiction: str = "ie",
    subject: str = "general",
    doc_type: str = "exam_paper",
    archetype: str = "map_diagram",
    max_pages: int = 2,
) -> ExtractionBenchmarkResult:
    """Run a real local read-only ``pymupdf`` or ``pymupdf4llm`` baseline on ``pdf_path``."""
    spec = ENGINE_REGISTRY[engine_id]
    p = Path(pdf_path).expanduser()
    if not p.exists():
        return ExtractionBenchmarkResult(
            engine_id=engine_id,
            track=spec.track,
            jurisdiction=jurisdiction,
            pdf_path=str(p),
            subject=subject,
            doc_type=doc_type,
            archetype=archetype,
            status="missing_pdf",
            latency_ms=None,
            pages_processed=0,
            char_count=0,
            word_count=0,
            fada_count=0,
            latex_math_markers=0,
            markdown_table_lines=0,
            marking_scheme_markers=0,
            raw_preview="",
            scores=_empty_scores(),
            note=f"PDF not found locally at {p}",
        )

    import contextlib
    import io

    import pymupdf

    has_md = engine_id == "pymupdf4llm" and importlib.util.find_spec("pymupdf4llm") is not None
    t0 = time.perf_counter()
    texts: list[str] = []
    pages_done = 0

    try:
        try:
            pymupdf.TOOLS.mupdf_display_errors(False)
            pymupdf.TOOLS.mupdf_display_warnings(False)
        except Exception:
            pass

        with pymupdf.open(str(p)) as doc:
            n_pages = min(max(1, int(max_pages)), len(doc))
            if has_md:
                import pymupdf4llm  # type: ignore[import-untyped]

                sink = io.StringIO()
                for pno in range(n_pages):
                    try:
                        with contextlib.redirect_stdout(sink):
                            md = str(pymupdf4llm.to_markdown(doc, pages=[pno], show_progress=False) or "")
                    except TypeError:
                        with contextlib.redirect_stdout(sink):
                            md = str(pymupdf4llm.to_markdown(doc, pages=[pno]) or "")
                    texts.append(md)
                    pages_done += 1
            else:
                for pno in range(n_pages):
                    texts.append(doc[pno].get_text("text") or "")
                    pages_done += 1
    except Exception as exc:
        return ExtractionBenchmarkResult(
            engine_id=engine_id,
            track=spec.track,
            jurisdiction=jurisdiction,
            pdf_path=str(p),
            subject=subject,
            doc_type=doc_type,
            archetype=archetype,
            status="error",
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            pages_processed=pages_done,
            char_count=0,
            word_count=0,
            fada_count=0,
            latex_math_markers=0,
            markdown_table_lines=0,
            marking_scheme_markers=0,
            raw_preview="",
            scores=_empty_scores(),
            note=f"{type(exc).__name__}: {exc}",
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    combined = "\n\n".join(texts).strip()
    fadas = count_celtic_diacritics(combined)
    latex_hits = len(_LATEX_OR_CHEM_RE.findall(combined))
    table_lines = sum(
        1 for ln in combined.splitlines() if ln.strip().startswith("|") and ln.strip().endswith("|")
    )
    mark_hits = len(_MARKING_MARKER_RE.findall(combined))
    scores = score_extraction_signals(
        combined,
        engine_spec=spec,
        latency_ms=elapsed_ms,
        pages_processed=pages_done,
        has_celtic_context=subject in ("gaeilge", "gaelic", "welsh") or fadas > 0,
    )

    backend_note = (
        "Live pymupdf4llm Markdown baseline (signal-presence scores; visual recall requires VLM + gold labels)"
        if has_md
        else (
            "Live PyMuPDF native text baseline (signal-presence scores; visual recall requires VLM + gold labels)"
            if engine_id == "pymupdf"
            else "pymupdf4llm not installed; fell back to PyMuPDF get_text()"
        )
    )

    return ExtractionBenchmarkResult(
        engine_id=engine_id,
        track=spec.track,
        jurisdiction=jurisdiction,
        pdf_path=str(p),
        subject=subject,
        doc_type=doc_type,
        archetype=archetype,
        status="completed",
        latency_ms=elapsed_ms,
        pages_processed=pages_done,
        char_count=len(combined),
        word_count=len(combined.split()),
        fada_count=fadas,
        latex_math_markers=latex_hits,
        markdown_table_lines=table_lines,
        marking_scheme_markers=mark_hits,
        raw_preview=combined[:500],
        scores=scores,
        note=backend_note,
        model_version_or_probe=spec.provider_model_id,
    )


def run_engine_benchmark(
    engine_id: str,
    pdf_path: str | os.PathLike[str],
    *,
    jurisdiction: str = "ie",
    subject: str = "general",
    doc_type: str = "exam_paper",
    archetype: str = "map_diagram",
    max_pages: int = 2,
    timeout_s: float = 0.8,
) -> ExtractionBenchmarkResult:
    """Run baseline extractors live, or probe Docker/VLM endpoints honestly without faking outputs."""
    if engine_id in ("pymupdf", "pymupdf4llm"):
        return run_pymupdf_baseline(
            pdf_path,
            engine_id=engine_id,  # type: ignore[arg-type]
            jurisdiction=jurisdiction,
            subject=subject,
            doc_type=doc_type,
            archetype=archetype,
            max_pages=max_pages,
        )

    spec = ENGINE_REGISTRY[engine_id]
    probe = probe_engine_health(engine_id, timeout_s=timeout_s)

    if not probe["reachable"]:
        status: BenchmarkStatus = (
            "missing_api_key"
            if spec.track == "vlm_cloud"
            else ("vlm_pending" if spec.track == "vlm_local" else "endpoint_offline")
        )
        return ExtractionBenchmarkResult(
            engine_id=engine_id,
            track=spec.track,
            jurisdiction=jurisdiction,
            pdf_path=str(pdf_path),
            subject=subject,
            doc_type=doc_type,
            archetype=archetype,
            status=status,
            latency_ms=None,
            pages_processed=0,
            char_count=0,
            word_count=0,
            fada_count=0,
            latex_math_markers=0,
            markdown_table_lines=0,
            marking_scheme_markers=0,
            raw_preview="",
            scores=_empty_scores(),
            note=f"{probe['note']} — no fabricated output recorded.",
            model_version_or_probe=probe["status"],
        )

    # Endpoint/key is live, but actual VLM page-image inference is invoked explicitly
    # via baml_client / Unsloth Studio / Docling REST hook so notebooks stay deterministic & low-cost.
    return ExtractionBenchmarkResult(
        engine_id=engine_id,
        track=spec.track,
        jurisdiction=jurisdiction,
        pdf_path=str(pdf_path),
        subject=subject,
        doc_type=doc_type,
        archetype=archetype,
        status="vlm_pending",
        latency_ms=None,
        pages_processed=0,
        char_count=0,
        word_count=0,
        fada_count=0,
        latex_math_markers=0,
        markdown_table_lines=0,
        marking_scheme_markers=0,
        raw_preview="",
        scores=_empty_scores(),
        note=(
            f"Endpoint/key reachable ({probe['note']}). Run the opt-in live hook "
            f"(e.g., `baml_client` / `POST {spec.default_endpoint}`) to populate measured scores."
        ),
        model_version_or_probe=probe["status"],
    )


def get_engine_profile_matrix() -> list[dict[str, Any]]:
    """Return design-spec capability priors (clearly flagged as non-measured priors)."""
    rows: list[dict[str, Any]] = []
    for spec in ENGINE_REGISTRY.values():
        rows.append(
            {
                "engine_id": spec.engine_id,
                "display_name": spec.display_name,
                "track": spec.track,
                "provider_model_id": spec.provider_model_id,
                "ram_vram_gb": spec.ram_vram_gb,
                "disk_gb": spec.disk_gb,
                "is_local_zero_egress": spec.is_local_zero_egress,
                "data_basis": "design_spec_prior",
                **{k: spec.spec_capability_prior.get(k) for k in SCORING_RUBRIC_KEYS},
            }
        )
    return rows


def build_downstream_asset_blueprint(
    bundle: Mapping[str, Any],
    archetype: str = "map_diagram",
    *,
    jurisdiction: str = "ie",
) -> AssetDesignMapping:
    """Build a concrete curriculum-bundle → learning-asset JSON blueprint.

    Connects ``syllabus learning outcome`` ↔ ``exam question`` ↔ ``marking scheme``
    ↔ ``teacher guideline pitfall`` ↔ ``generated problem / lab checklist / A2UI spec``.
    Works identically for live extracted JSON or clearly-labeled schema templates.
    """
    arch = SUBJECT_ARCHETYPES.get(archetype, SUBJECT_ARCHETYPES["map_diagram"])
    stage = str(bundle.get("stage", "leaving_cert"))
    subject = str(bundle.get("subject", "geography"))
    level = str(bundle.get("level", "HL"))
    language = str(bundle.get("language", "en"))
    year = bundle.get("year", 2025)
    provenance_status = str(bundle.get("provenance_status", "schema_template_vlm_pending"))

    outcome_id = f"{jurisdiction.upper()}-{stage.upper()}-{subject.upper()}-LO-01"
    question_id = f"{jurisdiction.upper()}-{stage.upper()}-{subject.upper()}-{level}-{year}-Q1"

    syllabus_outcome = bundle.get("syllabus_outcome") or {
        "outcome_id": outcome_id,
        "strand": "Core Strand (linked from syllabus_spec)",
        "statement": f"Placeholder — bind extracted {subject} ({level}) learning outcome from `syllabus_spec` PDF.",
        "keywords": list(arch.extraction_challenges[:2]),
    }
    exam_question = bundle.get("exam_question") or {
        "question_id": question_id,
        "source_doc_type": "exam_paper",
        "language": language,
        "prompt_summary": f"Placeholder — bind extracted {year} {level} question stem & diagram refs.",
        "linked_outcome_ids": [outcome_id],
        "has_visual_figure": archetype in ("experiment_lab", "map_diagram", "practical_project"),
    }
    marking_scheme = bundle.get("marking_scheme") or {
        "question_id": question_id,
        "source_doc_type": "marking_scheme",
        "max_marks": 25 if archetype != "experiment_lab" else 50,
        "criteria": [
            {"band": "concept_or_setup", "marks": 10, "evidence_required": "Core syllabus term or apparatus labeled"},
            {"band": "method_or_analysis", "marks": 10, "evidence_required": "Calculation, code trace, or SRP chain"},
            {"band": "evaluation_or_precision", "marks": 5, "evidence_required": "Units, fada spelling, or edge case"},
        ],
    }
    teacher_guideline = bundle.get("teacher_guideline") or {
        "source_doc_type": "teacher_guidelines_or_chief_examiner",
        "common_pitfalls": [
            "Missing units / axis labels on graphs or calculations"
            if archetype in ("experiment_lab", "map_diagram")
            else "Incomplete rubric evidence for higher mark bands"
        ],
        "teaching_tip": f"Use paired {arch.display_name.lower()} visual prompt + step-by-step rubric self-check.",
    }

    if archetype == "experiment_lab":
        generated_assets = [
            {
                "asset_type": "mandatory_experiment_checklist",
                "a2ui_component": "ExperimentChecklistCard",
                "inputs": ["syllabus_outcome", "experiment_guide", "marking_scheme"],
                "fields": ["apparatus_list", "safety_notes", "control_variables", "titration_or_data_table_schema"],
            },
            {
                "asset_type": "worked_calculation_problem",
                "a2ui_component": "StepwiseSolverCard",
                "inputs": ["exam_question", "marking_scheme", "teacher_guideline"],
                "fields": ["given_values", "balanced_equation_latex", "mark_checkpoints", "common_error_hint"],
            },
            {
                "asset_type": "diagram_apparatus_spec",
                "a2ui_component": "SvgDiagramPanel",
                "inputs": ["exam_question"],
                "fields": ["svg_or_fibo_prompt", "callout_labels_en", "callout_labels_ga"],
            },
        ]
    elif archetype == "practical_project":
        generated_assets = [
            {
                "asset_type": "alt_project_milestone_rubric",
                "a2ui_component": "RubricBandMatrix",
                "inputs": ["syllabus_outcome", "practical_brief", "marking_scheme"],
                "fields": ["milestones", "descriptor_bands", "artifact_evidence_checklist"],
            },
            {
                "asset_type": "guided_debugging_assignment",
                "a2ui_component": "PracticalTaskCard",
                "inputs": ["exam_question", "teacher_guideline"],
                "fields": ["starter_snippet_or_sketch", "acceptance_tests", "pitfall_callouts"],
            },
        ]
    elif archetype == "bilingual_oral":
        generated_assets = [
            {
                "asset_type": "sraith_pictiur_storyboard_prompts",
                "a2ui_component": "OralStudyPlayer",
                "inputs": ["exam_question", "marking_scheme"],
                "fields": ["panel_count", "key_fada_phrases", "dialect_tts_tag", "sample_dialogue"],
            },
            {
                "asset_type": "fada_sensitive_cloze_drill",
                "a2ui_component": "BilingualDrillCard",
                "inputs": ["syllabus_outcome", "teacher_guideline"],
                "fields": ["prompt_ga", "prompt_en", "diacritic_check_mode", "rubric_note"],
            },
        ]
    else:
        generated_assets = [
            {
                "asset_type": "srp_or_proof_scaffold_card",
                "a2ui_component": "StepwiseSolverCard",
                "inputs": ["syllabus_outcome", "exam_question", "marking_scheme"],
                "fields": ["scaffold_steps", "srp_or_theorem_tags", "mark_allocation_bar"],
            },
            {
                "asset_type": "annotated_map_or_diagram_task",
                "a2ui_component": "DiagramAnnotationCard",
                "inputs": ["exam_question", "teacher_guideline"],
                "fields": ["grid_ref_or_axis_prompts", "pitfall_alert", "exemplar_answer_stub"],
            },
        ]

    return AssetDesignMapping(
        jurisdiction=jurisdiction,
        stage=stage,
        subject=subject,
        archetype_id=arch.archetype_id,
        syllabus_outcome=dict(syllabus_outcome),
        exam_question=dict(exam_question),
        marking_scheme=dict(marking_scheme),
        teacher_guideline=dict(teacher_guideline),
        generated_assets=generated_assets,
        provenance_status=provenance_status,
    )


def render_comparison_matrix_svg(
    rows: Sequence[Mapping[str, Any]],
    col_keys: Sequence[str] = SCORING_RUBRIC_KEYS,
    *,
    title: str = "OCR vs VLM Comparison Matrix",
    subtitle: str = "Slate cells indicate unmeasured / vlm_pending entries (never fabricated).",
) -> str:
    """Render a self-contained inline SVG matrix comparing engines across rubric dimensions."""
    left_pad = 250
    top_pad = 92
    cell_w = 88
    cell_h = 30
    right_pad = 92
    bottom_pad = 36

    width = left_pad + len(col_keys) * cell_w + right_pad
    height = top_pad + len(rows) * cell_h + bottom_pad

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" style="max-width:100%;height:auto;'
        f'font-family:system-ui,-apple-system,sans-serif;background:#ffffff;'
        f'border:1px solid #cbd5e1;border-radius:10px;">',
        f'<text x="16" y="26" font-size="14" font-weight="700" fill="#0f172a">{html.escape(title)}</text>',
        f'<text x="16" y="44" font-size="11" fill="#64748b">{html.escape(subtitle)}</text>',
    ]

    for ci, ck in enumerate(col_keys):
        cx = left_pad + ci * cell_w + cell_w // 2
        lbl = SCORING_RUBRIC_LABELS.get(ck, ck)
        parts.append(
            f'<text x="{cx}" y="{top_pad - 12}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#334155">{html.escape(lbl)}</text>'
        )
    parts.append(
        f'<text x="{left_pad + len(col_keys) * cell_w + 42}" y="{top_pad - 12}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f172a">Track / Basis</text>'
    )

    for ri, row in enumerate(rows):
        ry = top_pad + ri * cell_h
        name = str(row.get("display_name") or row.get("engine_id") or "")
        if len(name) > 34:
            name = f"{name[:33]}…"
        parts.append(
            f'<text x="{left_pad - 10}" y="{ry + 19}" text-anchor="end" font-size="11" font-weight="600" fill="#1e293b">{html.escape(name)}</text>'
        )

        for ci, ck in enumerate(col_keys):
            raw_val = row.get(ck)
            cx = left_pad + ci * cell_w
            if raw_val is None:
                fill = "#f1f5f9"
                fg = "#64748b"
                txt = "pending"
            else:
                val = max(0.0, min(1.0, float(raw_val)))
                if val >= 0.85:
                    fill, fg = "#0f766e", "#ffffff"
                elif val >= 0.65:
                    fill, fg = "#2dd4bf", "#0f172a"
                elif val >= 0.45:
                    fill, fg = "#fde68a", "#78350f"
                else:
                    fill, fg = "#fecaca", "#7f1d1d"
                txt = f"{val:.2f}"
            parts.append(
                f'<rect x="{cx + 2}" y="{ry + 2}" width="{cell_w - 4}" height="{cell_h - 4}" rx="4" fill="{fill}" stroke="#e2e8f0" stroke-width="0.7"/>'
            )
            parts.append(
                f'<text x="{cx + cell_w // 2}" y="{ry + 19}" text-anchor="middle" font-size="10.5" font-weight="600" fill="{fg}">{html.escape(txt)}</text>'
            )

        basis = str(row.get("data_basis") or row.get("status") or row.get("track") or "")
        short_basis = basis.replace("design_spec_prior", "spec prior").replace("classical_docker", "Track A")
        parts.append(
            f'<text x="{left_pad + len(col_keys) * cell_w + 42}" y="{ry + 19}" text-anchor="middle" font-size="10" fill="#475569">{html.escape(short_basis[:14])}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


def render_radar_svg(
    series: Sequence[Mapping[str, Any]],
    axes: Sequence[str] = SCORING_RUBRIC_KEYS,
    *,
    title: str = "Capability Profile Radar (Design-Spec Priors)",
    subtitle: str = "Not live measured scores unless explicitly labeled as measured.",
) -> str:
    """Render a self-contained inline SVG radar chart comparing 2-5 extraction engines."""
    width, height = 680, 410
    cx, cy, radius = 250, 220, 140
    n_axes = len(axes)
    palette = ("#0f766e", "#2563eb", "#d97706", "#7c3aed", "#dc2626")

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" style="max-width:100%;height:auto;'
        f'font-family:system-ui,-apple-system,sans-serif;background:#ffffff;'
        f'border:1px solid #cbd5e1;border-radius:10px;">',
        f'<text x="16" y="26" font-size="14" font-weight="700" fill="#0f172a">{html.escape(title)}</text>',
        f'<text x="16" y="44" font-size="11" fill="#64748b">{html.escape(subtitle)}</text>',
    ]

    # Concentric grid polygons
    for ring in (0.25, 0.5, 0.75, 1.0):
        pts = []
        for i in range(n_axes):
            angle = -math.pi / 2 + 2 * math.pi * i / n_axes
            px = cx + radius * ring * math.cos(angle)
            py = cy + radius * ring * math.sin(angle)
            pts.append(f"{px:.1f},{py:.1f}")
        parts.append(
            f'<polygon points="{" ".join(pts)}" fill="none" stroke="#e2e8f0" stroke-width="1"/>'
        )

    # Spokes & axis labels
    for i, ax in enumerate(axes):
        angle = -math.pi / 2 + 2 * math.pi * i / n_axes
        px = cx + radius * math.cos(angle)
        py = cy + radius * math.sin(angle)
        lx = cx + (radius + 26) * math.cos(angle)
        ly = cy + (radius + 22) * math.sin(angle)
        anchor = "middle"
        if math.cos(angle) > 0.3:
            anchor = "start"
        elif math.cos(angle) < -0.3:
            anchor = "end"
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{px:.1f}" y2="{py:.1f}" stroke="#cbd5e1" stroke-width="1"/>')
        lbl = SCORING_RUBRIC_LABELS.get(ax, ax)
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-size="11" font-weight="600" fill="#334155">{html.escape(lbl)}</text>'
        )

    # Series polygons & legend
    for si, item in enumerate(series):
        color = palette[si % len(palette)]
        vals_map = item.get("values", {})
        pts = []
        for i, ax in enumerate(axes):
            v = vals_map.get(ax)
            r = 0.0 if v is None else max(0.0, min(1.0, float(v)))
            angle = -math.pi / 2 + 2 * math.pi * i / n_axes
            px = cx + radius * r * math.cos(angle)
            py = cy + radius * r * math.sin(angle)
            pts.append(f"{px:.1f},{py:.1f}")
        parts.append(
            f'<polygon points="{" ".join(pts)}" fill="{color}" fill-opacity="0.14" stroke="{color}" stroke-width="2.2"/>'
        )
        ly = 108 + si * 28
        parts.append(f'<rect x="462" y="{ly - 10}" width="12" height="12" rx="3" fill="{color}"/>')
        label = str(item.get("label", f"Series {si + 1}"))
        parts.append(
            f'<text x="480" y="{ly}" font-size="11.5" font-weight="600" fill="#0f172a">{html.escape(label[:28])}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


# Re-export offline System-1 calibration helpers when `cianfhoghlaim.dlt_common` is importable.
try:
    from cianfhoghlaim.dlt_common.system1_calibration import (
        apply_temperature,
        compute_brier_and_equal_mass_ece,
        compute_cross_lingual_flip_rate,
        evaluate_celtic_and_cascade_suite,
        fit_optimal_language_temperature,
    )
except Exception:  # pragma: no cover - optional fallback for minimal Colab environments
    apply_temperature = None  # type: ignore[assignment]
    compute_brier_and_equal_mass_ece = None  # type: ignore[assignment]
    compute_cross_lingual_flip_rate = None  # type: ignore[assignment]
    evaluate_celtic_and_cascade_suite = None  # type: ignore[assignment]
    fit_optimal_language_temperature = None  # type: ignore[assignment]


__all__ = [
    "ENGINE_REGISTRY",
    "JURISDICTION_CONFIGS",
    "SCORING_RUBRIC_KEYS",
    "SCORING_RUBRIC_LABELS",
    "SUBJECT_ARCHETYPES",
    "AssetDesignMapping",
    "ExtractionBenchmarkResult",
    "ExtractionEngineSpec",
    "SubjectArchetypeProfile",
    "apply_temperature",
    "build_downstream_asset_blueprint",
    "compute_brier_and_equal_mass_ece",
    "compute_cross_lingual_flip_rate",
    "evaluate_celtic_and_cascade_suite",
    "fit_optimal_language_temperature",
    "get_engine_profile_matrix",
    "probe_all_engines",
    "probe_engine_health",
    "render_comparison_matrix_svg",
    "render_radar_svg",
    "resolve_jurisdiction_config",
    "run_engine_benchmark",
    "run_pymupdf_baseline",
    "score_extraction_signals",
]
