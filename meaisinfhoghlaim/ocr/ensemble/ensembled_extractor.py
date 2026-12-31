"""EnsembledExtractor — the BIEP v2 4-path OCR/VLM extractor (Change 3).

Runs 4 paths in parallel for any incoming PDF:
  Path 1 (Pydantic v2):          Docling-serve -> text -> Pydantic v2 function
  Path 2 (Unstract):      Docling-serve -> Unstract workflow -> JSON
  Path 3 (gemma4_vision): gemma-4-26B-A4B-vision (LiteLLM / Unsloth Studio) page-level image -> JSON
  Path 4 (gemma4):        gemma-4-e4b (Unsloth Studio / llama-swap) page-level image -> JSON

Each path output lands in its own per-jurisdiction DuckLake table.
Then the RAGAS `biep_extraction_consensus` metric votes the canonical row.

Reference: openspec/changes/2026-07-22-biep-v2-ocr-vlm-pipeline-convergence-v1/

OCR_WEBHOOK_URL emission (post-trilogy, 2026-08-XX):
    On every successful extraction, the canonical envelope is POSTed to
    ``os.getenv("OCR_WEBHOOK_URL", "")`` via ``httpx.AsyncClient`` using
    a fire-and-forget async task. The webhook emission mirrors the
    langfuse callback pattern (one-way, never blocks the extraction).

    The payload schema (per the british-isles-education-pipeline-v3
    spec delta on the OCR webhook delta):
        {
          "document_id": "<uuid>",
          "capability": "<forms|layout|tables+latex|doctags|gaelic|english>",
          "backend_used": "<paddleocr|mlx-omni|olmocr|docling-serve|llama-swap|dots-ocr>",
          "model": "<model name>",
          "result_url": "<s3://lakehouse/ocr/...>",
          "duration_ms": <int>,
          "trace_id": "<opentelemetry trace id>",
          "completed_at": "<iso-8601 utc>"
        }

    Bearer auth: ``Authorization: Bearer ${OCR_WEBHOOK_TOKEN}`` if set.

    If ``OCR_WEBHOOK_URL`` is empty (dev mode), the emission is silently
    skipped (no error). The POST is wrapped in try/except so a webhook
    failure never blocks the extraction result.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from cianfhoghlaim.model_registry import (
    MODEL_REGISTRY,
    build_structured_client_registry,
    is_offline_mode,
)

try:
    import structlog

    logger = structlog.get_logger(__name__)
except ImportError:  # pragma: no cover
    logger = logging.getLogger(__name__)

PathName = Literal["structured", "unstract", "gemma4_vision", "qwen3_vl", "gemma4"]

DEFAULT_MAX_PAGES: int = 50
_BACKGROUND_TASKS: set[asyncio.Task[Any]] = set()

AIRGAPPED_ALLOWED_HOSTS: frozenset[str] = frozenset(
    {
        "127.0.0.1",
        "localhost",
        "::1",
        "ai-vault.cianfhoghlaim.ie",
    }
)


def _is_airgap_env_enabled() -> bool:
    """Return True if ``CIANDLITHE_AIRGAP_MODE`` enables strict zero-egress mode."""
    return os.getenv("CIANDLITHE_AIRGAP_MODE", "").lower() in {"1", "true", "yes"}


def assert_airgapped_endpoint(url: str) -> str:
    """Validate that ``url`` targets only a loopback host or the private vault host.

    Allowed hosts: ``127.0.0.1``, ``localhost``, ``::1``, ``ai-vault.cianfhoghlaim.ie``.
    Raises ``RuntimeError`` for any external or unparseable host.
    """
    raw = (url or "").strip()
    if not raw:
        raise RuntimeError("empty endpoint URL is not permitted in airgapped PRIVATE_VAULT mode")
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in AIRGAPPED_ALLOWED_HOSTS:
        raise RuntimeError(
            f"endpoint host {host!r} (from {raw!r}) violates airgapped zero-egress policy; "
            f"allowed hosts: {sorted(AIRGAPPED_ALLOWED_HOSTS)}"
        )
    return url

_UNSLOTH_SHORT_KEY_TO_GGUF: dict[str, str] = {
    "gemma-4-26b-a4b": "unsloth/gemma-4-26B-A4B-it-GGUF",
    "gemma-4-26B-A4B": "unsloth/gemma-4-26B-A4B-it-GGUF",
    "gemma-4-12b": "unsloth/gemma-4-12B-it-GGUF",
    "gemma-4-12B": "unsloth/gemma-4-12B-it-GGUF",
    "gemma-4-e4b": "unsloth/gemma-4-E4B-it-GGUF",
    "gemma-4-E4B": "unsloth/gemma-4-E4B-it-GGUF",
    "gemma-4-e2b": "unsloth/gemma-4-E2B-it-GGUF",
    "gemma-4-E2B": "unsloth/gemma-4-E2B-it-GGUF",
}


def _is_unsloth_endpoint(endpoint: str) -> bool:
    """Return True if ``endpoint`` targets Unsloth Studio (:8888) rather than LiteLLM/llama-swap."""
    ep = endpoint.lower()
    return not ("litellm" in ep or ":4000" in ep or "llama-swap" in ep or ":8080" in ep)


def _map_model_for_endpoint(model_key: str, endpoint: str) -> str:
    """Map short registry keys to full Unsloth GGUF IDs when targeting Unsloth Studio :8888."""
    if _is_unsloth_endpoint(endpoint):
        if model_key in _UNSLOTH_SHORT_KEY_TO_GGUF:
            return _UNSLOTH_SHORT_KEY_TO_GGUF[model_key]
        entry = MODEL_REGISTRY.get(model_key)
        if entry is not None and entry.unsloth_id:
            return entry.unsloth_id
    return model_key


def _resolve_gemma4_vision_model(endpoint: str) -> str:
    """Resolve the canonical Gemma 4 26B-A4B Vision model identifier via MODEL_REGISTRY."""
    vision_key = MODEL_REGISTRY.resolve("ocr_vision", "default")  # gemma-4-26B-A4B
    fallback_key = MODEL_REGISTRY.resolve("text_llm", "fallback")  # gemma-4-26b-a4b
    if "litellm" in endpoint.lower() or ":4000" in endpoint:
        entry = MODEL_REGISTRY.get("comic-scholarship-vlm")
        if entry and entry.litellm_alias:
            return entry.litellm_alias  # local/ocr/gemma-4-26B-A4B-vision
        v_entry = MODEL_REGISTRY.get(vision_key)
        if v_entry and v_entry.litellm_alias:
            return v_entry.litellm_alias
        return f"local/ocr/{vision_key}-vision"
    return _map_model_for_endpoint(fallback_key, endpoint)


def _resolve_gemma4_light_model(endpoint: str = "http://localhost:8888/v1") -> str:
    """Resolve the canonical Gemma 4 E4B model identifier via MODEL_REGISTRY."""
    light_key = MODEL_REGISTRY.resolve("text_llm", "fallback_light")  # gemma-4-e4b
    return _map_model_for_endpoint(light_key, endpoint)


@dataclass
class EnsemblePathOutput:
    """One path's output (before RAGAS voting)."""

    path: PathName
    raw_response: str
    confidence_score: float = 0.0
    schema_valid: bool = False
    ragas_faithfulness: float | None = None
    ragas_answer_relevance: float | None = None
    ragas_context_precision: float | None = None
    error: str | None = None

    # Pydantic v2 Collector observability fields (added by
    # 2026-08-17-hygiene-drift-cleanup-v1 P1.8). Populated when the
    # path's runtime supports Pydantic v2 Collector (only the Pydantic v2 path
    # today; Unstract / gemma4_vision / gemma4 leave these None until
    # their runtimes gain Collector parity).
    usage_input_tokens: int | None = None
    usage_output_tokens: int | None = None
    usage_total_tokens: int | None = None
    raw_llm_response: str | None = None
    http_responses: list[str] = field(default_factory=list)


