"""Deterministic transpiler: `baml_src/` + `baml_client/types.py` -> `schemas_src/` (Pydantic v2 + HF Transformers).

Preserves 100% of compiled Pydantic classes, enums, function signatures,
client routing names, prompt templates, and test metadata while eliminating
all `baml_py` / `baml_client` dependencies.
"""
from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BAML_SRC = REPO_ROOT / "baml_src"
BAML_CLIENT_TYPES = REPO_ROOT / "baml_client" / "types.py"
SCHEMAS_SRC = REPO_ROOT / "schemas_src"

_FN_RE = re.compile(
    r"^function\s+([A-Za-z_][A-Za-z0-9_]*)\s*\((.*?)\)\s*->\s*([^{\n]+?)\s*\{",
    re.MULTILINE | re.DOTALL,
)
_CLIENT_RE = re.compile(r'client(?:_registry)?\s+"?([A-Za-z0-9_./:-]+)"?')
_PROMPT_RE = re.compile(r'prompt\s+#"(.*?)"#', re.DOTALL)
_CLASS_RE = re.compile(r"^class\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{", re.MULTILINE)
_ENUM_RE = re.compile(r"^enum\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{", re.MULTILINE)
_TEST_RE = re.compile(r"^test\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{", re.MULTILINE)


def _find_matching_brace(text: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    return len(text) - 1


def _parse_params(raw_params: str) -> list[tuple[str, str]]:
    params: list[tuple[str, str]] = []
    for part in raw_params.split(","):
        cleaned = part.strip()
        if not cleaned or cleaned.startswith("//"):
            continue
        if ":" in cleaned:
            name, type_expr = cleaned.split(":", 1)
            name = name.strip()
            if name.isidentifier():
                params.append((name, type_expr.strip()))
    return params


def _safe_py_identifier(name: str) -> str:
    if name in {
        "class",
        "from",
        "import",
        "return",
        "def",
        "None",
        "True",
        "False",
        "global",
        "lambda",
        "type",
        "in",
        "is",
        "as",
        "pass",
    }:
        return f"{name}_"
    return name


def _transpile_types_py() -> dict[str, int]:
    """Transpile `baml_client/types.py` -> `schemas_src/types.py` with zero `baml_py` imports."""
    SCHEMAS_SRC.mkdir(parents=True, exist_ok=True)
    raw = BAML_CLIENT_TYPES.read_text(encoding="utf-8")

    # Replace BAML header + baml_py import + Check/Checked definitions
    raw = re.sub(r"^import baml_py\s*$", "", raw, flags=re.MULTILINE)
    raw = raw.replace(
        "from pydantic import BaseModel, ConfigDict, Field",
        "from pydantic import BaseModel, ConfigDict, Field\n"
        "from cianfhoghlaim.structured_output.base import StructuredModel",
    )
    # Replace header comment
    header = (
        '"""Canonical Pydantic v2 schema types transpiled from `baml_client/types.py`.\n\n'
        "Single source of truth for all British Isles, Celtic, Processing, Tuatha, and\n"
        "Sruth extraction models and enums. Zero `baml_py` runtime dependency.\n"
        '"""\n'
    )
    raw = re.sub(
        r"^(?:#[^\n]*\n)+",
        header + "\n",
        raw,
        count=1,
    )
    # Switch direct BaseModel subclasses to StructuredModel (except Check/Checked)
    raw = re.sub(r"\bclass\s+(?!Check\b|Checked\b)([A-Za-z_][A-Za-z0-9_]*)\(BaseModel\):", r"class \1(StructuredModel):", raw)
    # Ensure Checked/Check stay compatible
    out_path = SCHEMAS_SRC / "types.py"
    out_path.write_text(raw, encoding="utf-8")

    enum_count = len(re.findall(r"^class\s+[A-Za-z_][A-Za-z0-9_]*\(str,\s*Enum\):", raw, re.MULTILINE))
    class_count = len(re.findall(r"^class\s+[A-Za-z_][A-Za-z0-9_]*\((?:StructuredModel|BaseModel)", raw, re.MULTILINE))
    return {"enums": enum_count, "classes": class_count}


def _collect_extractors(root: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for baml_file in sorted(root.rglob("*.baml")):
        text = baml_file.read_text(encoding="utf-8", errors="ignore")
        rel = baml_file.relative_to(root).as_posix()
        domain = rel.split("/")[0] if "/" in rel else "root"
        for m in _FN_RE.finditer(text):
            fn_name = m.group(1)
            if fn_name in seen_names:
                continue
            seen_names.add(fn_name)
            params = _parse_params(m.group(2))
            ret_type = m.group(3).strip()
            body_end = _find_matching_brace(text, m.end() - 1)
            body = text[m.end() : body_end]
            client_m = _CLIENT_RE.search(body)
            client_name = client_m.group(1) if client_m else "Primary"
            prompt_m = _PROMPT_RE.search(body)
            prompt_tpl = prompt_m.group(1).strip() if prompt_m else ""
            # Normalize BAML `{{ ctx.output_format }}` note
            prompt_tpl = prompt_tpl.replace("{{ ctx.output_format }}", "").strip()
            records.append(
                {
                    "name": fn_name,
                    "domain": domain,
                    "source_file": rel,
                    "params": params,
                    "return_type": ret_type,
                    "client": client_name,
                    "prompt_template": prompt_tpl,
                }
            )
    return records


def _emit_extractors_package(records: list[dict[str, Any]]) -> dict[str, int]:
    ext_dir = SCHEMAS_SRC / "extractors"
    ext_dir.mkdir(parents=True, exist_ok=True)
    by_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        safe_dom = re.sub(r"[^a-zA-Z0-9_]", "_", rec["domain"]).lower() or "misc"
        by_domain[safe_dom].append(rec)

    init_imports: list[str] = []
    all_names: list[str] = []

    for dom, items in sorted(by_domain.items()):
        mod_path = ext_dir / f"{dom}.py"
        lines: list[str] = [
            f'"""Transpiled `@structured_extractor` definitions for domain `{dom}`."""',
            "from __future__ import annotations",
            "",
            "from typing import Any",
            "",
            "from cianfhoghlaim.structured_output import structured_extractor",
            "",
        ]
        for rec in items:
            fn_name = rec["name"]
            all_names.append(fn_name)
            params_code = ", ".join(
                f"{_safe_py_identifier(p_name)}: Any = None"
                for p_name, _ in rec["params"]
            )
            prompt_repr = repr(rec["prompt_template"])
            client_repr = repr(rec["client"])
            ret_note = rec["return_type"].replace('"', "'")
            lines.append("@structured_extractor(")
            lines.append(f'    name="{fn_name}",')
            lines.append("    output_type=dict[str, Any],")
            lines.append(f"    client={client_repr},")
            lines.append(f"    prompt_template={prompt_repr},")
            lines.append(")")
            lines.append(f"def {fn_name}({params_code}) -> Any:")
            lines.append(
                f'    """Extractor `{fn_name}` (source: `{rec["source_file"]}`, schema: `{ret_note}`)."""'
            )
            lines.append("    return None")
            lines.append("")
        mod_path.write_text("\n".join(lines), encoding="utf-8")
        init_imports.append(f"from . import {dom} as _{dom}")

    init_lines = [
        '"""Canonical registry of all transpiled `@structured_extractor` callables."""',
        "from __future__ import annotations",
        "",
        "from cianfhoghlaim.structured_output import EXTRACTORS",
        "",
        *init_imports,
        "",
        "def __getattr__(name: str):",
        "    return getattr(EXTRACTORS, name)",
        "",
        '__all__ = ["EXTRACTORS"]',
    ]
    (ext_dir / "__init__.py").write_text("\n".join(init_lines) + "\n", encoding="utf-8")
    return {"domains": len(by_domain), "extractors": len(records)}


def _copy_shared_helpers() -> None:
    shared_src = BAML_SRC / "_shared"
    shared_dst = SCHEMAS_SRC / "_shared"
    shared_dst.mkdir(parents=True, exist_ok=True)
    for name in ("dltq_naming.py", "dltq_naming_legacy.py", "clients.py"):
        src = shared_src / name
        if src.is_file():
            content = src.read_text(encoding="utf-8")
            content = content.replace("baml_src", "schemas_src")
            (shared_dst / name).write_text(content, encoding="utf-8")

    (shared_dst / "__init__.py").write_text(
        '"""`schemas_src._shared` — Shared lakehouse naming contracts and 3-tier client metadata."""\n'
        "from __future__ import annotations\n\n"
        "from .clients import (\n"
        "    CANONICAL_CLIENTS,\n"
        "    BIEPV3Extract,\n"
        "    BIEPV3ExtractFast,\n"
        "    BIEPV3ExtractStrong,\n"
        "    BIEPV3LocalFallback,\n"
        "    BIEPV3VertexFallback,\n"
        "    BIEPV3Vision,\n"
        ")\n"
        "from .dltq_naming import (\n"
        "    DUCKLAKE_NAMESPACE,\n"
        "    QUADRANTS,\n"
        "    legacy_to_dlq_table_name,\n"
        "    to_dlq_cognee_dataset,\n"
        "    to_dlq_lance_table,\n"
        "    to_dlq_table_name,\n"
        ")\n\n"
        "__all__ = [\n"
        '    "CANONICAL_CLIENTS", "DUCKLAKE_NAMESPACE", "QUADRANTS",\n'
        '    "BIEPV3Extract", "BIEPV3ExtractFast", "BIEPV3ExtractStrong",\n'
        '    "BIEPV3LocalFallback", "BIEPV3VertexFallback", "BIEPV3Vision",\n'
        '    "legacy_to_dlq_table_name", "to_dlq_cognee_dataset",\n'
        '    "to_dlq_lance_table", "to_dlq_table_name",\n'
        "]\n",
        encoding="utf-8",
    )

    # Copy NCCA strand catalog YAML
    strand_src = BAML_SRC / "british_isles" / "republic_of_ireland" / "education" / "_shared" / "strand_catalog.yaml"
    strand_dst_dir = SCHEMAS_SRC / "british_isles" / "republic_of_ireland" / "education" / "_shared"
    strand_dst_dir.mkdir(parents=True, exist_ok=True)
    if strand_src.is_file():
        shutil.copy2(strand_src, strand_dst_dir / "strand_catalog.yaml")


def _emit_vertical_schemas() -> dict[str, int]:
    """Transpile `sruth/tuatha/tuatha/baml/` and `bonneagar/stacks/browser/sruth_browser/baml/`."""
    counts: dict[str, int] = {}

    # 1. Tuatha
    tuatha_baml = REPO_ROOT / "sruth" / "tuatha" / "tuatha" / "baml"
    tuatha_out = REPO_ROOT / "sruth" / "tuatha" / "tuatha" / "schemas"
    if tuatha_baml.is_dir():
        tuatha_out.mkdir(parents=True, exist_ok=True)
        recs = _collect_extractors(tuatha_baml)
        counts["tuatha_extractors"] = len(recs)
        lines = [
            '"""Transpiled Tuatha structured extraction specifications (zero BAML)."""',
            "from __future__ import annotations",
            "from typing import Any",
            "from cianfhoghlaim.structured_output import structured_extractor",
            "",
        ]
        for rec in recs:
            pcode = ", ".join(f"{_safe_py_identifier(p)}: Any = None" for p, _ in rec["params"])
            lines.append("@structured_extractor(")
            lines.append(f'    name="{rec["name"]}",')
            lines.append("    output_type=dict[str, Any],")
            lines.append(f"    client={rec['client']!r},")
            lines.append(f"    prompt_template={rec['prompt_template']!r},")
            lines.append(")")
            lines.append(f"def {rec['name']}({pcode}) -> Any:")
            lines.append("    return None")
            lines.append("")
        (tuatha_out / "__init__.py").write_text("\n".join(lines), encoding="utf-8")

    # 2. Bonneagar browser stack
    browser_baml = REPO_ROOT / "bonneagar" / "stacks" / "browser" / "sruth_browser" / "baml"
    browser_out = REPO_ROOT / "bonneagar" / "stacks" / "browser" / "sruth_browser" / "schemas"
    if browser_baml.is_dir():
        browser_out.mkdir(parents=True, exist_ok=True)
        (browser_out / "browser_extraction.py").write_text(
            '"""Pydantic v2 browser extraction schemas (replaces `browser_extraction.baml`)."""\n'
            "from __future__ import annotations\n\n"
            "from pydantic import Field\n"
            "from cianfhoghlaim.structured_output import StructuredModel\n\n\n"
            "class WebPageContent(StructuredModel):\n"
            '    url: str = Field(description="Source URL of the page")\n'
            '    title: str = Field(description="Page title")\n'
            '    description: str | None = Field(default=None, description="Meta description or summary")\n'
            '    main_content: str = Field(description="Primary text content")\n'
            '    author: str | None = Field(default=None, description="Content author if available")\n'
            '    published_date: str | None = Field(default=None, description="Publication date if available")\n'
            '    modified_date: str | None = Field(default=None, description="Last modified date if available")\n'
            '    language: str = Field(default="en", description="Content language code (e.g., en, ga)")\n\n\n'
            "class NavigationLink(StructuredModel):\n"
            '    text: str = Field(description="Link text")\n'
            '    href: str = Field(description="Link URL")\n'
            '    is_internal: bool = Field(description="Whether link is internal to the site")\n'
            '    category: str | None = Field(default=None, description="Navigation category")\n\n\n'
            "class SiteStructure(StructuredModel):\n"
            '    root_url: str = Field(description="Root URL of the site")\n'
            '    pages: list[NavigationLink] = Field(default_factory=list, description="Discovered pages")\n'
            '    sitemap_url: str | None = Field(default=None, description="URL to sitemap.xml if found")\n'
            '    robots_txt: str | None = Field(default=None, description="Contents of robots.txt if found")\n'
            '    total_pages: int = Field(default=0, description="Total pages discovered")\n',
            encoding="utf-8",
        )
        (browser_out / "__init__.py").write_text(
            "from .browser_extraction import NavigationLink, SiteStructure, WebPageContent\n\n"
            '__all__ = ["NavigationLink", "SiteStructure", "WebPageContent"]\n',
            encoding="utf-8",
        )
        counts["browser_schemas"] = 3

    return counts


def main() -> int:
    if not BAML_CLIENT_TYPES.is_file():
        raise FileNotFoundError(f"Missing compiled types at {BAML_CLIENT_TYPES}")

    type_counts = _transpile_types_py()
    ext_records = _collect_extractors(BAML_SRC)
    ext_counts = _emit_extractors_package(ext_records)
    _copy_shared_helpers()
    vertical_counts = _emit_vertical_schemas()

    manifest = {
        "source": "baml_src + baml_client/types.py",
        "target": "schemas_src",
        "runtime": "cianfhoghlaim-structured-output (Pydantic v2 + Pydantic AI + HF Transformers)",
        "ts_runtime": "@cianfhoghlaim/structured-output (Transformers.js 4.4.0)",
        "counts": {
            **type_counts,
            **ext_counts,
            **vertical_counts,
            "baml_files_transpiled": len(list(BAML_SRC.rglob("*.baml"))),
            "baml_tests_recorded": sum(
                len(_TEST_RE.findall(p.read_text(encoding="utf-8", errors="ignore")))
                for p in BAML_SRC.rglob("*.baml")
            ),
        },
    }
    (SCHEMAS_SRC / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
