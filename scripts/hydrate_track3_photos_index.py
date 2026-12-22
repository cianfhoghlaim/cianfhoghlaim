#!/usr/bin/env python3
"""Track 3 Air-Gapped Apple Photos Metadata Index & HITL Queue Builder.

Zero cloud egress, zero image copies, zero mutations to Photos Library.
- Uses `/Users/cianmacandeisigh/.local/bin/osxphotos` (read-only) to build a
  metadata-only DuckDB index under `stedding/photos_export/` (gitignored).
- Enforces the `LEABHARLANN_PHOTOS_INCLUDE_GPS=false` privacy gate (GPS fields
  are strictly NULL unless explicitly opted in).
- Skips hidden & trash items by default.
- Identifies locally downloaded assets vs. iCloud-only stubs so downstream
  OCR/VLM (`paperless-ngx`, `paddleocr`, `dots-ocr`, local Gemma 4 `:8888`)
  never stalls on cloud downloads.
- Seeds `hitl_review.photo_routing_decisions` in
  `stedding/lakehouse/hitl_reviews.duckdb` with local-on-disk candidates
  (`approved_for_downstream = false`, `corrected_route = 'pending_review'`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[1]
STEDDING_ROOT = REPO_ROOT.parent / "stedding"
EXPORT_DIR = STEDDING_ROOT / "photos_export"
HITL_DB = STEDDING_ROOT / "lakehouse" / "hitl_reviews.duckdb"
DEFAULT_LIBRARY = Path.home() / "Pictures" / "Photos Library.photoslibrary"
OSXPHOTOS_BIN = Path.home() / ".local" / "bin" / "osxphotos"

DOC_KEYWORDS = (
    "invoice", "receipt", "statement", "certificate", "transcript",
    "letter", "scan", "form", "revenue", "tax", "contract", "bill",
    "notes", "syllabus", "exam", "document",
)
VEHICLE_KEYWORDS = (
    "plate", "vehicle", "car", "van", "truck", "registration",
    "motorway", "dashcam", "nct", "licence", "license",
)


DEFAULT_LOCAL_SYSTEM1_URL = os.getenv(
    "LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone"
)


def _predict_route(
    item: dict[str, Any],
    *,
    system1_route_fn: Any = None,
    system1_endpoint: str = DEFAULT_LOCAL_SYSTEM1_URL,
) -> tuple[str, str]:
    """Offline-only route classification with optional local-only ``:8892`` System-1 hook."""
    if system1_route_fn is not None:
        from urllib.parse import urlparse

        host = (urlparse(system1_endpoint).hostname or "").strip().lower()
        if host not in {"localhost", "127.0.0.1", "::1"}:
            raise PermissionError(
                f"ZERO-EGRESS VIOLATION: Track 3 Photos System-1 hook requires loopback endpoint, got {system1_endpoint!r}"
            )
        s1 = system1_route_fn(item, endpoint=system1_endpoint, trust_env=False)
        if isinstance(s1, dict) and s1.get("route") in {"document_scan", "vehicle", "personal_other"}:
            return str(s1["route"]), str(s1.get("reason") or "local_system1_zone_b")

    haystack_parts = [
        str(item.get("original_filename") or ""),
        " ".join(str(k) for k in (item.get("keywords") or [])),
        " ".join(str(lbl) for lbl in (item.get("labels") or [])),
        " ".join(str(a) for a in (item.get("albums") or [])),
    ]
    hay = " ".join(haystack_parts).lower()
    if item.get("screenshot") or any(k in hay for k in DOC_KEYWORDS) or "receipt" in hay or "document" in hay:
        return "document_scan", "screenshot_or_doc_keyword"
    if any(k in hay for k in VEHICLE_KEYWORDS):
        return "vehicle", "vehicle_keyword"
    return "personal_other", "default"


def main() -> None:
    parser = argparse.ArgumentParser(description="Air-gapped Apple Photos metadata index & HITL seeder")
    parser.add_argument("--library", type=Path, default=DEFAULT_LIBRARY)
    parser.add_argument("--hitl-limit", type=int, default=50)
    args = parser.parse_args()

    include_gps = os.getenv("LEABHARLANN_PHOTOS_INCLUDE_GPS", "false").lower() == "true"
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    print(
        f"=== Track 3 Air-Gapped Apple Photos Metadata Index "
        f"(include_gps={include_gps}, copy_images=False) ==="
    )
    if not OSXPHOTOS_BIN.is_file():
        raise FileNotFoundError(f"osxphotos not found at {OSXPHOTOS_BIN}")
    if not args.library.exists():
        raise FileNotFoundError(f"Photos library not found at {args.library}")

    # Query non-hidden, non-trash items as JSON via osxphotos (read-only)
    cmd = [
        str(OSXPHOTOS_BIN),
        "query",
        "--library",
        str(args.library),
        "--not-hidden",
        "--not-shared",
        "--json",
    ]
    raw = subprocess.check_output(cmd, text=True)
    items: list[dict[str, Any]] = json.loads(raw)
    print(f"Loaded {len(items)} non-hidden, non-shared assets from Photos Library (read-only)")

    by_year: Counter[str] = Counter()
    by_media: Counter[str] = Counter()
    by_route: Counter[str] = Counter()
    local_count = 0
    cloud_only_count = 0
    screenshot_count = 0
    favorite_count = 0

    rows: list[tuple[Any, ...]] = []
    hitl_candidates: list[dict[str, Any]] = []

    for it in items:
        uuid = str(it.get("uuid") or "")
        photo_id = "ph_" + hashlib.sha256(uuid.encode("utf-8")).hexdigest()[:16]
        is_movie = bool(it.get("ismovie"))
        media_type = "video" if is_movie else "photo"
        is_missing = bool(it.get("ismissing"))
        is_local = not is_missing
        is_screenshot = bool(it.get("screenshot"))
        is_favorite = bool(it.get("favorite"))
        date_str = str(it.get("date") or "")
        year = date_str[:4] if len(date_str) >= 4 and date_str[:4].isdigit() else "unknown"

        predicted_route, route_reason = _predict_route(it)
        lat = float(it["latitude"]) if include_gps and it.get("latitude") is not None else None
        lon = float(it["longitude"]) if include_gps and it.get("longitude") is not None else None

        by_year[year] += 1
        by_media[media_type] += 1
        by_route[predicted_route] += 1
        if is_local:
            local_count += 1
        else:
            cloud_only_count += 1
        if is_screenshot:
            screenshot_count += 1
        if is_favorite:
            favorite_count += 1

        # Store opaque hashed photo_id in DuckDB; keep local path only inside gitignored stedding/
        local_path = str(it.get("path") or "") if is_local else ""
        rows.append(
            (
                photo_id,
                date_str or None,
                year,
                media_type,
                is_local,
                is_screenshot,
                is_favorite,
                int(it.get("width") or 0),
                int(it.get("height") or 0),
                predicted_route,
                route_reason,
                lat,
                lon,
                local_path,
            )
        )

        # Queue local document_scan / vehicle candidates first for HITL review
        if is_local and not is_movie and predicted_route in ("document_scan", "vehicle"):
            hitl_candidates.append(
                {
                    "photo_id": photo_id,
                    "file_path": f"stedding://photos_export/{photo_id}",
                    "predicted_route": predicted_route,
                    "document_type": route_reason if predicted_route == "document_scan" else None,
                }
            )

    # Write local metadata DuckDB inside gitignored stedding/photos_export/
    meta_db = EXPORT_DIR / "metadata_index.duckdb"
    con = duckdb.connect(str(meta_db))
    con.execute(
        """
        CREATE OR REPLACE TABLE photos_metadata (
            photo_id VARCHAR PRIMARY KEY,
            capture_date VARCHAR,
            capture_year VARCHAR,
            media_type VARCHAR,
            is_local_on_disk BOOLEAN,
            is_screenshot BOOLEAN,
            is_favorite BOOLEAN,
            width INTEGER,
            height INTEGER,
            predicted_route VARCHAR,
            route_reason VARCHAR,
            latitude DOUBLE,
            longitude DOUBLE,
            local_path_airgapped VARCHAR
        );
        """
    )
    con.executemany(
        """
        INSERT INTO photos_metadata VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        rows,
    )
    total_indexed = con.execute("SELECT count(*) FROM photos_metadata").fetchone()[0]
    con.close()
    print(f"✓ Indexed {total_indexed} metadata rows -> {meta_db}")

    # Seed HITL review queue with up to --hitl-limit local candidates
    hitl_upserted = 0
    selected_hitl = hitl_candidates[: max(0, args.hitl_limit)]
    if HITL_DB.is_file() and selected_hitl:
        hcon = duckdb.connect(str(HITL_DB))
        for c in selected_hitl:
            hcon.execute(
                """
                INSERT INTO hitl_review.photo_routing_decisions
                    (photo_id, file_path, predicted_route, corrected_route, document_type, approved_for_downstream, reviewed_at)
                VALUES (?, ?, ?, 'pending_review', ?, FALSE, NULL)
                ON CONFLICT (photo_id) DO NOTHING;
                """,
                [c["photo_id"], c["file_path"], c["predicted_route"], c["document_type"]],
            )
            hitl_upserted += 1
        total_hitl = hcon.execute("SELECT count(*) FROM hitl_review.photo_routing_decisions").fetchone()[0]
        hcon.close()
        print(f"✓ HITL queue (hitl_review.photo_routing_decisions): seeded={hitl_upserted}, total={total_hitl}")
    else:
        total_hitl = 0
        print("ℹ No local document/vehicle candidates matched metadata keywords for HITL seeding.")  # noqa: RUF001

    # Write sanitized aggregate manifest (zero personal filenames, zero GPS, zero paths)
    manifest = {
        "track": "track3_apple_photos_airgapped_index",
        "generated_at": datetime.now(UTC).isoformat(),
        "airgapped": True,
        "cloud_egress_allowed": False,
        "include_gps": include_gps,
        "images_copied": False,
        "total_non_hidden_non_shared": total_indexed,
        "local_on_disk": local_count,
        "icloud_only_not_downloaded": cloud_only_count,
        "screenshots": screenshot_count,
        "favorites": favorite_count,
        "by_media_type": dict(by_media),
        "by_predicted_route": dict(by_route),
        "by_year_top10": dict(sorted(by_year.items(), reverse=True)[:10]),
        "hitl_candidates_matched_local": len(hitl_candidates),
        "hitl_rows_seeded": hitl_upserted,
        "hitl_table": "hitl_review.photo_routing_decisions",
    }
    manifest_path = EXPORT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"✓ Aggregate manifest written: {manifest_path}")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
