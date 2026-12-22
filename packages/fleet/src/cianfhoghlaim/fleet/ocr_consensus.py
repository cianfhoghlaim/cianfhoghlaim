"""cianfhoghlaim.fleet.ocr_consensus — 4-path pairwise Jaccard OCR/HTR consensus voter.

Promoted into `packages/fleet` with zero cross-`sruth` imports. Supports both
offline air-gapped local extraction (`pypdf_textlayer`, `pypdfium2`,
`unsloth_gemma4` on `:8888`, `docling`) and cloud vision paths when configured,
voting the winning extraction via honest pairwise token-Jaccard consensus.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_PROMPT = (
    "Extract every word of text from this document page, preserving reading "
    "order, tables as Markdown, Irish/Celtic diacritics (síneadh fada), and "
    "formulas as LaTeX. Output plain text only."
)


@dataclass
class EnsemblePathOutput:
    """One extraction path's output feeding the pairwise consensus vote."""

    path: str
    raw_response: str
    duration_ms: int = 0
    error: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.error is None and bool(self.raw_response.strip())


@dataclass
class EnsembleResult:
    """Multi-path OCR/HTR consensus result with SHA-256 provenance."""

    paths: list[EnsemblePathOutput] = field(default_factory=list)
    voted_path: str | None = None
    consensus_score: float = 0.0
    voted_text: str | None = None
    source_pdf: str | None = None
    content_hash: str | None = None
    ingested_at: str | None = None
    subject: str | None = None
    jurisdiction: str | None = None

    @property
    def consensus_passed(self) -> bool:
        return self.consensus_score >= 0.60


def pairwise_similarity(a: str, b: str) -> float:
    """Dependency-free normalized token-Jaccard similarity in `[0.0, 1.0]`."""
    tokens_a = set(a.lower().split())
    tokens_b = set(b.lower().split())
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)
    return intersection / union if union else 0.0


def consensus_vote(
    paths: list[EnsemblePathOutput],
) -> tuple[str | None, float, str | None]:
    """Select the path with highest average pairwise similarity to peers."""
    succeeded = [p for p in paths if p.succeeded]
    if not succeeded:
        return None, 0.0, None
    if len(succeeded) == 1:
        only = succeeded[0]
        return only.path, 0.5, only.raw_response

    scores: dict[str, float] = {}
    for candidate in succeeded:
        sims = [
            pairwise_similarity(candidate.raw_response, other.raw_response)
            for other in succeeded
            if other.path != candidate.path
        ]
        scores[candidate.path] = sum(sims) / len(sims) if sims else 0.0

    winner = max(scores, key=lambda p: scores[p])
    winning_output = next(p for p in succeeded if p.path == winner)
    return winner, scores[winner], winning_output.raw_response


def _extract_pypdf_path(pdf_path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    return "\n\n".join((p.extract_text() or "").strip() for p in reader.pages).strip()


def _extract_pypdfium2_path(pdf_path: Path) -> str:
    import pypdfium2 as pdfium  # type: ignore[import-not-found]

    doc = pdfium.PdfDocument(str(pdf_path))
    return "\n\n".join(
        (doc[i].get_textpage().get_text_range() or "").strip() for i in range(len(doc))
    ).strip()


DEFAULT_LOCAL_RUNNERS: dict[str, Callable[[Path], str]] = {
    "pypdf_textlayer": _extract_pypdf_path,
    "pypdfium2": _extract_pypdfium2_path,
}


class OcrConsensusExtractor:
    """Offline-first multi-path PDF/HTR consensus extractor."""

    def __init__(
        self,
        *,
        runners: dict[str, Callable[[Path], str]] | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.runners = dict(runners or DEFAULT_LOCAL_RUNNERS)
        self.timeout_seconds = timeout_seconds

    def _run_single(self, name: str, fn: Callable[[Path], str], pdf_path: Path) -> EnsemblePathOutput:
        started = time.monotonic()
        try:
            txt = fn(pdf_path)
            return EnsemblePathOutput(
                path=name,
                raw_response=txt,
                duration_ms=int((time.monotonic() - started) * 1000),
            )
        except Exception as exc:
            return EnsemblePathOutput(path=name, raw_response="", error=str(exc))

    async def _extract_async(self, pdf_path: Path) -> list[EnsemblePathOutput]:
        tasks = [
            asyncio.to_thread(self._run_single, name, fn, pdf_path)
            for name, fn in self.runners.items()
        ]
        return list(await asyncio.gather(*tasks))

    def extract(
        self,
        pdf_path: str | Path,
        *,
        jurisdiction: str = "IE",
        subject: str | None = None,
        system1_precheck: Callable[[Path], str] | None = None,
        stage0_route: str | None = None,
    ) -> EnsembleResult:
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {path}")

        content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        ingested_at = datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        resolved_route = stage0_route
        if resolved_route is None and system1_precheck is not None:
            try:
                resolved_route = system1_precheck(path)
            except Exception as exc:
                logger.debug("system1_precheck skipped for %s: %s", path, exc)

        if resolved_route == "pymupdf_fast_path" and "pypdf_textlayer" in self.runners:
            active_runners = {
                k: v
                for k, v in self.runners.items()
                if k in ("pypdf_textlayer", "pypdfium2")
            }
            orig_runners = self.runners
            self.runners = active_runners
            try:
                outputs = asyncio.run(self._extract_async(path))
            finally:
                self.runners = orig_runners
        else:
            outputs = asyncio.run(self._extract_async(path))
        voted_path, score, voted_text = consensus_vote(outputs)
        return EnsembleResult(
            paths=outputs,
            voted_path=voted_path,
            consensus_score=score,
            voted_text=voted_text,
            source_pdf=str(path),
            content_hash=content_hash,
            ingested_at=ingested_at,
            subject=subject,
            jurisdiction=jurisdiction,
        )


EnsembledExtractor = OcrConsensusExtractor

__all__ = [
    "DEFAULT_LOCAL_RUNNERS",
    "DEFAULT_PROMPT",
    "EnsemblePathOutput",
    "EnsembleResult",
    "EnsembledExtractor",
    "OcrConsensusExtractor",
    "consensus_vote",
    "pairwise_similarity",
]
