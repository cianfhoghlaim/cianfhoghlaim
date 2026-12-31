"""Deep-Research-to-Codebase-Plan Compiler (Antigravity `/plan` + OpenSpec v2.3 drafts).

Reads hydrated rows from `deep_research.deep_research_documents` + `work_items` +
`citations` and routes each report according to its `ResearchIntentClass`:
  - `corpus_and_context_synthesis` → writes a concise Context Intelligence Brief
    (no code-change OpenSpec proposal generated).
  - `codebase_implementation_plan` / `hybrid_context_and_architecture` /
    `external_challenge_blueprint` / `operational_playbook_and_policy` → writes:
      1. `plan.md` — Ground-truth reconciled Antigravity `/plan` blueprint with
         explicit retired-concept translations and `sruth/*` boundary checks.
      2. `openspec_draft/` (`proposal.md`, `tasks.md`, `spec_delta.md`) following
         OpenSpec v2.3 `SHALL`/`MUST` + `WHEN`/`THEN`/`AND` conventions.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[5]
DEFAULT_COMPILED_PLANS_DIR = (
    REPO_ROOT / "stedding" / "deep_research" / "compiled_plans"
)


def compile_plans_from_duckdb(
    *,
    duckdb_path: Path,
    output_dir: Path = DEFAULT_COMPILED_PLANS_DIR,
    dataset_name: str = "deep_research",
    only_slug: str | None = None,
    include_context_only: bool = True,
) -> list[dict[str, Any]]:
    """Compile reconciled plans or Context Briefs for ingested Deep Research reports."""
    output_dir.mkdir(parents=True, exist_ok=True)
    compiled: list[dict[str, Any]] = []

    with duckdb.connect(str(duckdb_path), read_only=True) as con:
        where = "WHERE slug = ?" if only_slug else ""
        params = [only_slug] if only_slug else []
        docs = con.execute(
            f"""
            SELECT document_id, slug, file_name, title, research_intent,
                   primary_quadrant, secondary_quadrants_json, assigned_teams_json,
                   jurisdictions_json, taxonomy_tags_json, reconciled_epic_id,
                   requires_code_change, temporal_anchors_json, stale_refs_json,
                   citation_count, table_count
            FROM {dataset_name}.deep_research_documents
            {where}
            ORDER BY slug
            """,
            params,
        ).fetchall()

        for row in docs:
            (
                doc_id,
                slug,
                file_name,
                title,
                intent,
                quadrant,
                _sec_quads_j,
                teams_j,
                jurs_j,
                tags_j,
                epic_id,
                requires_code,
                anchors_j,
                stale_j,
                cite_cnt,
                tbl_cnt,
            ) = row

            work_items = con.execute(
                f"""
                SELECT title, requires_code_change, component_layer, rationale
                FROM {dataset_name}.deep_research_work_items
                WHERE document_id = ?
                """,
                [doc_id],
            ).fetchall()

            stale_refs = json.loads(stale_j or "[]")
            teams = json.loads(teams_j or "[]")
            jurs = json.loads(jurs_j or "[]")
            tags = json.loads(tags_j or "[]")
            anchors = json.loads(anchors_j or "[]")

            doc_out = output_dir / slug
            doc_out.mkdir(parents=True, exist_ok=True)
            now = datetime.now(UTC).strftime("%Y-%m-%d")

            if not requires_code:
                if not include_context_only:
                    continue
                brief_path = doc_out / "context_brief.md"
                brief_path.write_text(
                    _render_context_brief(
                        title=title,
                        file_name=file_name,
                        quadrant=quadrant,
                        epic_id=epic_id,
                        teams=teams,
                        jurs=jurs,
                        tags=tags,
                        anchors=anchors,
                        cite_cnt=cite_cnt,
                        generated_date=now,
                    ),
                    encoding="utf-8",
                )
                compiled.append(
                    {
                        "slug": slug,
                        "mode": "context_brief",
                        "output_path": str(brief_path),
                        "requires_code_change": False,
                    }
                )
                continue

            plan_path = doc_out / "plan.md"
            plan_path.write_text(
                _render_antigravity_plan(
                    title=title,
                    file_name=file_name,
                    slug=slug,
                    intent=intent,
                    quadrant=quadrant,
                    epic_id=epic_id,
                    teams=teams,
                    jurs=jurs,
                    tags=tags,
                    anchors=anchors,
                    stale_refs=stale_refs,
                    work_items=work_items,
                    cite_cnt=cite_cnt,
                    tbl_cnt=tbl_cnt,
                    generated_date=now,
                ),
                encoding="utf-8",
            )

            draft_dir = doc_out / "openspec_draft"
            draft_dir.mkdir(parents=True, exist_ok=True)
            proposal_path = draft_dir / "proposal.md"
            proposal_path.write_text(
                _render_openspec_proposal(
                    slug=slug,
                    title=title,
                    file_name=file_name,
                    intent=intent,
                    quadrant=quadrant,
                    epic_id=epic_id,
                    teams=teams,
                    jurs=jurs,
                    anchors=anchors,
                    stale_refs=stale_refs,
                    work_items=work_items,
                    cite_cnt=cite_cnt,
                    generated_date=now,
                ),
                encoding="utf-8",
            )
            tasks_path = draft_dir / "tasks.md"
            tasks_path.write_text(
                _render_openspec_tasks(
                    slug=slug,
                    title=title,
                    quadrant=quadrant,
                    epic_id=epic_id,
                    work_items=work_items,
                ),
                encoding="utf-8",
            )
            spec_delta_text = _render_openspec_delta(
                slug=slug,
                title=title,
                quadrant=quadrant,
                epic_id=epic_id,
                work_items=work_items,
            )
            draft_spec_path = draft_dir / "spec_delta.md"
            draft_spec_path.write_text(spec_delta_text, encoding="utf-8")

            # Retain top-level openspec_spec_delta.md for backwards compatibility
            spec_path = doc_out / "openspec_spec_delta.md"
            spec_path.write_text(spec_delta_text, encoding="utf-8")

            compiled.append(
                {
                    "slug": slug,
                    "mode": "antigravity_plan_and_openspec_draft",
                    "output_path": str(plan_path),
                    "openspec_draft_dir": str(draft_dir),
                    "proposal_path": str(proposal_path),
                    "tasks_path": str(tasks_path),
                    "spec_delta_path": str(draft_spec_path),
                    "legacy_spec_delta_path": str(spec_path),
                    "requires_code_change": True,
                    "stale_refs_reconciled": len(stale_refs),
                }
            )

    return compiled


def _render_context_brief(
    *,
    title: str,
    file_name: str,
    quadrant: str,
    epic_id: str,
    teams: list[str],
    jurs: list[str],
    tags: list[str],
    anchors: list[str],
    cite_cnt: int,
    generated_date: str,
) -> str:
    return (
        f"# Context Intelligence Brief: {title}\n\n"
        f"- **Source Export**: `{file_name}`\n"
        f"- **Compiled**: {generated_date}\n"
        f"- **Primary Quadrant**: `{quadrant}` (Epic: `{epic_id}`)\n"
        f"- **Teams**: {', '.join(teams)}\n"
        f"- **Jurisdictions**: {', '.join(jurs)}\n"
        f"- **Citations Indexed**: {cite_cnt}\n"
        f"- **Temporal Anchors**: {', '.join(anchors) or 'None detected'}\n"
        f"- **Tags**: {', '.join(tags)}\n\n"
        "## Actionability Routing\n\n"
        "Classified as **Context-Only Intelligence** (`corpus_and_context_synthesis`). "
        "Indexed into DuckLake, LanceDB (`deep_research_chunks`), Cognee, and Graphiti "
        "for agent RAG recall without creating a repository code-change proposal.\n"
    )


def _render_antigravity_plan(
    *,
    title: str,
    file_name: str,
    slug: str,
    intent: str,
    quadrant: str,
    epic_id: str,
    teams: list[str],
    jurs: list[str],
    tags: list[str],
    anchors: list[str],
    stale_refs: list[dict[str, Any]],
    work_items: list[tuple[Any, ...]],
    cite_cnt: int,
    tbl_cnt: int,
    generated_date: str,
) -> str:
    stale_lines = (
        "\n".join(
            f"- **`{r['retired_key']}`** ({r['match_count']} hits) → {r['canonical_replacement']}"
            for r in stale_refs
        )
        or "- None detected; report aligns with current `GEMINI.md` invariants."
    )
    work_lines = "\n".join(
        f"- [ ] **[{layer}]** {w_title} — {rationale}"
        for w_title, _req, layer, rationale in work_items
    )
    return (
        f"# Reconciled Antigravity Implementation Plan: {title}\n\n"
        f"- **Slug**: `{slug}` · **Compiled**: {generated_date}\n"
        f"- **Source Export**: `{file_name}` ({tbl_cnt} tables, {cite_cnt} citations)\n"
        f"- **Intent**: `{intent}` · **Primary Quadrant**: `{quadrant}` · **Epic**: `{epic_id}`\n"
        f"- **Teams**: {', '.join(teams)} · **Jurisdictions**: {', '.join(jurs)}\n"
        f"- **Temporal Anchors**: {', '.join(anchors) or 'None'}\n"
        f"- **Taxonomy Tags**: {', '.join(tags)}\n\n"
        "## Ground-Truth Reconciliation (`GEMINI.md` Guardrails)\n\n"
        f"{stale_lines}\n\n"
        "## Extracted Engineering Work Items\n\n"
        f"{work_lines}\n\n"
        "## Verification Gate\n\n"
        "```bash\n"
        "mise run core:lint:schemas && mise run lint:registry && mise run cocoindex:conformance\n"
        "```\n"
    )


def _render_openspec_proposal(
    *,
    slug: str,
    title: str,
    file_name: str,
    intent: str,
    quadrant: str,
    epic_id: str,
    teams: list[str],
    jurs: list[str],
    anchors: list[str],
    stale_refs: list[dict[str, Any]],
    work_items: list[tuple[Any, ...]],
    cite_cnt: int,
    generated_date: str,
) -> str:
    change_lines = "\n".join(
        f"- **[{layer}]** {w_title}"
        for w_title, _req, layer, _rationale in work_items
    ) or "- Synthesize and integrate research deliverables."
    stale_section = (
        "\n".join(
            f"- `{r['retired_key']}` ({r['match_count']} hits) → {r['canonical_replacement']}"
            for r in stale_refs
        )
        or "- No retired references detected."
    )
    return (
        f"# Change: {title}\n\n"
        f"- **Draft Slug**: `{slug}` · **Compiled**: {generated_date}\n"
        f"- **Source Export**: `{file_name}` ({cite_cnt} citations)\n"
        f"- **Intent**: `{intent}` · **Quadrant**: `{quadrant}` · **Epic**: `{epic_id}`\n\n"
        "## Why\n\n"
        f"Synthesized from `{file_name}` covering jurisdictions {', '.join(jurs) or 'unspecified'} "
        f"(temporal anchors: {', '.join(anchors) or 'none'}).\n\n"
        "## What Changes\n\n"
        f"{change_lines}\n\n"
        "### Ground-Truth Reconciliations\n\n"
        f"{stale_section}\n\n"
        "## Impact\n\n"
        f"- **Teams**: {', '.join(teams) or 'unspecified'}\n"
        f"- **Boundaries**: Respect `sruth/*` isolation, `stedding/` zero-egress, and active vertical licences.\n"
    )


def _render_openspec_tasks(
    *,
    slug: str,
    title: str,
    quadrant: str,
    epic_id: str,
    work_items: list[tuple[Any, ...]],
) -> str:
    lines = [
        f"# Tasks: {title}",
        "",
        f"Target quadrant: `{quadrant}` · Epic: `{epic_id}` · Slug: `{slug}`",
        "",
    ]
    for idx, (w_title, _req, layer, _rationale) in enumerate(work_items, start=1):
        lines.append(f"- [ ] {idx}.1 **[{layer}]** {w_title}")
    lines.extend(
        [
            "",
            "## Verification",
            "- [ ] Run targeted `pytest` and `USE_LOCAL_SCRAPES=true` offline checks",
            "- [ ] Run `mise run core:lint:schemas && mise run lint:registry && openspec validate --strict`",
            "",
        ]
    )
    return "\n".join(lines)


def _render_openspec_delta(
    *,
    slug: str,
    title: str,
    quadrant: str,
    epic_id: str,
    work_items: list[tuple[Any, ...]],
) -> str:
    req_blocks: list[str] = []
    for idx, (w_title, _req, layer, _rationale) in enumerate(work_items[:4], start=1):
        req_blocks.append(
            f"### Requirement: {w_title}\n"
            f"The `{quadrant}` pipeline SHALL implement `{layer}` support for {w_title} "
            f"under `{epic_id}` without violating `sruth/*` isolation or `stedding/` zero-egress rules.\n\n"
            f"#### Scenario: Hydrate {slug} stage {idx}\n"
            f"- **WHEN** an operator executes the `{slug}` lakehouse pipeline with `USE_LOCAL_SCRAPES=true`\n"
            f"- **THEN** the `{layer}` tables SHALL hydrate cleanly in DuckLake\n"
            f"- **AND** `mise run lint:registry` and `openspec validate --strict` SHALL pass.\n"
        )
    return f"# Spec Delta Draft: {title}\n\n## ADDED Requirements\n\n" + "\n".join(req_blocks)


__all__ = [
    "DEFAULT_COMPILED_PLANS_DIR",
    "compile_plans_from_duckdb",
]
