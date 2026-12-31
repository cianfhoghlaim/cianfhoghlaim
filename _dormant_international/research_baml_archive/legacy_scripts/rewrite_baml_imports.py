"""Automated active-repo import rewriter: `baml_client` / `baml_py` -> `schemas_src` / `cianfhoghlaim.structured_output`.

Strictly skips `_dormant_international/`, `docs/`, `stedding/`, `.venv/`, `node_modules/`, and `scripts/migration/`.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKIP_PARTS = {
    "_dormant_international",
    "docs",
    "stedding",
    ".venv",
    "node_modules",
    "baml_client",
    "baml_client_ts",
    "baml_src",
    "__pycache__",
    ".git",
    "migration",
}

REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bfrom baml_client\.baml_client\.sync_client import b\b"), "from schemas_src import extractors as b"),
    (re.compile(r"\bfrom baml_client\.baml_client\.async_client import b\b"), "from schemas_src import extractors as b"),
    (re.compile(r"\bfrom baml_client\.sync_client import b\b"), "from schemas_src import extractors as b"),
    (re.compile(r"\bfrom baml_client\.async_client import b\b"), "from schemas_src import extractors as b"),
    (re.compile(r"\bfrom baml_client\.baml_client import b,\s*types\b"), "from schemas_src import extractors as b, types"),
    (re.compile(r"\bfrom baml_client\.baml_client import b\b"), "from schemas_src import extractors as b"),
    (re.compile(r"\bfrom baml_client\.baml_client import types\b"), "from schemas_src import types"),
    (re.compile(r"\bfrom baml_client\.baml_client\.types import\b"), "from schemas_src.types import"),
    (re.compile(r"\bfrom baml_client\.types import\b"), "from schemas_src.types import"),
    (re.compile(r"\bimport baml_client\.types as\b"), "from schemas_src import types as"),
    (re.compile(r"\bfrom baml_client\.type_builder import TypeBuilder\b"), "from cianfhoghlaim.structured_output import DynamicSchemaBuilder as TypeBuilder"),
    (re.compile(r"\bfrom baml_client import b,\s*types\b"), "from schemas_src import extractors as b, types"),
    (re.compile(r"\bfrom baml_client import b\b"), "from schemas_src import extractors as b"),
    (re.compile(r"\bfrom baml_client import types\b"), "from schemas_src import types"),
    (re.compile(r"\bfrom cianfhoghlaim\.baml_client import b\b"), "from schemas_src import extractors as b"),
    (re.compile(r"\bfrom baml_py import Collector\b"), "from cianfhoghlaim.structured_output import ExtractionCollector as Collector"),
    (re.compile(r"\bfrom baml_py import ClientRegistry\b"), "from cianfhoghlaim.structured_output import StructuredClientRegistry as ClientRegistry"),
    (re.compile(r"\bfrom baml_py import Image\b"), "from cianfhoghlaim.structured_output import ImageInput as Image"),
    (re.compile(r"\bfrom baml_py import Pdf\b"), "from cianfhoghlaim.structured_output import PdfInput as Pdf"),
    (re.compile(r"\bfrom baml_src\._shared\b"), "from schemas_src._shared"),
    (re.compile(r"\bfrom baml_src import\b"), "from schemas_src import"),
    (re.compile(r"\bbuild_baml_client_registry\b"), "build_structured_client_registry"),
    (re.compile(r"\bfrom baml_client\.baml_client\.sync_client import b as _baml_b\b"), "from schemas_src import extractors as _baml_b"),
    (re.compile(r"\bfrom baml_client\.sync_client import b as _baml_b\b"), "from schemas_src import extractors as _baml_b"),
    (re.compile(r"\bfrom baml_client\.sync_client import b as b_sync\b"), "from schemas_src import extractors as b_sync"),
]


def should_skip(path: Path) -> bool:
    return any(part in SKIP_PARTS for part in path.relative_to(REPO_ROOT).parts)


def main() -> int:
    changed = 0
    for py_file in sorted(REPO_ROOT.rglob("*.py")):
        if should_skip(py_file):
            continue
        original = py_file.read_text(encoding="utf-8", errors="ignore")
        updated = original
        for pattern, repl in REPLACEMENTS:
            updated = pattern.sub(repl, updated)
        if updated != original:
            py_file.write_text(updated, encoding="utf-8")
            changed += 1
    print(f"Rewrote {changed} Python files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
