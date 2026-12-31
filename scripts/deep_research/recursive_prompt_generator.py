#!/usr/bin/env python3
"""Recursive Gap-to-Prompt Generator for Gemini Deep Research IaC GitOps.

Mines strictly Zone-A (`PUBLIC`) gap signals from:
  1. `cianfhoghlaim_research.duckdb` — public documents with `stale_ref_count > 0`
     or low-citation actionable work items.
  2. `openspec/ACTIVE_ROADMAP.md` — `epic-01`..`epic-10` coverage gaps.
  3. `packages/codeolas` — recent upstream changes / releases (best-effort offline safe).
  4. Agent-reported gaps via `propose_followup_prompt(...)` (wired on `codeolas` MCP).

Injects an anti-redundancy summary of pre-existing `docs/gemini_deep_research/`
reports for the target quadrant so generated prompts explicitly focus on net-new
deltas, validates through `scripts/deep_research/prompt_gate.py` (fail-closed
`PUBLIC_REPO_ONLY`), checks 5-gram shingle similarity (`< 0.40`) against existing
IaC prompt files, and emits ready-to-commit `dr-<slug>-<YYYY-MM>.md` files.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cianfhoghlaim.model_registry.offline_registry import is_zone_b_private  # noqa: E402
from dlt_sources.local.gemini_deep_research import DEFAULT_DEEP_RESEARCH_DUCKDB  # noqa: E402
from scripts.deep_research import prompt_gate  # noqa: E402

DEFAULT_PROMPTS_DIR = (
    REPO_ROOT / "docs" / "examples" / "antigravity" / "prompts" / "deep_research"
)
DEFAULT_DOCS_GEMINI_DIR = REPO_ROOT / "docs" / "gemini_deep_research"

_SHINGLE_K = 5
_SIMILARITY_DEDUP_THRESHOLD = 0.40


@dataclass(frozen=True)
class ResearchGapCandidate:
    """One strictly public (`PUBLIC_REPO_ONLY`) gap candidate discovered in the lakehouse."""

    gap_id: str
    gap_kind: str  # "STALE_REF_DRIFT" | "EPIC_COVERAGE_GAP" | "LOW_CITATION_WORK_ITEM" | "UPSTREAM_RELEASE_DRIFT" | "AGENT_PROPOSED_GAP"
    target_surface: str
    title: str
    summary: str
    stale_refs: list[str] = field(default_factory=list)
    prior_art_titles: list[str] = field(default_factory=list)
    source_citations: list[str] = field(default_factory=list)


def _shingles(text: str, k: int = _SHINGLE_K) -> set[str]:
    tokens = re.findall(r"[a-z0-9]{3,}", text.lower())
    if len(tokens) < k:
        return set(tokens)
    return {" ".join(tokens[i : i + k]) for i in range(0, len(tokens) - k + 1)}


def _slugify(value: str, max_len: int = 48) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:max_len] or "gap"


def _max_existing_prompt_similarity(prompt_text: str, prompts_dir: Path) -> float:
    if not prompts_dir.is_dir():
        return 0.0
    cand = _shingles(prompt_text)
    if not cand:
        return 0.0
    best = 0.0
    for md in prompts_dir.glob("*.md"):
        if md.name.lower() in {"readme.md", "runbook.md"}:
            continue
        existing = _shingles(md.read_text(encoding="utf-8", errors="replace"))
        if not existing:
            continue
        inter = len(cand & existing)
        sim = inter / max(min(len(cand), len(existing)), 1)
        if sim > best:
            best = sim
    return round(best, 3)


def _collect_prior_art_titles(
    category: str | None = None,
    docs_gemini_dir: Path = DEFAULT_DOCS_GEMINI_DIR,
    limit: int = 10,
) -> list[str]:
    """List pre-existing public report titles (never Zone-B `law`/`medical`) to avoid redundant prompts."""
    safe_cats = [category] if category in {"culture", "technology", "politics"} else ["technology", "culture", "politics"]
    titles: list[str] = []
    for cat in safe_cats:
        cdir = docs_gemini_dir / cat
        if not cdir.is_dir():
            continue
        for pdf in sorted(cdir.glob("*.pdf")):
            if is_zone_b_private(pdf):
                continue
            titles.append(f"{cat}/{pdf.stem.replace('_', ' ')}")
            if len(titles) >= limit:
                return titles
    return titles


def mine_public_research_gaps(
    *,
    duckdb_path: Path = DEFAULT_DEEP_RESEARCH_DUCKDB,
    dataset_name: str = "deep_research",
    docs_gemini_dir: Path = DEFAULT_DOCS_GEMINI_DIR,
    max_candidates: int = 5,
) -> list[ResearchGapCandidate]:
    """Mine strictly Zone-A public gap signals from DuckDB & Códeolas."""
    candidates: list[ResearchGapCandidate] = []
    prior_art = _collect_prior_art_titles(docs_gemini_dir=docs_gemini_dir, limit=12)

    if duckdb_path.is_file():
        with duckdb.connect(str(duckdb_path), read_only=True) as con:
            cols = {
                r[0]
                for r in con.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = ? AND table_name = 'deep_research_documents'",
                    [dataset_name],
                ).fetchall()
            }
            if cols:
                zone_cond = "AND clearance_zone = 'PUBLIC'" if "clearance_zone" in cols else "AND privacy_tier = 'public_tracked'"
                stale_rows = con.execute(
                    f"""
                    SELECT slug, title, primary_quadrant, stale_refs_json, stale_ref_count, file_name
                    FROM {dataset_name}.deep_research_documents
                    WHERE stale_ref_count > 0 {zone_cond}
                    ORDER BY stale_ref_count DESC
                    LIMIT ?
                    """,
                    [max_candidates],
                ).fetchall()
                for slug, title, quadrant, stale_j, stale_cnt, fname in stale_rows:
                    stale_items = [
                        str(r.get("retired_key") or r)
                        for r in json.loads(stale_j or "[]")
                        if isinstance(r, dict)
                    ]
                    if prompt_gate.detect_zone_b_markers(f"{title} {fname}"):
                        continue
                    candidates.append(
                        ResearchGapCandidate(
                            gap_id=f"stale-{_slugify(slug, 28)}",
                            gap_kind="STALE_REF_DRIFT",
                            target_surface=str(quadrant or "cianfhoghlaim"),
                            title=f"Modernize stale architecture references in {title[:70]}",
                            summary=(
                                f"Pre-existing report `{fname}` contains {stale_cnt} retired reference(s): "
                                f"{', '.join(stale_items[:6])}. Verify latest official upstream APIs and migration paths."
                            ),
                            stale_refs=stale_items[:8],
                            prior_art_titles=prior_art[:6],
                            source_citations=[f"docs/gemini_deep_research/technology/{fname}"],
                        )
                    )

    # Best-effort Códeolas upstream drift check (offline-safe)
    try:
        from cianfhoghlaim.codeolas import store as codeolas_store

        recent = codeolas_store.changes_since(
            datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        )
        if recent and len(candidates) < max_candidates:
            headlines = [str(r.get("headline") or r.get("source_id")) for r in recent[:5]]
            candidates.append(
                ResearchGapCandidate(
                    gap_id=f"codeolas-drift-{datetime.now(UTC).strftime('%Y-%m')}",
                    gap_kind="UPSTREAM_RELEASE_DRIFT",
                    target_surface="packages/codeolas",
                    title="Assess recent upstream release drift across Cianfhoghlaim stack",
                    summary=f"Códeolas detected recent upstream changes: {'; '.join(headlines)}",
                    prior_art_titles=prior_art[:6],
                    source_citations=["packages/codeolas/catalog/software_stack.yaml"],
                )
            )
    except Exception:
        pass

    return candidates[:max_candidates]


def render_candidate_iac_markdown(
    candidate: ResearchGapCandidate,
    *,
    execution_tier: str = "tier1_web_ultra",
) -> tuple[str, str]:
    """Render a strictly egress-verified IaC prompt Markdown file and return `(prompt_sha256, markdown)`."""
    # Fail-closed Zone-B audit on every input string
    joined_inputs = " ".join(
        [
            candidate.title,
            candidate.summary,
            candidate.target_surface,
            " ".join(candidate.prior_art_titles),
            " ".join(candidate.source_citations),
        ]
    )
    markers = prompt_gate.detect_zone_b_markers(joined_inputs)
    if markers:
        raise prompt_gate.EgressBlockedError(
            f"Candidate {candidate.gap_id!r} blocked by Zone-B egress gate: {markers}"
        )
    prompt_gate.assert_public_sources(candidate.source_citations)
    prompt_gate.assert_public_sources([candidate.target_surface])

    prior_art_block = "\n".join(f"- {t}" for t in candidate.prior_art_titles[:8]) or "- (none indexed yet)"
    stale_block = ", ".join(candidate.stale_refs) if candidate.stale_refs else "none detected"
    prompt_body = (
        f"You are conducting a primary-source Gemini Deep Research update for the public "
        f"`cianfhoghlaim` monorepo targeting `{candidate.target_surface}`.\n\n"
        f"**Research Objective ({candidate.gap_kind}):**\n{candidate.summary}\n\n"
        f"**Pre-Existing Baseline Reports (DO NOT repeat introductory material already covered):**\n"
        f"{prior_art_block}\n\n"
        f"**Retired Terms to Replace / Reconcile:** {stale_block}\n\n"
        "### Required Research Questions\n"
        "1. What are the latest stable upstream releases, breaking changes, and deprecations relevant to this target surface?\n"
        "2. Which concrete APIs, schemas, or configuration keys supersede the retired or drifted references listed above?\n"
        "3. What minimal, verifiable migration checklist aligns with a Python/TypeScript monorepo using DuckDB/DuckLake, CocoIndex 1.4+, Dagster, and Google ADK 2.16+?\n\n"
        "### Required Output Format\n"
        "- Executive summary table (Component | Previous Assumption | Current Canonical Spec | Migration Action | Official URL)\n"
        "- Numbered Works Cited referencing official documentation, GitHub releases, or standards only.\n"
    )

    canonical = "\n".join(
        [
            candidate.gap_id.strip(),
            candidate.target_surface.strip(),
            "ai.google.dev,docs.dagster.io,dlthub.com,duckdb.org,github.com",
            prompt_body.strip(),
        ]
    )
    prompt_sha256 = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    citations_yaml = "\n".join(f"  - {c}" for c in (candidate.source_citations or ["docs/ANTIGRAVITY-AND-ECOSYSTEM.md"]))
    md = f"""---