@dataclass
class EnsembleResult:
    """The 4-path ensemble result + the RAGAS-voted canonical row."""

    # The 4 path outputs (input to RAGAS vote)
    paths: list[EnsemblePathOutput] = field(default_factory=list)

    # RAGAS vote metadata
    ragas_voted_path: PathName | None = None
    ragas_score: float = 0.0

    # Final consensus output (the winner's raw response, JSON-serialised)
    voted_output: str | None = None
    voted_canonical_id: str | None = None

    # Provenance trail (so the Change 4 audit notebook can show side-by-side)
    structured_canonical_id: str | None = None
    unstract_canonical_id: str | None = None
    gemma4_vision_canonical_id: str | None = None
    gemma4_canonical_id: str | None = None
    # Deprecated back-compat alias synced with gemma4_vision_canonical_id
    qwen3_vl_canonical_id: str | None = None

    # Common metadata
    source_pdf: str | None = None
    content_hash: str | None = None
    ingested_at: str | None = None
    board: str | None = None
    qualification_level: str | None = None
    subject: str | None = None

    # Rows actually written to DuckLake by `_land_paths_in_ducklake`. Stays
    # 0 if the landing did not run, so a caller can never report a row count
    # the store does not have.
    rows_landed: int = 0

    def __post_init__(self) -> None:
        if self.gemma4_vision_canonical_id and not self.qwen3_vl_canonical_id:
            self.qwen3_vl_canonical_id = self.gemma4_vision_canonical_id
        elif self.qwen3_vl_canonical_id and not self.gemma4_vision_canonical_id:
            self.gemma4_vision_canonical_id = self.qwen3_vl_canonical_id

    @property
    def consensus_markdown(self) -> str | None:
        """Voted consensus output (used by HTR multi-VLM consensus callers)."""
        return self.voted_output

    @property
    def ragas_passed(self) -> bool:
        """Whether the ensemble's RAGAS score meets the production threshold (0.70)."""
        return self.ragas_score >= 0.70


