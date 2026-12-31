"""3-Tier Pydantic v2 cross-check extraction for the Leaving Certificate pilot.

Runs each LC6 syllabus extraction twice using the canonical 3-Tier routing chain:
- PRIMARY: Tier-1 Google AI Ultra (`Primary` / Gemini 4 Neon)
- SECONDARY: Tier-3 Unsloth Studio Local Gemma 4 (`LocalGemma` on `http://localhost:8888/v1`)

Cross-model disagreements on key `LCSyllabus` scalar fields are logged to
local Langfuse (`http://localhost:3000`) with graceful structlog fallback.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import structlog

if TYPE_CHECKING:
    from schemas_src.types import LCSyllabus

logger = structlog.get_logger(__name__)

MAX_TEXT_CHARS = 200_000

SECONDARY_CLIENT = "LocalGemma"

# Key LCSyllabus scalar fields the cross-check diffs on.
_DIFF_FIELDS: tuple[str, ...] = (
    "topic_count",
    "learning_outcome_count",
    "level",
    "source_pages",
)

# Non-secret canonical 3-Tier endpoint defaults (NEVER API keys).
_ENDPOINT_DEFAULTS: dict[str, str] = {
    "UNSLOTH_BASE_URL": "http://localhost:8888/v1",
    "LANGFUSE_HOST": "http://localhost:3000",
}

_structured_cache: Any = None
_structured_loaded: bool = False


@dataclass
class CrossCheckResult:
    """Outcome of one primary/secondary cross-check extraction run."""

    source_pdf: str
    language: str
    structured_function: str
    status: str  # "agree" | "disagree" | "secondary_failed" | "primary_failed"
    primary: LCSyllabus | None = None
    secondary: LCSyllabus | None = None
    disagreements: list[str] = field(default_factory=list)
    secondary_error: str | None = None
    primary_error: str | None = None


def _ensure_endpoint_defaults() -> None:
    """Set documented non-secret endpoint env vars, only if absent.

    Must run BEFORE the first structured_client import: the Pydantic v2 runtime
    snapshots os.environ at import time. Never touches API keys.
    """
    for name, value in _ENDPOINT_DEFAULTS.items():
        if not os.environ.get(name):
            os.environ[name] = value
            logger.info("endpoint_default_set", var=name, value=value)


def _load_structured() -> Any:
    """Lazily import the generated Pydantic v2 sync client (cached)."""
    global _structured_cache, _structured_loaded
    if _structured_loaded:
        return _structured_cache
    try:
        from schemas_src import extractors as b
    except ImportError:
        try:
            from schemas_src import extractors as b
        except ImportError:
            b = None
    if b is None:
        logger.warning("structured_client_not_importable")
    _structured_cache = b
    _structured_loaded = True
    return b


def _call_structured(
    structured_function: str,
    subject: str,
    text: str,
    language: str,
    client_override: str | None = None,
) -> LCSyllabus:
    """Dispatch one Pydantic v2 extraction call, optionally to a named client."""
    b = _load_structured()
    if b is None:
        raise RuntimeError("structured_client not importable")
    kwargs: dict[str, Any] = {}
    if client_override is not None:
        kwargs["structured_options"] = {"client": client_override}
    if structured_function == "ExtractLC6Syllabus":
        return b.ExtractLC6Syllabus(subject, text, language, **kwargs)
    if structured_function == "ExtractChemSyllabus":
        return b.ExtractChemSyllabus(text, language, **kwargs)
    raise ValueError(f"unsupported structured_function: {structured_function}")


def _scalars(syllabus: LCSyllabus) -> dict[str, Any]:
    return {name: getattr(syllabus, name, None) for name in _DIFF_FIELDS}


def _diff_syllabus(
    primary: LCSyllabus, secondary: LCSyllabus
) -> list[str]:
    """Human-readable field-level diff descriptions between two results."""
    disagreements: list[str] = []
    for name in _DIFF_FIELDS:
        pv = getattr(primary, name, None)
        sv = getattr(secondary, name, None)
        if pv != sv:
            disagreements.append(f"{name}: primary={pv} secondary={sv}")
    return disagreements


def _langfuse_helpers() -> Any:
    """Import the canonical Langfuse helpers; None when unavailable."""
    try:
        from observability import langfuse_config

        return langfuse_config
    except ImportError as exc:
        logger.warning("langfuse_helpers_import_failed", error=str(exc))
        return None


def _log_to_langfuse(result: CrossCheckResult) -> None:
    """Log the cross-check outcome to Langfuse; NEVER raises."""
    try:
        helpers = _langfuse_helpers()
        if helpers is None:
            logger.warning(
                "langfuse_degraded", reason="observability helpers unavailable"
            )
            return

        client = helpers.get_langfuse_client()
        if client is None:
            logger.warning(
                "langfuse_degraded",
                reason="client None (langfuse not installed or init failed)",
            )

        score_value = {
            "agree": 1.0,
            "disagree": 0.0,
            "secondary_failed": 0.5,
        }.get(result.status, 0.5)

        with helpers.langfuse_trace(
            name="lc6_cross_check",
            metadata={
                "source_pdf": result.source_pdf,
                "language": result.language,
                "structured_function": result.structured_function,
                "status": result.status,
            },
            tags=["lc6", "cross-check", "chemistry-pilot"],
        ) as trace:
            if trace is None:
                logger.warning(
                    "langfuse_degraded",
                    reason="trace unavailable (local Langfuse down?)",
                    host=os.environ.get("LANGFUSE_HOST"),
                )
                return
            helpers.create_span(
                trace,
                name="cross_check_disagreements",
                input_data=(
                    _scalars(result.primary) if result.primary else None
                ),
                output_data=(
                    _scalars(result.secondary) if result.secondary else None
                ),
                metadata={
                    "disagreements": result.disagreements,
                    "secondary_error": result.secondary_error,
                },
            )
            helpers.score_trace(
                trace,
                name="cross_check_agreement",
                value=score_value,
                comment=(
                    "; ".join(result.disagreements)
                    or result.secondary_error
                    or "models agree"
                ),
            )
    except Exception as exc:
        logger.warning("langfuse_degraded", reason=str(exc))


def extract_with_cross_check(
    text: str,
    subject: str,
    language: str,
    source_pdf: str,
    structured_function: str = "ExtractLC6Syllabus",
) -> CrossCheckResult:
    """Run Tier-1 Primary / Tier-3 LocalGemma extraction and diff them."""
    result = CrossCheckResult(
        source_pdf=source_pdf,
        language=language,
        structured_function=structured_function,
        status="primary_failed",
    )

    try:
        result.primary = _call_structured(structured_function, subject, text, language)
    except Exception as exc:
        result.primary_error = str(exc)
        logger.error(
            "cross_check_primary_failed",
            source_pdf=source_pdf,
            structured_function=structured_function,
            error=result.primary_error[:200],
        )
        return result

    try:
        result.secondary = _call_structured(
            structured_function,
            subject,
            text,
            language,
            client_override=SECONDARY_CLIENT,
        )
    except Exception as exc:
        result.secondary_error = str(exc)
        result.status = "secondary_failed"
        logger.warning(
            "cross_check_secondary_failed",
            source_pdf=source_pdf,
            structured_function=structured_function,
            client=SECONDARY_CLIENT,
            error=result.secondary_error[:200],
        )
        _log_to_langfuse(result)
        return result

    result.disagreements = _diff_syllabus(result.primary, result.secondary)
    result.status = "disagree" if result.disagreements else "agree"
    logger.info(
        "cross_check_complete",
        source_pdf=source_pdf,
        structured_function=structured_function,
        status=result.status,
        disagreements=result.disagreements,
    )
    _log_to_langfuse(result)
    return result


def _extract_pdf_text(pdf_path: Path) -> tuple[str, int]:
    """Extract the text layer of a PDF via pypdf. Returns (text, pages)."""
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages), len(reader.pages)


def _summarize(result: CrossCheckResult, char_count: int) -> str:
    p_tc = result.primary.topic_count if result.primary else None
    s_tc = result.secondary.topic_count if result.secondary else None
    p_lo = result.primary.learning_outcome_count if result.primary else None
    s_lo = result.secondary.learning_outcome_count if result.secondary else None
    secondary_err = ""
    if result.secondary_error:
        secondary_err = f" secondary_error={result.secondary_error[:200]!r}"
    primary_err = ""
    if result.primary_error:
        primary_err = f" primary_error={result.primary_error[:200]!r}"
    return (
        f"{result.source_pdf} [{result.structured_function}/{result.language}] "
        f"chars={char_count} status={result.status} "
        f"topic_count primary={p_tc} secondary={s_tc} "
        f"lo_count primary={p_lo} secondary={s_lo} "
        f"disagreements={result.disagreements}{secondary_err}{primary_err}"
    )


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    # Must precede any structured_client import (env snapshot at import time).
    _ensure_endpoint_defaults()
    logger.info(
        "env_presence",
        GEMINI_API_KEY=bool(os.environ.get("GEMINI_API_KEY")),
        UNSLOTH_BASE_URL=os.environ.get("UNSLOTH_BASE_URL"),
        LANGFUSE_HOST=os.environ.get("LANGFUSE_HOST"),
    )

    chem_en = repo_root / "leaving_certificate/chemistry/en/SCSEC09_Chemistry_syllabus_Eng.pdf"
    chem_ga = repo_root / "leaving_certificate/chemistry/ga/SCSEC09_Chemistry_syllabus_Gaeilge.pdf"

    runs: list[tuple[Path, str, str]] = [
        (chem_en, "en", "ExtractLC6Syllabus"),
        (chem_ga, "ga", "ExtractLC6Syllabus"),
        (chem_en, "en", "ExtractChemSyllabus"),
    ]

    texts: dict[Path, str] = {}
    for pdf_path, _, _ in runs:
        if pdf_path in texts:
            continue
        try:
            text, page_count = _extract_pdf_text(pdf_path)
        except Exception as exc:
            logger.error("pdf_read_failed", pdf=str(pdf_path), error=str(exc))
            texts[pdf_path] = ""
            continue
        texts[pdf_path] = text
        logger.info(
            "pdf_text_extracted",
            pdf=pdf_path.name,
            pages=page_count,
            chars=len(text),
            has_text=bool(text.strip()),
        )

    print("=== lc6_cross_check dev runner ===")
    for pdf_path, language, structured_function in runs:
        text = texts.get(pdf_path, "")
        if not text.strip():
            print(
                f"{pdf_path.name} [{structured_function}/{language}] "
                f"SKIPPED: no extractable text layer (empty pypdf output); "
                f"not fabricating text"
            )
            continue
        truncated = len(text) > MAX_TEXT_CHARS
        if truncated:
            text = text[:MAX_TEXT_CHARS]
            logger.info(
                "text_truncated",
                pdf=pdf_path.name,
                kept_chars=MAX_TEXT_CHARS,
            )
        result = extract_with_cross_check(
            text=text,
            subject="chemistry",
            language=language,
            source_pdf=pdf_path.name,
            structured_function=structured_function,
        )
        print(_summarize(result, len(text)) + (f" TRUNCATED={truncated}" if truncated else ""))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
