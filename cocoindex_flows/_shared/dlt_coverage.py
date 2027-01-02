"""Single source of truth mapping every active `dlt_sources/` domain to `cocoindex_flows/`.

CLI usage:
    uv run python -m cocoindex_flows._shared.dlt_coverage
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from cocoindex_flows._shared.embedder import DEFAULT_EMBED_DIM, DEFAULT_EMBED_MODEL
from cocoindex_flows._shared.unified_factory import SensitivityTier

CoverageStatus = Literal["covered", "partial", "missing", "excluded"]

_REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class DltDomainCoverage:
    """Mapping between a `dlt_sources/` domain and its canonical CocoIndex 1.4 App."""

    domain: str
    dlt_path: str
    coco_module: str
    ducklake_tables: tuple[str, ...]
    lancedb_table: str
    embedder_id: str = DEFAULT_EMBED_MODEL
    embed_dim: int = DEFAULT_EMBED_DIM
    sensitivity_tier: SensitivityTier = "public"
    status: CoverageStatus = "covered"
    notes: str = ""


DLT_TO_COCOINDEX_COVERAGE: tuple[DltDomainCoverage, ...] = (
    DltDomainCoverage(
        domain="local/dev_pedagogy",
        dlt_path="dlt_sources/local/dev_pedagogy_source.py",
        coco_module="cocoindex_flows.local.dev_formative_indexing",
        ducklake_tables=(
            "cianfhoghlaim.dev_analytics.dev_episodes",
            "cianfhoghlaim.dev_analytics.plan_revisions",
            "cianfhoghlaim.dev_analytics.verification_runs",
            "cianfhoghlaim.dev_analytics.formative_learning_outcomes",
        ),
        lancedb_table="dev_formative_chunks",
        sensitivity_tier="internal",
        status="covered",
        notes="Zero-egress local telemetry; sanitized ledger exported to docs/SELF-REFERENTIAL-ENGINEERING-LEDGER.md.",
    ),
    # --- British Isles ---
    DltDomainCoverage(
        domain="british_isles/republic_of_ireland/education",
        dlt_path="dlt_sources/british_isles/republic_of_ireland/education",
        coco_module="cocoindex_flows.british_isles.republic_of_ireland.education.lc_subjects",
        ducklake_tables=(
            "cianfhoghlaim.ireland.leaving_cycle",
            "cianfhoghlaim.ireland.junior_cycle",
            "cianfhoghlaim.ireland.primary",
            "cianfhoghlaim.ireland.aistear",
        ),
        lancedb_table="cianfhoghlaim.ireland.leaving_cycle.<subject>.untiered_<lang>_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="british_isles/republic_of_ireland/law",
        dlt_path="dlt_sources/british_isles/republic_of_ireland/law",
        coco_module="cocoindex_flows.british_isles.republic_of_ireland.law.ireland_legal",
        ducklake_tables=("cianfhoghlaim.ireland.law_documents",),
        lancedb_table="ireland_legal_chunks",
        sensitivity_tier="internal",
        status="covered",
    ),
    DltDomainCoverage(
        domain="british_isles/united_kingdom/england",
        dlt_path="dlt_sources/british_isles/united_kingdom_of_great_britain_and_northern_ireland/england",
        coco_module="cocoindex_flows.british_isles.united_kingdom_of_great_britain_and_northern_ireland.england.education.gcse_alevel",
        ducklake_tables=(
            "cianfhoghlaim.england.national_curriculum",
            "cianfhoghlaim.england.ncce_computing",
        ),
        lancedb_table="cianfhoghlaim.eng.education.primary_en_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="british_isles/united_kingdom/northern_ireland",
        dlt_path="dlt_sources/british_isles/united_kingdom_of_great_britain_and_northern_ireland/northern_ireland",
        coco_module="cocoindex_flows.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.ccea_education",
        ducklake_tables=(
            "cianfhoghlaim.ni.curriculum",
            "cianfhoghlaim.extracted_documents",
            "cianfhoghlaim.subject_specs",
        ),
        lancedb_table="cianfhoghlaim.ni.education.gcse_en_chunks",
        sensitivity_tier="public",
        status="covered",
        notes="CCEA KS3, GCSE, GCE A-Level, DENI circulars & Irish-Medium Education (IME).",
    ),
    DltDomainCoverage(
        domain="british_isles/united_kingdom/scotland_wales",
        dlt_path="dlt_sources/british_isles/united_kingdom_of_great_britain_and_northern_ireland",
        coco_module="cocoindex_flows.curriculum.scotland",
        ducklake_tables=(
            "cianfhoghlaim.scotland.cfe",
            "cianfhoghlaim.wales.curriculum",
        ),
        lancedb_table="cianfhoghlaim.sct.education.primary_en_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="british_isles/crown_dependencies",
        dlt_path="dlt_sources/british_isles/crown_dependencies",
        coco_module="cocoindex_flows.curriculum.crown_dependencies_curriculum",
        ducklake_tables=(
            "cianfhoghlaim.im.education",
            "cianfhoghlaim.je.education",
            "cianfhoghlaim.gg.education",
        ),
        lancedb_table="cianfhoghlaim.im.education.primary_en_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="british_isles/hmgcc",
        dlt_path="dlt_sources/british_isles/hmgcc",
        coco_module="cocoindex_flows.british_isles.hmgcc.flows",
        ducklake_tables=("cianfhoghlaim.british_isles.hmgcc_rolling_window",),
        lancedb_table="cianfhoghlaim.british_isles.hmgcc_chunks",
        sensitivity_tier="internal",
        status="covered",
    ),
    # --- Ciancheiltis (Celtic languages, heritage, folklore) ---
    DltDomainCoverage(
        domain="ciancheiltis/languages",
        dlt_path="dlt_sources/ciancheiltis",
        coco_module="cocoindex_flows.ciancheiltis.vernacular_factory",
        ducklake_tables=(
            "cianfhoghlaim.gaeilge.corpus",
            "cianfhoghlaim.celtic.vernacular_documents",
        ),
        lancedb_table="cianfhoghlaim.british_isles.<jur>.<vernacular>.chunks",
        embedder_id=DEFAULT_EMBED_MODEL,
        embed_dim=DEFAULT_EMBED_DIM,
        sensitivity_tier="public",
        status="covered",
        notes="BAAI/bge-m3 (1024-d) retained as opt-in legacy fallback via CIANFHOGHLAIM_EMBED_MODEL.",
    ),
    # --- Tuatha (media intelligence & MMO lore) ---
    DltDomainCoverage(
        domain="tuatha/media_and_lore",
        dlt_path="dlt_sources/tuatha",
        coco_module="cocoindex_flows.tuatha.descriptors",
        ducklake_tables=(
            "cianfhoghlaim.tuatha.media_descriptors",
            "cianfhoghlaim.tuatha.anam_particles",
        ),
        lancedb_table="media_descriptors_lance",
        sensitivity_tier="public",
        status="covered",
    ),
    # --- Local (corpora, portfolio, codebase, photos) ---
    DltDomainCoverage(
        domain="local/codebase_and_docs",
        dlt_path="dlt_sources/local",
        coco_module="cocoindex_flows.local.codebase_indexing",
        ducklake_tables=(
            "cianfhoghlaim.local.codebase",
            "cianfhoghlaim.local.docs_skills",
            "cianfhoghlaim.local.leabharlann_corpora",
        ),
        lancedb_table="codebase_chunks",
        sensitivity_tier="internal",
        status="covered",
    ),
    DltDomainCoverage(
        domain="local/apple_photos",
        dlt_path="dlt_sources/local",
        coco_module="cocoindex_flows.local.apple_photos.chunks",
        ducklake_tables=("cianfhoghlaim.local.apple_photos",),
        lancedb_table="apple_photos_chunks",
        sensitivity_tier="vault",
        status="covered",
        notes="Personal media vault; keep local/zero-egress.",
    ),
    DltDomainCoverage(
        domain="local/portfolio",
        dlt_path="dlt_sources/local",
        coco_module="cocoindex_flows.local.portfolio.credentials",
        ducklake_tables=("cianfhoghlaim.local.portfolio_credentials",),
        lancedb_table="cv_credentials_chunks",
        sensitivity_tier="vault",
        status="covered",
        notes="Zone-A public vs Zone-B air-gapped split.",
    ),
    # --- Crypteolas (chain, defi, docs) ---
    DltDomainCoverage(
        domain="crypteolas/chain_defi_docs",
        dlt_path="dlt_sources/crypteolas",
        coco_module="cocoindex_flows.crypteolas.flows",
        ducklake_tables=(
            "cianfhoghlaim.crypteolas.chain_events",
            "cianfhoghlaim.crypteolas.defi_protocols",
            "cianfhoghlaim.crypteolas.protocol_docs",
        ),
        lancedb_table="cianfhoghlaim.crypteolas.<slice>_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    # --- Geospatial (boundaries & GeoParquet metadata) ---
    DltDomainCoverage(
        domain="geospatial/boundaries_and_geoparquet",
        dlt_path="dlt_sources/geospatial",
        coco_module="cocoindex_flows.geospatial.flows",
        ducklake_tables=(
            "cianfhoghlaim.geospatial.boundaries",
            "cianfhoghlaim.geospatial.geoparquet_metadata",
        ),
        lancedb_table="cianfhoghlaim.geospatial.<slice>_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    # --- Bonneagar (infra/stack catalog & workflows) ---
    DltDomainCoverage(
        domain="bonneagar/infra_and_workflows",
        dlt_path="dlt_sources/bonneagar",
        coco_module="cocoindex_flows.bonneagar.flows",
        ducklake_tables=(
            "cianfhoghlaim.bonneagar.infra_catalog",
            "cianfhoghlaim.bonneagar.interactive_workflows",
        ),
        lancedb_table="cianfhoghlaim.bonneagar.<slice>_chunks",
        sensitivity_tier="internal",
        status="covered",
    ),
    # --- Root API & media sources ---
    DltDomainCoverage(
        domain="root/youtube_videos",
        dlt_path="dlt_sources/youtube_videos.py",
        coco_module="cocoindex_flows.youtube_kg",
        ducklake_tables=("cianfhoghlaim.media.youtube_videos",),
        lancedb_table="video_segments",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="root/upstream_blog",
        dlt_path="dlt_sources/upstream_blog.py",
        coco_module="cocoindex_flows.local.upstream_blog_monitor",
        ducklake_tables=("cianfhoghlaim.infra.upstream_blog_posts",),
        lancedb_table="upstream_blog_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="root/ncca_sec_celt_duchas_wikipedia",
        dlt_path="dlt_sources/ncca_sec_celt_duchas_wikipedia.py",
        coco_module="cocoindex_flows.ciancheiltis.duchas",
        ducklake_tables=("cianfhoghlaim.education.ie.ncca_sec_celt_duchas",),
        lancedb_table="cianfhoghlaim.language.duchas_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="root/tg4_player_shows",
        dlt_path="dlt_sources/tg4_player_shows.py",
        coco_module="cocoindex_flows.ciancheiltis.tg4_foghlaim",
        ducklake_tables=("cianfhoghlaim.media.tg4_player_shows",),
        lancedb_table="tg4_segments",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="root/leabharlann_education_notes",
        dlt_path="dlt_sources/leabharlann_education_notes.py",
        coco_module="cocoindex_flows.local.leabharlann_corpora",
        ducklake_tables=("cianfhoghlaim.local.leabharlann_education_notes",),
        lancedb_table="leabharlann_chunks",
        sensitivity_tier="internal",
        status="covered",
    ),
    DltDomainCoverage(
        domain="root/google_ai_ecosystem_docs",
        dlt_path="dlt_sources/google_ai_ecosystem_docs.py",
        coco_module="cocoindex_flows.local.docs_skills_consolidation",
        ducklake_tables=("cianfhoghlaim.infra.google_ai_ecosystem_docs",),
        lancedb_table="docs_skills_chunks",
        sensitivity_tier="public",
        status="covered",
    ),
    DltDomainCoverage(
        domain="root/platform_policies",
        dlt_path="dlt_sources/platform_policies.py",
        coco_module="cocoindex_flows.local.platform_policy_indexing",
        ducklake_tables=(
            "cianfhoghlaim.platform_official_policies.platform_policy_documents",
            "cianfhoghlaim.platform_official_policies.platform_disclosure_matrix",
        ),
        lancedb_table="platform_policy_chunks",
        sensitivity_tier="public",
        status="covered",
        notes="Official policy, privacy, E2EE, cloud-backup, and law-enforcement guidelines across Discord, Meta, Instagram, Telegram, Signal, WhatsApp, and Apple iMessage.",
    ),
    DltDomainCoverage(
        domain="root/platform_ux_temporal_graph",
        dlt_path="dlt_sources/platform_ux_temporal_graph.py",
        coco_module="cocoindex_flows.local.platform_ux_temporal_indexing",
        ducklake_tables=(
            "cianfhoghlaim.platform_ux_temporal_graph.stock_and_arpu_regimes",
            "cianfhoghlaim.platform_ux_temporal_graph.software_update_docs",
            "cianfhoghlaim.platform_ux_temporal_graph.captive_ux_changes",
            "cianfhoghlaim.platform_ux_temporal_graph.regulatory_and_defensive_countermeasures",
            "cianfhoghlaim.platform_ux_temporal_graph.temporal_graph_nodes",
            "cianfhoghlaim.platform_ux_temporal_graph.temporal_graph_edges",
            "cianfhoghlaim.gdpr_app_takeout_self_audit.takeout_de_entrapment_summaries",
        ),
        lancedb_table="platform_ux_temporal_chunks",
        sensitivity_tier="public",
        status="covered",
        notes="Bi-temporal graph joining public stock/ARPU regimes, software-update documentation claims, captive UX dark patterns, ICD-11 6B41 trauma impacts, UK/ROI/EU countermeasures, and synthetic/zero-PII GDPR Art. 15/20 self-audit summaries across Tinder, Grindr, Snapchat, Hinge, OkCupid, Bumble, and Instagram.",
    ),
    DltDomainCoverage(
        domain="root/github_researchgate_linkedin_social",
        dlt_path="dlt_sources/github.py",
        coco_module="cocoindex_flows.local.api_indexing",
        ducklake_tables=(
            "cianfhoghlaim.external.github",
            "cianfhoghlaim.external.researchgate",
        ),
        lancedb_table="api_endpoints",
        sensitivity_tier="internal",
        status="partial",
        notes="GitHub/API endpoints indexed; LinkedIn/Instagram/Spotify/SoundCloud audio streams remain metadata-only or opt-in.",
    ),
    DltDomainCoverage(
        domain="common",
        dlt_path="dlt_sources/common",
        coco_module="cocoindex_flows._shared",
        ducklake_tables=(),
        lancedb_table="",
        sensitivity_tier="internal",
        status="excluded",
        notes="Shared DLT helper library — not an ingestion domain.",
    ),
)


def _module_exists(dotted: str) -> bool:
    rel = Path(*dotted.split("."))
    full = _REPO_ROOT / rel
    return full.with_suffix(".py").is_file() or (full / "__init__.py").is_file()


def evaluate_coverage() -> dict[str, object]:
    """Compute coverage counts and verify backing module files exist on disk."""
    entries: list[dict[str, object]] = []
    counts = {"covered": 0, "partial": 0, "missing": 0, "excluded": 0}
    missing_modules: list[str] = []

    for item in DLT_TO_COCOINDEX_COVERAGE:
        exists = _module_exists(item.coco_module)
        dlt_exists = (_REPO_ROOT / item.dlt_path).exists()
        effective_status: CoverageStatus = item.status
        if item.status != "excluded" and not exists:
            effective_status = "missing"
            missing_modules.append(item.coco_module)
        counts[effective_status] += 1
        row = asdict(item)
        row["coco_module_exists"] = exists
        row["dlt_path_exists"] = dlt_exists
        row["effective_status"] = effective_status
        entries.append(row)

    total_active = counts["covered"] + counts["partial"] + counts["missing"]
    return {
        "total_entries": len(DLT_TO_COCOINDEX_COVERAGE),
        "total_active_domains": total_active,
        "counts": counts,
        "missing_modules": missing_modules,
        "coverage_pct": round((counts["covered"] / total_active) * 100, 1) if total_active else 100.0,
        "entries": entries,
    }


def format_coverage_report(report: dict[str, object]) -> str:
    counts = report["counts"]
    lines = [
        "DLT -> CocoIndex 1.4 Sovereign Domain Coverage",
        "==============================================",
        f"Active domains: {report['total_active_domains']}  |  Covered: {counts['covered']}  |  Partial: {counts['partial']}  |  Missing: {counts['missing']}  |  Excluded: {counts['excluded']}",
        f"Full coverage:  {report['coverage_pct']}%",
        "",
    ]
    for entry in report["entries"]:  # type: ignore[union-attr]
        tag = str(entry["effective_status"]).upper()
        mod_mark = "ok" if entry["coco_module_exists"] else "MISSING"
        lines.append(
            f"  [{tag:8}] {entry['domain']:42} -> {entry['coco_module']} ({mod_mark}, tier={entry['sensitivity_tier']})"
        )
    if report["missing_modules"]:
        lines.append("")
        lines.append("Missing CocoIndex modules:")
        for mod in report["missing_modules"]:  # type: ignore[union-attr]
            lines.append(f"  - {mod}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    report = evaluate_coverage()
    if "--json" in args:
        print(json.dumps(report, indent=2))
    else:
        print(format_coverage_report(report))
    return 1 if report["missing_modules"] else 0


__all__ = [
    "DLT_TO_COCOINDEX_COVERAGE",
    "CoverageStatus",
    "DltDomainCoverage",
    "evaluate_coverage",
    "format_coverage_report",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())
