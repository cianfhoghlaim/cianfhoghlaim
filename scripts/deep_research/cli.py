#!/usr/bin/env python3
"""Unified CLI for Cianfhoghlaim Gemini Deep Research → Lakehouse, Case Studies & Plan Compiler.

Subcommands:
  ingest               Ingest `.docx`/`.pdf`/`.md` exports + Google AI ecosystem docs into DuckDB/DuckLake, LanceDB, and graph edges
  compile-plan         Compile reconciled Antigravity `/plan` + OpenSpec drafts (and Context Briefs for context-only docs)
  search               Hybrid FTS/SQL search over `deep_research_chunks` in LanceDB
  hydrate-politics     Hydrate the 5-nation 14-party leadership, official portal & ad-free Instagram media timeline
  hydrate-case-studies Hydrate all 7 Deep Research case-study pipelines into DuckDB/DuckLake
  run-api              Trigger a programmatic Gemini Interactions API (`deep-research-preview-04-2026`) run
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _cmd_ingest(args: argparse.Namespace) -> int:
    import dlt

    from agents.meaisinfhoghlaim.firecrawl_mcp.memory.deep_research_graph_sync import (
        sync_deep_research_graph_and_temporal,
    )
    from cocoindex_flows.corpus.deep_research_flow import (
        index_deep_research_from_duckdb,
    )
    from dlt_sources.api_sources.google_ai_ecosystem_docs import (
        google_ai_ecosystem_docs_source,
    )
    from dlt_sources.raw_files.gemini_deep_research import (
        DEFAULT_DEEP_RESEARCH_DUCKDB,
        DEFAULT_STEDDING_DEEP_RESEARCH_PATH,
        run_deep_research_ingestion,
    )

    base_path = Path(args.source_dir or DEFAULT_STEDDING_DEEP_RESEARCH_PATH)
    db_path = Path(args.duckdb or DEFAULT_DEEP_RESEARCH_DUCKDB)

    ingest_res = run_deep_research_ingestion(
        base_path=base_path,
        duckdb_path=db_path,
        max_files=args.max_files,
    )

    # Also hydrate official Google AI ecosystem docs into the same lakehouse DB
    docs_pipeline = dlt.pipeline(
        pipeline_name="cianfhoghlaim_google_ai_docs",
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="google_ai_docs",
    )
    docs_pipeline.run(google_ai_ecosystem_docs_source())

    lance_res = index_deep_research_from_duckdb(
        duckdb_path=db_path,
        use_embeddings=args.embed,
    )
    graph_res = sync_deep_research_graph_and_temporal(
        duckdb_path=db_path,
        push_live_graphiti=args.live_graphiti,
    )

    print(
        json.dumps(
            {
                "ingestion": ingest_res["counts"],
                "lancedb": lance_res,
                "graph_and_temporal": graph_res,
                "duckdb_path": str(db_path),
            },
            indent=2,
        )
    )
    return 0


def _cmd_compile_plan(args: argparse.Namespace) -> int:
    from cianfhoghlaim.dlt_common.plan_compiler import (
        DEFAULT_COMPILED_PLANS_DIR,
        compile_plans_from_duckdb,
    )
    from dlt_sources.raw_files.gemini_deep_research import DEFAULT_DEEP_RESEARCH_DUCKDB

    results = compile_plans_from_duckdb(
        duckdb_path=Path(args.duckdb or DEFAULT_DEEP_RESEARCH_DUCKDB),
        output_dir=Path(args.output_dir or DEFAULT_COMPILED_PLANS_DIR),
        only_slug=args.slug,
        include_context_only=not args.actionable_only,
    )
    print(json.dumps({"compiled_count": len(results), "plans": results}, indent=2))
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    import lancedb

    lance_dir = REPO_ROOT / "stedding" / "lakehouse" / "lancedb"
    db = lancedb.connect(str(lance_dir))
    tbl = db.open_table("deep_research_chunks")
    hits = tbl.search(args.query, query_type="fts").limit(args.limit).to_list()
    out = [
        {
            "file_name": h.get("file_name"),
            "primary_quadrant": h.get("primary_quadrant"),
            "research_intent": h.get("research_intent"),
            "heading_path": h.get("heading_path"),
            "snippet": (h.get("text") or "")[:240],
        }
        for h in hits
    ]
    print(json.dumps(out, indent=2))
    return 0


def _cmd_hydrate_politics(args: argparse.Namespace) -> int:
    from sruth.cianchosaint.dlt_sources.cianchosaint.politicians.british_isles_party_hydrator import (
        run_political_timeline_hydration,
    )

    party_list = [p.strip() for p in args.party.split(",") if p.strip()]
    res = run_political_timeline_hydration(party_ids=party_list)
    print(json.dumps(res, indent=2))
    return 0


def _cmd_hydrate_case_studies(args: argparse.Namespace) -> int:
    import dlt
    import duckdb

    from dlt_sources.api_sources.music_screenshot_isrc_pipeline import (
        music_screenshot_isrc_source,
    )
    from dlt_sources.british_isles.northern_ireland.education.ni_full_lifecycle_sources import (
        ni_full_lifecycle_education_source,
    )
    from dlt_sources.tuatha_media_intel.curriculum_media_bridge import (
        tuatha_curriculum_media_bridge_source,
    )
    from sruth.cianchosaint.dlt_sources.cianchosaint.bipp_v2.reform_uk_accountability import (
        reform_uk_accountability_source,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.multi_jurisdiction_road_ontology import (
        hmgcc_road_forensics_ontology_source,
    )
    from sruth.cianchosaint.dlt_sources.road_safety.psni_all_island_road_harm import (
        psni_all_island_road_harm_source,
    )
    from sruth.ciandlithe.dlt_sources.transnational_political_corpus import (
        leabharlann_transnational_politics_source,
    )

    db_path = Path(args.duckdb or (REPO_ROOT / "stedding" / "lakehouse" / "case_studies.duckdb"))
    db_path.parent.mkdir(parents=True, exist_ok=True)
    dest = dlt.destinations.duckdb(str(db_path))

    jobs: list[tuple[str, Any]] = [
        ("psni_road_harm", psni_all_island_road_harm_source()),
        ("hmgcc_forensics", hmgcc_road_forensics_ontology_source()),
        ("ni_education", ni_full_lifecycle_education_source()),
        ("tuatha_media", tuatha_curriculum_media_bridge_source()),
        ("music_isrc", music_screenshot_isrc_source()),
        ("leabharlann_politics", leabharlann_transnational_politics_source()),
        ("reform_uk_bipp", reform_uk_accountability_source()),
    ]
    summary: dict[str, Any] = {}
    for dataset_name, source in jobs:
        pipe = dlt.pipeline(
            pipeline_name=f"case_study_{dataset_name}",
            destination=dest,
            dataset_name=dataset_name,
        )
        pipe.run(source)
        with duckdb.connect(str(db_path), read_only=True) as con:
            tables = con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = ? AND table_name NOT LIKE '_dlt_%'",
                [dataset_name],
            ).fetchall()
            summary[dataset_name] = {
                t[0]: con.execute(f"SELECT COUNT(*) FROM {dataset_name}.{t[0]}").fetchone()[0]
                for t in tables
            }

    print(json.dumps({"duckdb_path": str(db_path), "case_studies": summary}, indent=2))
    return 0


def _cmd_run_api(args: argparse.Namespace) -> int:
    from cianfhoghlaim.model_registry.google_ai_primitives import (
        InteractionsDeepResearchClient,
    )

    client = InteractionsDeepResearchClient()
    out_path = Path(args.output) if args.output else None
    res = client.run(args.prompt, output_path=out_path, dry_run=args.dry_run)
    print(json.dumps(res.__dict__, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cianfhoghlaim Deep Research → Lakehouse CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ing = sub.add_parser("ingest", help="Ingest Deep Research exports + Google AI docs")
    p_ing.add_argument("--source-dir", default=None)
    p_ing.add_argument("--duckdb", default=None)
    p_ing.add_argument("--max-files", type=int, default=None)
    p_ing.add_argument("--embed", action="store_true", help="Compute EmbeddingGemma-2 dense vectors")
    p_ing.add_argument("--live-graphiti", action="store_true")
    p_ing.set_defaults(func=_cmd_ingest)

    p_plan = sub.add_parser("compile-plan", help="Compile Antigravity /plan & OpenSpec drafts")
    p_plan.add_argument("--duckdb", default=None)
    p_plan.add_argument("--output-dir", default=None)
    p_plan.add_argument("--slug", default=None)
    p_plan.add_argument("--actionable-only", action="store_true")
    p_plan.set_defaults(func=_cmd_compile_plan)

    p_search = sub.add_parser("search", help="Search indexed Deep Research chunks in LanceDB")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=5)
    p_search.set_defaults(func=_cmd_search)

    p_pol = sub.add_parser("hydrate-politics", help="Hydrate 5-nation 14-party political timeline")
    p_pol.add_argument("--party", default="all-14")
    p_pol.set_defaults(func=_cmd_hydrate_politics)

    p_cs = sub.add_parser("hydrate-case-studies", help="Hydrate all 7 Deep Research case studies")
    p_cs.add_argument("--duckdb", default=None)
    p_cs.set_defaults(func=_cmd_hydrate_case_studies)

    p_api = sub.add_parser("run-api", help="Run Gemini Interactions API Deep Research agent")
    p_api.add_argument("--prompt", required=True)
    p_api.add_argument("--output", default=None)
    p_api.add_argument("--dry-run", action="store_true")
    p_api.set_defaults(func=_cmd_run_api)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
