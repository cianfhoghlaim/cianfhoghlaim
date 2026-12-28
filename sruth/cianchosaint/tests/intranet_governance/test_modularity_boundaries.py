"""Modularity boundary tests for `sruth/cianchosaint`.

Enforces:
1. Zero cross-`sruth` Python imports in `sruth/cianchosaint/` (scanning `.py` files
   under `meaisinfhoghlaim/`, `agents/`, and `dlt_sources/`).
2. Zero `minimax` or `gemini-2.5` strings anywhere in `BAILO_TIER_CHAIN_MODELS`.
3. All 6 root agents (`ga`, `psni`, `met`, `intel`, `mod`, `idf`) import cleanly and
   expose `query_oversight_and_devolved_sources` and `check_bailo_and_sub_judice_gate`
   (plus their `*_tool` wrappers).
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

from sruth.cianchosaint.dlt_sources.cianchosaint.uk.bailo.model_registry import (
    BAILO_TIER_CHAIN_MODELS,
)

_CIANCHOSAINT_ROOT = Path(__file__).resolve().parents[2]
_SCAN_DIRS = (
    _CIANCHOSAINT_ROOT / "meaisinfhoghlaim",
    _CIANCHOSAINT_ROOT / "agents",
    _CIANCHOSAINT_ROOT / "dlt_sources",
)
_ROOT_AGENCIES = ("ga", "psni", "met", "intel", "mod", "idf")
_REQUIRED_TOOL_ATTRS = (
    "query_oversight_and_devolved_sources",
    "query_oversight_and_devolved_sources_tool",
    "check_bailo_and_sub_judice_gate",
    "check_bailo_and_sub_judice_gate_tool",
)


def _find_cross_sruth_imports(py_path: Path) -> list[str]:
    source = py_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(py_path))
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                if name.startswith("sruth.") and not name.startswith("sruth.cianchosaint"):
                    violations.append(f"{py_path}:{node.lineno}: import {name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level == 0 and module.startswith("sruth.") and not module.startswith("sruth.cianchosaint"):
                violations.append(f"{py_path}:{node.lineno}: from {module} import ...")
    return violations


def test_zero_cross_sruth_python_imports() -> None:
    violations: list[str] = []
    scanned = 0
    for scan_dir in _SCAN_DIRS:
        assert scan_dir.is_dir(), f"Expected directory to exist: {scan_dir}"
        for py_path in sorted(scan_dir.rglob("*.py")):
            scanned += 1
            violations.extend(_find_cross_sruth_imports(py_path))

    assert scanned > 0
    assert not violations, "Cross-sruth Python imports found:\n" + "\n".join(violations)


def test_bailo_tier_chain_models_excludes_legacy_models() -> None:
    assert BAILO_TIER_CHAIN_MODELS, "BAILO_TIER_CHAIN_MODELS must not be empty"
    forbidden = ("minimax", "gemini-2.5")
    hits: list[str] = []
    for entry in BAILO_TIER_CHAIN_MODELS:
        for key, value in entry.items():
            lowered = str(value).lower()
            for token in forbidden:
                if token in lowered:
                    hits.append(f"{entry.get('model_id', '<unknown>')}.{key}={value!r}")

    assert not hits, "Forbidden model strings in BAILO_TIER_CHAIN_MODELS:\n" + "\n".join(hits)


@pytest.mark.parametrize("agency", _ROOT_AGENCIES)
def test_root_agent_imports_and_exposes_intranet_tools(agency: str) -> None:
    mod = importlib.import_module(f"sruth.cianchosaint.agents.cianchosaint.{agency}_root_agent")
    for attr in _REQUIRED_TOOL_ATTRS:
        assert hasattr(mod, attr), f"{agency}_root_agent missing {attr}"
        assert getattr(mod, attr) is not None, f"{agency}_root_agent.{attr} is None"
