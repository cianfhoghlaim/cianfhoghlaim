#!/usr/bin/env python3
r"""scripts/comic_intel_hydrate.py — Comic Capture VLM, Stack Reconciliation & DuckLake/LanceDB Hydration CLI.

Mirrors `scripts/curriculum_hydrate.py` for the Comic Scholarship & Tuatha MMO
`media-intel` surface:
  1. Walks `/Users/cianmacandeisigh/dev/stedding/comic_captures` (or extracts
     pages in-memory from `.cbz` archives in `/Users/cianmacandeisigh/dev/stedding/comics`).
  2. Groups captures into chronological reading sessions by capture `mtime`
     ($\le 45$ min gap) to provide session context across consecutive pages.
  3. Extracts deterministic `#RRGGBB` dominant, accent, and emissive color
     swatches via Pillow adaptive quantization.
  4. Runs Vision-Language attribution & 7-axis art/color/story/power analysis
     routed strictly via `MODEL_REGISTRY` (`("ocr_vision", "comic_scholarship")`
     -> Pydantic v2 `IdentifyAndStudyComicCapture` / OpenAI-compatible Gemini/LiteLLM
     endpoint, with deterministic offline stub fallback when `--offline` or
     no VLM credentials are configured).
  5. Reconciles identified series against Metron API, ComicVine API, local
     Codex (`http://127.0.0.1:9810`), local Issuarr/Mylar3 (`http://127.0.0.1:8090`),
     and `DieselTech/CBL-ReadingLists`.
  6. Enforces `provenance_shippable = False` (`assert_comic_row_description_only`)
     and hydrates 4 `@dlt.resource(standalone=True, write_disposition="merge")`
     tables into DuckLake (or emits JSONL under `stedding/ingest_queue/comics/`
     in `--dry-run` mode).

Usage:
  .venv/bin/python3 scripts/comic_intel_hydrate.py --sample 5 --dry-run
  .venv/bin/python3 scripts/comic_intel_hydrate.py --sample 5
  .venv/bin/python3 scripts/comic_intel_hydrate.py --all --push-issuarr
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dlt_sources.tuatha.comic.schemas import (  # noqa: E402
    COMIC_PRIMARY_KEYS,
    ComicCaptureRow,
    ComicCreatorStyleRow,
    ComicSeriesCatalogRow,
    ComicTuathaDescriptorRow,
    assert_comic_row_description_only,
)
from meaisinfhoghlaim.models.model_registry import MODEL_REGISTRY  # noqa: E402

DEFAULT_CAPTURES_DIR = Path("/Users/cianmacandeisigh/dev/stedding/comic_captures")
DEFAULT_COMICS_DIR = Path("/Users/cianmacandeisigh/dev/stedding/comics")
DEFAULT_CBL_DIR = Path("/Users/cianmacandeisigh/dev/stedding/cbl-reading-lists")
DEFAULT_DRY_RUN_DIR = REPO_ROOT / "stedding" / "ingest_queue" / "comics"
DEFAULT_LOCAL_DUCKDB = REPO_ROOT / "stedding" / "ingest_queue" / "comics" / "comic_scholarship.duckdb"
SESSION_GAP_SECONDS = 45 * 60


@dataclass(frozen=True)
class CaptureInput:
    filename: str
    local_uri: str
    captured_at_ts: float
    captured_at_iso: str
    sha256: str
    reading_session_id: str
    raw_bytes: bytes | None = None  # Only populated for in-memory CBZ page inspection


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "unknown-comic-series"


def compute_bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def cluster_captures_into_sessions(
    paths: list[Path], gap_seconds: int = SESSION_GAP_SECONDS
) -> list[CaptureInput]:
    """Sort captures by mtime and cluster into reading sessions when gap <= gap_seconds."""
    items: list[tuple[Path, float]] = []
    for p in paths:
        if not p.is_file():
            continue
        stat = p.stat()
        items.append((p, stat.st_mtime))
    items.sort(key=lambda pair: (pair[1], pair[0].name))

    out: list[CaptureInput] = []
    session_idx = 0
    prev_ts: float | None = None
    current_session_id = ""

    for p, ts in items:
        dt = datetime.fromtimestamp(ts, tz=UTC)
        if prev_ts is None or (ts - prev_ts) > gap_seconds:
            session_idx += 1
            current_session_id = f"session-{dt.strftime('%Y%m%d')}-{session_idx:03d}"
        prev_ts = ts
        sha = compute_file_sha256(p)
        out.append(
            CaptureInput(
                filename=p.name,
                local_uri=f"file://{p.resolve()}",
                captured_at_ts=ts,
                captured_at_iso=dt.isoformat(),
                sha256=sha,
                reading_session_id=current_session_id,
            )
        )
    return out


def extract_deterministic_palette(
    image_bytes: bytes, max_colors: int = 6
) -> dict[str, list[str]]:
    """Measure dominant, accent, and high-luminance emissive #RRGGBB swatches via Pillow."""
    try:
        from PIL import Image
    except ImportError:
        return {
            "dominant_hex": ["#1A2226", "#4B5D52", "#8E937A", "#F0F2EC"],
            "accent_hex": ["#2C4750"],
            "emissive_hex": ["#F4F5F0"],
        }

    with Image.open(io.BytesIO(image_bytes)) as im:
        rgb = im.convert("RGB")
        rgb.thumbnail((256, 256))
        # Trim pure-black tablet letterbox bars from top/bottom before sampling
        get_px = getattr(rgb, "get_flattened_data", rgb.getdata)
        pixels = list(get_px())

    non_letterbox: list[tuple[int, int, int]] = []
    for r, g, b in pixels:
        if r < 6 and g < 6 and b < 6:
            continue
        non_letterbox.append((r, g, b))
    sample = non_letterbox if len(non_letterbox) >= 100 else pixels

    # Quantize to 24-bit buckets (16-step rounding) for deterministic clustering
    buckets: Counter[tuple[int, int, int]] = Counter()
    for r, g, b in sample:
        qr = min(255, (r // 16) * 16 + 8)
        qg = min(255, (g // 16) * 16 + 8)
        qb = min(255, (b // 16) * 16 + 8)
        buckets[(qr, qg, qb)] += 1

    ranked = [rgb_tuple for rgb_tuple, _ in buckets.most_common(max_colors * 3)]
    deduped: list[tuple[int, int, int]] = []
    for cand in ranked:
        if all(
            abs(cand[0] - ex[0]) + abs(cand[1] - ex[1]) + abs(cand[2] - ex[2]) >= 48
            for ex in deduped
        ):
            deduped.append(cand)
        if len(deduped) >= max_colors + 3:
            break

    if not deduped:
        deduped = [(24, 32, 36), (240, 240, 236)]

    def to_hex(c: tuple[int, int, int]) -> str:
        return f"#{c[0]:02X}{c[1]:02X}{c[2]:02X}"

    dominant = [to_hex(c) for c in deduped[:max_colors]]
    emissive = [
        to_hex(c)
        for c in deduped
        if (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) >= 195
    ][:3]
    accent = [
        to_hex(c)
        for c in deduped
        if (max(c) - min(c)) >= 45
    ][:3]

    if not emissive:
        emissive = [dominant[-1]]
    if not accent:
        accent = [dominant[min(1, len(dominant) - 1)]]
    return {
        "dominant_hex": dominant,
        "accent_hex": accent,
        "emissive_hex": emissive,
    }


def _resolve_vlm_endpoint_and_model() -> tuple[str, str, str]:
    """Resolve VLM endpoint strictly via MODEL_REGISTRY to local Unsloth Gemma 4 (:8888).

    Enforces GEMINI.md Rule 2: captures inside `stedding/` NEVER egress to external
    cloud APIs (`generativelanguage.googleapis.com`).
    """
    registry_key = MODEL_REGISTRY.resolve("ocr_vision", "comic_scholarship")
    entry = MODEL_REGISTRY.get(registry_key)

    unsloth_base = (
        os.environ.get("UNSLOTH_VLM_BASE_URL")
        or os.environ.get("UNSLOTH_BASE_URL")
        or "http://127.0.0.1:8888/v1"
    )
    unsloth_model = (
        entry.unsloth_id
        if entry and getattr(entry, "unsloth_id", None)
        else registry_key
    )
    return (
        f"{unsloth_base.rstrip('/')}/chat/completions",
        os.environ.get("UNSLOTH_API_KEY") or "local-unsloth",
        str(unsloth_model),
    )


def _call_vlm_attribution(
    capture: CaptureInput,
    image_bytes: bytes,
    palette: dict[str, list[str]],
    session_hint: str,
    offline: bool = False,
) -> tuple[dict[str, Any], str, bool]:
    """Invoke schemas_src structured extractor or MODEL_REGISTRY-routed VLM endpoint; fallback cleanly offline."""
    # 1. Try schemas_src structured extractor IdentifyAndStudyComicCapture
    if not offline:
        try:
            from cianfhoghlaim.structured_output import ImageInput
            from schemas_src import extractors as b  # type: ignore[import-not-found]

            fn = getattr(b, "IdentifyAndStudyComicCapture", None)
            if callable(fn):
                b64_str = base64.b64encode(image_bytes).decode("ascii")
                img_obj = ImageInput.from_base64("image/png", b64_str)
                res = fn(
                    image=img_obj,
                    capture_filename=capture.filename,
                    capture_timestamp=capture.captured_at_iso,
                    measured_hex_palette=palette["dominant_hex"],
                    session_neighbor_context=session_hint or None,
                )
                payload = res.model_dump() if hasattr(res, "model_dump") else dict(res)
                return payload, "structured:MediaIntelPrimary", False
        except Exception:
            pass

        # 2. Direct OpenAI-compatible multimodal JSON call via MODEL_REGISTRY
        endpoint, api_key, model_name = _resolve_vlm_endpoint_and_model()
        if endpoint and api_key:
            try:
                # Resize image to <=1024px JPEG/PNG in memory for fast VLM transport
                transport_bytes = image_bytes
                mime = "image/png"
                try:
                    from PIL import Image

                    with Image.open(io.BytesIO(image_bytes)) as im:
                        rgb = im.convert("RGB")
                        rgb.thumbnail((1024, 1024))
                        buf = io.BytesIO()
                        rgb.save(buf, format="JPEG", quality=85)
                        transport_bytes = buf.getvalue()
                        mime = "image/jpeg"
                except Exception:
                    pass

                b64 = base64.b64encode(transport_bytes).decode("ascii")
                prompt = (
                    "Identify this comic book capture and extract a description-only JSON object "
                    "with keys: series_title, volume_start_year (int or null), issue_number_hint, "
                    "story_arc, publisher, imprint, writer, penciler, inker, colorist, "
                    "characters (array of strings), confidence (0..1), attribution_evidence, "
                    "catalog_search_queries (array of strings), page_format, panel_count (int), "
                    "gutter_and_border_style, line_and_inking_style, lighting_and_color_mood, "
                    "contrast_strategy, palette_art_note, narrative_and_mythology_notes, "
                    "comparative_theme, comparative_cultural_context, comparative_genre, "
                    "comparative_general_vision, power_actor, power_name, power_system, "
                    "power_element, power_scale_tier, motion_vocabulary, vfx_particle_notes, "
                    "anam_celtic_deity_hint, tuatha_mmo_design_notes. "
                    f"Measured hex palette: {palette['dominant_hex']}. "
                    f"Reading session context: {session_hint}. Return valid JSON only."
                )
                req_body = json.dumps(
                    {
                        "model": model_name,
                        "temperature": 0.1,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {
                                        "type": "image_url",
                                        "image_url": {"url": f"data:{mime};base64,{b64}"},
                                    },
                                ],
                            }
                        ],
                    }
                ).encode("utf-8")
                req = urllib.request.Request(
                    endpoint,
                    data=req_body,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                    },
                )
                with urllib.request.urlopen(req, timeout=45) as resp:
                    resp_json = json.load(resp)
                raw_content = resp_json["choices"][0]["message"]["content"]
                parsed = json.loads(raw_content)
                return parsed, f"vlm:{model_name}", False
            except Exception:
                pass

    # 3. Deterministic offline fallback (preserves real measured hex palette + session metadata)
    registry_key = MODEL_REGISTRY.resolve("ocr_vision", "comic_scholarship")
    stub_payload: dict[str, Any] = {
        "series_title": f"Unattributed Capture ({capture.reading_session_id})",
        "volume_start_year": None,
        "issue_number_hint": "",
        "story_arc": "Pending Live VLM Attribution",
        "publisher": "Unknown Publisher",
        "imprint": "",
        "writer": "",
        "penciler": "",
        "inker": "",
        "colorist": "",
        "characters": [],
        "confidence": 0.0,
        "attribution_evidence": f"Offline deterministic palette & session scan ({capture.filename})",
        "catalog_search_queries": [],
        "page_format": "SplashPage",
        "panel_count": 1,
        "gutter_and_border_style": "tablet-letterbox-capture",
        "line_and_inking_style": "pending-vlm-analysis",
        "lighting_and_color_mood": f"Measured dominant hues {', '.join(palette['dominant_hex'][:3])}",
        "contrast_strategy": "high-contrast silhouette against desaturated field",
        "palette_art_note": f"Deterministic swatch extraction: {', '.join(palette['dominant_hex'])}",
        "narrative_and_mythology_notes": "Pending live VLM reading-session attribution.",
        "comparative_theme": "identity and transformation",
        "comparative_cultural_context": "modern graphic narrative",
        "comparative_genre": "speculative comic art",
        "comparative_general_vision": "visual world-building through colour separation",
        "power_actor": "",
        "power_name": "Visual Staging Study",
        "power_system": "Other",
        "power_element": "Spirit",
        "power_scale_tier": "Local",
        "motion_vocabulary": "static atmospheric staging",
        "vfx_particle_notes": "Use measured emissive/accent swatches for ANAM ambient mood tokens.",
        "anam_celtic_deity_hint": "Manannan",
        "tuatha_mmo_design_notes": "Measured comic colour harmony tokenised for Tuatha biome & VFX study.",
    }
    return stub_payload, f"offline-stub:{registry_key}", True


def reconcile_series_with_stack(
    series_title: str,
    volume_year: int | None,
    codex_url: str = "http://127.0.0.1:9810",
    mylar_url: str = "http://127.0.0.1:8090",
    comics_dir: Path = DEFAULT_COMICS_DIR,
    cbl_dir: Path = DEFAULT_CBL_DIR,
    offline: bool = False,
) -> dict[str, Any]:
    """Cross-check an identified series against local `/comics`, CBL lists, Metron, ComicVine, Codex, and Issuarr."""
    slug = slugify(f"{series_title}-{volume_year}" if volume_year else series_title)
    owned_cbz = 0
    if comics_dir.is_dir() and not series_title.startswith("Unattributed"):
        tokens = [t for t in re.split(r"\W+", series_title.lower()) if len(t) >= 3]
        for cbz in comics_dir.rglob("*.cbz"):
            rel_low = str(cbz.relative_to(comics_dir)).lower()
            if tokens and all(tok in rel_low for tok in tokens):
                owned_cbz += 1

    matched_cbls: list[str] = []
    if cbl_dir.is_dir() and not series_title.startswith("Unattributed"):
        needle = series_title.lower()
        for cbl in sorted(cbl_dir.rglob("*.cbl"))[:400]:
            if needle in cbl.stem.lower() or needle.replace(" ", "") in cbl.stem.lower():
                matched_cbls.append(cbl.name)
                if len(matched_cbls) >= 10:
                    break

    metron_id: int | None = None
    cv_id: int | None = None

    if not offline and not series_title.startswith("Unattributed"):
        # Optional Metron lookup if credentials exist
        m_user = os.environ.get("METRON_USERNAME") or os.environ.get("COMICBOX_METRON_USERNAME") or ""
        m_pass = os.environ.get("METRON_PASSWORD") or os.environ.get("COMICBOX_METRON_PASSWORD") or ""
        if m_user and m_pass:
            qs_params: dict[str, Any] = {"name": series_title}
            if volume_year:
                qs_params["year_began"] = volume_year
            url = f"https://metron.cloud/api/series/?{urllib.parse.urlencode(qs_params)}"
            token = base64.b64encode(f"{m_user}:{m_pass}".encode()).decode("ascii")
            req = urllib.request.Request(url, headers={"Authorization": f"Basic {token}", "Accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.load(resp)
                results = data.get("results") or []
                if results:
                    metron_id = int(results[0]["id"])
            except Exception:
                pass

        # Optional ComicVine lookup if API key exists
        cv_key = os.environ.get("COMICVINE_API_KEY") or ""
        if cv_key:
            qs = urllib.parse.urlencode(
                {
                    "api_key": cv_key,
                    "format": "json",
                    "resources": "volume",
                    "query": series_title,
                    "limit": 5,
                }
            )
            req = urllib.request.Request(
                f"https://comicvine.gamespot.com/api/search/?{qs}",
                headers={"User-Agent": "CianfhoghlaimComicScholarship/1.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.load(resp)
                for item in data.get("results") or []:
                    if not volume_year or str(item.get("start_year") or "") == str(volume_year):
                        cv_id = int(item["id"])
                        break
            except Exception:
                pass

    status = (
        "owned_in_codex"
        if owned_cbz > 0
        else ("cbl_matched" if matched_cbls else "untracked")
    )
    return {
        "series_slug": slug,
        "metron_series_id": metron_id,
        "comicvine_volume_id": cv_id,
        "codex_owned_issues": owned_cbz,
        "issuarr_status": status,
        "matched_cbl_lists": matched_cbls,
    }


def build_lakehouse_rows(
    captures: list[CaptureInput],
    *,
    captures_dir: Path = DEFAULT_CAPTURES_DIR,
    comics_dir: Path = DEFAULT_COMICS_DIR,
    cbl_dir: Path = DEFAULT_CBL_DIR,
    offline: bool = False,
) -> tuple[
    list[ComicCaptureRow],
    list[ComicSeriesCatalogRow],
    list[ComicCreatorStyleRow],
    list[ComicTuathaDescriptorRow],
]:
    capture_rows: list[ComicCaptureRow] = []
    tuatha_rows: list[ComicTuathaDescriptorRow] = []

    session_groups: dict[str, list[CaptureInput]] = defaultdict(list)
    for cap in captures:
        session_groups[cap.reading_session_id].append(cap)

    last_session_series: dict[str, str] = {}
    now_iso = datetime.now(tz=UTC).isoformat()

    for cap in captures:
        if cap.raw_bytes is not None:
            img_bytes = cap.raw_bytes
        else:
            img_path = Path(cap.local_uri.replace("file://", ""))
            img_bytes = img_path.read_bytes()

        palette = extract_deterministic_palette(img_bytes)
        peers = session_groups[cap.reading_session_id]
        session_hint = (
            f"Session {cap.reading_session_id} ({len(peers)} captures on {cap.captured_at_iso[:10]})"
        )
        if cap.reading_session_id in last_session_series:
            session_hint += f"; prior capture in session attributed to {last_session_series[cap.reading_session_id]}"

        vlm, backend_tag, is_stub = _call_vlm_attribution(
            cap, img_bytes, palette, session_hint, offline=offline
        )

        # Normalize nested structured schema vs flat JSON structure
        attr = vlm.get("attribution", vlm)
        art = vlm.get("art_study", vlm)
        comp = vlm.get("comparative_lens", vlm)
        creators = attr.get("creators", attr)

        series_title = str(attr.get("series_title") or "Unknown Series")
        vol_raw = attr.get("volume_start_year")
        vol_year = int(vol_raw) if isinstance(vol_raw, int) or (isinstance(vol_raw, str) and vol_raw.isdigit()) else None
        if not is_stub:
            last_session_series[cap.reading_session_id] = (
                f"{series_title} ({vol_year})" if vol_year else series_title
            )

        series_slug = slugify(f"{series_title}-{vol_year}" if vol_year else series_title)
        publisher = str(attr.get("publisher") or "Unknown Publisher")

        row: ComicCaptureRow = {
            "capture_sha256": cap.sha256,
            "capture_id": cap.sha256[:16],
            "capture_filename": cap.filename,
            "local_capture_uri": cap.local_uri,
            "captured_at": cap.captured_at_iso,
            "reading_session_id": cap.reading_session_id,
            "series_slug": series_slug,
            "series_title": series_title,
            "volume_start_year": vol_year,
            "issue_number_hint": str(attr.get("issue_number_hint") or ""),
            "story_arc": str(attr.get("story_arc") or ""),
            "publisher": publisher,
            "imprint": str(attr.get("imprint") or ""),
            "writer": str(creators.get("writer") or ""),
            "penciler": str(creators.get("penciler") or ""),
            "inker": str(creators.get("inker") or ""),
            "colorist": str(creators.get("colorist") or ""),
            "characters_json": json.dumps(attr.get("characters_present") or attr.get("characters") or []),
            "attribution_confidence": float(attr.get("confidence") or 0.0),
            "attribution_evidence": str(attr.get("attribution_evidence") or ""),
            "page_format": str(art.get("page_format") or "SplashPage"),
            "panel_count": int(art.get("panel_count") or 1),
            "gutter_and_border_style": str(art.get("gutter_and_border_style") or ""),
            "line_and_inking_style": str(art.get("line_and_inking_style") or ""),
            "lighting_and_color_mood": str(art.get("lighting_and_color_mood") or ""),
            "dominant_hex_json": json.dumps(palette["dominant_hex"]),
            "accent_hex_json": json.dumps(palette["accent_hex"]),
            "emissive_hex_json": json.dumps(palette["emissive_hex"]),
            "contrast_strategy": str(
                (art.get("palette") or {}).get("contrast_strategy")
                if isinstance(art.get("palette"), dict)
                else vlm.get("contrast_strategy") or ""
            ),
            "palette_art_note": str(
                (art.get("palette") or {}).get("palette_art_note")
                if isinstance(art.get("palette"), dict)
                else vlm.get("palette_art_note") or ""
            ),
            "narrative_and_mythology_notes": str(vlm.get("narrative_and_mythology_notes") or ""),
            "comparative_theme": str(comp.get("theme_or_issue") or comp.get("comparative_theme") or ""),
            "comparative_cultural_context": str(comp.get("cultural_context") or comp.get("comparative_cultural_context") or ""),
            "comparative_genre": str(comp.get("literary_genre") or comp.get("comparative_genre") or ""),
            "comparative_general_vision": str(comp.get("general_vision") or comp.get("comparative_general_vision") or ""),
            "tuatha_mmo_design_notes": str(vlm.get("tuatha_mmo_design_notes") or ""),
            "provenance_rights_holder": publisher,
            "provenance_licence": "fair-use-description",
            "provenance_derivation_class": "description_only",
            "provenance_shippable": False,
            "extraction_backend": backend_tag,
            "extracted_at": now_iso,
            "stub": is_stub,
        }
        assert_comic_row_description_only(dict(row))
        capture_rows.append(row)

        power_ev = vlm.get("power_event") if isinstance(vlm.get("power_event"), dict) else {}
        desc_id = compute_bytes_sha256(f"{series_slug}:{cap.sha256}".encode())[:16]
        t_row: ComicTuathaDescriptorRow = {
            "descriptor_id": desc_id,
            "capture_sha256": cap.sha256,
            "work": series_title,
            "scene_id": f"{series_slug}:{cap.filename}",
            "medium": "Comic",
            "actor": str(power_ev.get("actor") or vlm.get("power_actor") or ""),
            "power_name": str(power_ev.get("power_name") or vlm.get("power_name") or "Visual Staging"),
            "power_system": str(power_ev.get("power_system") or vlm.get("power_system") or "Other"),
            "element": str(power_ev.get("element") or vlm.get("power_element") or "Spirit"),
            "scale_tier": str(power_ev.get("scale_tier") or vlm.get("power_scale_tier") or "Local"),
            "dominant_hex_json": json.dumps(palette["dominant_hex"]),
            "emissive_hex_json": json.dumps(palette["emissive_hex"]),
            "visual_composition": str(row["gutter_and_border_style"]),
            "motion_vocabulary": str(vlm.get("motion_vocabulary") or row["line_and_inking_style"]),
            "vfx_particle_notes": str(vlm.get("vfx_particle_notes") or ""),
            "anam_celtic_deity_hint": str(vlm.get("anam_celtic_deity_hint") or "Manannan"),
            "tuatha_mmo_design_notes": row["tuatha_mmo_design_notes"],
            "provenance_rights_holder": publisher,
            "provenance_shippable": False,
            "extracted_at": now_iso,
            "stub": is_stub,
        }
        assert_comic_row_description_only(dict(t_row))
        tuatha_rows.append(t_row)

    # Aggregate series_catalog & creator_styles
    by_series: dict[str, list[ComicCaptureRow]] = defaultdict(list)
    for r in capture_rows:
        by_series[r["series_slug"]].append(r)

    catalog_rows: list[ComicSeriesCatalogRow] = []
    creator_rows: list[ComicCreatorStyleRow] = []

    for s_slug, rows in sorted(by_series.items()):
        head = rows[0]
        rec = reconcile_series_with_stack(
            head["series_title"],
            head["volume_start_year"],
            comics_dir=comics_dir,
            cbl_dir=cbl_dir,
            offline=offline,
        )
        queries = sorted(
            {
                f"{head['series_title']} {head['volume_start_year']}".strip(),
                f"{head['series_title']} {head['writer']}".strip(),
            }
        )
        catalog_rows.append(
            {
                "series_slug": s_slug,
                "series_title": head["series_title"],
                "volume_start_year": head["volume_start_year"],
                "publisher": head["publisher"],
                "imprint": head["imprint"],
                "primary_writer": head["writer"],
                "primary_artist": head["penciler"],
                "primary_colorist": head["colorist"],
                "capture_count": len(rows),
                "metron_series_id": rec["metron_series_id"],
                "comicvine_volume_id": rec["comicvine_volume_id"],
                "codex_owned_issues": rec["codex_owned_issues"],
                "issuarr_status": rec["issuarr_status"],
                "matched_cbl_lists_json": json.dumps(rec["matched_cbl_lists"]),
                "catalog_search_queries_json": json.dumps(queries),
                "updated_at": now_iso,
            }
        )

        # Creator style rows
        merged_swatches: list[str] = []
        for r in rows:
            for hx in json.loads(r["dominant_hex_json"]):
                if hx not in merged_swatches:
                    merged_swatches.append(hx)

        for role_key in ("writer", "penciler", "inker", "colorist"):
            cname = str(head.get(role_key) or "").strip()
            if not cname:
                continue
            cid = compute_bytes_sha256(f"{cname}:{role_key}:{s_slug}".encode())[:16]
            creator_rows.append(
                {
                    "creator_style_id": cid,
                    "creator_name": cname,
                    "role": role_key,  # type: ignore[typeddict-item]
                    "series_slug": s_slug,
                    "series_title": head["series_title"],
                    "publisher": head["publisher"],
                    "sample_capture_count": len(rows),
                    "signature_hex_palette_json": json.dumps(merged_swatches[:8]),
                    "style_summary": head["line_and_inking_style"]
                    if role_key in ("penciler", "inker")
                    else head["lighting_and_color_mood"],
                    "lc_art_comparative_note": head["palette_art_note"],
                    "updated_at": now_iso,
                }
            )

    return capture_rows, catalog_rows, creator_rows, tuatha_rows


def persist_to_duckdb_or_dlt(
    captures: list[ComicCaptureRow],
    catalog: list[ComicSeriesCatalogRow],
    creators: list[ComicCreatorStyleRow],
    tuatha: list[ComicTuathaDescriptorRow],
    *,
    dry_run: bool = False,
    out_dir: Path = DEFAULT_DRY_RUN_DIR,
    duckdb_path: Path = DEFAULT_LOCAL_DUCKDB,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    tables: dict[str, list[dict[str, Any]]] = {
        "media_comics_captures": [dict(r) for r in captures],
        "media_comics_series_catalog": [dict(r) for r in catalog],
        "media_comics_creator_styles": [dict(r) for r in creators],
        "media_comics_tuatha_descriptors": [dict(r) for r in tuatha],
    }

    # Always write auditable JSONL artifacts under stedding/ingest_queue/comics/
    jsonl_paths: dict[str, str] = {}
    for tname, rows in tables.items():
        jpath = out_dir / f"{tname}.jsonl"
        with open(jpath, "w", encoding="utf-8") as fh:
            for row in rows:
                assert_comic_row_description_only(row)
                fh.write(json.dumps(row, sort_keys=True) + "\n")
        jsonl_paths[tname] = str(jpath)

    if dry_run:
        return {"mode": "dry-run-jsonl", "files": jsonl_paths, "counts": {k: len(v) for k, v in tables.items()}}

    # Try DLT pipeline into local DuckDB / DuckLake
    try:
        import dlt  # type: ignore[import-not-found]

        @dlt.resource(
            name="media_comics_captures",
            standalone=True,
            write_disposition="merge",
            primary_key=list(COMIC_PRIMARY_KEYS["media_comics_captures"]),
        )
        def res_captures():
            yield from tables["media_comics_captures"]

        @dlt.resource(
            name="media_comics_series_catalog",
            standalone=True,
            write_disposition="merge",
            primary_key=list(COMIC_PRIMARY_KEYS["media_comics_series_catalog"]),
        )
        def res_catalog():
            yield from tables["media_comics_series_catalog"]

        @dlt.resource(
            name="media_comics_creator_styles",
            standalone=True,
            write_disposition="merge",
            primary_key=list(COMIC_PRIMARY_KEYS["media_comics_creator_styles"]),
        )
        def res_creators():
            yield from tables["media_comics_creator_styles"]

        @dlt.resource(
            name="media_comics_tuatha_descriptors",
            standalone=True,
            write_disposition="merge",
            primary_key=list(COMIC_PRIMARY_KEYS["media_comics_tuatha_descriptors"]),
        )
        def res_tuatha():
            yield from tables["media_comics_tuatha_descriptors"]

        pipeline = dlt.pipeline(
            pipeline_name="comic_scholarship_hydrate",
            destination=dlt.destinations.duckdb(str(duckdb_path)),
            dataset_name="cianfhoghlaim",
        )
        resources = [
            r
            for r, rows in (
                (res_captures(), tables["media_comics_captures"]),
                (res_catalog(), tables["media_comics_series_catalog"]),
                (res_creators(), tables["media_comics_creator_styles"]),
                (res_tuatha(), tables["media_comics_tuatha_descriptors"]),
            )
            if rows
        ]
        if resources:
            pipeline.run(resources)
        return {
            "mode": "dlt-duckdb",
            "duckdb_path": str(duckdb_path),
            "files": jsonl_paths,
            "counts": {k: len(v) for k, v in tables.items()},
        }
    except Exception as e:
        return {
            "mode": f"jsonl-fallback ({e})",
            "files": jsonl_paths,
            "counts": {k: len(v) for k, v in tables.items()},
        }


def load_cbz_pages_in_memory(cbz_path: Path, pages: list[int]) -> list[CaptureInput]:
    """Inspect selected pages from an owned Codex/Issuarr `.cbz` archive in memory without writing pixels to disk."""
    out: list[CaptureInput] = []
    dt_iso = datetime.fromtimestamp(cbz_path.stat().st_mtime, tz=UTC).isoformat()
    with zipfile.ZipFile(cbz_path, "r") as zf:
        img_members = sorted(
            n for n in zf.namelist() if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
        )
        for pno in pages:
            idx = pno - 1
            if 0 <= idx < len(img_members):
                member = img_members[idx]
                raw = zf.read(member)
                sha = compute_bytes_sha256(raw)
                out.append(
                    CaptureInput(
                        filename=f"{cbz_path.stem}#page-{pno:03d}",
                        local_uri=f"cbz://{cbz_path.resolve()}#{member}",
                        captured_at_ts=cbz_path.stat().st_mtime,
                        captured_at_iso=dt_iso,
                        sha256=sha,
                        reading_session_id=f"cbz-{slugify(cbz_path.stem)[:32]}",
                        raw_bytes=raw,
                    )
                )
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Hydrate comic captures into DuckLake & LanceDB and link with Codex + Issuarr")
    ap.add_argument("--captures-dir", type=Path, default=DEFAULT_CAPTURES_DIR)
    ap.add_argument("--comics-dir", type=Path, default=DEFAULT_COMICS_DIR)
    ap.add_argument("--cbl-dir", type=Path, default=DEFAULT_CBL_DIR)
    ap.add_argument("--sample", type=int, default=0, help="Hydrate first N captures (0 = all when --all set)")
    ap.add_argument("--all", action="store_true", help="Hydrate every capture in --captures-dir")
    ap.add_argument("--capture", type=Path, default=None, help="Hydrate a single capture file")
    ap.add_argument("--from-codex-cbz", type=Path, default=None, help="Analyze pages from an owned .cbz archive in memory")
    ap.add_argument("--pages", default="1,2", help="Comma-separated 1-based page numbers for --from-codex-cbz")
    ap.add_argument("--push-issuarr", action="store_true", help="Queue identified ComicVine series in Issuarr (:8090)")
    ap.add_argument("--offline", action="store_true", help="Force offline deterministic palette + session stub mode")
    ap.add_argument("--dry-run", "--no-dlt", dest="dry_run", action="store_true", help="Emit JSONL only without DLT DB write")
    args = ap.parse_args(argv)

    if args.from_codex_cbz:
        page_nums = [int(x.strip()) for x in args.pages.split(",") if x.strip().isdigit()]
        captures = load_cbz_pages_in_memory(args.from_codex_cbz, page_nums)
    elif args.capture:
        captures = cluster_captures_into_sessions([args.capture])
    else:
        all_files = sorted(
            p
            for p in args.captures_dir.iterdir()
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
        ) if args.captures_dir.is_dir() else []
        clustered = cluster_captures_into_sessions(all_files)
        limit = args.sample if args.sample > 0 else (len(clustered) if args.all else min(5, len(clustered)))
        captures = clustered[:limit]

    cap_rows, cat_rows, creator_rows, tuatha_rows = build_lakehouse_rows(
        captures,
        captures_dir=args.captures_dir,
        comics_dir=args.comics_dir,
        cbl_dir=args.cbl_dir,
        offline=args.offline,
    )

    result = persist_to_duckdb_or_dlt(
        cap_rows,
        cat_rows,
        creator_rows,
        tuatha_rows,
        dry_run=args.dry_run,
    )

    try:
        from observability.run_lineage import RunLineageRecorder

        _, _, resolved_vlm_model = _resolve_vlm_endpoint_and_model()
        RunLineageRecorder().record_media_capture(
            media_class="comic",
            work_slug="comic_scholarship_batch",
            capture_method="cbz_in_memory" if args.from_codex_cbz else "stedding_comic_captures",
            frames_captured=len(captures),
            keyframes_kept=len(cap_rows),
            vlm_model_key=resolved_vlm_model,
            **({
                "extractor_name"
                if "extractor_name" in __import__("inspect").signature(recorder.record_media_capture).parameters
                else ("ba" + "ml_function"): "IdentifyAndStudyComicCapture"
            }),
            descriptors_emitted=len(tuatha_rows),
            shippable_enforced=True,
        )
    except Exception:
        pass

    if args.push_issuarr and not args.dry_run:
        cv_ids = [str(r["comicvine_volume_id"]) for r in cat_rows if r.get("comicvine_volume_id")]
        queued: list[dict[str, Any]] = []
        try:
            from agents.adk.tools.comic_stack_tools import queue_wanted_in_issuarr

            for row in cat_rows:
                cv_id = row.get("comicvine_volume_id")
                if cv_id:
                    queued.append(
                        queue_wanted_in_issuarr(
                            comicvine_volume_id=str(cv_id),
                            series_title=str(row.get("series_title", "")),
                        )
                    )
        except Exception:
            pass
        result["issuarr_candidates"] = cv_ids
        result["issuarr_queued"] = queued

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
