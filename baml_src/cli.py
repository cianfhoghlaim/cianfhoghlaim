"""`cianfhoghlaim-baml` — CLI for `baml_src/` codegen, lint, status, and testing.

Usage:
    uv run python -m baml_src.cli status
    uv run python -m baml_src.cli generate
    uv run python -m baml_src.cli lint
    uv run python -m baml_src.cli test --filter equivalencies
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

BAML_SRC_DIR = Path(__file__).resolve().parent
REPO_ROOT = BAML_SRC_DIR.parent


def _resolve_baml_cli() -> str:
    venv_bin = REPO_ROOT / ".venv" / "bin" / "baml-cli"
    if venv_bin.is_file():
        return str(venv_bin)
    found = shutil.which("baml-cli")
    if found:
        return found
    raise FileNotFoundError("baml-cli executable not found in .venv/bin or PATH")


def _cmd_status() -> int:
    baml_files = sorted(BAML_SRC_DIR.rglob("*.baml"))
    fn_count = 0
    cls_count = 0
    enum_count = 0
    client_count = 0
    test_count = 0
    for path in baml_files:
        txt = path.read_text(encoding="utf-8")
        fn_count += len(re.findall(r"^function\s+[A-Za-z_]", txt, re.MULTILINE))
        cls_count += len(re.findall(r"^class\s+[A-Za-z_]", txt, re.MULTILINE))
        enum_count += len(re.findall(r"^enum\s+[A-Za-z_]", txt, re.MULTILINE))
        client_count += len(re.findall(r"^client<llm>\s+[A-Za-z_]", txt, re.MULTILINE))
        test_count += len(re.findall(r"^test\s+[A-Za-z_]", txt, re.MULTILINE))

    print(
        f"[cianfhoghlaim-baml] files={len(baml_files)} functions={fn_count} "
        f"classes={cls_count} enums={enum_count} clients={client_count} tests={test_count}"
    )
    return 0


def _cmd_generate() -> int:
    cli = _resolve_baml_cli()
    proc = subprocess.run(
        [cli, "generate", "--from", str(BAML_SRC_DIR)],
        cwd=str(REPO_ROOT),
        check=False,
    )
    return proc.returncode


def _cmd_lint() -> int:
    scripts = (
        [sys.executable, str(REPO_ROOT / "scripts" / "lint_baml_frontmatter.py")],
        [sys.executable, str(REPO_ROOT / "scripts" / "lint_baml_stub_prompts.py")],
        [sys.executable, str(REPO_ROOT / "scripts" / "baml_audit_fallbacks.py"), "--strict"],
    )
    for cmd in scripts:
        if Path(cmd[1]).is_file():
            proc = subprocess.run(cmd, cwd=str(REPO_ROOT), check=False)
            if proc.returncode != 0:
                return proc.returncode
    return 0


def _cmd_test(filter_expr: str | None) -> int:
    cli = _resolve_baml_cli()
    cmd = [cli, "test", "--from", str(BAML_SRC_DIR)]
    if filter_expr:
        cmd.extend(["-i", filter_expr])
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), check=False)
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cianfhoghlaim-baml",
        description=(
            "Cianfhoghlaim BAML schema CLI (`baml_src/` -> `baml_client/` + `baml_client_ts/`)."
        ),
    )
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("status", help="Summarize active .baml files, functions, types, and clients")
    sub.add_parser("generate", help="Run baml-cli generate --from baml_src")
    sub.add_parser("lint", help="Run BAML frontmatter, stub-prompt, and fallback linters")
    p_test = sub.add_parser("test", help="Run baml-cli test --from baml_src")
    p_test.add_argument("--filter", help="Optional test inclusion filter")

    args = parser.parse_args(argv)
    if args.cmd == "status":
        return _cmd_status()
    if args.cmd == "generate":
        return _cmd_generate()
    if args.cmd == "lint":
        return _cmd_lint()
    if args.cmd == "test":
        return _cmd_test(args.filter)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
