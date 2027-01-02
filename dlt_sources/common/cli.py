"""cianfhoghlaim-dlt — Canonical CLI for curated DLT ingestion sources & pipelines.

Usage:
    uv run python -m dlt_sources.cli list-sources
    uv run python -m dlt_sources.cli run-pipeline --source logainm_placenames --dry-run
    USE_LOCAL_SCRAPES=true uv run python -m dlt_sources.cli run-pipeline --source ie_education_pipeline --limit 5
"""
from __future__ import annotations

import argparse
import importlib
import sys
from collections.abc import Callable
from typing import Any

# Canonical curated DLT sources & jurisdiction pipelines (`source_name -> module:attr`).
DLT_SOURCE_REGISTRY: dict[str, str] = {
    # Flagship British Isles BIEP v3 Jurisdiction Pipelines (8 subnations)
    "ie_education_pipeline": "dlt_sources.british_isles.republic_of_ireland.education.ireland_jurisdiction_pipeline:ie_education_pipeline",
    "eng_education_pipeline": "dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.england.education.england_jurisdiction_pipeline:eng_education_pipeline",
    "sct_education_pipeline": "dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.scotland.education.scotland_jurisdiction_pipeline:sct_education_pipeline",
    "wls_education_pipeline": "dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.wales.education.wales_jurisdiction_pipeline:wls_education_pipeline",
    "ni_education_pipeline": "dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.northern_ireland_jurisdiction_pipeline:ni_education_pipeline",
    "im_education_pipeline": "dlt_sources.british_isles.crown_dependencies.isle_of_man.education.isle_of_man_jurisdiction_pipeline:im_education_pipeline",
    "je_education_pipeline": "dlt_sources.british_isles.crown_dependencies.jersey.education.jersey_jurisdiction_pipeline:je_education_pipeline",
    "gg_education_pipeline": "dlt_sources.british_isles.crown_dependencies.guernsey.education.guernsey_jurisdiction_pipeline:gg_education_pipeline",
    # Flagship ROI LC6, gov.ie Circulars, Ensemble & Tertiary (UoG / NUI / BI)
    "gov_ie_circulars": "dlt_sources.british_isles.republic_of_ireland.education.gov_ie_circulars:gov_ie_circulars_source",
    "lcga_exam_papers": "dlt_sources.british_isles.republic_of_ireland.education.lcga_exam_papers:lcga_exam_papers_source",
    "leaving_cert_lc6": "dlt_sources.local.leaving_cert_source:leaving_cert_source",
    "biep_4_path_ensemble": "dlt_sources.british_isles._cross.biep_4_path_ensemble_runner:biep_ensemble_manifest_source",
    "uog_deep": "dlt_sources.british_isles.republic_of_ireland.education.university_of_galway_deep:university_of_galway_deep_source",
    "uog_exam_papers": "dlt_sources.british_isles.republic_of_ireland.education.university.exam_papers.uog_exam_papers_source:uog_exam_papers_source",
    "uog_official_docs": "dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.uog_official_docs_source:uog_official_docs_source",
    "nui_federation": "dlt_sources.british_isles.republic_of_ireland.education.university.official_docs.nui_federation_source:nui_federation_source",
    "british_isles_tertiary_qub": "dlt_sources.british_isles.british_isles_tertiary_factory:bitertiary_qub_source",
    # Lexicographic, Vernaculars, Cultural Heritage & Language Models
    "logainm_placenames": "dlt_sources.ciancheiltis.logainm:logainm_source",
    "tearma_terminology": "dlt_sources.ciancheiltis.tearma:tearma_source",
    "ainm_biographies": "dlt_sources.ciancheiltis.ainm:ainm_source",
    "gaois_combined": "dlt_sources.ciancheiltis.gaois_combined:gaois_combined_source",
    "duchas_folklore": "dlt_sources.ciancheiltis.duchas:duchas_source",
    "canuint_pronunciation": "dlt_sources.ciancheiltis.canuint:canuint_source",
    "canuint_audio_download": "dlt_sources.ciancheiltis.canuint_audio:canuint_audio_source",
    "bilingual_alignment": "dlt_sources.ciancheiltis.bilingual_alignment:bilingual_alignment_source",
    "welsh_vernacular": "dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.wales.education.welsh_vernacular:welsh_vernacular_source",
    "scottish_gaelic_vernacular": "dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.scotland.education.scottish_gaelic_vernacular:scottish_gaelic_vernacular_source",
    "manx_vernacular": "dlt_sources.british_isles.crown_dependencies.isle_of_man.education.manx_vernacular:manx_vernacular_source",
    "jersey_french_vernacular": "dlt_sources.british_isles.crown_dependencies.jersey.education.jersey_french_vernacular:jersey_french_vernacular_source",
    "guernsey_french_vernacular": "dlt_sources.british_isles.crown_dependencies.guernsey.education.guernsey_french_vernacular:guernsey_french_vernacular_source",
    "ulster_scots_vernacular": "dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.ulster_scots_vernacular:ulster_scots_vernacular_source",
    "breton_vernacular": "dlt_sources.ciancheiltis.breton_vernacular:breton_vernacular_source",
    "cornish_vernacular": "dlt_sources.ciancheiltis.cornish_vernacular:cornish_vernacular_source",
    "clarin_uk": "dlt_sources.ciancheiltis.clarin_uk:clarin_uk_source",
    "duchas_images": "dlt_sources.ciancheiltis.duchas_corpus:duchas_images_source",
    "celtic_mythology": "dlt_sources.ciancheiltis.celtic_mythology:celtic_mythology_source",
    "cultural_heritage_ie": "dlt_sources.cultural_heritage.heritage:ie_culture_heritage_source",
    "hidden_heritages": "dlt_sources.ciancheiltis.hidden_heritages:hidden_heritages_source",
    "universal_dependencies": "dlt_sources.ciancheiltis.universal_dependencies:ud_source",
    # Raw Files, External Drives & Leabharlann Personal Archive
    "raw_external_drives": "dlt_sources.local.external_drives:external_drives_source",
    "author_archive_uog": "dlt_sources.local.uog_personal_archive:uog_personal_archive_source",
    "author_archive_gemini": "dlt_sources.local.gemini_corpus_source:gemini_corpus_source",
    "author_archive_takeout": "dlt_sources.local.google_takeout:google_takeout_source",
    "leabharlann_books": "dlt_sources.local.leabharlann_books:leabharlann_books_source",
    "leabharlann_zotero": "dlt_sources.local.zotero:zotero_source",
    "leabharlann_takeout": "dlt_sources.local.takeout_v1:takeout_v1_source",
    "leabharlann_email_inbox": "dlt_sources.local.email_inbox:email_inbox_source",
    "leabharlann_education_notes": "dlt_sources.leabharlann_education_notes:leabharlann_education_notes",
    "academic_context_source": "dlt_sources.local.academic_context_source:academic_context_source",
    "dev_pedagogy": "dlt_sources.local.dev_pedagogy_source:dev_pedagogy_source",
    # Official Media, API Sources, Platform Policies, Portfolio, Crypteolas, Media-Intel & Geospatial
    "upstream_blog_post": "dlt_sources.upstream_blog:upstream_blog_source",
    "platform_official_policies": "dlt_sources.platform_policies:platform_official_policies_source",
    "platform_ux_temporal_graph": "dlt_sources.platform_ux_temporal_graph:platform_ux_temporal_graph_source",
    "gdpr_app_takeout_self_audit": "dlt_sources.gdpr_app_takeout_self_audit:gdpr_app_takeout_self_audit_source",
    "instagram_export": "dlt_sources.instagram_export:instagram_export_source",
    "instagram_profile_case_study": "dlt_sources.instagram_profile_case_study:instagram_profile_case_study_source",
    "unified_party_evidence": "dlt_sources.british_isles.unified_party_evidence:unified_party_evidence_source",
    "liverpool_2027_elections": "dlt_sources.british_isles.elections.liverpool_2027_source:liverpool_2027_elections_source",
    "ni_2027_eoni_elections": "dlt_sources.british_isles.elections.ni_2027_eoni_source:ni_2027_eoni_elections_source",
    "british_isles_in_depth_parties": "dlt_sources.british_isles.in_depth_party_datasets:british_isles_in_depth_parties_source",
    "linkedin_profiles": "dlt_sources.linkedin:linkedin_profiles_source",
    "researchgate_profiles": "dlt_sources.researchgate:researchgate_profiles_source",
    "github_repos": "dlt_sources.github:github_repos_source",
    "spotify_api": "dlt_sources.spotify:spotify_source",
    "soundcloud_scraper": "dlt_sources.soundcloud:soundcloud_source",
    "youtube_videos": "dlt_sources.youtube_videos:youtube_videos_source",
    "tg4_player_shows": "dlt_sources.tg4_player_shows:tg4_player_shows_source",
    "foghlaim_lessons": "dlt_sources.foghlaim_lessons:foghlaim_lessons_source",
    "portfolio_cv": "dlt_sources.portfolio.cv.cv:cv_pdf_source",
    "portfolio_split_credentials": "dlt_sources.portfolio.cv.split_credentials:croilar_split_credentials_source",
    "portfolio_artwork": "dlt_sources.portfolio.artwork.artwork:artwork_source",
    "portfolio_labels": "dlt_sources.portfolio.labels.labels_scraper:label_source",
    "crypteolas_defillama": "dlt_sources.crypteolas.defi.defillama:defillama_source",
    "crypteolas_subgraphs": "dlt_sources.crypteolas.defi.subgraphs:the_graph_source",
    "media_intel": "dlt_sources.media_intel.cross_media_source:media_intel_source",
    "tuatha_curriculum_media_bridge": "dlt_sources.tuatha.curriculum_media_bridge:tuatha_curriculum_media_bridge_source",
    "nisra_soa_boundaries": "dlt_sources.geospatial.boundaries.soa_northern_ireland:nisra_soa_boundaries_source",
}

