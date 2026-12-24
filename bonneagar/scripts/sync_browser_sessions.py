#!/usr/bin/env python3
"""Scan Chrome CDP session recordings and emit a sanitized manifest for lakehouse/GDrive/MLflow.

Zero cookies, browser profiles, tokens, or vault paths are ever read, logged, or uploaded.
Default mode (`--dry-run`) performs zero network, rclone, or MLflow writes.

Usage:
    # Preview and write sanitized manifest to stedding/browser_sessions/manifest.json:
    .venv/bin/python bonneagar/scripts/sync_browser_sessions.py --dry-run

    # CI graceful 0-file check:
    .venv/bin/python bonneagar/scripts/sync_browser_sessions.py --dry-run --brain-root /tmp/empty_brain_ci

    # Upload recordings + manifest to Google Drive (metadata-only MLflow logging optional):
    .venv/bin/python bonneagar/scripts/sync_browser_sessions.py --apply --log-mlflow \
        --prompt-slug pangolin-sso-debug --mlflow-prompt-uri prompts:/bonneagar-pangolin-private-diag@production
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
# Keep stedding/ at workspace root (/Users/.../dev/stedding) if present, else repo-local.
_WORKSPACE_STEDDING = REPO_ROOT.parent / "stedding"
DEFAULT_MANIFEST_PATH = (
    (_WORKSPACE_STEDDING if _WORKSPACE_STEDDING.is_dir() else REPO_ROOT / "stedding")
    / "browser_sessions"
    / "manifest.json"
)
DEFAULT_BRAIN_ROOT = Path.home() / ".gemini" / "antigravity" / "brain"
DEFAULT_RCLONE_REMOTE = os.getenv("CIANFHOGHLAIM_GDRIVE_REMOTE", "gdrive").rstrip(":")
DEFAULT_REMOTE_PREFIX = "cianfhoghlaim_raw/observability/browser_sessions"
DEFAULT_MLFLOW_EXPERIMENT = "bonneagar_browser_sessions"

STRICT_EXCLUDES: tuple[str, ...] = (
    "*.cookies*",
    "*profile*",
    "*.env*",
    "*vault*",
)


def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            hasher.update(chunk)
    return hasher.hexdigest()


def resolve_git_short_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(REPO_ROOT),
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out or "unknown"
    except Exception:
        return "unknown"


def discover_recordings(brain_root: Path, limit: int | None = None) -> list[Path]:
    """Return matching `recording*.mp4` files under `<brain_root>/*/` (graceful if missing)."""
    if not brain_root.is_dir():
        return []
    matches = sorted(
        (p for p in brain_root.glob("*/recording*.mp4") if p.is_file()),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if limit is not None and limit >= 0:
        return matches[:limit]
    return matches


def build_records(
    recordings: Sequence[Path],
    *,
    prompt_slug: str,
    commit_sha: str,
    commands: str,
    mlflow_prompt_uri: str,
    rclone_remote: str,
    remote_prefix: str,
) -> list[dict[str, Any]]:
    now_iso = datetime.now(UTC).isoformat()
    records: list[dict[str, Any]] = []
    for path in recordings:
        stat = path.stat()
        conv_id = path.parent.name
        sha256 = compute_sha256(path)
        remote_dir = f"{rclone_remote}:{remote_prefix.strip('/')}/{conv_id}/"
        records.append(
            {
                "recording_sha256": sha256,
                "conv_id": conv_id,
                "filename": path.name,
                "size_bytes": stat.st_size,
                "mtime_utc": datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(),
                "prompt_slug": prompt_slug,
                "commit_sha": commit_sha,
                "commands": commands,
                "mlflow_prompt_uri": mlflow_prompt_uri,
                "gdrive_remote_dir": remote_dir,
                "gdrive_uri": f"{remote_dir}{path.name}",
                "indexed_at_utc": now_iso,
            }
        )
    return records


def write_manifest(manifest_path: Path, payload: dict[str, Any]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def sync_to_gdrive(
    records: Sequence[dict[str, Any]],
    brain_root: Path,
    manifest_path: Path,
    *,
    rclone_remote: str,
    remote_prefix: str,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    exclude_args: list[str] = []
    for pat in STRICT_EXCLUDES:
        exclude_args.extend(["--exclude", pat])

    by_conv: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        by_conv.setdefault(rec["conv_id"], []).append(rec)

    for conv_id, conv_recs in sorted(by_conv.items()):
        conv_dir = brain_root / conv_id
        remote_dir = f"{rclone_remote}:{remote_prefix.strip('/')}/{conv_id}/"
        include_args: list[str] = []
        for rec in conv_recs:
            include_args.extend(["--include", rec["filename"]])
        cmd = [
            "rclone",
            "copy",
            str(conv_dir),
            remote_dir,
            *exclude_args,
            *include_args,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        results.append(
            {
                "conv_id": conv_id,
                "remote_dir": remote_dir,
                "files": len(conv_recs),
                "returncode": proc.returncode,
            }
        )
        # Copy sanitized manifest alongside each conversation folder
        m_cmd = ["rclone", "copyto", str(manifest_path), f"{remote_dir}manifest.json", *exclude_args]
        subprocess.run(m_cmd, capture_output=True, text=True, check=False)
    return results


def log_metadata_to_mlflow(
    manifest_path: Path,
    records: Sequence[dict[str, Any]],
    *,
    tracking_uri: str,
    experiment_name: str,
    commit_sha: str,
    prompt_slug: str,
    mlflow_prompt_uri: str,
) -> None:
    """Log metadata-only tags, params, and sanitized manifest JSON (NEVER raw `.mp4` bytes)."""
    import mlflow

    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)
    total_bytes = sum(int(r["size_bytes"]) for r in records)
    with mlflow.start_run(run_name=f"browser_sessions_{commit_sha}"):
        mlflow.set_tags(
            {
                "domain": "bonneagar",
                "component": "browser_cdp_sessions",
                "commit_sha": commit_sha,
                "prompt_slug": prompt_slug,
                "mlflow_prompt_uri": mlflow_prompt_uri,
                "raw_mp4_uploaded_to_mlflow": "false",
            }
        )
        mlflow.log_params(
            {
                "recording_count": len(records),
                "total_bytes": total_bytes,
                "conversation_count": len({r["conv_id"] for r in records}),
            }
        )
        mlflow.log_artifact(str(manifest_path), artifact_path="manifests")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan CDP browser session recordings into a sanitized manifest (and optional GDrive/MLflow sync)."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan recordings and write sanitized manifest only; no network/rclone/MLflow calls (default).",
    )
    mode.add_argument(
        "--apply",
        action="store_true",
        help="Upload recordings + sanitized manifest to Google Drive via rclone.",
    )
    parser.add_argument(
        "--log-mlflow",
        action="store_true",
        help="With --apply, log metadata-only run + manifest JSON to MLflow experiment bonneagar_browser_sessions.",
    )
    parser.add_argument(
        "--brain-root",
        type=Path,
        default=DEFAULT_BRAIN_ROOT,
        help=f"Antigravity brain root directory (default: {DEFAULT_BRAIN_ROOT}).",
    )
    parser.add_argument(
        "--manifest-path",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help=f"Output manifest JSON path (default: {DEFAULT_MANIFEST_PATH}).",
    )
    parser.add_argument("--prompt-slug", default="unspecified", help="Logical prompt slug associated with the session.")
    parser.add_argument("--commit-sha", default=None, help="Git commit SHA (default: git rev-parse --short HEAD).")
    parser.add_argument("--commands", default="", help="Optional sanitized command summary.")
    parser.add_argument("--mlflow-prompt-uri", default="", help="Optional MLflow prompt URI (e.g. prompts:/...@production).")
    parser.add_argument("--rclone-remote", default=DEFAULT_RCLONE_REMOTE, help="rclone remote name (default: gdrive).")
    parser.add_argument("--remote-prefix", default=DEFAULT_REMOTE_PREFIX, help="Remote path prefix on Google Drive.")
    parser.add_argument("--limit", type=int, default=None, help="Optional max number of recordings to scan.")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    commit_sha = args.commit_sha or resolve_git_short_sha()
    recordings = discover_recordings(args.brain_root, limit=args.limit)
    records = build_records(
        recordings,
        prompt_slug=args.prompt_slug,
        commit_sha=commit_sha,
        commands=args.commands,
        mlflow_prompt_uri=args.mlflow_prompt_uri,
        rclone_remote=args.rclone_remote.rstrip(":"),
        remote_prefix=args.remote_prefix,
    )
    payload: dict[str, Any] = {
        "schema_version": "v1",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "mode": "apply" if args.apply else "dry_run",
        "brain_root_exists": args.brain_root.is_dir(),
        "recording_count": len(records),
        "total_bytes": sum(int(r["size_bytes"]) for r in records),
        "commit_sha": commit_sha,
        "excludes": list(STRICT_EXCLUDES),
        "recordings": records,
    }
    write_manifest(args.manifest_path, payload)

    print(
        json.dumps(
            {
                "mode": payload["mode"],
                "manifest_path": str(args.manifest_path),
                "recording_count": payload["recording_count"],
                "total_bytes": payload["total_bytes"],
                "commit_sha": commit_sha,
            },
            indent=2,
        )
    )

    if not args.apply:
        return 0

    sync_results = sync_to_gdrive(
        records,
        args.brain_root,
        args.manifest_path,
        rclone_remote=args.rclone_remote.rstrip(":"),
        remote_prefix=args.remote_prefix,
    )
    print(json.dumps({"rclone_sync": sync_results}, indent=2))
    failed = any(r["returncode"] != 0 for r in sync_results)

    if args.log_mlflow:
        tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "https://mlflow.cianfhoghlaim.ie")
        log_metadata_to_mlflow(
            args.manifest_path,
            records,
            tracking_uri=tracking_uri,
            experiment_name=DEFAULT_MLFLOW_EXPERIMENT,
            commit_sha=commit_sha,
            prompt_slug=args.prompt_slug,
            mlflow_prompt_uri=args.mlflow_prompt_uri,
        )
        print(f"Logged metadata-only run to MLflow experiment '{DEFAULT_MLFLOW_EXPERIMENT}' at {tracking_uri}.")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
