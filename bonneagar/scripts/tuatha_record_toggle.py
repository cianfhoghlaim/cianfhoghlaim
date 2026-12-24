#!/usr/bin/env python3
"""Toggleable RetroArch/libretro recording & state controller with manifest logging.

Sends UDP netcommand instructions (`RECORDING_TOGGLE`, `SAVE_STATE`,
`LOAD_STATE`) to RetroArch / libretro (`127.0.0.1:55355` by default) when
`--apply` is passed, and appends deterministic, description-only metadata
(`shippable: false`) to `stedding/game_captures/manifest.json`.

Defaults to `--dry-run`: prints the planned UDP payload and manifest entry
without opening sockets or modifying existing files on disk.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import socket
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 55355
DEFAULT_MANIFEST_PATH = Path("stedding/game_captures/manifest.json")
ALLOWED_COMMANDS = ("RECORDING_TOGGLE", "SAVE_STATE", "LOAD_STATE")


def _sha256_file(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _build_capture_id(
    game_slug: str, command: str, timestamp: str, rom_sha256: str | None
) -> str:
    seed = f"{game_slug}|{command}|{timestamp}|{rom_sha256 or 'none'}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]


def build_entry(
    *,
    game_slug: str,
    command: str,
    rom_path: Path | None,
    save_state_path: Path | None,
    bsv_path: Path | None,
    codec: str,
    gdrive_uri: str | None,
    host: str,
    port: int,
) -> dict[str, Any]:
    timestamp = datetime.now(UTC).isoformat()
    rom_sha256 = _sha256_file(rom_path)
    save_state_sha256 = _sha256_file(save_state_path)
    capture_id = _build_capture_id(game_slug, command, timestamp, rom_sha256)
    resolved_gdrive = gdrive_uri or (
        f"gdrive:cianfhoghlaim_raw/media_processed/game_captures/{game_slug}/{capture_id}/"
    )
    return {
        "capture_id": capture_id,
        "timestamp": timestamp,
        "game_slug": game_slug,
        "command": command,
        "netcommand_target": f"{host}:{port}",
        "rom_sha256": rom_sha256,
        "save_state_sha256": save_state_sha256,
        "bsv_path": str(bsv_path) if bsv_path else None,
        "codec": codec,
        "gdrive_uri": resolved_gdrive,
        "shippable": False,
    }


def _send_udp(host: str, port: int, command: str) -> None:
    payload = f"{command}\n".encode("ascii")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(2.0)
        sock.sendto(payload, (host, port))


def _append_manifest(manifest_path: Path, entry: dict[str, Any]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    if manifest_path.is_file():
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        if isinstance(existing, list):
            records = [r for r in existing if isinstance(r, dict)]
        elif isinstance(existing, dict) and isinstance(existing.get("captures"), list):
            records = [r for r in existing["captures"] if isinstance(r, dict)]
    records.append(entry)
    manifest_path.write_text(
        json.dumps({"captures": records}, indent=2) + "\n",
        encoding="utf-8",
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Toggle RetroArch/libretro recording via netcommand UDP and log metadata."
    )
    parser.add_argument(
        "--command",
        choices=ALLOWED_COMMANDS,
        default="RECORDING_TOGGLE",
        help="RetroArch netcommand UDP verb (default: RECORDING_TOGGLE).",
    )
    parser.add_argument(
        "--game-slug",
        default="default-game",
        help="Short slug identifying the game session.",
    )
    parser.add_argument("--rom-path", type=Path, default=None, help="Optional user-owned ROM path (hashed only).")
    parser.add_argument(
        "--save-state-path",
        type=Path,
        default=None,
        help="Optional save-state (.sav/.state) path (hashed only).",
    )
    parser.add_argument("--bsv-path", type=Path, default=None, help="Optional RetroArch .bsv input replay path.")
    parser.add_argument(
        "--codec",
        default="hevc_videotoolbox",
        help="Target capture/compression codec (default: hevc_videotoolbox).",
    )
    parser.add_argument("--gdrive-uri", default=None, help="Optional override Google Drive destination URI.")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Netcommand host (default: {DEFAULT_HOST}).")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Netcommand UDP port (default: {DEFAULT_PORT}).")
    parser.add_argument(
        "--manifest-path",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help=f"Output manifest JSON path (default: {DEFAULT_MANIFEST_PATH}).",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True, help="Preview only (default).")
    mode.add_argument("--apply", action="store_true", help="Send UDP packet and append manifest.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    apply_mode = bool(args.apply)
    entry = build_entry(
        game_slug=args.game_slug,
        command=args.command,
        rom_path=args.rom_path,
        save_state_path=args.save_state_path,
        bsv_path=args.bsv_path,
        codec=args.codec,
        gdrive_uri=args.gdrive_uri,
        host=args.host,
        port=args.port,
    )

    if not apply_mode:
        print(json.dumps({"mode": "dry-run", "manifest_path": str(args.manifest_path), "entry": entry}, indent=2))
        return 0

    _send_udp(args.host, args.port, args.command)
    _append_manifest(args.manifest_path, entry)
    print(json.dumps({"mode": "applied", "manifest_path": str(args.manifest_path), "entry": entry}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