DLT_SOURCES: tuple[str, ...] = tuple(DLT_SOURCE_REGISTRY.keys())

_TARGET_DESTINATION_MAP: dict[str, str] = {
    "dev": "local",
    "staging": "motherduck",
    "prod": "bonneagar",
}


def resolve_source_callable(source_name: str) -> Callable[..., Any]:
    """Dynamically import and return the registered `@dlt.source` callable (or `.build_source` for `JurisdictionPipelineBase`)."""
    spec = DLT_SOURCE_REGISTRY.get(source_name)
    if not spec:
        raise ValueError(
            f"Unknown DLT source {source_name!r}. Available: {', '.join(DLT_SOURCES)}"
        )
    module_path, attr_name = spec.split(":", 1)
    mod = importlib.import_module(module_path)
    target = getattr(mod, attr_name, None)
    if target is None:
        raise ImportError(
            f"Registered source {source_name!r} resolved module {module_path!r} "
            f"without attribute {attr_name!r}"
        )
    if callable(target):
        return target
    build_source = getattr(target, "build_source", None)
    if callable(build_source):
        return build_source
    raise ImportError(
        f"Registered source {source_name!r} resolved {module_path}:{attr_name} "
        f"which is neither callable nor exposes `.build_source()`"
    )


def run_registered_pipeline(
    source_name: str,
    target: str = "dev",
    *,
    dry_run: bool = False,
    limit: int | None = None,
) -> int:
    """Dynamically import and run a registered DLT source against `target`."""
    import dlt

    source_fn = resolve_source_callable(source_name)
    dest_choice = _TARGET_DESTINATION_MAP.get(target, "local")

    if dry_run:
        qualname = getattr(source_fn, "__qualname__", getattr(source_fn, "__name__", str(source_fn)))
        modname = getattr(source_fn, "__module__", "")
        print(
            f"[cianfhoghlaim-dlt] dry-run ok: source={source_name} "
            f"callable={modname}.{qualname} target={target} ({dest_choice})"
        )
        return 0

    try:
        from ..lakehouse.destinations import get_destination

        destination = get_destination(dest_choice)
    except Exception:
        destination = "duckdb"

    source_obj = source_fn()
    # Some factory functions (e.g. bitertiary_qub_source) return a @dlt.source callable
    if callable(source_obj) and not hasattr(source_obj, "resources"):
        source_obj = source_obj()
    if limit is not None and hasattr(source_obj, "add_limit"):
        source_obj = source_obj.add_limit(limit)

    pipeline = dlt.pipeline(
        pipeline_name=f"cianfhoghlaim_{source_name}",
        destination=destination,
        dataset_name=source_name,
    )
    load_info = pipeline.run(source_obj)
    print(f"[cianfhoghlaim-dlt] completed {source_name}: {load_info}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cianfhoghlaim-dlt",
        description=(
            "Cianfhoghlaim DLT CLI — manages the 67 curated DLT sources across "
            "British Isles BIEP v3, Celtic lexicographic/vernacular/cultural heritage, "
            "raw files/external drives, official media, portfolio, and media-intel."
        ),
    )
    sub = parser.add_subparsers(dest="cmd")

    p_run = sub.add_parser("run-pipeline", help="Run a curated DLT pipeline against a target")
    p_run.add_argument("--target", choices=("dev", "staging", "prod"), default="dev")
    p_run.add_argument("positional_source", nargs="?", help="Optional positional source name")
    p_run.add_argument("--source", help="Source name to run (default: all)")
    p_run.add_argument("--limit", type=int, default=None, help="Optional row limit via .add_limit(N)")
    p_run.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate source import & callable resolution without executing the load",
    )

    sub.add_parser("list-sources", help="List all registered DLT sources")

    args = parser.parse_args(argv)

    if args.cmd == "run-pipeline":
        chosen = args.source or args.positional_source
        sources_to_run = [chosen] if chosen else list(DLT_SOURCES)
        exit_code = 0
        for src_name in sources_to_run:
            try:
                run_registered_pipeline(
                    src_name,
                    target=args.target,
                    dry_run=args.dry_run,
                    limit=args.limit,
                )
            except Exception as exc:
                print(
                    f"[cianfhoghlaim-dlt] ERROR running {src_name}: {exc}",
                    file=sys.stderr,
                )
                exit_code = 1
        return exit_code

    if args.cmd == "list-sources":
        for src in DLT_SOURCES:
            print(src)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