class EnsembledExtractor:
    """The canonical BIEP v2 4-path OCR/VLM extractor.

    Parameters
    ----------
    docling_url : str
        The IBM Docling HTTP REST API base URL (default: `http://localhost:5001/v1`).
    unstract_url : str
        The Unstract Prompt Studio HTTP REST API base URL
        (default: `http://localhost:8000/api/v1/deployment`).
    unstract_workflow_id : str | None
        The per-doc-type Unstract workflow ID (e.g. `aqa_gcse_spec`,
        `ncca_jc_cba`, `sec_lc_marking`). If None, falls back to Pydantic v2-only.
    gemma4_vision_endpoint : str | None
        The LiteLLM / Unsloth Studio endpoint for `gemma-4-26b-a4b` /
        `local/ocr/gemma-4-26B-A4B-vision` (default: `UNSLOTH_BASE_URL` or
        `LITELLM_BASE_URL` or `http://localhost:8888/v1`).
    gemma4_endpoint : str | None
        The Unsloth Studio / llama-swap endpoint for `gemma-4-e4b`
        (default: `LLAMA_SWAP_BASE_URL` or `UNSLOTH_BASE_URL` or
        `http://llama-swap:8080/v1`).
    ragas_threshold : float
        The production RAGAS score threshold (default: 0.70).
    qwen3_vl_endpoint : str | None
        Deprecated alias for `gemma4_vision_endpoint`.
    """

    def __init__(
        self,
        docling_url: str = "http://localhost:5001/v1",
        unstract_url: str = "http://localhost:8000/api/v1/deployment",
        unstract_workflow_id: str | None = None,
        gemma4_vision_endpoint: str | None = None,
        gemma4_endpoint: str | None = None,
        ragas_threshold: float = 0.70,
        qwen3_vl_endpoint: str | None = None,
        max_pages: int = DEFAULT_MAX_PAGES,
        private_vault: bool = False,
    ) -> None:
        self.private_vault = bool(private_vault or _is_airgap_env_enabled())
        self.docling_url = docling_url
        self.unstract_url = unstract_url
        self.unstract_workflow_id = unstract_workflow_id
        default_unsloth = os.environ.get("UNSLOTH_BASE_URL", "http://localhost:8888/v1")
        resolved_vision_ep = (
            gemma4_vision_endpoint
            or qwen3_vl_endpoint
            or default_unsloth
        )
        self.gemma4_vision_endpoint = resolved_vision_ep
        self.qwen3_vl_endpoint = resolved_vision_ep
        self.gemma4_endpoint = (
            gemma4_endpoint
            or default_unsloth
        )
        if self.private_vault:
            os.environ.pop("OCR_WEBHOOK_URL", None)
            for ep in (
                self.docling_url,
                self.unstract_url,
                self.gemma4_vision_endpoint,
                self.gemma4_endpoint,
            ):
                assert_airgapped_endpoint(ep)
        self.ragas_threshold = ragas_threshold
        self.max_pages = max(1, int(max_pages))
        # Stashed observations from the most recent Pydantic v2 Collector
        # invocation (Path 1). Read by _to_path_output after the
        # asyncio.gather() completes. Added by
        # 2026-08-17-hygiene-drift-cleanup-v1 P1.8.
        self._last_structured_collector_observations: dict[str, Any] | None = None

    # ─── Public API ────────────────────────────────────────────────────────

    def extract(
        self,
        pdf_path: str | Path,
        extractor_name: str,
        jurisdiction: str = "ireland",
        scope: str = "education",
        subject: str | None = None,
        board: str | None = None,
        qualification_level: str | None = None,
    ) -> EnsembleResult:
        """Run the 4-path ensemble on one PDF and return the RAGAS-voted result.

        Parameters
        ----------
        pdf_path : str | Path
            The local path to the PDF to extract.
        extractor_name : str
            The Pydantic v2 function name to invoke for Path 1 (e.g.
            `b.ExtractJCCurriculum`).
        jurisdiction : str
            The jurisdiction (`"ireland"` | `"england"` | ...) for the
            DuckLake namespace routing.
        scope : str
            The scope (`"education"` | `"law"` | `"medicine"` | ...).
        subject : str | None
            The subject slug (e.g. `"english"`, `"mathematics"`).
        board : str | None
            The awarding body (`"aqa"`, `"ocr"`, `"edexcel"` — England only).
        qualification_level : str | None
            The qualification level (`"gcse"`, `"a_level"` — England only).

        Returns
        -------
        EnsembleResult
            The 4-path output + the RAGAS-voted canonical row + provenance IDs.
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        start_time = time.time()
        content_hash = _file_hash(pdf_path)
        ingested_at = _now_iso()

        # Run the 4 paths in parallel (asyncio.gather).
        path_results = asyncio.run(
            asyncio.gather(
                self._run_path_structured(pdf_path, extractor_name),
                self._run_path_unstract(pdf_path),
                self._run_path_gemma4_vision(pdf_path),
                self._run_path_gemma4(pdf_path),
                return_exceptions=True,
            )
        )

        # Materialise as EnsemblePathOutputs (gracefully degrade on per-path
        # failures — the RAGAS vote still runs on whatever succeeded).
        paths: list[EnsemblePathOutput] = [
            _to_path_output(
                path_results[0], "structured",
                collector_observations=self._last_structured_collector_observations,
            ),
            _to_path_output(path_results[1], "unstract"),
            _to_path_output(path_results[2], "gemma4_vision"),
            _to_path_output(path_results[3], "gemma4"),
        ]

        # RAGAS vote.
        voted_path, ragas_score, voted_output = _ragas_vote(paths)

        result = EnsembleResult(
            paths=paths,
            ragas_voted_path=voted_path,
            ragas_score=ragas_score,
            voted_output=voted_output,
            source_pdf=str(pdf_path),
            content_hash=content_hash,
            ingested_at=ingested_at,
            board=board,
            qualification_level=qualification_level,
            subject=subject,
        )

        # Per-path canonical IDs (so the Change 4 audit notebook can deep-link
        # back to the DuckLake rows).
        for path in paths:
            cid = _path_canonical_id(jurisdiction, scope, subject, board, content_hash, path.path)
            if path.path == "structured":
                result.structured_canonical_id = cid
            elif path.path == "unstract":
                result.unstract_canonical_id = cid
            elif path.path == "gemma4_vision":
                result.gemma4_vision_canonical_id = cid
                result.qwen3_vl_canonical_id = cid
            elif path.path == "gemma4":
                result.gemma4_canonical_id = cid

        # Voted canonical ID for the warehouse.
        result.voted_canonical_id = _voted_canonical_id(
            jurisdiction, scope, subject, board, content_hash, voted_path,
        )

        # Land each path's row + the voted canonical in the per-jurisdiction
        # DuckLake namespace, via the canonical dlt destination factory.
        result.rows_landed = self._land_paths_in_ducklake(
            result, jurisdiction, scope, subject, board
        )

        # OCR_WEBHOOK_URL emission (post-trilogy delta). Fire-and-forget
        # async POST — never blocks the extraction result. The payload
        # conforms to the british-isles-education-pipeline-v3 spec delta.
        self._emit_ocr_webhook(
            result=result,
            jurisdiction=jurisdiction,
            scope=scope,
            subject=subject,
            board=board,
            qualification_level=qualification_level,
            elapsed_seconds=time.time() - start_time,
        )

        return result

    # ─── 4-path runners ─────────────────────────────────────────────────────

    async def _run_path_structured(
        self, pdf_path: Path, extractor_name: str
    ) -> str:
        """Path 1: Docling-serve -> text -> Pydantic v2 function.

        Per the 2026-08-13-ocr-vision-activation-completion-v1 change:
        this path now does a real Pydantic v2 call against the docling-extracted
        text. The `extractor_name` parameter is the canonical Pydantic v2 function
        name (e.g. `ExtractCurriculumSyllabus`, `ExtractExamPaperLayout`,
        `ExtractMarkingSchemeGuideline`, `ExtractSyllabusDiagram`); the
        function is invoked via `schemas_src.extractors` if
        available, else gracefully degrades to returning the docling text
        as the path output so the orchestrator can still vote.
        """
        try:
            _docling_text = await _call_docling(
                pdf_path, self.docling_url, max_pages=self.max_pages
            )
        except Exception as e:
            logger.warning("docling_text_extraction_failed", error=str(e))
            _docling_text = extract_pdf_text_fallback(pdf_path, max_pages=self.max_pages)

        # Real Pydantic v2 call (per 2026-08-13-ocr-vision-activation-completion-v1 / cianfhoghlaim-structured-output 0.226.3)
        try:
            from schemas_src import extractors as _structured_b
        except ImportError:
            logger.warning(
                "structured_client_not_available",
                extractor_name=extractor_name,
                hint="Run `uv run python -m schemas_src.cli lint` to produce the structured_client package",
            )
            return f"[STRUCTURED_PATH] structured_client not available for {extractor_name}"

        try:
            # Invoke the Pydantic v2 function dynamically via the sync client `b`.
            # The Pydantic v2-generated `b.<Function>` accessor wraps each function
            # directly as a callable accepting optional `structured_options`.
            structured_fn = getattr(_structured_b, extractor_name, None)
            if structured_fn is None:
                return f"[STRUCTURED_PATH] unknown_function: {extractor_name}"
            collector = None
            try:
                from cianfhoghlaim.structured_output import (
                    ExtractionCollector as _ExtractionCollector,
                )
                collector = _ExtractionCollector(name=f"biep_ocr_{extractor_name}")
            except ImportError:
                logger.debug("structured_collector_unavailable", extractor_name=extractor_name)
            structured_options: dict[str, Any] = {}
            if collector is not None:
                structured_options["collector"] = collector
            if is_offline_mode(pdf_path):
                structured_options["client_registry"] = build_structured_client_registry(
                    source_path=pdf_path
                )
            structured_kwargs: dict[str, Any] = {
                "text": _docling_text,
                "source_pdf": str(pdf_path),
            }
            if structured_options:
                structured_kwargs["structured_options"] = structured_options
            result = structured_fn(**structured_kwargs)
            json_response = json.dumps(
                result.model_dump() if hasattr(result, "model_dump") else result,
                default=str,
            )
            # Stash the collector observations on the closure-bound
            # attribute so _to_path_output can read them after the
            # asyncio.gather() completes (collector is per-call, not
            # per-path-output).
            if collector is not None and hasattr(collector, "last") and collector.last is not None:
                self._last_structured_collector_observations = {
                    "usage_input_tokens": getattr(collector.last.usage, "input_tokens", None) if collector.last.usage else None,
                    "usage_output_tokens": getattr(collector.last.usage, "output_tokens", None) if collector.last.usage else None,
                    "raw_llm_response": collector.last.raw_llm_response,
                    "http_responses": [
                        str(getattr(c, "http_response", ""))
                        for c in (collector.last.calls or [])
                    ],
                }
            else:
                self._last_structured_collector_observations = None
            return json_response
        except Exception as e:
            logger.warning("structured_call_failed", extractor_name=extractor_name, error=str(e))
            return f"[STRUCTURED_PATH] error={e}"

    async def _run_path_unstract(self, pdf_path: Path) -> str:
        """Path 2: Docling-serve -> Unstract workflow -> JSON."""
        if self.unstract_workflow_id is None:
            return "[UNSTRACT_PATH] no_workflow_id_configured"
        try:
            return await _call_unstract(
                pdf_path, self.unstract_url, self.unstract_workflow_id,
            )
        except Exception as e:
            logger.warning("unstract_call_failed", error=str(e))
            return f'[UNSTRACT_PATH] error={e}'

    async def _run_path_gemma4_vision(self, pdf_path: Path) -> str:
        """Path 3: Gemma 4 26B-A4B Vision (LiteLLM / Unsloth Studio) multi-page image -> JSON."""
        try:
            return await _call_gemma4_vision(
                pdf_path, self.gemma4_vision_endpoint, max_pages=self.max_pages
            )
        except Exception as e:
            logger.warning("gemma4_vision_call_failed", error=str(e))
            return f"[GEMMA4_VISION_PATH] error={e}"

    async def _run_path_qwen3_vl(self, pdf_path: Path) -> str:
        """Deprecated alias for `_run_path_gemma4_vision`."""
        return await self._run_path_gemma4_vision(pdf_path)

    async def _run_path_gemma4(self, pdf_path: Path) -> str:
        """Path 4: Gemma 4 E4B (Unsloth Studio / llama-swap) multi-page image -> JSON."""
        try:
            return await _call_gemma4(
                pdf_path, self.gemma4_endpoint, max_pages=self.max_pages
            )
        except Exception as e:
            logger.warning("gemma4_call_failed", error=str(e))
            return f"[GEMMA4_PATH] error={e}"

    # ─── DuckLake landing (stub for now) ─────────────────────────────────

    def _land_paths_in_ducklake(
        self,
        result: EnsembleResult,
        jurisdiction: str,
        scope: str,
        subject: str | None,
        board: str | None,
    ) -> int:
        """Land each path's output + the voted canonical row in DuckLake.

        Returns the number of rows actually written (4 path rows + 1 voted
        row per PDF, when all four paths ran).

        IMPLEMENTED 2026-08-14. This was previously two `logger.info` calls
        with a docstring promising a "real implementation" — so the flagship
        4-path ensemble produced no persisted output at all, while its
        Dagster asset check reported success. Routed through the canonical
        `get_dlt_destination()` so it honours the same DuckLake/DuckDB tier
        selection as every other writer.
        """
        import dlt

        from dlt_sources.common.destinations_cianfhoghlaim import (
            get_ducklake_destination,
        )

        rows: list[dict[str, Any]] = []
        for path in result.paths:
            rows.append(
                {
                    "namespace": _path_destination_namespace(
                        jurisdiction, scope, subject, board, path.path,
                    ),
                    "row_kind": "path",
                    "path": path.path,
                    "raw_response": path.raw_response,
                    "raw_llm_response": getattr(path, "raw_llm_response", None),
                    "usage_input_tokens": getattr(path, "usage_input_tokens", None),
                    "usage_output_tokens": getattr(path, "usage_output_tokens", None),
                    "confidence_score": path.confidence_score,
                    "schema_valid": path.schema_valid,
                    "ragas_faithfulness": path.ragas_faithfulness,
                    "ragas_answer_relevance": path.ragas_answer_relevance,
                    "ragas_context_precision": path.ragas_context_precision,
                    "error": path.error,
                    "source_pdf": result.source_pdf,
                    "content_hash": result.content_hash,
                    "ingested_at": result.ingested_at,
                    "jurisdiction": jurisdiction,
                    "scope": scope,
                    "subject": subject or result.subject,
                    "board": board or result.board,
                    "qualification_level": result.qualification_level,
                }
            )

        rows.append(
            {
                "namespace": _path_destination_namespace(
                    jurisdiction, scope, subject, board, "voted_canonical",
                ),
                "row_kind": "voted_canonical",
                "path": result.ragas_voted_path,
                "raw_response": result.voted_output,
                "confidence_score": result.ragas_score,
                "schema_valid": True,
                "voted_canonical_id": result.voted_canonical_id,
                "source_pdf": result.source_pdf,
                "content_hash": result.content_hash,
                "ingested_at": result.ingested_at,
                "jurisdiction": jurisdiction,
                "scope": scope,
                "subject": subject or result.subject,
                "board": board or result.board,
                "qualification_level": result.qualification_level,
            }
        )

        pipeline = dlt.pipeline(
            pipeline_name="biep_ocr_ensemble",
            destination=get_ducklake_destination(),
            dataset_name="ocr_ensemble",
            dev_mode=False,
        )
        # `content_hash` + `path` identify a row uniquely, so re-running the
        # ensemble on the same PDF updates rather than duplicates.
        load_info = pipeline.run(
            rows,
            table_name="ensemble_paths",
            write_disposition="merge",
            primary_key=["content_hash", "row_kind", "path"],
        )
        logger.info(
            "ensemble_landed",
            rows=len(rows),
            source_pdf=result.source_pdf,
            ragas_score=result.ragas_score,
            voted_path=result.ragas_voted_path,
            loads_ids=str(load_info.loads_ids[0]) if load_info.loads_ids else "",
        )
        return len(rows)

    # ─── OCR_WEBHOOK_URL emission (post-trilogy delta) ────────────────────

    def _emit_ocr_webhook(
        self,
        result: EnsembleResult,
        jurisdiction: str,
        scope: str,
        subject: str | None,
        board: str | None,
        qualification_level: str | None,
        elapsed_seconds: float,
    ) -> None:
        """Fire-and-forget POST to ``OCR_WEBHOOK_URL`` on a successful extraction.

        Mirrors the langfuse callback pattern (one-way, never blocks the
        extraction result). The payload conforms to the
        ``british-isles-education-pipeline-v3`` spec delta.

        If ``OCR_WEBHOOK_URL`` is empty (dev mode), the emission is silently
        skipped. A webhook failure is caught by the background task's
        try/except — it never propagates back to the caller.
        """
        if self.private_vault or _is_airgap_env_enabled():
            os.environ.pop("OCR_WEBHOOK_URL", None)
            return  # zero-egress PRIVATE_VAULT / airgap mode — never emit webhooks
        webhook_url = os.getenv("OCR_WEBHOOK_URL", "")
        if not webhook_url:
            return  # dev mode — skip silently

        document_id = str(uuid.uuid4())
        completed_at = datetime.now(UTC).isoformat()
        duration_ms = int(elapsed_seconds * 1000)

        # The capability + backend_used map to the 4-path ensemble + the
        # 6 canonical BIEP v3 capabilities (forms | layout | tables+latex |
        # doctags | gaelic | english). The python manifest supplies a
        # stable mapping for the source quartet.
        capability = _capability_for(
            scope=scope, subject=subject, board=board,
            qualification_level=qualification_level,
        )
        backend_used = _backend_used_for(result.ragas_voted_path or "structured")
        model = _model_for_path(result.ragas_voted_path or "structured")
        result_url = _result_s3_url(
            jurisdiction=jurisdiction,
            scope=scope,
            subject=subject,
            board=board,
            content_hash=result.content_hash or "",
        )

        # Pull the OpenTelemetry trace id if available (best-effort;
        # missing trace_id is fine — the webhook accepts null).
        trace_id = _current_trace_id() or ""

        envelope = {
            "document_id": document_id,
            "capability": capability,
            "backend_used": backend_used,
            "model": model,
            "result_url": result_url,
            "duration_ms": duration_ms,
            "trace_id": trace_id,
            "completed_at": completed_at,
        }

        # Fire-and-forget — schedule the POST in the background.
        # If there's no running event loop (e.g. sync caller), fall back
        # to a thread-pool dispatch so the main call still returns.
        try:
            loop = asyncio.get_running_loop()
            task = loop.create_task(
                _post_ocr_webhook(webhook_url, envelope),
                name=f"ocr-webhook-{document_id}",
            )
            _BACKGROUND_TASKS.add(task)
            task.add_done_callback(_BACKGROUND_TASKS.discard)
        except RuntimeError:
            # No running loop — fall back to background thread.
            import threading

            threading.Thread(
                target=_post_ocr_webhook_sync,
                args=(webhook_url, envelope),
                daemon=True,
                name=f"ocr-webhook-{document_id}",
            ).start()


# ─── Helpers ────────────────────────────────────────────────────────────


# ─── Helpers ────────────────────────────────────────────────────────────


def _file_hash(path: Path) -> str:
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha.update(chunk)
    return sha.hexdigest()


def _now_iso() -> str:
    from datetime import UTC, datetime
    return datetime.now(UTC).isoformat()


def _to_path_output(
    result: Any,
    path: PathName,
    collector_observations: dict[str, Any] | None = None,
) -> EnsemblePathOutput:
    """Normalise an asyncio path result into an EnsemblePathOutput.

    The optional `collector_observations` dict (only populated for the
    Pydantic v2 path today, via the `ExtractionCollector` API) populates the
    observability fields on the EnsemblePathOutput. Added by
    2026-08-17-hygiene-drift-cleanup-v1 P1.8.
    """
    if isinstance(result, Exception):
        return EnsemblePathOutput(
            path=path,
            raw_response="",
            confidence_score=0.0,
            schema_valid=False,
            error=str(result),
        )
    obs = collector_observations or {}
    return EnsemblePathOutput(
        path=path,
        raw_response=str(result) if result is not None else "",
        confidence_score=0.9 if result else 0.0,
        schema_valid=True,
        usage_input_tokens=obs.get("usage_input_tokens"),
        usage_output_tokens=obs.get("usage_output_tokens"),
        raw_llm_response=obs.get("raw_llm_response"),
        http_responses=list(obs.get("http_responses") or []),
    )


def _ragas_vote(paths: list[EnsemblePathOutput]) -> tuple[PathName, float, str | None]:
    """The RAGAS-voted canonical path + score + output.

    Per the 2026-08-13-ocr-vision-activation-completion-v1 change:
    delegates to `evaluate_ensemble()` from
    `meaisinfhoghlaim.evaluation.ragas_biep_ensemble`. The previous
    inline scoring implementation is replaced by the canonical RAGAS
    vote (which also fires the MLflow observability hook).

    The helper takes a list of `EnsemblePathOutput` records, builds a
    temporary `EnsembleResult` wrapping them, calls `evaluate_ensemble`,
    and returns `(voted_path, ragas_score, voted_output)` by selecting
    the path with the highest `composite` RAGAS score.
    """
    from meaisinfhoghlaim.evaluation.ragas_biep_ensemble import (
        RAGASScore,
        evaluate_ensemble,
    )

    if not paths:
        return "structured", 0.0, None

    # Build a minimal EnsembleResult so evaluate_ensemble can consume it.
    # Source PDF + provenance fields are not known at this layer; the
    # caller (`EnsembledExtractor.extract`) is the source of truth for
    # those. The RAGAS vote only depends on `paths`.
    result = EnsembleResult(paths=list(paths))

    try:
        scores: dict[str, RAGASScore] = evaluate_ensemble(result, mlflow_run=True)
    except Exception as e:
        logger.warning("evaluate_ensemble_failed", error=str(e))
        return paths[0].path, 0.0, paths[0].raw_response

    if not scores:
        return paths[0].path, 0.0, paths[0].raw_response

    # Pick the path with the highest composite score
    winner_path_name, winner_score = max(
        scores.items(), key=lambda kv: kv[1].composite
    )
    winner_output = next(
        (p.raw_response for p in paths if p.path == winner_path_name),
        None,
    )
    return winner_path_name, winner_score.composite, winner_output


def _path_destination_namespace(
    jurisdiction: str,
    scope: str,
    subject: str | None,
    board: str | None,
    path: str,
) -> str:
    """Return the canonical DuckLake namespace for one path's output row."""
    base = f"cianfhoghlaim.{scope}.british_isles.{jurisdiction}"
    if subject:
        base = f"{base}.{subject}"
    if board:
        base = f"{base}.{board}"
    return f"{base}.{path}"