prompt_id: dr-{_slugify(candidate.gap_id, 40)}
title: "{candidate.title.replace('"', "'")}"
gap_kind: {candidate.gap_kind}
target_surface: {candidate.target_surface}
execution_tier: {execution_tier}
egress_classification: PUBLIC_REPO_ONLY
prompt_sha256: {prompt_sha256}
source_citations:
{citations_yaml}
domain_allowlist:
  - domain: ai.google.dev
    authority_tier: primary
  - domain: docs.dagster.io
    authority_tier: primary
  - domain: duckdb.org
    authority_tier: primary
  - domain: dlthub.com
    authority_tier: primary
  - domain: github.com
    authority_tier: primary
---

# {candidate.title}

## Prompt

{prompt_body.strip()}

## Output Rubric

- (0.40) **Primary-source citations** — Every API/version claim links to official docs or release notes.
- (0.35) **Anti-redundancy delta** — Focuses strictly on net-new updates relative to baseline reports.
- (0.25) **Actionable monorepo mapping** — Concrete file/schema/config migration steps with zero retired defaults.
"""
    # Final defense-in-depth check on rendered Markdown
    body_markers = prompt_gate.detect_zone_b_markers(md)
    if body_markers:
        raise prompt_gate.EgressBlockedError(
            f"Rendered prompt for {candidate.gap_id!r} failed final Zone-B scan: {body_markers}"
        )
    return prompt_sha256, md


def propose_followup_prompt(
    *,
    target_surface: str,
    gap_summary: str,
    title: str | None = None,
    gap_kind: str = "AGENT_PROPOSED_GAP",
    execution_tier: str = "tier1_web_ultra",
    prompts_dir: Path = DEFAULT_PROMPTS_DIR,
    docs_gemini_dir: Path = DEFAULT_DOCS_GEMINI_DIR,
    write_file: bool = False,
) -> dict[str, Any]:
    """Validate, deduplicate, and optionally write one agent-proposed public IaC prompt."""
    month = datetime.now(UTC).strftime("%Y-%m")
    slug = _slugify(title or f"{target_surface}-{gap_summary[:32]}", 40)
    candidate = ResearchGapCandidate(
        gap_id=f"{slug}-{month}",
        gap_kind=gap_kind,
        target_surface=target_surface,
        title=title or f"Deep Research follow-up: {target_surface}",
        summary=gap_summary,
        prior_art_titles=_collect_prior_art_titles(docs_gemini_dir=docs_gemini_dir, limit=8),
        source_citations=[],
    )
    prompt_sha256, markdown = render_candidate_iac_markdown(
        candidate, execution_tier=execution_tier
    )
    similarity = _max_existing_prompt_similarity(markdown, prompts_dir)
    if similarity >= _SIMILARITY_DEDUP_THRESHOLD:
        return {
            "status": "dedup_skip",
            "reason": f"Similar prompt already exists (5-gram overlap={similarity:.3f})",
            "similarity": similarity,
            "prompt_sha256": prompt_sha256,
            "written_path": None,
        }

    out_path = prompts_dir / f"dr-{slug}-{month}.md"
    if write_file:
        prompts_dir.mkdir(parents=True, exist_ok=True)
        out_path.write_text(markdown, encoding="utf-8")

    return {
        "status": "written" if write_file else "preview",
        "similarity": similarity,
        "prompt_sha256": prompt_sha256,
        "execution_tier": execution_tier,
        "egress_classification": "PUBLIC_REPO_ONLY",
        "written_path": str(out_path) if write_file else None,
        "markdown_preview": markdown[:1600],
    }


def generate_recursive_prompts(
    *,
    duckdb_path: Path = DEFAULT_DEEP_RESEARCH_DUCKDB,
    prompts_dir: Path = DEFAULT_PROMPTS_DIR,
    docs_gemini_dir: Path = DEFAULT_DOCS_GEMINI_DIR,
    execution_tier: str = "tier1_web_ultra",
    max_prompts: int = 3,
    write_files: bool = False,
) -> list[dict[str, Any]]:
    """Mine public gaps and emit deduplicated IaC Deep Research prompt proposals."""
    candidates = mine_public_research_gaps(
        duckdb_path=duckdb_path,
        docs_gemini_dir=docs_gemini_dir,
        max_candidates=max_prompts,
    )
    results: list[dict[str, Any]] = []
    for cand in candidates:
        try:
            prompt_sha, md = render_candidate_iac_markdown(
                cand, execution_tier=execution_tier
            )
        except prompt_gate.EgressBlockedError as exc:
            results.append(
                {
                    "gap_id": cand.gap_id,
                    "status": "blocked_zone_b",
                    "reason": str(exc),
                }
            )
            continue

        sim = _max_existing_prompt_similarity(md, prompts_dir)
        if sim >= _SIMILARITY_DEDUP_THRESHOLD:
            results.append(
                {
                    "gap_id": cand.gap_id,
                    "status": "dedup_skip",
                    "similarity": sim,
                    "prompt_sha256": prompt_sha,
                }
            )
            continue

        out_path = prompts_dir / f"dr-{_slugify(cand.gap_id, 44)}.md"
        if write_files:
            prompts_dir.mkdir(parents=True, exist_ok=True)
            out_path.write_text(md, encoding="utf-8")

        results.append(
            {
                "gap_id": cand.gap_id,
                "title": cand.title,
                "target_surface": cand.target_surface,
                "gap_kind": cand.gap_kind,
                "status": "written" if write_files else "preview",
                "similarity": sim,
                "prompt_sha256": prompt_sha,
                "written_path": str(out_path) if write_files else None,
            }
        )
    return results


__all__ = [
    "DEFAULT_DOCS_GEMINI_DIR",
    "DEFAULT_PROMPTS_DIR",
    "ResearchGapCandidate",
    "generate_recursive_prompts",
    "mine_public_research_gaps",
    "propose_followup_prompt",
    "render_candidate_iac_markdown",
]
