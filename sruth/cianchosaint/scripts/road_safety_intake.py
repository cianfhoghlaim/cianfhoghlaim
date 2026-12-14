"""CLI entrypoint for CIANCHOSAINT Citizen Photo + Description Intake & Firecrawl-Free Official Policy Scraper.

Usage examples:
  # 1. Scrape official UK / NI / ROI / EU policing & statutory policies (Crawl4AI -> httpx -> digest, ZERO Firecrawl):
  PYTHONPATH=/Users/cianmacandeisigh/dev/cianfhoghlaim .venv/bin/python \
    sruth/cianchosaint/scripts/road_safety_intake.py --scrape-policies-only

  # 2. Generalise a single photo + brief witness description into DuckDB + LanceDB + draft dossier:
  PYTHONPATH=/Users/cianmacandeisigh/dev/cianfhoghlaim .venv/bin/python \
    sruth/cianchosaint/scripts/road_safety_intake.py \
    --photo /Users/cianmacandeisigh/Documents/iphone/IMG_0001.HEIC \
    --description "Green laser pointer shone from passenger window of speeding car near school"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sruth.cianchosaint.dlt_sources.road_safety.citizen_intake import (
    ingest_single_citizen_photo_incident,
)
from sruth.cianchosaint.dlt_sources.road_safety.official_policy_scraper import (
    ingest_official_policing_policies,
)
from sruth.cianchosaint.dlt_sources.road_safety.pipeline import DEFAULT_ROAD_VAULT_DIR


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "CIANCHOSAINT Citizen Photo + Description Intake & Firecrawl-Free Official Policing Policy Scraper."
        )
    )
    parser.add_argument(
        "--photo",
        type=str,
        default=None,
        help="Path to a citizen-captured vehicle/license-plate photo (.HEIC/.JPG/.PNG).",
    )
    parser.add_argument(
        "--description",
        type=str,
        default="",
        help="Brief witness description of the road hazard (e.g. laser pointer, daytime fog lights, speeding).",
    )
    parser.add_argument(
        "--jurisdiction",
        type=str,
        default=None,
        choices=["UK-ENG", "UK-NIR", "IE"],
        help="Optional explicit jurisdiction override when photo has no GPS EXIF.",
    )
    parser.add_argument(
        "--clearance",
        type=str,
        default="internal",
        choices=["internal", "restricted", "public"],
        help="ClearanceScope (default 'internal' enforces zero external cloud egress).",
    )
    parser.add_argument(
        "--vault-dir",
        type=str,
        default=str(DEFAULT_ROAD_VAULT_DIR),
        help="Gitignored vault directory for DuckDB, LanceDB, and draft dossiers.",
    )
    parser.add_argument(
        "--no-apple-vision",
        action="store_true",
        help="Skip macOS Apple Silicon Vision OCR (useful for quick synthetic smoke runs).",
    )
    parser.add_argument(
        "--enable-vlm-http",
        action="store_true",
        help="Opt-in: call local Unsloth Studio Gemma 4 VLM on :8888 for deeper visual analysis.",
    )
    parser.add_argument(
        "--scrape-policies-only",
        action="store_true",
        help="Run the Firecrawl-free official UK/NI/ROI/EU policing policy scraper into DuckDB + LanceDB and exit.",
    )
    parser.add_argument(
        "--offline-policy-digest",
        action="store_true",
        help="When scraping policies, skip live HTTP/Crawl4AI fetches and ingest verified statutory digests only.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    vault_dir = Path(args.vault_dir).expanduser().resolve()

    if args.scrape_policies_only:
        result = ingest_official_policing_policies(
            vault_dir=vault_dir,
            live_fetch=not args.offline_policy_digest,
        )
        print(json.dumps(result, indent=2, default=str))
        return 0

    if not args.photo:
        print("Error: --photo is required unless --scrape-policies-only is specified.", file=sys.stderr)
        return 2

    result = ingest_single_citizen_photo_incident(
        photo_path=args.photo,
        witness_description=args.description or "Road-safety incident photo submitted for review.",
        vault_dir=vault_dir,
        clearance_scope=args.clearance,
        use_apple_vision=not args.no_apple_vision,
        enable_vlm_http=args.enable_vlm_http,
        jurisdiction_override=args.jurisdiction,
        write_dossier=True,
    )
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