def _path_canonical_id(
    jurisdiction: str,
    scope: str,
    subject: str | None,
    board: str | None,
    content_hash: str,
    path: PathName,
) -> str:
    """The canonical ID of the per-path DuckLake row."""
    return f"{jurisdiction}.{scope}.{subject or '*'}.{board or '*'}.{content_hash[:16]}.{path}"


def _voted_canonical_id(
    jurisdiction: str,
    scope: str,
    subject: str | None,
    board: str | None,
    content_hash: str,
    voted_path: PathName | None,
) -> str:
    """The canonical ID of the RAGAS-voted DuckLake row."""
    return f"{jurisdiction}.{scope}.{subject or '*'}.{board or '*'}.{content_hash[:16]}.voted_canonical.{voted_path or 'unknown'}"


# ─── PDF page count & real per-page text fallback ───────────────────────


def _get_pdf_page_count(pdf_path: Path) -> int:
    """Return the page count of ``pdf_path`` via pymupdf, pypdfium2, or pypdf."""
    try:
        import pymupdf  # type: ignore[import-not-found]

        doc = pymupdf.open(str(pdf_path))
        try:
            return max(1, int(doc.page_count))
        finally:
            doc.close()
    except Exception:
        pass

    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]

        pdf = pdfium.PdfDocument(str(pdf_path))
        try:
            return max(1, len(pdf))
        finally:
            pdf.close()
    except Exception:
        pass

    try:
        import pypdf  # type: ignore[import-not-found]

        reader = pypdf.PdfReader(str(pdf_path))
        return max(1, len(reader.pages))
    except Exception:
        pass

    return 1


