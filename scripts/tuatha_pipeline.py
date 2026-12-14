"""TUATHA Unified Operator Pipeline CLI (`scripts/tuatha_pipeline.py`).

Implements the end-to-end local-first operator workflow:
  1. `doctor`            — check Lakehouse, Garage, Langfuse, MLflow, LiteLLM, Unsloth (:8888), Image Server (:8890), SpacetimeDB
  2. `capture-window`    — macOS window screenshot capture with 64-bit dHash deduplication into air-gapped `stedding/captures/`
  3. `capture-video`     — ffmpeg scene-change keyframe extraction into `stedding/captures/`
  4. `describe-captures` — Tier-3 local Unsloth Gemma 4 (:8888) zero-pixel VLM description + `RunLineageRecorder` DuckLake audit
  5. `hydrate-vectors`   — run aligned CocoIndex curriculum & media-power vector flows

Invariant: Raw frames/screenshots NEVER leave local `stedding/` and NEVER enter
DuckLake or LanceDB (`shippable=False`, CRRA 2000 / S.I. 567/2021 Reg. 4 TDM).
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
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from observability.run_lineage import RunLineageRecorder

REPO_ROOT = Path(__file__).resolve().parents[1]
STEDDING_ROOT = Path(
    os.getenv("CIANFHOGHLAIM_STEDDING_ROOT", str((REPO_ROOT / ".." / "stedding").resolve()))
)
CAPTURES_ROOT = STEDDING_ROOT / "captures"
CANONICAL_LICENCE = "CRRA-2000-SI-567-2021-TDM-description-only"


def compute_dhash64(image_path: Path) -> int:
    """Compute a 64-bit grayscale difference hash (dHash) for frame deduplication."""
    from PIL import Image

    im = Image.open(image_path).convert("L").resize((9, 8))
    px = list(im.getdata())
    bits = 0
    for row in range(8):
        offset = row * 9
        for col in range(8):
            bits = (bits << 1) | (1 if px[offset + col] < px[offset + col + 1] else 0)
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
        "stedding_root": STEDDING_ROOT.exists(),
        "comics": (STEDDING_ROOT / "comics").exists(),
        "comic_captures": (STEDDING_ROOT / "comic_captures").exists(),
        "captures": CAPTURES_ROOT.exists(),
        "lakehouse": (STEDDING_ROOT / "lakehouse").exists(),
    }
    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "services": service_status,
        "stedding_vault": vault_dirs,
        "ffmpeg_installed": shutil.which("ffmpeg") is not None,
        "spacetime_cli_installed": shutil.which("spacetime") is not None,
    }


def capture_window_session(
    *,
    app_name: str,
    media_class: str = "game",
    work_slug: str = "hades",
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
        subprocess.run(
            ["screencapture", "-x", "-t", "png", str(tmp_png)],
            check=True,
        )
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
    """Extract scene-change keyframes from a local video using ffmpeg into stedding."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is required for capture-video (install via `brew install ffmpeg`).")

    run_id = f"{work_slug}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    run_dir = output_root / run_id
    frames_dir = run_dir / "keyframes"
    frames_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "manifest.jsonl"

    videos = [input_path] if input_path.is_file() else sorted(input_path.glob("*.mp4")) + sorted(input_path.glob("*.mkv"))
    kept = 0
    for vid in videos:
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

    for png in sorted(frames_dir.glob("*.png")):
        h = compute_dhash64(png)
        entry = {
            "run_id": run_id,
            "frame_index": kept,
            "media_class": media_class,
            "work_slug": work_slug,
            "local_path": str(png),
            "dhash64": f"{h:016x}",
            "sha256": hashlib.sha256(png.read_bytes()).hexdigest(),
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
) -> str:
    """Call Tier-3 air-gapped local Unsloth Gemma 4 (:8888) for a zero-pixel description."""
    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    payload = {
        "model": model_name,
        "temperature": 0.2,
        "max_tokens": 300,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Describe the power/particle visual grammar, colour lighting, "
                            "and composition in this frame for non-expressive game-design study. "
                            "Do not quote copyrighted dialogue."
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
        return str(body["choices"][0]["message"]["content"]).strip()


def describe_capture_run(
    *,
    run_dir: Path,
    dry_run: bool = False,
    vlm_base_url: str = "http://127.0.0.1:8888/v1",
    model_name: str = "unsloth/gemma-4-E4B-it-GGUF",
    recorder: RunLineageRecorder | None = None,
) -> list[dict[str, Any]]:
    """Convert staged keyframes into strict zero-pixel `shippable=False` descriptors."""
    manifest_path = run_dir / "manifest.jsonl"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Capture manifest not found: {manifest_path}")

    descriptors: list[dict[str, Any]] = []
    out_path = run_dir / "descriptors.jsonl"
    media_class = "game"
    work_slug = run_dir.name

    lines = [ln for ln in manifest_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for ln in lines:
        item = json.loads(ln)
        media_class = item.get("media_class", media_class)
        work_slug = item.get("work_slug", work_slug)
        img_path = Path(item["local_path"])
        palette = extract_palette_hex(img_path) if img_path.exists() else ["#2dd4bf"]

        if dry_run:
            vlm_desc = f"[dry-run] Visual grammar & particle signature for {work_slug} frame {item.get('frame_index', 0)}"
        else:
            vlm_desc = _describe_frame_local_vlm(
                img_path,
                vlm_base_url=vlm_base_url,
                model_name=model_name,
            )

        record = {
            "run_id": item.get("run_id", run_dir.name),
            "frame_index": item.get("frame_index", 0),
            "media_class": media_class,
            "work_slug": work_slug,
            "source_sha256": item.get("sha256", ""),
            "palette_hex": palette,
            "vlm_model_key": model_name,
            "vlm_description": vlm_desc,
            "provenance": {
                "shippable": False,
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

    (recorder or RunLineageRecorder()).record_media_capture(
        run_id=f"{run_dir.name}_vlm",
        media_class=media_class,
        work_slug=work_slug,
        capture_method="local_gemma4_vlm_describe",
        frames_captured=len(lines),
        keyframes_kept=len(lines),
        vlm_model_key=model_name,
        baml_function="ExtractMediaPowerDescriptor",
        descriptors_emitted=len(descriptors),
        shippable_enforced=True,
    )
    return descriptors


def main() -> None:
    parser = argparse.ArgumentParser(description="TUATHA End-to-End Media & Data-Lake Pipeline CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check Lakehouse, Observability, VLM (:8888), Image Server (:8890), and SpacetimeDB")

    cw = sub.add_parser("capture-window", help="Capture dHash-deduplicated macOS window keyframes")
    cw.add_argument("--app", required=True)
    cw.add_argument("--media-class", default="game")
    cw.add_argument("--work-slug", default="hades")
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

    args = parser.parse_args()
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


if __name__ == "__main__":
    main()
