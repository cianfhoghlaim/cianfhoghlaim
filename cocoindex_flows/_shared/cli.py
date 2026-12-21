"""cianfhoghlaim-cocoindex — CLI & partial-subject update helper for CocoIndex 1.4 Apps.

Supports:
  - `cocoindex update --select <subject>` partial subject/target updates
  - `conformance` command running the R1-R4 AST conformance checker
  - `list` command listing all discovered active CocoIndex 1.4 Apps
  - `status` command reporting embedder, conformance, and canonical LanceDB tables
  - `blob-config` command emitting Lance Blob V2 multimodal column config
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Sequence

from .cocoindex_query_api import CANONICAL_APP_TABLE_MAP
from .lance_blob_v2 import (
    DEFAULT_MULTIMODAL_BLOB_COLUMNS,
    LanceBlobV2ColumnConfig,
    build_multimodal_blob_v2_table_options,
)

V1_APPS = tuple(sorted(CANONICAL_APP_TABLE_MAP.keys()))


def build_cocoindex_update_cmd(
    app_target: str,
    *,
    select: Sequence[str] | str | None = None,
    live: bool = False,
    cocoindex_bin: str = "cocoindex",
) -> list[str]:
    """Construct a `cocoindex update [--select ...] [-L] <app_target>` argv list."""
    cmd: list[str] = [cocoindex_bin, "update"]
    if live:
        cmd.append("-L")
    if select:
        items = [select] if isinstance(select, str) else list(select)
        for item in items:
            cleaned = item.strip()
            if cleaned:
                cmd.extend(["--select", cleaned])
    cmd.append(app_target)
    return cmd


def run_partial_subject_update(
    app_target: str,
    *,
    select: Sequence[str] | str | None = None,
    live: bool = False,
    dry_run: bool = False,
) -> subprocess.CompletedProcess[str] | list[str]:
    """Run (or preview when `dry_run=True`) `cocoindex update --select ...`."""
    cmd = build_cocoindex_update_cmd(app_target, select=select, live=live)
    if dry_run:
        return cmd
    return subprocess.run(cmd, check=False, text=True, capture_output=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cianfhoghlaim-cocoindex",
        description="CocoIndex 1.4 CLI wrapper (partial `--select` updates, R1-R4 conformance, status, Lance Blob V2).",
    )
    sub = parser.add_subparsers(dest="cmd")

    p_index = sub.add_parser("index", help="Index one v1 App (supports --select)")
    p_index.add_argument("--app", required=True)
    p_index.add_argument(
        "--select",
        action="append",
        default=[],
        help="Partial subject/key selector forwarded to `cocoindex update --select`",
    )
    p_index.add_argument("--live", action="store_true", help="Run in -L live mode")
    p_index.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved cocoindex command without executing",
    )

    p_update = sub.add_parser(
        "update",
        help="Run `cocoindex update --select` partial subject update",
    )
    p_update.add_argument("target", help="CocoIndex App module:app target or name")
    p_update.add_argument(
        "--select",
        action="append",
        default=[],
        help="Subject/key selector(s) passed to `cocoindex update --select`",
    )
    p_update.add_argument("--live", action="store_true", help="Run in -L live mode")
    p_update.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved cocoindex command without executing",
    )

    sub.add_parser("conformance", help="Run the R1-R4 4-rule conformance linter")
    sub.add_parser("list", help="List discovered CocoIndex 1.4 Apps")
    p_status = sub.add_parser("status", help="Show CocoIndex 1.4 fleet status or single app details")
    p_status.add_argument("--app", default=None, help="Optional App name to inspect")
    sub.add_parser("blob-config", help="Print default Lance Blob V2 multimodal column config JSON")

    args = parser.parse_args(argv)

    if args.cmd in ("index", "update"):
        target = args.app if args.cmd == "index" else args.target
        cmd = build_cocoindex_update_cmd(target, select=args.select, live=args.live)
        if args.dry_run:
            print(" ".join(cmd))
            return 0
        proc = subprocess.run(cmd, check=False)
        return proc.returncode

    if args.cmd == "conformance":
        from ..infrastructure.cocoindex_v1_conformance import run_conformance_check_sync

        summary = run_conformance_check_sync()
        print(summary.summary())
        return 0 if summary.all_passed else 1

    if args.cmd == "list":
        from cocoindex_flows import V1_APPS as discovered_apps

        for app_name in discovered_apps or V1_APPS:
            table = CANONICAL_APP_TABLE_MAP.get(app_name, "")
            suffix = f" -> {table}" if table else ""
            print(f"{app_name}{suffix}")
        return 0

    if args.cmd == "status":
        from cocoindex_flows import V1_APPS as discovered_apps

        from .._shared._lifespan import EMBED_DIM, EMBED_MODEL, LANCEDB_URI
        from ..infrastructure.cocoindex_v1_conformance import run_conformance_check_sync

        summary = run_conformance_check_sync()
        payload = {
            "embed_model": EMBED_MODEL,
            "embed_dim": EMBED_DIM,
            "lancedb_uri": LANCEDB_URI,
            "discovered_apps_count": len(discovered_apps),
            "conformance_total_modules": summary.total_apps,
            "conformance_passing": summary.passing_apps,
            "conformance_failing": summary.failing_apps,
        }
        if args.app:
            payload["app"] = args.app
            payload["lance_table"] = CANONICAL_APP_TABLE_MAP.get(args.app, args.app)
        print(json.dumps(payload, indent=2))
        return 0 if summary.all_passed else 1

    if args.cmd == "blob-config":
        opts = build_multimodal_blob_v2_table_options(DEFAULT_MULTIMODAL_BLOB_COLUMNS)
        print(json.dumps(opts, indent=2))
        return 0

    parser.print_help()
    return 0


__all__ = [
    "DEFAULT_MULTIMODAL_BLOB_COLUMNS",
    "V1_APPS",
    "LanceBlobV2ColumnConfig",
    "build_cocoindex_update_cmd",
    "build_multimodal_blob_v2_table_options",
    "main",
    "run_partial_subject_update",
]


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