def extract_pdf_text_per_page(
    pdf_path: Path,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> list[tuple[int, str]]:
    """Extract real text per page (1-indexed) via pymupdf -> pypdfium2 -> pypdf -> fitz.

    Never reads raw binary PDF stream bytes via ``read_bytes().decode(...)``.
    """
    limit_cap = max(1, int(max_pages))

    # 1. pymupdf (preferred)
    try:
        import pymupdf  # type: ignore[import-not-found]

        doc = pymupdf.open(str(pdf_path))
        try:
            n_pages = min(doc.page_count, limit_cap)
            return [
                (idx + 1, doc[idx].get_text("text") or "")
                for idx in range(n_pages)
            ]
        finally:
            doc.close()
    except Exception:
        pass

    # 2. pypdfium2
    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]

        pdf = pdfium.PdfDocument(str(pdf_path))
        try:
            n_pages = min(len(pdf), limit_cap)
            pages_out: list[tuple[int, str]] = []
            for idx in range(n_pages):
                page = pdf[idx]
                textpage = page.get_textpage()
                try:
                    pages_out.append((idx + 1, textpage.get_text_range() or ""))
                finally:
                    textpage.close()
                    page.close()
            return pages_out
        finally:
            pdf.close()
    except Exception:
        pass

    # 3. pypdf
    try:
        import pypdf  # type: ignore[import-not-found]

        reader = pypdf.PdfReader(str(pdf_path))
        n_pages = min(len(reader.pages), limit_cap)
        return [
            (idx + 1, reader.pages[idx].extract_text() or "")
            for idx in range(n_pages)
        ]
    except Exception:
        pass

    # 4. fitz legacy alias
    try:
        import fitz  # type: ignore[import-not-found]

        doc = fitz.open(str(pdf_path))
        try:
            n_pages = min(doc.page_count, limit_cap)
            return [
                (idx + 1, doc[idx].get_text("text") or "")
                for idx in range(n_pages)
            ]
        finally:
            doc.close()
    except Exception as exc:
        logger.warning("pdf_text_fallback_failed", path=str(pdf_path), error=str(exc))
        return []


