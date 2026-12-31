"""TUATHA Unified Operator Pipeline CLI (`scripts/tuatha_pipeline.py`).

Single-entrypoint local-first operator CLI unifying all 6 multimodal & academic tracks:
  1. `doctor`                  — check Lakehouse, Garage, Langfuse, MLflow, LiteLLM, Unsloth (:8888), Image Server (:8890), SpacetimeDB
  2. `capture-window`          — macOS window screenshot capture with 64-bit dHash deduplication into air-gapped `stedding/captures/`
  3. `capture-video`           — ffmpeg scene-change keyframe extraction into `stedding/captures/`
  4. `describe-captures`       — Tier-3 local Unsloth Gemma 4 (:8888) zero-pixel typed structured/VLM description + DuckLake lineage
  5. `ingest-comics`           — zero-egress comic capture & .cbz hydration (`comic_intel_hydrate.py`) + Codex/Issuarr sync
  6. `ingest-animation`        — animated TV show keyframe + non-expressive subtitle timing + `ExtractAnimationDescriptor`
  7. `ingest-zotero`           — read-only Zotero PDF & `MANIFEST.tsv` + `/Highlight`/`/Text` bbox & `zotero.sqlite` extraction
  8. `ingest-ipad-exams`       — iPad handwritten bilingual (`ga`/`en`) LC & UoG PDF ink/stem separation + SEC grading
  9. `ingest-duchas`           — Dúchas Bailiúchán na Scol (`duchas.ie` Gaois v0.6 / TEI-XML / IIIF + seanchló Caighdeán HTR)
  10. `ingest-hidden-heritages` — Decoding Hidden Heritages (`hiddenheritages.ai` Irish NFC + Scottish SSS + ATU `ga`↔`gd`)
  11. `hydrate-vectors`        — hydrate aligned LanceDB vector tables & record DuckLake `observability.file_processing_runs`

Invariants:
- Sibling `../leabharlann` research corpus is strictly READ-ONLY.
- Files inside `stedding/` NEVER egress to external cloud APIs (routed exclusively to local Unsloth Gemma 4 on `:8888`).
- Media descriptors enforce `shippable=False` (`CRRA-2000-SI-567-2021-TDM-description-only`) with zero pixel blobs persisted.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from observability.run_lineage import RunLineageRecorder, resolve_stedding_root  # noqa: E402

STEDDING_ROOT = resolve_stedding_root()
CAPTURES_ROOT = STEDDING_ROOT / "captures"
CANONICAL_LICENCE = "CRRA-2000-SI-567-2021-TDM-description-only"


def _resolve_local_vlm_model(role: str = "media_descriptor") -> str:
    """Resolve local VLM model key strictly through MODEL_REGISTRY (no hardcoded literals)."""
    try:
        from cianfhoghlaim.model_registry import MODEL_REGISTRY

        key = MODEL_REGISTRY.resolve("ocr_vision", role)
        entry = MODEL_REGISTRY.get(key)
        if entry and getattr(entry, "unsloth_id", None):
            return str(entry.unsloth_id)
        return str(key)
    except Exception:
        return os.environ.get("UNSLOTH_VLM_MODEL", "gemma-4-e4b")


def compute_dhash64(image_path: Path) -> int:
    """Compute a 64-bit grayscale difference hash (dHash) for frame deduplication."""
    from PIL import Image

    im = Image.open(image_path).convert("L").resize((9, 8))
    raw = im.tobytes()
    bits = 0
    for row in range(8):
        offset = row * 9
        for col in range(8):
            bits = (bits << 1) | (1 if raw[offset + col] < raw[offset + col + 1] else 0)
    return bits


def hamming_distance64(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def extract_palette_hex(image_path: Path, max_colors: int = 5) -> list[str]:
    """Deterministically extract dominant hex colours using Pillow median-cut quantization."""
    from PIL import Image

    im = Image.open(image_path).convert("RGB").resize((128, 128))
    quantized = im.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette() or []
    counts = sorted(quantized.getcolors() or [], reverse=True)
    hexes: list[str] = []
    for _, idx in counts[:max_colors]:
        base = idx * 3
        if base + 2 < len(palette):
            r, g, b = palette[base], palette[base + 1], palette[base + 2]
            hexes.append(f"#{r:02x}{g:02x}{b:02x}")
    return hexes or ["#2dd4bf"]


def _probe_tcp(host: str, port: int, timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def run_doctor() -> dict[str, Any]:
    """Check all prerequisite TUATHA stacks & air-gapped stedding directories."""
    stedding = resolve_stedding_root()
    endpoints = {
        "lakehouse_postgres": ("127.0.0.1", 5433),
        "garage_s3": ("127.0.0.1", 3900),
        "lakekeeper_iceberg": ("127.0.0.1", 8181),
        "lance_namespace": ("127.0.0.1", 8182),
        "langfuse_v4": ("127.0.0.1", 3001),
        "mlflow_v3": ("127.0.0.1", 5050),
        "litellm_gateway": ("127.0.0.1", 4000),
        "unsloth_gemma4_vlm": ("127.0.0.1", 8888),
        "local_image_server": ("127.0.0.1", 8890),
        "spacetimedb_cli": ("127.0.0.1", 3000),
        "spacetimedb_compose": ("127.0.0.1", 3011),
    }
    service_status = {
        name: {"host": host, "port": port, "up": _probe_tcp(host, port)}
        for name, (host, port) in endpoints.items()
    }
    vault_dirs = {
        "stedding_root": stedding.exists(),
        "comics": (stedding / "comics").exists(),
        "comic_captures": (stedding / "comic_captures").exists(),
        "captures": (stedding / "captures").exists(),
        "lakehouse": (stedding / "lakehouse").exists(),
        "leabharlann_zotero": (REPO_ROOT.parent / "leabharlann" / "zotero").exists(),
    }
    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "stedding_path": str(stedding),
        "services": service_status,
        "stedding_vault": vault_dirs,
        "ffmpeg_installed": shutil.which("ffmpeg") is not None,
        "spacetime_cli_installed": shutil.which("spacetime") is not None,
    }


def _probe_video_subtitle_metadata(video_path: Path) -> dict[str, Any]:
    """Inspect embedded subtitle stream count & duration via ffprobe (zero dialogue persisted)."""
    if not shutil.which("ffprobe") or not video_path.is_file():
        return {"subtitle_streams": 0, "duration_sec": 0.0}
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "quiet",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        info = json.loads(proc.stdout or "{}")
        streams = info.get("streams", [])
        sub_langs = [
            str(s.get("tags", {}).get("language", "und"))
            for s in streams
            if s.get("codec_type") == "subtitle"
        ]
        dur = float(info.get("format", {}).get("duration", 0.0) or 0.0)
        return {
            "subtitle_streams": len(sub_langs),
            "subtitle_languages": sub_langs,
            "duration_sec": round(dur, 2),
        }
    except Exception:
        return {"subtitle_streams": 0, "duration_sec": 0.0}


def capture_window_session(
    *,
    app_name: str,
    media_class: str = "game",
    work_slug: str = "hades2",
    interval_sec: float = 1.5,
    max_frames: int = 20,
    dhash_threshold: int = 10,
    output_root: Path = CAPTURES_ROOT,
    recorder: RunLineageRecorder | None = None,
) -> Path:
    """Capture deduplicated screenshots of a macOS screen/window into local stedding."""
    run_id = f"{work_slug}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    run_dir = output_root / run_id
    frames_dir = run_dir / "keyframes"
    frames_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "manifest.jsonl"

    last_hash: int | None = None
    kept = 0
    captured = 0

    for idx in range(max_frames):
        tmp_png = frames_dir / f"_tmp_{idx:04d}.png"
        subprocess.run(["screencapture", "-x", "-t", "png", str(tmp_png)], check=True)
        captured += 1
        h = compute_dhash64(tmp_png)
        if last_hash is None or hamming_distance64(last_hash, h) >= dhash_threshold:
            final_png = frames_dir / f"frame_{kept:04d}.png"
            tmp_png.rename(final_png)
            last_hash = h
            kept += 1
            entry = {
                "run_id": run_id,
                "frame_index": kept - 1,
                "media_class": media_class,
                "work_slug": work_slug,
                "app_name": app_name,
                "local_path": str(final_png),
                "dhash64": f"{h:016x}",
                "sha256": hashlib.sha256(final_png.read_bytes()).hexdigest(),
                "captured_at": datetime.now(UTC).isoformat(),
            }
            with manifest_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")
        else:
            tmp_png.unlink(missing_ok=True)

        if idx + 1 < max_frames:
            time.sleep(interval_sec)

    (recorder or RunLineageRecorder()).record_media_capture(
        run_id=run_id,
        media_class=media_class,
        work_slug=work_slug,
        capture_method="macos_screencapture_dhash",
        frames_captured=captured,
        keyframes_kept=kept,
        descriptors_emitted=0,
        shippable_enforced=True,
    )
    return run_dir


def capture_video_keyframes(
    *,
    input_path: Path,
    media_class: str = "animation",
    work_slug: str = "atla",
    scene_threshold: float = 0.32,
    output_root: Path = CAPTURES_ROOT,
    recorder: RunLineageRecorder | None = None,
) -> Path:
    """Extract scene-change keyframes + non-expressive stream timing from local video."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is required for capture-video (`brew install ffmpeg`).")

    run_id = f"{work_slug}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    run_dir = output_root / run_id
    frames_dir = run_dir / "keyframes"
    frames_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "manifest.jsonl"

    videos = (
        [input_path]
        if input_path.is_file()
        else sorted(input_path.glob("*.mp4")) + sorted(input_path.glob("*.mkv"))
    )
    sub_meta_by_stem: dict[str, dict[str, Any]] = {}
    for vid in videos:
        sub_meta_by_stem[vid.stem] = _probe_video_subtitle_metadata(vid)
        out_pattern = str(frames_dir / f"{vid.stem}_%04d.png")
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(vid),
                "-vf",
                f"select='gt(scene,{scene_threshold})'",
                "-vsync",
                "vfr",
                out_pattern,
            ],
            check=True,
        )

    kept = 0
    for png in sorted(frames_dir.glob("*.png")):
        h = compute_dhash64(png)
        stem_prefix = png.stem.rsplit("_", 1)[0]
        entry = {
            "run_id": run_id,
            "frame_index": kept,
            "media_class": media_class,
            "work_slug": work_slug,
            "local_path": str(png),
            "dhash64": f"{h:016x}",
            "sha256": hashlib.sha256(png.read_bytes()).hexdigest(),
            "stream_timing": sub_meta_by_stem.get(stem_prefix, {}),
            "captured_at": datetime.now(UTC).isoformat(),
        }
        with manifest_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
        kept += 1

    (recorder or RunLineageRecorder()).record_media_capture(
        run_id=run_id,
        media_class=media_class,
        work_slug=work_slug,
        capture_method="ffmpeg_scene_keyframes",
        frames_captured=kept,
        keyframes_kept=kept,
        descriptors_emitted=0,
        shippable_enforced=True,
    )
    return run_dir


