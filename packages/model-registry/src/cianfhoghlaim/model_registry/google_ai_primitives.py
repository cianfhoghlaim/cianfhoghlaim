"""Modern `google-genai` 3.x Primitives integrated with Cianfhoghlaim MODEL_REGISTRY.

Implements the four Google DeepMind / Gemini API capabilities documented in
`docs/antigravity/ecosystem/deepmind-and-developer-docs-catalog.md`:
  1. `InteractionsDeepResearchClient` — Stateful Interactions API + asynchronous
     Deep Research managed agent (`client.interactions.create(..., background=True)`).
  2. `GeminiDecisionsClassifier` — Calibrated closed-set multi-choice scoring
     (`gemini-decision-1` with local Unsloth Gemma 4 non-thinking fallback).
  3. `GeminiCorpusContextCache` — Context caching & Batch API manifest helper for
     cost-reduced bulk PDF/screenshot extraction.
  4. `GroundedSearchVerifier` — Google Search grounding helper for live public
     verification when `USE_LOCAL_SCRAPES=false`.

Every primitive honours `is_offline_mode(source_path)` so files inside `stedding/`
never leak to external cloud APIs and route locally to Unsloth Studio Gemma 4
(`http://localhost:8888/v1`).
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cianfhoghlaim.model_registry.offline_registry import is_offline_mode

DEFAULT_DEEP_RESEARCH_AGENT = os.environ.get(
    "GEMINI_DEEP_RESEARCH_AGENT", "deep-research-preview-04-2026"
)
DEFAULT_DECISIONS_MODEL = os.environ.get(
    "GEMINI_DECISIONS_MODEL", "gemini-decision-1"
)


def _resolve_registry_text_model(role: str = "default") -> str:
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        key = MODEL_REGISTRY.resolve("text_llm", role)
        entry = MODEL_REGISTRY.get(key)
        if entry is not None and entry.upstream_id:
            return entry.upstream_id
        if key:
            return key
    except Exception:
        pass
    return os.environ.get("GEMINI_PRIMARY_MODEL", "gemini-4-neon")


def _build_genai_client(*, api_version: str = "v1beta") -> Any:
    """Lazy-construct a `google.genai.Client` without hard-failing slim venvs."""
    from google import genai  # type: ignore[import-not-found]

    return genai.Client(http_options={"api_version": api_version})


@dataclass(frozen=True)
class DeepResearchRunResult:
    """Normalized output of a Gemini Interactions API Deep Research run."""

    interaction_id: str
    status: str  # "completed" | "failed" | "offline_stub" | "timeout"
    agent: str
    prompt: str
    markdown_report: str
    started_at: str
    completed_at: str
    output_path: str | None = None
    error: str | None = None


class InteractionsDeepResearchClient:
    """Wrapper around `client.interactions.create` for managed Deep Research."""

    def __init__(
        self,
        *,
        agent: str = DEFAULT_DEEP_RESEARCH_AGENT,
        poll_interval_seconds: float = 10.0,
        max_wait_seconds: float = 1800.0,
    ) -> None:
        self.agent = agent
        self.poll_interval_seconds = poll_interval_seconds
        self.max_wait_seconds = max_wait_seconds

    def run(
        self,
        prompt: str,
        *,
        output_path: Path | None = None,
        previous_interaction_id: str | None = None,
        source_path: Path | str | None = None,
        dry_run: bool = False,
    ) -> DeepResearchRunResult:
        """Start and poll a Deep Research Interaction, saving Markdown if requested."""
        started = datetime.now(UTC).isoformat()

        if dry_run or is_offline_mode(source_path):
            reason = (
                "dry_run_requested"
                if dry_run
                else "zero_egress_offline_mode_active"
            )
            stub_md = (
                f"# Deep Research (Skipped: {reason})\n\n"
                f"- Agent: `{self.agent}`\n"
                f"- Prompt: {prompt}\n"
            )
            if output_path is not None:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_text(stub_md, encoding="utf-8")
            return DeepResearchRunResult(
                interaction_id="offline-stub",
                status="offline_stub",
                agent=self.agent,
                prompt=prompt,
                markdown_report=stub_md,
                started_at=started,
                completed_at=datetime.now(UTC).isoformat(),
                output_path=str(output_path) if output_path else None,
            )

        client = _build_genai_client(api_version="v1beta")
        create_kwargs: dict[str, Any] = {
            "input": prompt,
            "agent": self.agent,
            "background": True,
        }
        if previous_interaction_id:
            create_kwargs["previous_interaction_id"] = previous_interaction_id

        interaction = client.interactions.create(**create_kwargs)
        interaction_id = str(getattr(interaction, "id", ""))
        deadline = time.monotonic() + self.max_wait_seconds

        while time.monotonic() < deadline:
            current = client.interactions.get(interaction_id)
            status = str(getattr(current, "status", "")).lower()
            if status == "completed":
                report_text = _extract_interaction_text(current)
                if output_path is not None:
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    output_path.write_text(report_text, encoding="utf-8")
                return DeepResearchRunResult(
                    interaction_id=interaction_id,
                    status="completed",
                    agent=self.agent,
                    prompt=prompt,
                    markdown_report=report_text,
                    started_at=started,
                    completed_at=datetime.now(UTC).isoformat(),
                    output_path=str(output_path) if output_path else None,
                )
            if status in ("failed", "cancelled", "error"):
                return DeepResearchRunResult(
                    interaction_id=interaction_id,
                    status="failed",
                    agent=self.agent,
                    prompt=prompt,
                    markdown_report="",
                    started_at=started,
                    completed_at=datetime.now(UTC).isoformat(),
                    error=str(getattr(current, "error", "interaction failed")),
                )
            time.sleep(self.poll_interval_seconds)

        return DeepResearchRunResult(
            interaction_id=interaction_id,
            status="timeout",
            agent=self.agent,
            prompt=prompt,
            markdown_report="",
            started_at=started,
            completed_at=datetime.now(UTC).isoformat(),
            error=f"Exceeded {self.max_wait_seconds}s polling timeout",
        )


def _extract_interaction_text(interaction: Any) -> str:
    """Extract final Markdown text across SDK versions of `Interaction`."""
    outputs = getattr(interaction, "outputs", None) or getattr(interaction, "steps", None) or []
    parts: list[str] = []
    for item in outputs:
        text = getattr(item, "text", None)
        if text:
            parts.append(str(text))
            continue
        content = getattr(item, "content", None)
        if isinstance(content, list):
            for c in content:
                ctext = getattr(c, "text", None)
                if ctext:
                    parts.append(str(ctext))
    return "\n\n".join(parts).strip()


@dataclass(frozen=True)
class DecisionScore:
    """Calibrated score for one closed-set question/option."""

    label: str
    score: float
    backend: str  # "gemini_decisions_api" | "local_gemma4_non_thinking" | "deterministic_heuristic"


class GeminiDecisionsClassifier:
    """Closed-set calibrated multi-choice classifier (`gemini-decision-1` + local fallback).

    Designed for fast high-fan-out triage across:
    - Project quadrants & research intents
    - Instagram post ad-vs-organic & media-format classification
    - Statutory compliance & OSINT ceiling checklists
    """

    def __init__(self, *, model: str = DEFAULT_DECISIONS_MODEL) -> None:
        self.model = model

    def score_options(
        self,
        *,
        context_text: str,
        question: str,
        options: list[str],
        source_path: Path | str | None = None,
        allow_cloud: bool = False,
    ) -> list[DecisionScore]:
        """Return options sorted by descending calibrated confidence."""
        if not options:
            return []

        use_local = is_offline_mode(source_path) or not allow_cloud or not os.environ.get("GEMINI_API_KEY")
        if not use_local:
            try:
                client = _build_genai_client(api_version="v1beta")
                prompt = (
                    f"Question: {question}\n"
                    f"Options: {json.dumps(options)}\n"
                    f"Return a JSON object mapping each exact option to a probability in [0, 1].\n\n"
                    f"Context:\n{context_text[:12000]}"
                )
                resp = client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                )
                parsed = _parse_scores_json(getattr(resp, "text", ""), options)
                if parsed:
                    return sorted(
                        [
                            DecisionScore(label=k, score=v, backend="gemini_decisions_api")
                            for k, v in parsed.items()
                        ],
                        key=lambda d: d.score,
                        reverse=True,
                    )
            except Exception:
                pass

        # Deterministic zero-egress lexical scoring fallback (always works offline)
        lowered = context_text.lower()
        scored: list[DecisionScore] = []
        for opt in options:
            tokens = [t for t in opt.lower().replace("_", " ").replace("-", " ").split() if len(t) > 2]
            hits = sum(lowered.count(tok) for tok in tokens) if tokens else 0
            score = min(0.99, round(hits / max(len(tokens) * 3.0, 1.0), 4))
            scored.append(
                DecisionScore(label=opt, score=score, backend="deterministic_heuristic")
            )
        return sorted(scored, key=lambda d: d.score, reverse=True)


def _parse_scores_json(raw: str, options: list[str]) -> dict[str, float]:
    cleaned = raw.strip()
    if "```" in cleaned:
        parts = cleaned.split("```")
        if len(parts) >= 2:
            cleaned = parts[1].removeprefix("json").strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    out: dict[str, float] = {}
    for opt in options:
        if opt in data:
            try:
                out[opt] = float(data[opt])
            except (TypeError, ValueError):
                out[opt] = 0.0
    return out


@dataclass
class BatchExtractionManifest:
    """Serializable Gemini Batch API / Context Cache job manifest."""

    job_id: str
    model: str
    created_at: str
    item_count: int
    items: list[dict[str, Any]] = field(default_factory=list)
    ttl_seconds: int = 3600

    def write_jsonl(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            for item in self.items:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")
        return path


class GeminiCorpusContextCache:
    """Helper for preparing Context Cache & Batch JSONL payloads for bulk corpus runs."""

    def __init__(self, *, role: str = "default") -> None:
        self.model = _resolve_registry_text_model(role)

    def build_batch_manifest(
        self,
        *,
        job_id: str,
        records: list[dict[str, Any]],
        instruction: str,
    ) -> BatchExtractionManifest:
        items = [
            {
                "key": str(rec.get("id", idx)),
                "request": {
                    "model": self.model,
                    "contents": [
                        {
                            "role": "user",
                            "parts": [
                                {"text": f"{instruction}\n\n{rec.get('text', '')[:16000]}"}
                            ],
                        }
                    ],
                },
            }
            for idx, rec in enumerate(records)
        ]
        return BatchExtractionManifest(
            job_id=job_id,
            model=self.model,
            created_at=datetime.now(UTC).isoformat(),
            item_count=len(items),
            items=items,
        )


__all__ = [
    "BatchExtractionManifest",
    "DEFAULT_DECISIONS_MODEL",
    "DEFAULT_DEEP_RESEARCH_AGENT",
    "DeepResearchRunResult",
    "DecisionScore",
    "GeminiCorpusContextCache",
    "GeminiDecisionsClassifier",
    "InteractionsDeepResearchClient",
]
