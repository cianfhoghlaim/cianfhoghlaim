"""orchestration.cli — Real CLI wrapper over Dagster 1.13 `dg` and `dagster` commands.

Replaces the legacy 69-line print-only stub (and fixes the `leabharlann.takout.embedding` typo).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run(cmd: list[str]) -> int:
    return subprocess.call(cmd, cwd=str(REPO_ROOT))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cianfhoghlaim-orchestration",
        description="Dagster 1.13 dg Components CLI for orchestration.definitions",
    )
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("check", help="Validate all Dagster definitions via `dg check defs`")
    sub.add_parser("list", help="List all Dagster assets/jobs/sensors via `dg list defs`")
    sub.add_parser("components", help="List registered dg Components via `dg list components`")
    sub.add_parser("dev", help="Launch Dagster UI for orchestration.definitions")

    p_mat = sub.add_parser("materialize", help="Materialize one or more assets")
    p_mat.add_argument("select", help="Asset selection expression (e.g. 'group:ingestion')")

    args = parser.parse_args(argv)
    dg = shutil.which("dg") or str(REPO_ROOT / ".venv" / "bin" / "dg")
    dagster = shutil.which("dagster") or str(REPO_ROOT / ".venv" / "bin" / "dagster")

    if args.cmd == "check":
        return _run([dg, "check", "defs"])
    if args.cmd == "list":
        return _run([dg, "list", "defs"])
    if args.cmd == "components":
        return _run([dg, "list", "components"])
    if args.cmd == "dev":
        return _run([dagster, "dev", "-m", "orchestration.definitions"])
    if args.cmd == "materialize":
        return _run([dagster, "asset", "materialize", "-m", "orchestration.definitions", "--select", args.select])

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
