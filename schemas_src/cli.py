"""`cianfhoghlaim-schemas` — CLI for `schemas_src/` status, lint/check, codegen, and smoke tests.

Usage:
    uv run python -m schemas_src.cli status
    uv run python -m schemas_src.cli lint
    uv run python -m schemas_src.cli check
    uv run python -m schemas_src.cli codegen
    uv run python -m schemas_src.cli test
"""
from __future__ import annotations

import argparse
import inspect
import json
import subprocess
import sys
from pathlib import Path

SCHEMAS_SRC_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCHEMAS_SRC_DIR.parent

_FORBIDDEN_IMPORT_PREFIXES: tuple[str, ...] = (
    "import " + "baml_py",
    "from " + "baml_py",
    "import " + "baml_client",
    "from " + "baml_client",
    "import " + "pydantic_ai",
    "from " + "pydantic_ai",
)


def _cmd_status() -> int:
    from pydantic import BaseModel

    from . import extractors, types

    enum_count = 0
    model_count = 0
    for name in dir(types):
        obj = getattr(types, name, None)
        if inspect.isclass(obj):
            if issubclass(obj, BaseModel) and obj is not BaseModel:
                model_count += 1
            elif hasattr(obj, "__members__"):
                enum_count += 1
    ext_count = len(extractors.EXTRACTORS)
    print(
        f"[cianfhoghlaim-schemas] models={model_count} enums={enum_count} "
        f"extractors={ext_count} runtime=pydantic-v2+google-genai+hf-transformers"
    )
    return 0


def _cmd_lint() -> int:
    """Verify zero legacy structured-DSL imports inside `schemas_src/` and valid Pydantic v2 JSON Schemas."""
    from pydantic import BaseModel

    from . import extractors, types

    violations: list[str] = []
    for py_file in SCHEMAS_SRC_DIR.rglob("*.py"):
        if py_file.name == "cli.py":
            continue
        text = py_file.read_text(encoding="utf-8", errors="ignore")
        for line_no, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith(_FORBIDDEN_IMPORT_PREFIXES):
                violations.append(f"{py_file.relative_to(REPO_ROOT)}:{line_no}: {stripped}")

    schema_checked = 0
    for name in dir(types):
        obj = getattr(types, name, None)
        if inspect.isclass(obj) and issubclass(obj, BaseModel) and obj is not BaseModel:
            try:
                obj.model_json_schema()
                schema_checked += 1
            except Exception as exc:
                violations.append(f"schemas_src/types.py:{name}: model_json_schema() failed: {exc}")

    from pydantic import TypeAdapter

    prompt_checked = 0
    typed_extractors = 0
    for ext_name in extractors.EXTRACTORS.list_names():
        ext = extractors.EXTRACTORS.get(ext_name)
        if ext is None:
            continue
        try:
            TypeAdapter(ext.output_type).json_schema()
            if ext.output_type is not dict and not str(ext.output_type).startswith("dict[str, typing.Any]") and not str(ext.output_type).startswith("dict[str, Any]"):
                typed_extractors += 1
        except Exception as exc:
            violations.append(f"schemas_src/extractors:{ext_name}: output_type json_schema() failed: {exc}")
        try:
            dummy_kwargs = {k: "sample" for k in ext.__signature__.parameters}
            ext.render_prompt(**dummy_kwargs)
            prompt_checked += 1
        except Exception as exc:
            violations.append(f"schemas_src/extractors:{ext_name}: render_prompt() failed: {exc}")

    if violations:
        print("FAIL: schema lint violations found in schemas_src/:")
        for v in violations:
            print(f"  - {v}")
        return 1
    print(
        f"OK: schemas_src lint passed (0 legacy imports, {schema_checked} Pydantic v2 JSON Schemas valid, "
        f"{typed_extractors}/{len(extractors.EXTRACTORS)} typed extractors, {prompt_checked} prompt templates rendered)"
    )
    return 0


def _cmd_codegen() -> int:
    cmd = ["bun", "run", "scripts/schema-codegen/index.ts"]
    return subprocess.run(cmd, cwd=str(REPO_ROOT), check=False).returncode


def _cmd_test() -> int:
    cmd = [sys.executable, "-m", "pytest", "tests/structured_output/", "-q"]
    return subprocess.run(cmd, cwd=str(REPO_ROOT), check=False).returncode


def _cmd_smoke(extractor_name: str, enable_thinking: bool) -> int:
    from cianfhoghlaim.structured_output import parse_chat_response

    from . import extractors

    ext = extractors.EXTRACTORS.get(extractor_name)
    if ext is None:
        print(f"FAIL: unknown extractor {extractor_name!r}", file=sys.stderr)
        return 1
    sample_raw = (
        "<|channel|>thought\nVerified schema fields before JSON emission.<channel|>\n"
        '{"status": "ok", "extractor": "' + extractor_name + '"}'
    )
    parsed = parse_chat_response(sample_raw)
    print(
        json.dumps(
            {
                "extractor": ext.name,
                "client": ext.client,
                "enable_thinking": enable_thinking,
                "reasoning_content": parsed.reasoning_content,
                "content": parsed.content,
            },
            indent=2,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cianfhoghlaim-schemas",
        description="Canonical Pydantic v2 + google-genai + HF Transformers schema CLI.",
    )
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("status", help="Show active models, enums, and extractors")
    sub.add_parser("lint", help="Verify zero legacy imports and valid JSON Schemas inside schemas_src/")
    sub.add_parser("check", help="Alias for `lint`")
    sub.add_parser("codegen", help="Run Pydantic -> JSON Schema -> Zod v4 codegen")
    sub.add_parser("test", help="Run structured-output pytest suite")
    p_smoke = sub.add_parser("smoke", help="Smoke-test thinking-aware response parsing")
    p_smoke.add_argument("--extractor", default="ExtractCurriculumSyllabus")
    p_smoke.add_argument("--enable-thinking", action="store_true")

    args = parser.parse_args(argv)
    if args.cmd == "status":
        return _cmd_status()
    if args.cmd in {"lint", "check"}:
        return _cmd_lint()
    if args.cmd == "codegen":
        return _cmd_codegen()
    if args.cmd == "test":
        return _cmd_test()
    if args.cmd == "smoke":
        return _cmd_smoke(args.extractor, args.enable_thinking)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
