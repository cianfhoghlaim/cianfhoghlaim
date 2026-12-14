#!/usr/bin/env python3
"""Unified CLI for OpenAI & Anthropic data export, Gemini handoff, and gated erasure.

Usage:
    uv run python scripts/ai_provider_migration.py request-export --provider all
    uv run python scripts/ai_provider_migration.py export-api --provider all
    uv run python scripts/ai_provider_migration.py ingest
    uv run python scripts/ai_provider_migration.py prepare-gemini [--skip-llm]
    uv run python scripts/ai_provider_migration.py assist-gemini-import
    uv run python scripts/ai_provider_migration.py erase --provider openai --email you@example.com [--dry-run | --confirm-delete]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from dlt_sources.raw_files._ai_memory_handoff import (
    DEFAULT_LOCAL_GEMMA4_MODEL,
    DEFAULT_LOCAL_GEMMA4_URL,
    generate_gdpr_erasure_packet,
    prepare_gemini_handoff,
)
from dlt_sources.raw_files._ai_provider_api import (
    assert_erasure_gate,
    delete_anthropic_api_resources,
    delete_openai_api_resources,
    export_anthropic_api_resources,
    export_openai_api_resources,
)
from dlt_sources.raw_files._ai_provider_browser import (
    DEFAULT_CDP_URL,
    assist_consumer_deletion,
    assist_gemini_import,
    trigger_consumer_export,
)
from dlt_sources.raw_files._ai_provider_parsers import (
    RECEIPT_FILENAME,
    ExportVerificationReceipt,
    ProviderName,
)
from dlt_sources.raw_files.ai_provider_exports import (
    DEFAULT_AI_EXPORTS_DUCKDB,
    DEFAULT_AI_EXPORTS_ROOT,
    ai_provider_exports_source,
    create_ai_provider_exports_pipeline,
)


def _providers_from_arg(choice: str) -> list[ProviderName]:
    if choice == "all":
        return ["openai", "anthropic"]
    return [choice]  # type: ignore[list-item]


def _latest_receipt(root: Path, provider: ProviderName) -> ExportVerificationReceipt | None:
    provider_dir = root / provider
    if not provider_dir.exists():
        return None
    receipts = sorted(provider_dir.rglob(RECEIPT_FILENAME), reverse=True)
    if not receipts:
        return None
    return ExportVerificationReceipt.model_validate_json(
        receipts[0].read_text(encoding="utf-8")
    )


def _cmd_request_export(args: argparse.Namespace) -> int:
    for provider in _providers_from_arg(args.provider):
        trigger_consumer_export(provider, cdp_url=args.cdp_url)
    return 0


def _cmd_export_api(args: argparse.Namespace) -> int:
    root = Path(args.root)
    stamp = datetime.now(UTC).strftime("%Y-%m-%d")
    for provider in _providers_from_arg(args.provider):
        out_dir = root / provider / stamp
        if provider == "openai":
            counts = export_openai_api_resources(out_dir)
        else:
            counts = export_anthropic_api_resources(out_dir)
        print(json.dumps({"provider": provider, "out_dir": str(out_dir), "counts": counts}, indent=2))
    return 0


def _cmd_ingest(args: argparse.Namespace) -> int:
    root = Path(args.root)
    duckdb_path = Path(args.duckdb)
    pipeline = create_ai_provider_exports_pipeline(duckdb_path=duckdb_path)
    source = ai_provider_exports_source(exports_root=root, write_receipts=True)
    load_info = pipeline.run(source)
    print(load_info)
    return 0


def _cmd_prepare_gemini(args: argparse.Namespace) -> int:
    root = Path(args.root)
    duckdb_path = Path(args.duckdb)
    handoff_dir = root / "gemini_handoff"
    manifest = prepare_gemini_handoff(
        duckdb_path=duckdb_path,
        out_dir=handoff_dir,
        use_local_llm=not args.skip_llm,
        endpoint_url=args.gemma_url,
        model=args.gemma_model,
    )
    print(json.dumps(manifest, indent=2))
    return 0


def _cmd_assist_gemini_import(args: argparse.Namespace) -> int:
    root = Path(args.root)
    handoff_dir = root / "gemini_handoff"
    manifest_path = handoff_dir / "handoff_manifest.json"
    zip_paths: list[Path] = []
    summary_path: Path | None = handoff_dir / "memory_summary.md"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        zip_paths = [
            Path(item["archive_path"])
            for item in manifest.get("verified_archives") or []
            if item.get("gemini_upload_eligible")
        ]
        if manifest.get("memory_summary_path"):
            summary_path = Path(manifest["memory_summary_path"])
    assist_gemini_import(zip_paths, summary_path, cdp_url=args.cdp_url)
    return 0


def _cmd_erase(args: argparse.Namespace) -> int:
    root = Path(args.root)
    duckdb_path = Path(args.duckdb)
    provider: ProviderName = args.provider
    dry_run = not args.confirm_delete

    receipt = _latest_receipt(root, provider)
    assert_erasure_gate(receipt, duckdb_path=duckdb_path, require_duckdb_rows=True)
    assert receipt is not None

    audit_path = root / provider / "erasure_audit.jsonl"
    packets_dir = root / "erasure_packets"
    packet_path = generate_gdpr_erasure_packet(
        provider=provider,
        receipt=receipt,
        account_email=args.email,
        out_dir=packets_dir,
        audit_path=audit_path,
    )
    print(f"Generated GDPR Art. 17 DSAR erasure packet: {packet_path}")

    if not dry_run:
        expected = f"DELETE-{provider.upper()}"
        typed = input(
            f"\nIRREVERSIBLE ACTION: Type '{expected}' to proceed with live erasure for {provider}: "
        ).strip()
        if typed != expected:
            print("Confirmation token mismatch — aborting live erasure.")
            return 2

    # Developer API deletion (if api_dump exists alongside latest export)
    dump_dirs = sorted((root / provider).rglob("api_dump"), reverse=True)
    if dump_dirs:
        if provider == "openai":
            api_events = delete_openai_api_resources(
                dump_dirs[0],
                receipt,
                audit_path,
                duckdb_path=duckdb_path,
                dry_run=dry_run,
            )
        else:
            api_events = delete_anthropic_api_resources(
                dump_dirs[0],
                receipt,
                audit_path,
                duckdb_path=duckdb_path,
                dry_run=dry_run,
            )
        print(f"Developer API erasure events recorded: {len(api_events)} (dry_run={dry_run})")

    # Consumer UI + Privacy Portal HITL deletion
    ui_event = assist_consumer_deletion(
        provider=provider,
        receipt=receipt,
        audit_path=audit_path,
        duckdb_path=duckdb_path,
        dry_run=dry_run,
        cdp_url=args.cdp_url,
    )
    print(json.dumps(ui_event, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Automated OpenAI & Anthropic export, Gemini handoff, and gated erasure CLI."
    )
    parser.add_argument("--root", default=str(DEFAULT_AI_EXPORTS_ROOT), help="Local exports vault root (stedding/)")
    parser.add_argument("--duckdb", default=str(DEFAULT_AI_EXPORTS_DUCKDB), help="Local DuckDB lakehouse path")
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL, help="Local Chrome CDP URL")

    sub = parser.add_subparsers(dest="command", required=True)

    p_req = sub.add_parser("request-export", help="Guide Chrome CDP to trigger consumer .zip export")
    p_req.add_argument("--provider", choices=["openai", "anthropic", "all"], default="all")
    p_req.set_defaults(func=_cmd_request_export)

    p_api = sub.add_parser("export-api", help="Export OpenAI / Anthropic Developer API resources")
    p_api.add_argument("--provider", choices=["openai", "anthropic", "all"], default="all")
    p_api.set_defaults(func=_cmd_export_api)

    p_ing = sub.add_parser("ingest", help="Verify local .zip exports and ingest into DuckDB via DLT")
    p_ing.set_defaults(func=_cmd_ingest)

    p_gem = sub.add_parser("prepare-gemini", help="Stage verified .zip archives and synthesize local Gemma 4 memory summary")
    p_gem.add_argument("--skip-llm", action="store_true", help="Skip local Gemma 4 synthesis and output deterministic extract")
    p_gem.add_argument("--gemma-url", default=DEFAULT_LOCAL_GEMMA4_URL)
    p_gem.add_argument("--gemma-model", default=DEFAULT_LOCAL_GEMMA4_MODEL)
    p_gem.set_defaults(func=_cmd_prepare_gemini)

    p_imp = sub.add_parser("assist-gemini-import", help="Open gemini.google.com via Chrome CDP to upload .zip & paste memory")
    p_imp.set_defaults(func=_cmd_assist_gemini_import)

    p_del = sub.add_parser("erase", help="Two-stage gated erasure (dry-run by default)")
    p_del.add_argument("--provider", choices=["openai", "anthropic"], required=True)
    p_del.add_argument("--email", required=True, help="Account email for GDPR Art. 17 DSAR packet")
    p_del.add_argument("--confirm-delete", action="store_true", help="Execute live API deletes and HITL UI deletion")
    p_del.set_defaults(func=_cmd_erase)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
