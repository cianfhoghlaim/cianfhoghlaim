"""cianfhoghlaim-dlt — CLI for the DLT ingestion sources + destination factory.

Usage:
    uv run cianfhoghlaim-dlt --help
    uv run cianfhoghlaim-dlt run-pipeline --target dev --source logainm_placenames
    uv run cianfhoghlaim-dlt list-sources
"""
from __future__ import annotations

import argparse
import importlib
import sys
from collections.abc import Callable
from typing import Any

# Canonical DLT sources exposed by `dlt_sources` (source_name -> module:callable).
DLT_SOURCE_REGISTRY: dict[str, str] = {
    "logainm_placenames": "dlt_sources.lexicographic.logainm:logainm_source",
    "tearma_terminology": "dlt_sources.lexicographic.tearma:tearma_source",
    "ainm_biographies": "dlt_sources.lexicographic.ainm:ainm_source",
    "gaois_combined": "dlt_sources.lexicographic.gaois_combined:gaois_combined_source",
    "duchas_folklore": "dlt_sources.lexicographic.duchas:duchas_source",
    "duchas_images": "dlt_sources.cultural_heritage.duchas_corpus:duchas_images_source",
    "canuint_pronunciation": "dlt_sources.lexicographic.canuint:canuint_source",
    "canuint_audio_download": "dlt_sources.lexicographic.canuint_audio:canuint_audio_source",
    "universal_dependencies": "dlt_sources.lexicographic.universal_dependencies:ud_source",
    "author_archive_uog": "dlt_sources.raw_files.uog_personal_archive:uog_personal_archive_source",
    "author_archive_gemini": "dlt_sources.raw_files.gemini_corpus_source:gemini_corpus_source",
    "author_archive_takeout": "dlt_sources.raw_files.google_takeout:google_takeout_source",
    "leabharlann_books": "dlt_sources.raw_files.leabharlann_books:leabharlann_books_source",
    "leabharlann_zotero": "dlt_sources.raw_files.zotero_library:zotero_source",
    "leabharlann_takeout": "dlt_sources.raw_files.google_takeout:google_takeout_source",
    "leabharlann_email_inbox": "dlt_sources.raw_files.email_inbox:email_inbox_source",
    "upstream_blog_post": "dlt_sources.api_sources.upstream_blog:upstream_blog_source",
    "instagram_export": "dlt_sources.api_sources.instagram_export:instagram_export_source",
    "linkedin_profiles": "dlt_sources.api_sources.linkedin_profiles:linkedin_profiles_source",
    "github_repos": "dlt_sources.api_sources.github_repos:github_repos_source",
    "spotify_api": "dlt_sources.api_sources.spotify_api:spotify_source",
    "soundcloud_scraper": "dlt_sources.api_sources.soundcloud_scraper:soundcloud_source",
    "youtube_videos": "dlt_sources.api_sources.youtube_videos:youtube_source",
    "tg4_player_shows": "dlt_sources.api_sources.tg4_player_shows:tg4_player_source",
    "foghlaim_lessons": "dlt_sources.api_sources.foghlaim_lessons:foghlaim_lessons_source",
}

DLT_SOURCES: tuple[str, ...] = tuple(DLT_SOURCE_REGISTRY.keys())

_TARGET_DESTINATION_MAP: dict[str, str] = {
    "dev": "local",
    "staging": "motherduck",
    "prod": "bonneagar",
}


def resolve_source_callable(source_name: str) -> Callable[..., Any]:
    """Dynamically import and return the registered `@dlt.source` callable."""
    spec = DLT_SOURCE_REGISTRY.get(source_name)
    if not spec:
        raise ValueError(
            f"Unknown DLT source {source_name!r}. Available: {', '.join(DLT_SOURCES)}"
        )
    module_path, attr_name = spec.split(":", 1)
    mod = importlib.import_module(module_path)
    fn = getattr(mod, attr_name, None)
    if fn is None or not callable(fn):
        raise ImportError(
            f"Registered source {source_name!r} resolved module {module_path!r} "
            f"without callable {attr_name!r}"
        )
    return fn


def run_registered_pipeline(
    source_name: str,
    target: str = "dev",
    *,
    dry_run: bool = False,
) -> int:
    """Dynamically import and run a registered DLT source against `target`."""
    import dlt

    source_fn = resolve_source_callable(source_name)
    dest_choice = _TARGET_DESTINATION_MAP.get(target, "local")

    if dry_run:
        print(
            f"[cianfhoghlaim-dlt] dry-run ok: source={source_name} "
            f"callable={source_fn.__module__}.{source_fn.__name__} target={target} ({dest_choice})"
        )
        return 0

    try:
        from dlt_sources.lakehouse.destinations import get_destination

        destination = get_destination(dest_choice)
    except Exception:
        destination = "duckdb"

    pipeline = dlt.pipeline(
        pipeline_name=f"cianfhoghlaim_{source_name}",
        destination=destination,
        dataset_name=source_name,
    )
    load_info = pipeline.run(source_fn())
    print(f"[cianfhoghlaim-dlt] completed {source_name}: {load_info}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cianfhoghlaim-dlt",
        description=(
            "DLT CLI. Manages the 30+ dlt sources (Ireland + UK + Celtic + leabharlann + "
            "official-media + croilar streams) and the 3-target destination factory "
            "(DEV = local DuckDB; STAGING = MotherDuck BYOB; PROD = Garage S3 + Lakekeeper)."
        ),
    )
    sub = parser.add_subparsers(dest="cmd")

    p_run = sub.add_parser("run-pipeline", help="Run a DLT pipeline against a target")
    p_run.add_argument("--target", choices=("dev", "staging", "prod"), default="dev")
    p_run.add_argument("--source", help="Source name to run (default: all)")
    p_run.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate source import without executing the pipeline",
    )

    sub.add_parser("list-sources", help="List all DLT sources")

    args = parser.parse_args(argv)

    if args.cmd == "run-pipeline":
        sources_to_run = [args.source] if args.source else list(DLT_SOURCES)
        exit_code = 0
        for src_name in sources_to_run:
            try:
                run_registered_pipeline(src_name, target=args.target, dry_run=args.dry_run)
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