def extract_pdf_text_fallback(
    pdf_path: Path,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> str:
    """Extract clean, concatenated multi-page PDF text when docling-serve is offline."""
    page_texts = extract_pdf_text_per_page(pdf_path, max_pages=max_pages)
    if not page_texts:
        return ""
    blocks = [
        f"--- Page {page_num} ---\n{text.strip()}"
        for page_num, text in page_texts
        if text and text.strip()
    ]
    return "\n\n".join(blocks)[:200_000]


# ─── Async HTTP & VLM runners ───────────────────────────────────────────


async def _call_docling(
    pdf_path: Path,
    docling_url: str,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> str:
    """Call the IBM Docling HTTP REST API, falling back to real per-page PDF text."""
    try:
        import httpx  # type: ignore[import-not-found]

        timeout = httpx.Timeout(60.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            with open(pdf_path, "rb") as f:
                files = {"file": (pdf_path.name, f, "application/pdf")}
                params = {"to_formats": "doctags"}
                base_docling = docling_url.rstrip("/")
                if base_docling.endswith("/v1"):
                    base_docling = base_docling[:-3]
                resp = await client.post(
                    f"{base_docling}/v1/convert/file",
                    files=files,
                    params=params,
                )
                resp.raise_for_status()
                return resp.text
    except Exception as e:
        logger.info(
            "docling_offline_using_local_pdf_text_fallback",
            docling_url=docling_url,
            error=f"{type(e).__name__}: {e}",
        )
        extracted = extract_pdf_text_fallback(pdf_path, max_pages=max_pages)
        if extracted:
            return extracted
        return f'[{{"workflow":"docling","error":"{type(e).__name__}: {e}","fallback":"empty_pdf_text"}}]'


async def _call_unstract(pdf_path: Path, unstract_url: str, workflow_id: str) -> str:
    """Call the Unstract HTTP REST API and return the workflow JSON output."""
    try:
        import httpx  # type: ignore[import-not-found]

        timeout = httpx.Timeout(120.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            with open(pdf_path, "rb") as f:
                files = {"file": (pdf_path.name, f, "application/pdf")}
                base_unstract = unstract_url.rstrip("/")
                if base_unstract.endswith("/api/v1/deployment"):
                    base_unstract = base_unstract[: -len("/api/v1/deployment")]
                resp = await client.post(
                    f"{base_unstract}/api/v1/deployment/{workflow_id}/process",
                    files=files,
                )
                resp.raise_for_status()
                return resp.text
    except ImportError:
        text = extract_pdf_text_fallback(pdf_path)
        if text:
            return json.dumps([{"workflow_id": workflow_id, "text": text[:2000]}])
        return f'[{{"workflow_id":"{workflow_id}","stub":true}}]'
    except Exception as e:
        return f'[{{"workflow":"unstract","error":"{type(e).__name__}: {e}","fallback":"stub"}}]'


async def _call_gemma4_vision(
    pdf_path: Path,
    endpoint: str,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> str:
    """Call Gemma 4 26B-A4B Vision across pages ``1..min(page_count, max_pages)``.

    Renders each PDF page via `meaisinfhoghlaim.document_factory.pdf_to_image_bridge`
    and sends an OpenAI-compatible `image_url` content block to Unsloth Studio
    (`UNSLOTH_BASE_URL` :8888, model `unsloth/gemma-4-26B-A4B-it-GGUF`) or LiteLLM
    (`LITELLM_BASE_URL`, model `local/ocr/gemma-4-26B-A4B-vision`).
    """
    model_id = _resolve_gemma4_vision_model(endpoint)
    try:
        import httpx  # type: ignore[import-not-found]

        from meaisinfhoghlaim.document_factory.pdf_to_image_bridge import (
            render_pdf_page_to_data_uri,
        )

        page_count = _get_pdf_page_count(pdf_path)
        limit = max(1, min(page_count, max(1, int(max_pages))))

        base = endpoint.rstrip("/")
        chat_url = (
            f"{base}/chat/completions"
            if base.endswith("/v1")
            else f"{base}/v1/chat/completions"
        )
        api_key = os.environ.get("UNSLOTH_API_KEY", "local-unsloth")
        headers = {"Authorization": f"Bearer {api_key}"}
        timeout = httpx.Timeout(180.0)

        pages_results: list[dict[str, Any]] = []
        async with httpx.AsyncClient(timeout=timeout) as client:
            for page_number in range(1, limit + 1):
                image_url = render_pdf_page_to_data_uri(
                    pdf_path, page_number=page_number
                )
                prompt_text = (
                    f"Extract the structured content from page {page_number} "
                    f"of {page_count} of this document."
                )
                content: Any = (
                    [
                        {"type": "text", "text": prompt_text},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ]
                    if image_url is not None
                    else f"{prompt_text} (No page image was available to attach for this call.)"
                )
                resp = await client.post(
                    chat_url,
                    headers=headers,
                    json={
                        "model": model_id,
                        "messages": [{"role": "user", "content": content}],
                        "max_tokens": 4096,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                msg_text = ""
                choices = data.get("choices") if isinstance(data, dict) else None
                if isinstance(choices, list) and choices:
                    msg_text = (
                        (choices[0].get("message") or {}).get("content", "")
                        if isinstance(choices[0], dict)
                        else ""
                    )
                pages_results.append(
                    {
                        "page_number": page_number,
                        "content": msg_text,
                        "response": data,
                    }
                )

        return json.dumps(
            {
                "model": model_id,
                "page_count": page_count,
                "pages_processed": len(pages_results),
                "pages": pages_results,
            }
        )
    except ImportError:
        try:
            size = pdf_path.stat().st_size
            return f'[{{"vlm":"{model_id}","file_size":{size}}}]'
        except Exception:
            return f'[{{"vlm":"{model_id}","stub":true}}]'
    except Exception as e:
        return f'[{{"vlm":"{model_id}","error":"{type(e).__name__}: {e}","fallback":"stub"}}]'


async def _call_qwen3_vl(
    pdf_path: Path,
    endpoint: str,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> str:
    """Deprecated alias for `_call_gemma4_vision`."""
    return await _call_gemma4_vision(pdf_path, endpoint, max_pages=max_pages)


async def _call_gemma4(
    pdf_path: Path,
    endpoint: str,
    max_pages: int = DEFAULT_MAX_PAGES,
) -> str:
    """Call Gemma 4 E4B across pages ``1..min(page_count, max_pages)`` and return JSON.

    Uses OpenAI-compatible `/v1/chat/completions` when targeting Unsloth Studio
    (`:8888/v1`, model `unsloth/gemma-4-E4B-it-GGUF`) or LiteLLM, and llama.cpp
    `/completion` (`image_data`) only when targeting raw `llama-swap` (`:8080`).
    """
    model_id = _resolve_gemma4_light_model(endpoint)
    try:
        import base64 as _base64

        import httpx  # type: ignore[import-not-found]

        from meaisinfhoghlaim.document_factory.pdf_to_image_bridge import (
            render_pdf_page_to_bytes,
            render_pdf_page_to_data_uri,
        )

        page_count = _get_pdf_page_count(pdf_path)
        limit = max(1, min(page_count, max(1, int(max_pages))))

        base = endpoint.rstrip("/")
        timeout = httpx.Timeout(180.0)
        is_raw_llama_swap = "llama-swap" in base.lower() or ":8080" in base

        # Unsloth Studio (:8888) or any OpenAI-compatible v1 endpoint
        if not is_raw_llama_swap:
            chat_url = (
                f"{base}/chat/completions"
                if base.endswith("/v1")
                else f"{base}/v1/chat/completions"
            )
            api_key = os.environ.get("UNSLOTH_API_KEY", "local-unsloth")
            headers = {"Authorization": f"Bearer {api_key}"}
            pages_results: list[dict[str, Any]] = []
            async with httpx.AsyncClient(timeout=timeout) as client:
                for page_number in range(1, limit + 1):
                    image_url = render_pdf_page_to_data_uri(
                        pdf_path, page_number=page_number
                    )
                    prompt_text = (
                        f"Extract the structured content from page {page_number} "
                        f"of {page_count} of this document."
                    )
                    content: Any = (
                        [
                            {"type": "text", "text": prompt_text},
                            {"type": "image_url", "image_url": {"url": image_url}},
                        ]
                        if image_url is not None
                        else f"{prompt_text} (No page image was available to attach for this call.)"
                    )
                    resp = await client.post(
                        chat_url,
                        headers=headers,
                        json={
                            "model": model_id,
                            "messages": [{"role": "user", "content": content}],
                            "max_tokens": 4096,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    msg_text = ""
                    choices = data.get("choices") if isinstance(data, dict) else None
                    if isinstance(choices, list) and choices:
                        msg_text = (
                            (choices[0].get("message") or {}).get("content", "")
                            if isinstance(choices[0], dict)
                            else ""
                        )
                    pages_results.append(
                        {
                            "page_number": page_number,
                            "content": msg_text,
                            "response": data,
                        }
                    )
            return json.dumps(
                {
                    "model": model_id,
                    "page_count": page_count,
                    "pages_processed": len(pages_results),
                    "pages": pages_results,
                }
            )

        # llama-swap / llama.cpp `/completion` multimodal contract
        completion_base = base[:-3] if base.endswith("/v1") else base
        pages_results = []
        async with httpx.AsyncClient(timeout=timeout) as client:
            for page_number in range(1, limit + 1):
                image_bytes = render_pdf_page_to_bytes(
                    pdf_path, page_number=page_number
                )
                if image_bytes is not None:
                    prompt = (
                        f"Extract the structured content from page {page_number} "
                        f"of {page_count} of this document: [img-1]"
                    )
                    image_data = [
                        {
                            "data": _base64.b64encode(image_bytes).decode("ascii"),
                            "id": 1,
                        }
                    ]
                else:
                    prompt = (
                        f"Extract structured content from page {page_number} "
                        f"of {page_count} of this document. "
                        "(No page image was available to attach for this call.)"
                    )
                    image_data = []
                resp = await client.post(
                    f"{completion_base}/completion",
                    json={
                        "model": model_id,
                        "prompt": prompt,
                        "image_data": image_data,
                        "max_tokens": 4096,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                pages_results.append(
                    {
                        "page_number": page_number,
                        "response": data,
                    }
                )
        return json.dumps(
            {
                "model": model_id,
                "page_count": page_count,
                "pages_processed": len(pages_results),
                "pages": pages_results,
            }
        )
    except ImportError:
        try:
            size = pdf_path.stat().st_size
            return f'[{{"vlm":"{model_id}","file_size":{size}}}]'
        except Exception:
            return f'[{{"vlm":"{model_id}","stub":true}}]'
    except Exception as e:
        return f'[{{"vlm":"{model_id}","error":"{type(e).__name__}: {e}","fallback":"stub"}}]'


# ─── OCR_WEBHOOK_URL helpers (post-trilogy) ──────────────────────────────


# Stable mapping from the 4-path ensemble winner to the canonical BIEP
# backend_used + model strings. The 6 canonical BIEP v3 capabilities are:
#   forms | layout | tables+latex | doctags | gaelic | english
_PATH_TO_BACKEND: dict[str, tuple[str, str]] = {
    # path -> (backend_used, model)
    "structured": ("docling-serve", "docling-serve"),
    "unstract": ("llama-swap", "unstract-v1"),
    "gemma4_vision": ("llama-swap", MODEL_REGISTRY.resolve("text_llm", "fallback")),
    "gemma4": ("llama-swap", MODEL_REGISTRY.resolve("text_llm", "fallback_light")),
}


def _backend_used_for(path: str) -> str:
    """Return the canonical `backend_used` for a 4-path ensemble winner."""
    return _PATH_TO_BACKEND.get(path, ("paddleocr", "paddleocr-v4"))[0]


def _model_for_path(path: str) -> str:
    """Return the canonical `model` string for a 4-path ensemble winner."""
    return _PATH_TO_BACKEND.get(path, ("paddleocr", "paddleocr-v4"))[1]


def _capability_for(
    scope: str | None,
    subject: str | None,
    board: str | None,
    qualification_level: str | None,
) -> str:
    """Return the canonical BIEP v3 `capability` for the current extract call.

    Picks from the 6 canonical capabilities: forms | layout |
    tables+latex | doctags | gaelic | english. The default is ``doctags``
    (the (subject, board, qualification_level) tuple drives the more
    specific capability).
    """
    if subject == "gaeilge" or subject == "irish":
        return "gaelic"
    if subject == "english":
        return "english"
    if board and qualification_level == "a_level":
        return "forms"
    if qualification_level == "gcse":
        return "tables+latex"
    return "doctags"


def _result_s3_url(
    jurisdiction: str,
    scope: str,
    subject: str | None,
    board: str | None,
    content_hash: str,
) -> str:
    """Return the canonical S3 URL for the per-extraction result blob.

    The path mirrors the BIEP v3 snake_case S3 contract:
        ``s3://lakehouse/ocr/<jurisdiction>/<scope>/<subject>/<board>/<content_hash>.json``

    Subject + board are optional; the URL elides them when missing.
    """
    parts = ["s3://lakehouse/ocr", jurisdiction, scope]
    if subject:
        parts.append(subject)
    if board:
        parts.append(board)
    parts.append(f"{content_hash[:16] if content_hash else 'unknown'}.json")
    return "/".join(parts)


def _current_trace_id() -> str | None:
    """Return the current OpenTelemetry trace id (best-effort, or None).

    Falls back gracefully when OTel isn't installed or no trace is active.
    """
    try:
        from opentelemetry import trace  # type: ignore[import-not-found]

        span = trace.get_current_span()
        if span is None:
            return None
        ctx = span.get_span_context()
        if ctx is None or not ctx.is_valid:
            return None
        return format(ctx.trace_id, "032x")
    except Exception:
        return None


async def _post_ocr_webhook(webhook_url: str, envelope: dict[str, Any]) -> None:
    """Async POST the OCR_WEBHOOK envelope. Never raises."""
    try:
        import httpx
    except ImportError:
        logger.warning("ocr_webhook_skipped: httpx not installed")
        return

    headers = {"Content-Type": "application/json"}
    token = os.getenv("OCR_WEBHOOK_TOKEN", "")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(webhook_url, json=envelope, headers=headers)
            if resp.status_code >= 400:
                logger.warning(
                    "ocr_webhook_non_2xx",
                    url=webhook_url,
                    status=resp.status_code,
                    body=resp.text[:200],
                )
    except Exception as e:
        logger.warning(
            "ocr_webhook_failed",
            url=webhook_url,
            error=type(e).__name__,
            detail=str(e)[:200],
        )


def _post_ocr_webhook_sync(webhook_url: str, envelope: dict[str, Any]) -> None:
    """Synchronous fallback for callers without a running event loop."""
    try:
        import httpx
    except ImportError:
        logger.warning("ocr_webhook_skipped: httpx not installed")
        return

    headers = {"Content-Type": "application/json"}
    token = os.getenv("OCR_WEBHOOK_TOKEN", "")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(webhook_url, json=envelope, headers=headers)
            if resp.status_code >= 400:
                logger.warning(
                    "ocr_webhook_non_2xx",
                    url=webhook_url,
                    status=resp.status_code,
                    body=resp.text[:200],
                )
    except Exception as e:
        logger.warning(
            "ocr_webhook_failed",
            url=webhook_url,
            error=type(e).__name__,
            detail=str(e)[:200],
        )