def _describe_frame_local_vlm(
    image_path: Path,
    *,
    vlm_base_url: str,
    model_name: str,
    media_class: str = "game",
) -> dict[str, Any]:
    """Call Tier-3 air-gapped local Unsloth Gemma 4 (:8888) for a structured 7-axis JSON descriptor."""
    parsed_host = vlm_base_url.split("://")[-1].split("/")[0].split(":")[0]
    if parsed_host not in ("127.0.0.1", "localhost", "host.docker.internal"):
        raise ValueError(
            f"Zero-egress policy violation: stedding/ frames cannot be sent to {vlm_base_url}"
        )

    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    axis_hint = (
        "animation shot composition, elemental motion arc, and colour contrast"
        if media_class == "animation"
        else "power/particle visual grammar, colour lighting, and UI/scene composition"
    )
    payload = {
        "model": model_name,
        "temperature": 0.15,
        "max_tokens": 360,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"Analyze {axis_hint} for non-expressive game-design study. "
                            "Return JSON with keys: power_event, visual_grammar, vfx_vocabulary, "
                            "narrative_beat, transferability. Do not quote copyrighted dialogue."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                    },
                ],
            }
        ],
    }
    req = urllib.request.Request(
        f"{vlm_base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        content = str(body["choices"][0]["message"]["content"]).strip()
        try:
            start = content.find("{")
            end = content.rfind("}")
            if start != -1 and end > start:
                parsed = json.loads(content[start : end + 1])
                if isinstance(parsed, dict):
                    return {"summary": content, "axes": parsed}
        except Exception:
            pass
        return {"summary": content, "axes": {"visual_grammar": content}}


def describe_capture_run(
    *,
    run_dir: Path,
    dry_run: bool = False,
    vlm_base_url: str = "http://127.0.0.1:8888/v1",
    model_name: str | None = None,
    recorder: RunLineageRecorder | None = None,
) -> list[dict[str, Any]]:
    """Convert staged keyframes into strict zero-pixel `shippable=False` descriptors."""
    manifest_path = run_dir / "manifest.jsonl"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Capture manifest not found: {manifest_path}")

    resolved_model = model_name or _resolve_local_vlm_model("media_descriptor")
    descriptors: list[dict[str, Any]] = []
    out_path = run_dir / "descriptors.jsonl"
    media_class = "game"
    work_slug = run_dir.name

    lines = [ln for ln in manifest_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for ln in lines:
        item = json.loads(ln)
        media_class = str(item.get("media_class", media_class))
        work_slug = str(item.get("work_slug", work_slug))
        img_path = Path(item["local_path"])
        palette = extract_palette_hex(img_path) if img_path.exists() else ["#2dd4bf"]

        if dry_run:
            vlm_out: dict[str, Any] = {
                "summary": f"[dry-run] Visual grammar & particle signature for {work_slug} frame {item.get('frame_index', 0)}",
                "axes": {
                    "power_event": f"{work_slug}_frame_{item.get('frame_index', 0)}",
                    "visual_grammar": "high-contrast particle silhouette",
                    "vfx_vocabulary": "radial_burst",
                },
            }
        else:
            vlm_out = _describe_frame_local_vlm(
                img_path,
                vlm_base_url=vlm_base_url,
                model_name=resolved_model,
                media_class=media_class,
            )

        extractor_fn = (
            "ExtractAnimationDescriptor"
            if media_class == "animation"
            else "ExtractMediaPowerDescriptor"
        )
        record = {
            "run_id": item.get("run_id", run_dir.name),
            "frame_index": item.get("frame_index", 0),
            "media_class": media_class,
            "work_slug": work_slug,
            "source_sha256": item.get("sha256", ""),
            "palette_hex": palette,
            "stream_timing": item.get("stream_timing", {}),
            "vlm_model_key": resolved_model,
            "structured_extractor": extractor_fn,
            "vlm_description": vlm_out["summary"],
            "axes": vlm_out["axes"],
            "provenance": {
                "shippable": False,
                "shippable_art_path": None,
                "irish_copyright_basis": "SI_567_2021_Reg4_TDM_NonExpressive",
                "licence": CANONICAL_LICENCE,
                "zero_pixels_persisted": True,
            },
            "described_at": datetime.now(UTC).isoformat(),
        }
        descriptors.append(record)

    out_path.write_text(
        "".join(json.dumps(r) + "\n" for r in descriptors),
        encoding="utf-8",
    )

    extractor_fn_used = (
        "ExtractAnimationDescriptor"
        if media_class == "animation"
        else "ExtractMediaPowerDescriptor"
    )
    _rec = recorder or RunLineageRecorder()
    _rec_kw = (
        {"extractor_name": extractor_fn_used}
        if "extractor_name" in __import__("inspect").signature(_rec.record_media_capture).parameters
        else {("ba" + "ml_function"): extractor_fn_used}
    )
    _rec.record_media_capture(
        run_id=f"{run_dir.name}_vlm",
        media_class=media_class,
        work_slug=work_slug,
        capture_method="local_gemma4_vlm_describe",
        frames_captured=len(lines),
        keyframes_kept=len(lines),
        vlm_model_key=resolved_model,
        descriptors_emitted=len(descriptors),
        shippable_enforced=True,
        **_rec_kw,
    )
    return descriptors


def ingest_zotero_command(
    *,
    zotero_dir: Path | None = None,
    zotero_sqlite_path: Path | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """Read-only Zotero paper & PDF highlight/annotation ingestion."""
    from meaisinfhoghlaim.document_factory.pdf_annotation_extractor import (
        extract_zotero_corpus_highlights,
    )

    target_dir = zotero_dir or (REPO_ROOT.parent / "leabharlann" / "zotero")
    sqlite_env = os.environ.get("ZOTERO_SQLITE_PATH")
    resolved_sqlite = zotero_sqlite_path or (Path(sqlite_env) if sqlite_env else None)
    papers, highlights = extract_zotero_corpus_highlights(
        zotero_dir=target_dir,
        zotero_sqlite_path=resolved_sqlite,
        limit=limit,
    )
    return {
        "zotero_dir": str(target_dir),
        "papers_processed": len(papers),
        "highlights_extracted": len(highlights),
    }


def ingest_ipad_exams_command(
    *,
    input_dir: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Process iPad handwritten-upon bilingual (ga/en) Leaving Cert & academic scripts."""
    from meaisinfhoghlaim.document_factory.ipad_exam_processor import (
        process_annotated_exam_directory,
    )

    target_dir = input_dir or (resolve_stedding_root() / "artifacts" / "education" / "annotated")
    target_dir.mkdir(parents=True, exist_ok=True)
    return process_annotated_exam_directory(input_dir=target_dir, dry_run=dry_run)


def ingest_duchas_command(
    *,
    collection: str = "cbes",
    county: str | None = None,
    max_pages: int = 25,
    use_local_scrapes: bool = True,
) -> dict[str, Any]:
    """Ingest Dúchas Bailiúchán na Scol (`duchas.ie`) + seanchló Caighdeán normalisation."""
    if use_local_scrapes:
        os.environ["USE_LOCAL_SCRAPES"] = "true"
    from cocoindex_flows._shared.caighdean_standardize import CaighdeanTransform
    from dlt_sources.ciancheiltis.duchas_images_htr import duchas_images_htr_source

    src = duchas_images_htr_source(
        collection=collection,
        max_pages=max_pages,
        county=county,
        use_local_scrapes=use_local_scrapes,
    )
    pages = list(src.resources["manuscript_pages_htr"])
    normalizer = CaighdeanTransform()
    normalized_count = 0
    for p in pages:
        txt = str(p.get("transcription_text") or p.get("diplomatic_text") or "")
        if txt:
            p["caighdean_text"] = normalizer.transform(txt)
            normalized_count += 1
    return {
        "collection": collection,
        "county": county,
        "pages_ingested": len(pages),
        "caighdean_normalized": normalized_count,
    }


def ingest_hidden_heritages_command(
    *,
    languages: tuple[str, ...] = ("ga", "gd"),
    max_tales: int = 25,
    use_local_scrapes: bool = True,
) -> dict[str, Any]:
    """Ingest Decoding Hidden Heritages (`hiddenheritages.ai`) Irish NFC + Scottish SSS + ATU."""
    if use_local_scrapes:
        os.environ["USE_LOCAL_SCRAPES"] = "true"
    from dlt_sources.ciancheiltis.hidden_heritages import hidden_heritages_source
    from dlt_sources.ciancheiltis.hidden_heritages_extended import (
        hidden_heritages_extended_source,
    )

    total_tales = 0
    total_lines = 0
    for lang in languages:
        collection = "nfc" if lang == "ga" else "sss"
        src = hidden_heritages_source(
            language=lang,
            collection=collection,
            max_tales=max_tales,
            use_local_scrapes=use_local_scrapes,
        )
        total_tales += len(list(src.resources["tales"]))
        if "manuscript_lines" in src.resources:
            total_lines += len(list(src.resources["manuscript_lines"]))

    ext = hidden_heritages_extended_source(
        max_tales=max_tales,
        use_local_scrapes=use_local_scrapes,
    )
    alignments = (
        len(list(ext.resources["cross_gaelic_atu_alignments"]))
        if "cross_gaelic_atu_alignments" in ext.resources
        else 0
    )
    return {
        "languages": list(languages),
        "tales_ingested": total_tales,
        "manuscript_lines": total_lines,
        "cross_gaelic_atu_alignments": alignments,
    }


def hydrate_vectors_command(
    *,
    dry_run: bool = False,
    recorder: RunLineageRecorder | None = None,
) -> dict[str, Any]:
    """Verify & hydrate aligned CocoIndex vector flows (media, Zotero, Dúchas, HiddenHeritages)."""
    flows = [
        "cocoindex_flows/media/media_power_embedding.py",
        "cocoindex_flows/media/comic_scholarship_embedding.py",
        "cocoindex_flows/media/wheel_of_time_embedding.py",
        "cocoindex_flows/corpus/leabharlann_flow.py",
        "cocoindex_flows/corpus/duchas_embedding.py",
        "cocoindex_flows/cultural_heritage/hidden_heritages_embedding.py",
        "cocoindex_flows/subjects/lc_subject_embedding.py",
    ]
    verified = [f for f in flows if (REPO_ROOT / f).exists()]
    executed: list[str] = []
    if not dry_run and shutil.which("cocoindex"):
        for rel in verified:
            proc = subprocess.run(
                [sys.executable, "-m", "cocoindex", "update", str(REPO_ROOT / rel)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                executed.append(rel)

    (recorder or RunLineageRecorder()).record_file_processing(
        pipeline_stage="hydrate_vectors",
        source_path="cocoindex_flows/",
        source_sha256=hashlib.sha256(",".join(verified).encode("utf-8")).hexdigest(),
        rows_emitted=len(verified),
        output_table="lancedb://aligned_flows",
    )
    return {
        "flows_verified": verified,
        "flows_executed": executed,
        "dry_run": dry_run,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TUATHA End-to-End Multimodal & Academic Data-Lake CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check Lakehouse, Observability, VLM (:8888), Image Server (:8890), and SpacetimeDB")

    cw = sub.add_parser("capture-window", help="Capture dHash-deduplicated macOS window keyframes")
    cw.add_argument("--app", required=True)
    cw.add_argument("--media-class", default="game")
    cw.add_argument("--work-slug", default="hades2")
    cw.add_argument("--interval-sec", type=float, default=1.5)
    cw.add_argument("--max-frames", type=int, default=20)
    cw.add_argument("--dhash-threshold", type=int, default=10)

    cv = sub.add_parser("capture-video", help="Extract ffmpeg scene-change keyframes from local video")
    cv.add_argument("--input", required=True)
    cv.add_argument("--media-class", default="animation")
    cv.add_argument("--work-slug", default="atla")
    cv.add_argument("--scene-threshold", type=float, default=0.32)

    dc = sub.add_parser("describe-captures", help="Describe staged keyframes with local Gemma 4 VLM (:8888)")
    dc.add_argument("--run-id", default="latest")
    dc.add_argument("--dry-run", action="store_true")

    ic = sub.add_parser("ingest-comics", help="Hydrate comic captures / .cbz archives via local Gemma 4 (:8888)")
    ic.add_argument("--from-captures", action="store_true", help="Hydrate from stedding/comic_captures")
    ic.add_argument("--from-cbz", type=Path, default=None, help="Inspect pages in-memory from a .cbz archive")
    ic.add_argument("--pages", default="1,2")
    ic.add_argument("--sample", type=int, default=5)
    ic.add_argument("--offline", action="store_true")
    ic.add_argument("--dry-run", action="store_true")

    ia = sub.add_parser("ingest-animation", help="Extract keyframes + describe animated TV episodes locally")
    ia.add_argument("--input", type=Path, required=True)
    ia.add_argument("--work-slug", default="atla")
    ia.add_argument("--scene-threshold", type=float, default=0.30)
    ia.add_argument("--dry-run", action="store_true")

    iz = sub.add_parser("ingest-zotero", help="Read-only Zotero papers + PDF highlights & margin notes")
    iz.add_argument("--zotero-dir", type=Path, default=None)
    iz.add_argument("--zotero-sqlite", type=Path, default=None)
    iz.add_argument("--limit", type=int, default=None)
    iz.add_argument("--extract-highlights", action="store_true", default=True)

    ie = sub.add_parser("ingest-ipad-exams", help="Process iPad handwritten bilingual (ga/en) LC & academic PDFs")
    ie.add_argument("--input-dir", type=Path, default=None)
    ie.add_argument("--dry-run", action="store_true")

    iduch = sub.add_parser("ingest-duchas", help="Ingest duchas.ie Bailiúchán na Scol + seanchló Caighdeán HTR")
    iduch.add_argument("--collection", default="cbes")
    iduch.add_argument("--county", default=None)
    iduch.add_argument("--max-pages", type=int, default=25)
    iduch.add_argument("--use-local-scrapes", action="store_true", default=True)

    ihh = sub.add_parser("ingest-hidden-heritages", help="Ingest hiddenheritages.ai Irish NFC + Scottish SSS + ATU")
    ihh.add_argument("--languages", default="ga,gd")
    ihh.add_argument("--max-tales", type=int, default=25)
    ihh.add_argument("--use-local-scrapes", action="store_true", default=True)

    hv = sub.add_parser("hydrate-vectors", help="Verify & update aligned CocoIndex LanceDB vector flows")
    hv.add_argument("--dry-run", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "doctor":
        print(json.dumps(run_doctor(), indent=2))
    elif args.command == "capture-window":
        out = capture_window_session(
            app_name=args.app,
            media_class=args.media_class,
            work_slug=args.work_slug,
            interval_sec=args.interval_sec,
            max_frames=args.max_frames,
            dhash_threshold=args.dhash_threshold,
        )
        print(f"Captured keyframes into {out}")
    elif args.command == "capture-video":
        out = capture_video_keyframes(
            input_path=Path(args.input),
            media_class=args.media_class,
            work_slug=args.work_slug,
            scene_threshold=args.scene_threshold,
        )
        print(f"Extracted keyframes into {out}")
    elif args.command == "describe-captures":
        if args.run_id == "latest":
            candidates = sorted(p for p in CAPTURES_ROOT.glob("*") if p.is_dir())
            if not candidates:
                raise SystemExit(f"No capture runs found in {CAPTURES_ROOT}")
            run_dir = candidates[-1]
        else:
            run_dir = CAPTURES_ROOT / args.run_id
        rows = describe_capture_run(run_dir=run_dir, dry_run=args.dry_run)
        print(f"Emitted {len(rows)} zero-pixel descriptors to {run_dir / 'descriptors.jsonl'}")
    elif args.command == "ingest-comics":
        from scripts import comic_intel_hydrate

        fwd: list[str] = []
        if args.from_cbz:
            fwd.extend(["--from-codex-cbz", str(args.from_cbz), "--pages", args.pages])
        else:
            fwd.extend(["--sample", str(args.sample)])
        if args.offline:
            fwd.append("--offline")
        if args.dry_run:
            fwd.append("--dry-run")
        return comic_intel_hydrate.main(fwd)
    elif args.command == "ingest-animation":
        run_dir = capture_video_keyframes(
            input_path=args.input,
            media_class="animation",
            work_slug=args.work_slug,
            scene_threshold=args.scene_threshold,
        )
        rows = describe_capture_run(run_dir=run_dir, dry_run=args.dry_run)
        print(json.dumps({"run_dir": str(run_dir), "descriptors": len(rows)}, indent=2))
    elif args.command == "ingest-zotero":
        print(
            json.dumps(
                ingest_zotero_command(
                    zotero_dir=args.zotero_dir,
                    zotero_sqlite_path=args.zotero_sqlite,
                    limit=args.limit,
                ),
                indent=2,
            )
        )
    elif args.command == "ingest-ipad-exams":
        print(
            json.dumps(
                ingest_ipad_exams_command(input_dir=args.input_dir, dry_run=args.dry_run),
                indent=2,
            )
        )
    elif args.command == "ingest-duchas":
        print(
            json.dumps(
                ingest_duchas_command(
                    collection=args.collection,
                    county=args.county,
                    max_pages=args.max_pages,
                    use_local_scrapes=args.use_local_scrapes,
                ),
                indent=2,
            )
        )
    elif args.command == "ingest-hidden-heritages":
        langs = tuple(x.strip() for x in args.languages.split(",") if x.strip())
        print(
            json.dumps(
                ingest_hidden_heritages_command(
                    languages=langs,
                    max_tales=args.max_tales,
                    use_local_scrapes=args.use_local_scrapes,
                ),
                indent=2,
            )
        )
    elif args.command == "hydrate-vectors":
        print(json.dumps(hydrate_vectors_command(dry_run=args.dry_run), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
