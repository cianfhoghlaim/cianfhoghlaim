#!/usr/bin/env python3
"""MacBook-as-intermediary video compression & Plane-3 Google Drive offload.

Compresses screen recordings, game captures, or video assets locally using
Apple Silicon hardware encoding (`hevc_videotoolbox`), archival AV1
(`libsvtav1`), or portable HEVC (`libx265`), writes a SHA-256 provenance
manifest (`shippable: false` by default), and optionally offloads to Google
Drive via `rclone copy` with strict vault/cookie/profile excludes.

Defaults to `--dry-run` (zero ffmpeg/rclone/delete side effects).
Local pruning (`--prune-local-after-verify`) ONLY executes when `--apply` is
set AND `rclone check --one-way` exits 0.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final, Literal

CodecName = Literal["hevc_videotoolbox", "libsvtav1", "libx265"]

DEFAULT_GDRIVE_ROOT: Final[str] = os.getenv(
    "MEDIA_GDRIVE_ROOT",
    "gdrive:cianfhoghlaim_raw/media_processed",
)

DEFAULT_EXCLUDES: Final[tuple[str, ...]] = (
    "*.cookies*",
    "*profile*",
    "*.env*",
    "*vault*",
)


def choose_default_codec() -> CodecName:
    """Pick the best default video encoder for the current host."""
    if sys.platform == "darwin" and platform.machine() == "arm64":
        return "hevc_videotoolbox"
    return "libx265"


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 digest of a file without loading it fully into RAM."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def build_ffmpeg_cmd(
    input_path: Path,
    output_path: Path,
    *,
    codec: CodecName,
    crf: int = 24,
    quality: int = 60,
    preset: str = "medium",
    audio: bool = True,
    fps: int | None = None,
) -> list[str]:
    """Build a hardware-aware ffmpeg transcode command."""
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-i",
        str(input_path),
    ]
    if fps is not None:
        cmd.extend(["-r", str(fps)])

    if codec == "hevc_videotoolbox":
        cmd.extend(
            [
                "-c:v",
                "hevc_videotoolbox",
                "-q:v",
                str(quality),
                "-tag:v",
                "hvc1",
            ]
        )
    elif codec == "libsvtav1":
        cmd.extend(
            [
                "-c:v",
                "libsvtav1",
                "-crf",
                str(crf),
                "-preset",
                str(preset if preset.isdigit() else 6),
            ]
        )
    elif codec == "libx265":
        cmd.extend(
            [
                "-c:v",
                "libx265",
                "-crf",
                str(crf),
                "-preset",
                preset,
                "-tag:v",
                "hvc1",
            ]
        )
    else:
        raise ValueError(f"Unsupported codec: {codec!r}")

    if audio:
        cmd.extend(["-c:a", "aac", "-b:a", "128k"])
    else:
        cmd.append("-an")

    cmd.extend(["-movflags", "+faststart", str(output_path)])
    return cmd


def _exclude_args(excludes: tuple[str, ...] = DEFAULT_EXCLUDES) -> list[str]:
    args: list[str] = []
    for pattern in excludes:
        args.extend(["--exclude", pattern])
    return args


def build_rclone_copy_cmd(
    source_dir: Path,
    remote_dest: str,
    *,
    excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
) -> list[str]:
    """Build a safe `rclone copy` command with strict privacy excludes."""
    return [
        "rclone",
        "copy",
        str(source_dir),
        remote_dest,
        *_exclude_args(excludes),
    ]


def build_rclone_check_cmd(
    source_dir: Path,
    remote_dest: str,
    *,
    excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
) -> list[str]:
    """Build a one-way checksum verification command before any local prune."""
    return [
        "rclone",
        "check",
        "--one-way",
        str(source_dir),
        remote_dest,
        *_exclude_args(excludes),
    ]


@dataclass(frozen=True, slots=True)
class VideoJob:
    """Provenance record for a compressed intermediary video artifact."""

    kind: str
    slug: str
    codec: CodecName
    shippable: bool
    input_path: str
    output_path: str
    remote_dest: str
    input_sha256: str | None
    output_sha256: str | None
    input_bytes: int | None
    output_bytes: int | None
    created_at: str
    dry_run: bool
    verified_remote: bool = False
    pruned_local: bool = False


def write_manifest(manifest_path: Path, job: VideoJob) -> Path:
    """Write a sanitized JSON provenance manifest next to the processed output."""
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0.0",
        "excludes": list(DEFAULT_EXCLUDES),
        "job": asdict(job),
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def _default_output_ext(codec: CodecName) -> str:
    return ".mkv" if codec == "libsvtav1" else ".mp4"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="MacBook-as-intermediary video compression & Google Drive offload pipeline.",
    )
    parser.add_argument("--input", type=Path, default=None, help="Source video file path.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("stedding/media_processed"),
        help="Local staging directory for compressed output and manifest.json.",
    )
    parser.add_argument("--kind", default="game_captures", help="Media category (e.g. game_captures, browser_sessions).")
    parser.add_argument("--slug", default="sample", help="Deterministic item slug.")
    parser.add_argument(
        "--codec",
        choices=("hevc_videotoolbox", "libsvtav1", "libx265"),
        default=choose_default_codec(),
        help="Video codec (defaults to hevc_videotoolbox on Apple Silicon).",
    )
    parser.add_argument("--crf", type=int, default=24, help="CRF for libsvtav1 / libx265.")
    parser.add_argument("--quality", type=int, default=60, help="Quality (1-100) for hevc_videotoolbox.")
    parser.add_argument("--preset", default="medium", help="Encoder preset.")
    parser.add_argument("--fps", type=int, default=None, help="Optional output FPS override.")
    parser.add_argument("--no-audio", action="store_true", help="Strip audio track.")
    parser.add_argument("--shippable", action="store_true", help="Mark output shippable (default: false).")
    parser.add_argument("--gdrive-root", default=DEFAULT_GDRIVE_ROOT, help="rclone Google Drive destination root.")
    parser.add_argument("--skip-upload", action="store_true", help="Skip rclone copy even with --apply.")
    parser.add_argument(
        "--prune-local-after-verify",
        action="store_true",
        help="Delete local compressed output ONLY after `rclone check --one-way` passes (requires --apply).",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True, help="Print plan only (default).")
    mode.add_argument("--apply", action="store_true", help="Execute ffmpeg, manifest write, and rclone offload.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    dry_run = not args.apply
    codec: CodecName = args.codec
    remote_dest = f"{args.gdrive_root.rstrip('/')}/{args.kind}/{args.slug}/"
    stage_dir = args.output_dir / args.kind / args.slug
    input_path = args.input if args.input is not None else Path(f"<input:{args.slug}.mov>")
    output_path = stage_dir / f"{args.slug}{_default_output_ext(codec)}"
    manifest_path = stage_dir / "manifest.json"

    ffmpeg_cmd = build_ffmpeg_cmd(
        input_path,
        output_path,
        codec=codec,
        crf=args.crf,
        quality=args.quality,
        preset=args.preset,
        audio=not args.no_audio,
        fps=args.fps,
    )
    rclone_copy_cmd = build_rclone_copy_cmd(stage_dir, remote_dest)
    rclone_check_cmd = build_rclone_check_cmd(stage_dir, remote_dest)

    input_exists = args.input is not None and args.input.is_file()
    input_sha256 = sha256_file(args.input) if input_exists else None
    input_bytes = args.input.stat().st_size if input_exists else None

    if dry_run:
        plan = {
            "mode": "dry-run",
            "codec": codec,
            "shippable": bool(args.shippable),
            "stage_dir": str(stage_dir),
            "remote_dest": remote_dest,
            "excludes": list(DEFAULT_EXCLUDES),
            "ffmpeg_cmd": ffmpeg_cmd,
            "rclone_copy_cmd": rclone_copy_cmd,
            "rclone_check_cmd": rclone_check_cmd,
            "prune_local_after_verify": bool(args.prune_local_after_verify),
            "input_exists": input_exists,
            "input_bytes": input_bytes,
            "input_sha256": input_sha256,
        }
        print(json.dumps(plan, indent=2))
        return 0

    if not input_exists:
        print(f"ERROR: --input file does not exist: {args.input}", file=sys.stderr)
        return 2

    stage_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(ffmpeg_cmd, check=True)
    output_sha256 = sha256_file(output_path)
    output_bytes = output_path.stat().st_size

    job = VideoJob(
        kind=args.kind,
        slug=args.slug,
        codec=codec,
        shippable=bool(args.shippable),
        input_path=str(args.input),
        output_path=str(output_path),
        remote_dest=remote_dest,
        input_sha256=input_sha256,
        output_sha256=output_sha256,
        input_bytes=input_bytes,
        output_bytes=output_bytes,
        created_at=datetime.now(UTC).isoformat(),
        dry_run=False,
    )
    write_manifest(manifest_path, job)

    verified_remote = False
    pruned_local = False
    if not args.skip_upload:
        subprocess.run(rclone_copy_cmd, check=True)
        if args.prune_local_after_verify:
            check_res = subprocess.run(rclone_check_cmd, check=False)
            if check_res.returncode == 0:
                verified_remote = True
                output_path.unlink()
                pruned_local = True
            else:
                print(
                    "ERROR: rclone check --one-way failed; refusing to prune local file.",
                    file=sys.stderr,
                )
                return check_res.returncode
        job = VideoJob(
            kind=job.kind,
            slug=job.slug,
            codec=job.codec,
            shippable=job.shippable,
            input_path=job.input_path,
            output_path=job.output_path,
            remote_dest=job.remote_dest,
            input_sha256=job.input_sha256,
            output_sha256=job.output_sha256,
            input_bytes=job.input_bytes,
            output_bytes=job.output_bytes,
            created_at=job.created_at,
            dry_run=False,
            verified_remote=verified_remote,
            pruned_local=pruned_local,
        )
        write_manifest(manifest_path, job)

    print(json.dumps(asdict(job), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
