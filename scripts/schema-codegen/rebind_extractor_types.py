#!/usr/bin/env python3
"""Deterministic AST/regex rebinder for `schemas_src/extractors/*.py`.

Replaces post-BAML `output_type=dict[str, Any]` placeholders with their exact
Pydantic v2 `schemas_src.types.<Model>` types (including `list[...]`, `...|None`,
`dict[str, ...]`, and primitives) and strips leftover `{{ _.role("user") }}`
macros cleanly from `prompt_template` strings.
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from schemas_src import types as st  # noqa: E402

EXTRACTORS_DIR = REPO_ROOT / "schemas_src" / "extractors"

PRIMITIVE_MAP: dict[str, str] = {
    "string": "str",
    "str": "str",
    "int": "int",
    "float": "float",
    "bool": "bool",
}


def resolve_schema_expr(raw_schema: str) -> tuple[str, set[str]] | None:
    """Convert a docstring schema expression like `ENSubjectSpec` or `TermEntry[]` into Python type syntax."""
    s = raw_schema.strip()
    needed_imports: set[str] = set()

    # Optional suffix `?`
    is_optional = s.endswith("?")
    if is_optional:
        s = s[:-1].strip()

    # Union `A | B`
    if "|" in s and not s.startswith("map<"):
        parts = [p.strip() for p in s.split("|") if p.strip()]
        if parts == ["null"] or not parts:
            return None
        non_null = [p for p in parts if p.lower() not in {"null", "none"}]
        has_null = len(non_null) != len(parts)
        resolved_parts: list[str] = []
        for p in non_null:
            sub = resolve_schema_expr(p)
            if sub is None:
                return None
            resolved_parts.append(sub[0])
            needed_imports.update(sub[1])
        expr = " | ".join(resolved_parts)
        if has_null or is_optional:
            expr = f"{expr} | None"
        return expr, needed_imports

    # map<K, V>
    m_map = re.fullmatch(r"map<\s*([^,]+)\s*,\s*(.+)\s*>", s)
    if m_map:
        k_res = resolve_schema_expr(m_map.group(1))
        v_res = resolve_schema_expr(m_map.group(2))
        if k_res and v_res:
            needed_imports.update(k_res[1])
            needed_imports.update(v_res[1])
            expr = f"dict[{k_res[0]}, {v_res[0]}]"
            if is_optional:
                expr = f"{expr} | None"
            return expr, needed_imports
        return None

    # Array `T[]`
    if s.endswith("[]"):
        inner = resolve_schema_expr(s[:-2].strip())
        if inner is None:
            return None
        needed_imports.update(inner[1])
        expr = f"list[{inner[0]}]"
        if is_optional:
            expr = f"{expr} | None"
        return expr, needed_imports

    if s in PRIMITIVE_MAP:
        expr = PRIMITIVE_MAP[s]
        return (f"{expr} | None" if is_optional else expr), needed_imports

    if hasattr(st, s):
        needed_imports.add(s)
        expr = f"st.{s}"
        if is_optional:
            expr = f"{expr} | None"
        return expr, needed_imports

    return None


_BLOCK_RE = re.compile(
    r"(?P<prefix>@structured_extractor\(\n"
    r"    name=\"(?P<name>[^\"]+)\",\n"
    r"    output_type=)(?P<out_type>[^\n]+)(?P<between>,\n"
    r".*?"
    r"\)\n"
    r"def (?P=name)\([^)]*\) -> )(?P<ret_type>[^\n:]+)(?P<suffix>:\n"
    r"    \"\"\"[^\"]*?schema: `(?P<schema>[^`]+)`[^\"]*\"\"\")",
    re.DOTALL,
)

_ROLE_MACRO_RE = re.compile(r"\{\{\s*_\.role\([^)]*\)\s*\}\}(?:\\n\s*)?")


def process_file(py_path: Path) -> tuple[int, int]:
    text = py_path.read_text(encoding="utf-8")
    rebound = 0
    macros_cleaned = 0
    used_st = False

    def _repl(m: re.Match[str]) -> str:
        nonlocal rebound, used_st
        raw_schema = m.group("schema")
        cur_out = m.group("out_type").strip()
        resolved = resolve_schema_expr(raw_schema)
        if resolved is None or cur_out not in {"dict[str, Any]", "dict[str, typing.Any]"}:
            return m.group(0)
        type_expr, needed = resolved
        if needed:
            used_st = True
        rebound += 1
        return (
            f"{m.group('prefix')}{type_expr}{m.group('between')}"
            f"{type_expr}{m.group('suffix')}"
        )

    new_text = _BLOCK_RE.sub(_repl, text)

    macro_hits = len(_ROLE_MACRO_RE.findall(new_text))
    if macro_hits:
        new_text = _ROLE_MACRO_RE.sub("", new_text)
        macros_cleaned += macro_hits

    if used_st and "from schemas_src import types as st" not in new_text:
        new_text = new_text.replace(
            "from cianfhoghlaim.structured_output import structured_extractor\n",
            "from cianfhoghlaim.structured_output import structured_extractor\nfrom schemas_src import types as st\n",
            1,
        )

    if new_text != text:
        # Validate syntax before writing!
        ast.parse(new_text, filename=str(py_path))
        py_path.write_text(new_text, encoding="utf-8")
    return rebound, macros_cleaned


def main() -> int:
    total_rebound = 0
    total_macros = 0
    for py_file in sorted(EXTRACTORS_DIR.glob("*.py")):
        if py_file.name == "__init__.py":
            continue
        r, mc = process_file(py_file)
        if r or mc:
            print(f"  {py_file.name}: rebound={r}, cleaned_role_macros={mc}")
        total_rebound += r
        total_macros += mc
    print(f"Done: total_rebound={total_rebound}, total_cleaned_role_macros={total_macros}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
