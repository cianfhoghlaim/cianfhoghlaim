"""agents/adk/tools/comic_stack_tools.py — Google ADK tools bridging Comic Scholarship, Codex, Issuarr & Tuatha MMO.

Provides 7 typed function tools for `comic_scholarship_agent` and `retro_pattern_agent`:
  1. `list_comic_captures` — enumerate `stedding/comic_captures` grouped by reading session
  2. `identify_and_study_capture` — run VLM attribution + deterministic Pillow hex swatches
  3. `reconcile_with_metron_and_codex` — resolve Metron/ComicVine IDs & Codex ownership
  4. `queue_wanted_in_issuarr` — add a discovered series to Issuarr/Mylar3 (`:8090`) Wanted queue
  5. `find_cbl_reading_orders` — search `DieselTech/CBL-ReadingLists` for matching `.cbl` orders
  6. `query_comic_scholarship_lakehouse` — query hydrated DuckLake/JSONL comic study tables
  7. `project_comic_capture_to_tuatha` — project a studied capture into a `shippable=False`
     Tuatha MMO `MediaPowerDescriptor` & `MEDIA_LIBRARY` entry
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from agents.adk.tools.media_library import (
    MEDIA_LIBRARY,
    MediaClass,
    MediaEntry,
    MediaMedium,
    PowerSystemKind,
    Provenance,
)
from dlt_sources.tuatha.comic.schemas import assert_comic_row_description_only

DEFAULT_CAPTURES_DIR = Path("/Users/cianmacandeisigh/dev/stedding/comic_captures")
DEFAULT_COMICS_DIR = Path("/Users/cianmacandeisigh/dev/stedding/comics")
DEFAULT_CBL_DIR = Path("/Users/cianmacandeisigh/dev/stedding/cbl-reading-lists")
DEFAULT_INGEST_DIR = Path(__file__).resolve().parents[3] / "stedding" / "ingest_queue" / "comics"


def list_comic_captures(limit: int = 25, session_id: str = "") -> dict[str, Any]:
    """List comic captures from stedding/comic_captures grouped into chronological reading sessions."""
    from scripts.comic_intel_hydrate import cluster_captures_into_sessions

    if not DEFAULT_CAPTURES_DIR.is_dir():
        return {"total": 0, "sessions": {}, "captures": []}

    files = sorted(
        p
        for p in DEFAULT_CAPTURES_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
    )
    clustered = cluster_captures_into_sessions(files)
    if session_id:
        clustered = [c for c in clustered if c.reading_session_id == session_id]

    session_counts: dict[str, int] = {}
    for c in clustered:
        session_counts[c.reading_session_id] = session_counts.get(c.reading_session_id, 0) + 1

    return {
        "total": len(clustered),
        "session_count": len(session_counts),
        "sessions": session_counts,
        "captures": [
            {
                "filename": c.filename,
                "captured_at": c.captured_at_iso,
                "reading_session_id": c.reading_session_id,
                "capture_id": c.sha256[:16],
            }
            for c in clustered[: max(1, limit)]
        ],
    }


def identify_and_study_capture(capture_filename: str, offline: bool = False) -> dict[str, Any]:
    """Identify comic series, creators, art/layout grammar, hex palette, and Tuatha notes for a capture."""
    from scripts.comic_intel_hydrate import build_lakehouse_rows, cluster_captures_into_sessions

    target = DEFAULT_CAPTURES_DIR / capture_filename
    if not target.is_file():
        return {"error": f"Capture not found: {target}"}

    clustered = cluster_captures_into_sessions([target])
    cap_rows, cat_rows, _creator_rows, tuatha_rows = build_lakehouse_rows(
        clustered, offline=offline
    )
    row = dict(cap_rows[0])
    assert_comic_row_description_only(row)
    return {
        "capture": row,
        "catalog_match": dict(cat_rows[0]) if cat_rows else {},
        "tuatha_descriptor": dict(tuatha_rows[0]) if tuatha_rows else {},
    }


def reconcile_with_metron_and_codex(
    series_title: str, volume_year: int = 0
) -> dict[str, Any]:
    """Resolve deterministic Metron & ComicVine IDs and check Codex (:9810) local ownership."""
    from scripts.comic_intel_hydrate import reconcile_series_with_stack

    return reconcile_series_with_stack(
        series_title,
        volume_year if volume_year > 0 else None,
        comics_dir=DEFAULT_COMICS_DIR,
        cbl_dir=DEFAULT_CBL_DIR,
    )


def queue_wanted_in_issuarr(comicvine_volume_id: str, series_title: str = "") -> dict[str, Any]:
    """Queue a ComicVine series volume ID as Wanted in local Issuarr / Mylar3 (:8090)."""
    mylar_url = os.environ.get("MYLAR_URL", "http://127.0.0.1:8090").rstrip("/")
    api_key = os.environ.get("MYLAR_API_KEY", "")
    clean_id = comicvine_volume_id.replace("4050-", "").strip()
    if not clean_id.isdigit():
        return {"status": "error", "detail": f"Invalid ComicVine volume ID: {comicvine_volume_id!r}"}
    if not api_key:
        return {
            "status": "pending_api_key",
            "series_title": series_title,
            "comicvine_volume_id": clean_id,
            "detail": "Set MYLAR_API_KEY (seeded in local Infisical /mylar3/api_key) to execute live addComic.",
        }

    qs = urllib.parse.urlencode({"apikey": api_key, "cmd": "addComic", "id": clean_id})
    try:
        with urllib.request.urlopen(f"{mylar_url}/api?{qs}", timeout=15) as resp:
            body = resp.read().decode("utf-8", errors="replace")[:300]
        return {
            "status": "queued_in_issuarr",
            "series_title": series_title,
            "comicvine_volume_id": clean_id,
            "response": body,
        }
    except Exception as e:
        return {"status": "error", "comicvine_volume_id": clean_id, "detail": str(e)}


def find_cbl_reading_orders(query: str, limit: int = 10) -> dict[str, Any]:
    """Search synced DieselTech/CBL-ReadingLists `.cbl` files for a series, character, or crossover event."""
    if not DEFAULT_CBL_DIR.is_dir():
        return {"query": query, "matches": []}

    needle = query.lower().strip()
    matches: list[dict[str, Any]] = []
    for p in sorted(DEFAULT_CBL_DIR.rglob("*.cbl")):
        rel = str(p.relative_to(DEFAULT_CBL_DIR))
        if needle in rel.lower():
            matches.append({"name": p.stem, "relative_path": rel})
            if len(matches) >= limit:
                break
    return {"query": query, "count": len(matches), "matches": matches}


def query_comic_scholarship_lakehouse(
    query: str = "",
    creator: str = "",
    publisher: str = "",
    hex_color: str = "",
    limit: int = 20,
) -> dict[str, Any]:
    """Search hydrated comic captures & creator style tables in DuckLake / ingest JSONL."""
    jsonl_file = DEFAULT_INGEST_DIR / "media_comics_captures.jsonl"
    if not jsonl_file.is_file():
        return {"count": 0, "results": [], "note": "Run `mise run data:hydrate:comics` first."}

    results: list[dict[str, Any]] = []
    q_low = query.lower().strip()
    c_low = creator.lower().strip()
    p_low = publisher.lower().strip()
    h_low = hex_color.lower().strip()

    for line in jsonl_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        assert_comic_row_description_only(row)
        hay = json.dumps(row).lower()
        if q_low and q_low not in hay:
            continue
        if c_low and c_low not in (
            f"{row.get('writer', '')} {row.get('penciler', '')} {row.get('inker', '')} {row.get('colorist', '')}".lower()
        ):
            continue
        if p_low and p_low not in str(row.get("publisher", "")).lower():
            continue
        if h_low and h_low not in str(row.get("dominant_hex_json", "")).lower():
            continue
        results.append(row)
        if len(results) >= limit:
            break

    return {"count": len(results), "results": results}


def project_comic_capture_to_tuatha(
    capture_id: str, register_in_media_library: bool = True
) -> dict[str, Any]:
    """Project a hydrated comic capture into a strict `shippable=False` Tuatha MMO descriptor and Class A MediaEntry."""
    tuatha_jsonl = DEFAULT_INGEST_DIR / "media_comics_tuatha_descriptors.jsonl"
    captures_jsonl = DEFAULT_INGEST_DIR / "media_comics_captures.jsonl"
    if not tuatha_jsonl.is_file() or not captures_jsonl.is_file():
        return {"error": "No hydrated comic descriptors found; run `mise run data:hydrate:comics` first."}

    cap_match: dict[str, Any] | None = None
    for line in captures_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("capture_id") == capture_id or str(row.get("capture_sha256", "")).startswith(capture_id):
            cap_match = row
            break

    if cap_match is None:
        return {"error": f"Capture id {capture_id!r} not found in hydrated lakehouse."}

    assert_comic_row_description_only(cap_match)
    desc_match: dict[str, Any] = {}
    for line in tuatha_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        drow = json.loads(line)
        if drow.get("capture_sha256") == cap_match.get("capture_sha256"):
            assert_comic_row_description_only(drow)
            desc_match = drow
            break

    registered_key = ""
    if register_in_media_library and not str(cap_match.get("series_title", "")).startswith("Unattributed"):
        slug = str(cap_match["series_slug"]).replace("-", "_")
        existing_keys = {e.key for e in MEDIA_LIBRARY}
        if slug not in existing_keys:
            entry = MediaEntry(
                key=slug,
                title=str(cap_match["series_title"]),
                media_class=MediaClass.COMIC,
                medium=MediaMedium.COMIC,
                power_system_kind=PowerSystemKind.OTHER,
                structured_function="IdentifyAndStudyComicCapture",
                model_family="ocr_vision",
                model_role="comic_scholarship",
                source_url="https://metron.cloud/",
                provenance=Provenance(
                    rights_holder=str(cap_match.get("publisher") or "Unknown Publisher"),
                    licence="fair-use-description",
                    derivation_class="description_only",
                    shippable=False,
                ),
                first_appearance=str(cap_match.get("volume_start_year") or ""),
                notes=str(cap_match.get("tuatha_mmo_design_notes") or ""),
                tags=("comic-scholarship", "tuatha-inspiration"),
            )
            MEDIA_LIBRARY.append(entry)
            registered_key = entry.key
        else:
            registered_key = slug

    return {
        "capture_id": cap_match["capture_id"],
        "series_title": cap_match["series_title"],
        "tuatha_descriptor": desc_match,
        "media_library_key": registered_key,
        "shippable": False,
    }


COMIC_SCHOLARSHIP_TOOLS = [
    list_comic_captures,
    identify_and_study_capture,
    reconcile_with_metron_and_codex,
    queue_wanted_in_issuarr,
    find_cbl_reading_orders,
    query_comic_scholarship_lakehouse,
    project_comic_capture_to_tuatha,
]

__all__ = [
    "COMIC_SCHOLARSHIP_TOOLS",
    "find_cbl_reading_orders",
    "identify_and_study_capture",
    "list_comic_captures",
    "project_comic_capture_to_tuatha",
    "query_comic_scholarship_lakehouse",
    "queue_wanted_in_issuarr",
    "reconcile_with_metron_and_codex",
]
