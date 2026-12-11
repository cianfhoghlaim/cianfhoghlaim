#!/usr/bin/env python3
"""CIANCHOSAINT Road-Safety & License-Plate Photo Export Hydration CLI.

Processes a macOS Image Capture iOS photo export (default `/Users/cianmacandeisigh/Documents/iphone`)
or Google Drive folder into gitignored `/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety/`:
  - DuckDB lakehouse (`road_safety.duckdb`: 5 merged tables)
  - Lance Namespace hybrid Vector + FTS index (`lancedb/cianchosaint_road_observations`)
  - GeoParquet spatial layer (`road_media_geospatial.parquet`)
  - GCHQ Gaffer Entity-Edge Graph (`road_safety_gaffer_graph.json`) & Stroom JSONL
  - HMGCC Co-Creation May 2025 TRL-6 offline vehicle-component dataset manifest

Examples:
  # 100-file stratified pilot (100% local zero-egress `internal` clearance):
  uv run python sruth/cianchosaint/scripts/road_safety_hydrate.py --sample 100

  # Dry-run summary JSON without DuckDB write:
  uv run python sruth/cianchosaint/scripts/road_safety_hydrate.py --sample 50 --dry-run

  # Full 41 GB directory hydration:
  uv run python sruth/cianchosaint/scripts/road_safety_hydrate.py --all
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sruth.cianchosaint.cocoindex_flows.cianchosaint.road_safety_index import (  # noqa: E402
    materialize_road_observations_lance_index,
)
from sruth.cianchosaint.dlt_sources.road_safety.photo_ingest_adapters import (  # noqa: E402
    DEFAULT_IMAGE_CAPTURE_DIR,
)
from sruth.cianchosaint.dlt_sources.road_safety.pipeline import (  # noqa: E402
    DEFAULT_ROAD_VAULT_DIR,
    export_gaffer_stroom_and_hmgcc_bundles,
    persist_road_artifacts_via_dlt,
    run_road_safety_extraction,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--source-dir",
        type=Path,
        default=DEFAULT_IMAGE_CAPTURE_DIR,
        help="Local macOS Image Capture export directory (default: /Users/cianmacandeisigh/Documents/iphone)",
    )
    p.add_argument(
        "--gdrive-target",
        type=str,
        default=None,
        help="Optional Google Drive local mount path or Drive folder ID",
    )
    p.add_argument(
        "--vault-dir",
        type=Path,
        default=DEFAULT_ROAD_VAULT_DIR,
        help="Gitignored output vault directory inside stedding/",
    )
    p.add_argument(
        "--clearance",
        choices=["internal", "restricted", "public"],
        default="internal",
        help="ClearanceScope (default 'internal': 100%% local zero cloud egress)",
    )
    p.add_argument(
        "--sample",
        type=int,
        default=100,
        help="Number of media bundles to process (use --all for the entire directory)",
    )
    p.add_argument(
        "--all",
        action="store_true",
        help="Process every file in --source-dir",
    )
    p.add_argument(
        "--sequential-sample",
        action="store_true",
        help="Disable stratified sampling when --sample is set",
    )
    p.add_argument(
        "--no-mov-keyframes",
        action="store_true",
        help="Skip on-demand Live Photo .MOV keyframe extraction",
    )
    p.add_argument(
        "--no-apple-vision",
        action="store_true",
        help="Skip on-device Apple Silicon Vision OCR pass",
    )
    p.add_argument(
        "--enable-vlm-http",
        action="store_true",
        help="Query running local Unsloth Studio (:8888) or public VLM HTTP endpoint",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Run extraction and print summary JSON without writing DuckDB/LanceDB",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    limit = None if args.all else args.sample
    t0 = time.perf_counter()

    artifacts = run_road_safety_extraction(
        source_dir=args.source_dir,
        gdrive_target=args.gdrive_target,
        clearance_scope=args.clearance,
        limit=limit,
        stratified_sample=not args.sequential_sample,
        enable_mov_keyframes=not args.no_mov_keyframes,
        enable_apple_vision_ocr=not args.no_apple_vision,
        enable_vlm_http=args.enable_vlm_http,
    )
    elapsed_extract = time.perf_counter() - t0

    triage_counts = Counter(r["triage_kind"] for r in artifacts.manifest_rows)
    force_counts = Counter(r["target_police_force"] for r in artifacts.manifest_rows)
    lighting_counts = Counter(r["lighting_phase"] for r in artifacts.manifest_rows)
    status_counts = Counter(r["road_scene_status"] for r in artifacts.manifest_rows)
    multi_frame_bursts = len(
        {r["burst_id"] for r in artifacts.manifest_rows if r.get("burst_frame_count", 1) >= 2}
    )

    summary: dict[str, object] = {
        "source_dir": str(args.source_dir),
        "clearance_scope": args.clearance,
        "elapsed_extraction_s": round(elapsed_extract, 2),
        "manifest_total": len(artifacts.manifest_rows),
        "triage_breakdown": dict(triage_counts),
        "jurisdiction_force_breakdown": dict(force_counts),
        "solar_lighting_phase_breakdown": dict(lighting_counts),
        "road_scene_status_breakdown": dict(status_counts),
        "multi_frame_optical_bursts": multi_frame_bursts,
        "vehicle_observations_extracted": len(artifacts.observation_rows),
        "sequence_kinematics_computed": len(artifacts.kinematics_rows),
        "distinct_plates_in_ledger": len(artifacts.repeat_plate_rows),
        "hmgcc_dataset_samples": len(artifacts.hmgcc_dataset_rows),
    }

    if not args.dry_run:
        db_path = persist_road_artifacts_via_dlt(artifacts, vault_dir=args.vault_dir)
        lance_info = materialize_road_observations_lance_index(
            artifacts.observation_rows,
            lance_dir=args.vault_dir / "lancedb",
        )
        export_paths = export_gaffer_stroom_and_hmgcc_bundles(
            artifacts,
            vault_dir=args.vault_dir,
        )
        summary["duckdb_path"] = str(db_path)
        summary["lance_index"] = lance_info
        summary["exports"] = export_paths
        summary_file = args.vault_dir / "latest_hydration_summary.json"
        summary_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
