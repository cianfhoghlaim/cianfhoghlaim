#!/usr/bin/env python3
"""Unified CLI for Cianfhoghlaim Gemini Deep Research → Lakehouse, Case Studies & Plan Compiler.

Subcommands:
  sync-gdrive          Incrementally sync Google Docs from Google Drive -> stedding/deep_research/gdrive_exports/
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
    from cocoindex_flows.local.deep_research import (
        index_deep_research_from_duckdb,
    )
    from dlt_sources.google_ai_ecosystem_docs import (
        google_ai_ecosystem_docs_source,
    )
    from dlt_sources.local.gemini_deep_research import (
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
        write_mode="overwrite" if getattr(args, "rebuild_lance", False) else "upsert",
    )
    graph_res = sync_deep_research_graph_and_temporal(
        duckdb_path=db_path,
        push_live_graphiti=args.live_graphiti,
        push_live_cognee=getattr(args, "live_cognee", False),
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
    from dlt_sources.local.gemini_deep_research import DEFAULT_DEEP_RESEARCH_DUCKDB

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

    from dlt_sources.music_screenshot_isrc_pipeline import (
        music_screenshot_isrc_source,
    )
    from dlt_sources.gdpr_app_takeout_self_audit import (
        gdpr_app_takeout_self_audit_source,
    )
    from dlt_sources.platform_ux_temporal_graph import (
        platform_ux_temporal_graph_source,
    )
    from dlt_sources.british_isles.united_kingdom_of_great_britain_and_northern_ireland.northern_ireland.education.ni_full_lifecycle_sources import (
        ni_full_lifecycle_education_source,
    )
    from dlt_sources.tuatha.curriculum_media_bridge import (
        tuatha_curriculum_media_bridge_source,
    )
    from sruth.cianchosaint.dlt_sources.cianchosaint.bipp_v2.reform_uk_accountability import (
        reform_uk_accountability_source,
    )
    from sruth.cianchosaint.dlt_sources.hardware_forensics.hmgcc_counterfeit_phone_ontology import (
        hmgcc_counterfeit_phone_ontology_source,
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
        ("hmgcc_counterfeit_phone", hmgcc_counterfeit_phone_ontology_source()),
        ("ni_education", ni_full_lifecycle_education_source()),
        ("tuatha_media", tuatha_curriculum_media_bridge_source()),
        ("music_isrc", music_screenshot_isrc_source()),
        ("leabharlann_politics", leabharlann_transnational_politics_source()),
        ("reform_uk_bipp", reform_uk_accountability_source()),
        ("platform_ux_temporal_graph", platform_ux_temporal_graph_source()),
        ("gdpr_takeout_self_audit", gdpr_app_takeout_self_audit_source()),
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


def _cmd_auth_doctor(_args: argparse.Namespace) -> int:
    from scripts.deep_research.auth_doctor import run_auth_doctor

    report = run_auth_doctor()
    print(json.dumps(report.to_dict(), indent=2))
    return 0 if report.overall_status != "action_required" else 1


def _cmd_ground_context(args: argparse.Namespace) -> int:
    from agents.antigravity_sdk.deep_research_context import (
        build_grounded_antigravity_prompt,
        load_deep_research_context,
    )

    packet = load_deep_research_context(
        args.doc_url or args.doc_id,
        query=args.query,
        limit=args.limit,
    )
    payload: dict[str, Any] = {"context_packet": packet.to_dict()}
    if args.task:
        payload["grounded_prompt"] = build_grounded_antigravity_prompt(packet, args.task)
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_sync_gdrive(args: argparse.Namespace) -> int:
    from scripts.deep_research.gdrive_sync import (
        DEFAULT_FOLDER_ID,
        DEFAULT_FOLDER_NAME,
        DEFAULT_OUTPUT_DIR,
        sync_gdrive_deep_research,
    )

    out_dir = Path(args.output_dir) if args.output_dir else DEFAULT_OUTPUT_DIR
    res = sync_gdrive_deep_research(
        output_dir=out_dir,
        folder_name=args.folder or DEFAULT_FOLDER_NAME,
        folder_id=args.folder_id or DEFAULT_FOLDER_ID,
        doc_urls=args.doc_url or None,
        scan_root=args.scan_root,
        from_local_stubs=args.from_local_stubs,
        export_format=args.format,
        only_deep_research=args.only_deep_research,
        max_files=args.max_files,
        force=args.force,
        dry_run=args.dry_run,
        transport=args.transport,
    )
    payload: dict[str, Any] = {"sync": res.to_dict()}

    should_chain = not args.dry_run and (
        res.exported_count > 0 or (bool(args.doc_url) and res.failed_count == 0)
    )
    if args.then_ingest and should_chain:
        ingest_args = argparse.Namespace(
            source_dir=None,
            duckdb=None,
            max_files=None,
            embed=args.embed,
            live_graphiti=False,
        )
        _cmd_ingest(ingest_args)
        payload["chained_ingest"] = True

    if args.then_compile_plan and should_chain:
        plan_args = argparse.Namespace(
            duckdb=None,
            output_dir=None,
            slug=None,
            actionable_only=False,
        )
        _cmd_compile_plan(plan_args)
        payload["chained_compile_plan"] = True

    print(json.dumps(payload, indent=2))
    return 0 if res.failed_count == 0 else 1


def _cmd_generate_prompts(args: argparse.Namespace) -> int:
    from scripts.deep_research.recursive_prompt_generator import (
        generate_recursive_prompts,
    )

    results = generate_recursive_prompts(
        max_prompts=args.max_prompts,
        execution_tier=args.tier,
        write_files=args.write,
    )
    print(json.dumps({"generated_count": len(results), "proposals": results}, indent=2))
    return 0


def _cmd_dispatch_iac(args: argparse.Namespace) -> int:
    from scripts.deep_research.dispatch_registry import (
        compute_budget_summary,
        open_registry_con,
        record_dispatch,
        should_dispatch,
    )
    from scripts.deep_research.iac_queue import (
        DEFAULT_PROMPTS_DIR,
        iter_prompt_files,
        verify_prompt_file,
    )

    prompts_dir = Path(args.prompts_dir or DEFAULT_PROMPTS_DIR)
    con = open_registry_con()
    queued: list[dict[str, Any]] = []
    skipped: list[str] = []
    try:
        budget = compute_budget_summary(con)
        for path in iter_prompt_files(prompts_dir):
            info = verify_prompt_file(path)
            if not should_dispatch(con, prompt_sha256=info["prompt_sha256"], ttl_days=args.ttl_days):
                skipped.append(info["prompt_id"])
                continue
            raw_text = path.read_text(encoding="utf-8")
            tier = "tier2_interactions_api" if "execution_tier: tier2_interactions_api" in raw_text else "tier1_web_ultra"
            if tier in budget.get("over_budget_tiers", []):
                skipped.append(f"{info['prompt_id']}(over_budget:{tier})")
                continue
            if not args.dry_run:
                record_dispatch(
                    con,
                    prompt_id=info["prompt_id"],
                    prompt_sha256=info["prompt_sha256"],
                    target_surface=info["target_surface"],
                    tier=tier,
                    status="queued",
                    ttl_days=args.ttl_days,
                )
            queued.append(
                {
                    "prompt_id": info["prompt_id"],
                    "tier": tier,
                    "file": info["file"],
                    "target_surface": info["target_surface"],
                }
            )
    finally:
        con.close()

    if not args.dry_run and queued:
        qpath = REPO_ROOT / "stedding" / "deep_research" / "tier1_hitl_queue.json"
        qpath.parent.mkdir(parents=True, exist_ok=True)
        qpath.write_text(json.dumps(queued, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {"dry_run": args.dry_run, "queued": queued, "skipped": skipped},
            indent=2,
        )
    )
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

    p_auth = sub.add_parser(
        "auth-doctor",
        help="Verify all 3 Google-first credential tiers (gdrive/gdocs plugin, headless OAuth/Infisical, Gemini/ADK/Antigravity)",
    )
    p_auth.set_defaults(func=_cmd_auth_doctor)

    p_ctx = sub.add_parser(
        "ground-context",
        help="Build a grounded Antigravity SDK context packet from the hydrated lakehouse for a Google Doc",
    )
    p_ctx.add_argument("--doc-url", default=None, help="Google Docs URL")
    p_ctx.add_argument("--doc-id", default=None, help="Google Doc ID")
    p_ctx.add_argument("--query", default=None, help="Optional LanceDB FTS query to focus snippets")
    p_ctx.add_argument("--task", default=None, help="Optional coding task prompt to wrap with grounded context")
    p_ctx.add_argument("--limit", type=int, default=5)
    p_ctx.set_defaults(func=_cmd_ground_context)

    p_sync = sub.add_parser(
        "sync-gdrive",
        help="Incrementally sync Gemini Deep Research Google Docs from Google Drive",
    )
    p_sync.add_argument("--folder", default=None, help="Drive folder name (default: 'Gemini Deep Research')")
    p_sync.add_argument("--folder-id", default=None, help="Explicit Google Drive folder ID")
    p_sync.add_argument(
        "--doc-url",
        action="append",
        default=[],
        help="Specific Google Docs URL or Doc ID to sync directly (repeatable)",
    )
    p_sync.add_argument("--output-dir", default=None, help="Output dir (default: stedding/deep_research/gdrive_exports)")
    p_sync.add_argument("--scan-root", action="store_true", help="Also scan My Drive root .gdoc files (backfill mode)")
    p_sync.add_argument("--from-local-stubs", action="store_true", help="Discover doc_ids from local macOS .gdoc stubs")
    p_sync.add_argument("--format", choices=["md", "docx"], default="md", help="Export format (default: md)")
    p_sync.add_argument("--only-deep-research", action="store_true", help="Heuristic filter for Deep Research reports")
    p_sync.add_argument("--max-files", type=int, default=None)
    p_sync.add_argument("--force", action="store_true", help="Re-export even if unchanged in manifest")
    p_sync.add_argument("--dry-run", action="store_true", help="Preview what would be exported without writing")
    p_sync.add_argument("--transport", choices=["auto", "gdrive-cli", "drive-api"], default="auto")
    p_sync.add_argument("--then-ingest", action="store_true", help="Chain into `ingest` when docs are synced")
    p_sync.add_argument("--then-compile-plan", action="store_true", help="Chain into `compile-plan` after ingest")
    p_sync.add_argument("--embed", action="store_true", help="Compute EmbeddingGemma-2 vectors if --then-ingest")
    p_sync.set_defaults(func=_cmd_sync_gdrive)

    p_ing = sub.add_parser("ingest", help="Ingest Deep Research exports + Google AI docs")
    p_ing.add_argument("--source-dir", default=None)
    p_ing.add_argument("--duckdb", default=None)
    p_ing.add_argument("--max-files", type=int, default=None)
    p_ing.add_argument("--embed", action="store_true", help="Compute EmbeddingGemma-2 dense vectors")
    p_ing.add_argument("--rebuild-lance", action="store_true", help="Force overwrite rebuild of LanceDB table (e.g. migrating to DeepResearchChunk/v2)")
    p_ing.add_argument("--live-graphiti", action="store_true")
    p_ing.add_argument("--live-cognee", action="store_true")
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

    p_gen = sub.add_parser(
        "generate-prompts",
        help="Recursively mine public stale_refs/drift gaps and emit egress-safe IaC prompt specs",
    )
    p_gen.add_argument("--max-prompts", type=int, default=3)
    p_gen.add_argument("--tier", choices=["tier1_web_ultra", "tier2_interactions_api"], default="tier1_web_ultra")
    p_gen.add_argument("--write", action="store_true", help="Write verified .md files to docs/examples/antigravity/prompts/deep_research/")
    p_gen.set_defaults(func=_cmd_generate_prompts)

    p_disp = sub.add_parser(
        "dispatch-iac",
        help="Verify and queue READY public IaC prompts into dispatch_registry + Tier-1 HITL queue",
    )
    p_disp.add_argument("--prompts-dir", default=None)
    p_disp.add_argument("--ttl-days", type=int, default=14)
    p_disp.add_argument("--dry-run", action="store_true")
    p_disp.set_defaults(func=_cmd_dispatch_iac)

    p_api = sub.add_parser("run-api", help="Run Gemini Interactions API Deep Research agent")
    p_api.add_argument("--prompt", required=True)
    p_api.add_argument("--output", default=None)
    p_api.add_argument("--dry-run", action="store_true")
    p_api.set_defaults(func=_cmd_run_api)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
