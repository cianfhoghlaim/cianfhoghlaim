"""Fail-closed egress gate and IaC Markdown renderer for Deep Research prompts.

Enforces Zone-B privacy (`stedding/`, `dlithe_vault/`, `chosaint_vault/`,
`identity/`) before any prompt leaves the machine for `gemini.google.com` or
the Gemini Interactions API (`deep-research-preview-04-2026`).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING

from cianfhoghlaim.model_registry.offline_registry import (
    ZONE_B_MARKERS,
    is_zone_b_private,
)

if TYPE_CHECKING:
    from schemas_src.types import DeepResearchPromptSpec

_ZONE_B_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(m) for m in ZONE_B_MARKERS) + r")\b",
    re.IGNORECASE,
)


class EgressBlockedError(ValueError):
    """Raised when a Deep Research prompt fails the Zone-B egress gate."""


def detect_zone_b_markers(text: str) -> list[str]:
    """Return sorted unique Zone-B markers found in free-form text."""
    return sorted({m.group(1).lower() for m in _ZONE_B_PATTERN.finditer(text)})


def assert_public_sources(paths: Iterable[str | Path]) -> None:
    """Fail closed if any cited repository path resolves inside Zone B."""
    blocked = [str(p) for p in paths if is_zone_b_private(p)]
    if blocked:
        raise EgressBlockedError(
            f"Zone-B source paths cannot egress to external Deep Research: {blocked}"
        )


def assert_prompt_spec_egress_safe(spec: DeepResearchPromptSpec) -> str:
    """Validate a generated `DeepResearchPromptSpec` and return its SHA-256."""
    assert_public_sources(spec.source_citations)
    assert_public_sources([spec.target_surface])

    egress_value = getattr(spec.egress_classification, "value", str(spec.egress_classification))
    if egress_value != "PUBLIC_REPO_ONLY":
        raise EgressBlockedError(
            f"Prompt {spec.prompt_id!r} blocked: egress_classification={egress_value!r}"
        )
    if spec.excluded_markers_found:
        raise EgressBlockedError(
            f"Prompt {spec.prompt_id!r} blocked: excluded_markers_found={spec.excluded_markers_found!r}"
        )

    text_markers = detect_zone_b_markers(spec.prompt_markdown)
    if text_markers:
        raise EgressBlockedError(
            f"Prompt {spec.prompt_id!r} blocked: Zone-B markers in prompt_markdown={text_markers!r}"
        )

    canonical = "\n".join(
        [
            spec.prompt_id.strip(),
            spec.target_surface.strip(),
            ",".join(sorted(r.domain.lower() for r in spec.domain_allowlist)),
            spec.prompt_markdown.strip(),
        ]
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def render_iac_prompt_markdown(spec: DeepResearchPromptSpec) -> str:
    """Render an egress-verified `DeepResearchPromptSpec` as IaC Markdown."""
    prompt_sha256 = assert_prompt_spec_egress_safe(spec)
    gap_value = getattr(spec.gap_kind, "value", str(spec.gap_kind))
    allowlist_yaml = "\n".join(
        f"  - domain: {r.domain}\n    authority_tier: {r.authority_tier}"
        for r in spec.domain_allowlist
    )
    citations_yaml = "\n".join(f"  - {c}" for c in spec.source_citations)
    questions_md = "\n".join(f"{i}. {q}" for i, q in enumerate(spec.key_questions, start=1))
    rubric_md = "\n".join(
        f"- ({r.weight:.2f}) **{r.criterion}** — {r.verification_hint}"
        for r in spec.output_rubric
    )
    return f"""---
prompt_id: {spec.prompt_id}
title: "{spec.title}"
gap_kind: {gap_value}
target_surface: {spec.target_surface}
egress_classification: PUBLIC_REPO_ONLY
prompt_sha256: {prompt_sha256}
confidence: {spec.confidence:.2f}
source_citations:
{citations_yaml}
domain_allowlist:
{allowlist_yaml}
---

# {spec.title}

## Key Questions

{questions_md}

## Prompt

{spec.prompt_markdown.strip()}

## Output Rubric

{rubric_md}
"""
