"""Regression guard ensuring zero Agno / PhiData / AgentOS footprint remains active."""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

_EXCLUDED_TOP_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "node_modules",
        "_dormant_international",
        "stedding",
        "downloads",
        ".claude",
        ".worktrees",
        ".mypy_cache",
        ".turbo",
        "dist",
        "build",
    }
)

_FORBIDDEN_PKG_NAMES: tuple[str, ...] = ("ag" + "no", "phi" + "data")
_FORBIDDEN_IMPORT_PREFIXES: tuple[str, ...] = (
    "import ag" + "no",
    "from ag" + "no",
    "import phi" + "data",
    "from phi" + "data",
)
_FORBIDDEN_FILENAME_RE = re.compile(r"(ag" + r"no|phi" + r"data|agent[_-]?os)", re.IGNORECASE)
_FORBIDDEN_PROSE_RE = re.compile(r"\b(ag" + r"no|phi" + r"data|agentos)\b", re.IGNORECASE)


def _iter_active_files(glob_pattern: str = "*") -> list[Path]:
    out: list[Path] = []
    for path in REPO_ROOT.rglob(glob_pattern):
        rel = path.relative_to(REPO_ROOT)
        rel_parts = rel.parts
        if any(part in _EXCLUDED_TOP_DIRS or part == "__pycache__" for part in rel_parts):
            continue
        if rel_parts[:3] == ("openspec", "changes", "archive"):
            continue
        if path.is_file():
            out.append(path)
    return out


def test_zero_active_agno_files_or_dirs() -> None:
    offenders: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        rel = path.relative_to(REPO_ROOT)
        parts = rel.parts
        if any(part in _EXCLUDED_TOP_DIRS or part == "__pycache__" for part in parts):
            continue
        if parts[:3] == ("openspec", "changes", "archive"):
            continue
        if parts[:3] == ("openspec", "changes", "2026-12-31-decommission-agno-and-maximize-google-adk-v1"):
            continue
        if parts[:2] == ("docs", "research"):
            continue
        if path == Path(__file__).resolve():
            continue
        if any(w in path.name.lower() for w in ("diagnostic", "diagnose", "diagnosis")):
            continue
        if _FORBIDDEN_FILENAME_RE.search(path.name):
            offenders.append(str(rel))
    assert not offenders, f"Found retired Agno/AgentOS files or dirs: {offenders[:20]}"


def test_zero_agno_dependencies_in_manifests() -> None:
    manifests = (
        _iter_active_files("pyproject.toml")
        + _iter_active_files("requirements*.txt")
        + _iter_active_files("package.json")
    )
    offenders: list[str] = []
    for mf in manifests:
        text = mf.read_text(encoding="utf-8", errors="ignore")
        for line_no, raw_line in enumerate(text.splitlines(), 1):
            stripped = raw_line.split("#", 1)[0].strip().lower()
            if any(re.search(rf'["\']?{pkg}(?:[<>=!~\[;]|["\']|$)', stripped) for pkg in _FORBIDDEN_PKG_NAMES):
                if "diagnostic" not in stripped and "agnostic" not in stripped:
                    offenders.append(f"{mf.relative_to(REPO_ROOT)}:{line_no}: {raw_line.strip()}")
    assert not offenders, f"Found retired Agno/PhiData dependencies: {offenders}"


def test_zero_agno_imports_or_symbols_in_active_python() -> None:
    offenders: list[str] = []
    for py_file in _iter_active_files("*.py"):
        rel = str(py_file.relative_to(REPO_ROOT))
        if rel.startswith("docs/research/"):
            continue
        if py_file == Path(__file__).resolve():
            continue
        text = py_file.read_text(encoding="utf-8", errors="ignore")
        for line_no, raw_line in enumerate(text.splitlines(), 1):
            stripped = raw_line.strip()
            if stripped.startswith(_FORBIDDEN_IMPORT_PREFIXES):
                offenders.append(f"{rel}:{line_no}: {stripped}")
            elif "AgentFramework.AGNO" in stripped or "agents.agno" in stripped:
                offenders.append(f"{rel}:{line_no}: {stripped}")
    assert not offenders, f"Found retired Agno imports/symbols: {offenders[:25]}"


def test_zero_agno_in_svgs_skills_and_handbooks() -> None:
    targets: list[Path] = []
    for name in ("GEMINI.md", "AGENTS.md", "README.md"):
        p = REPO_ROOT / name
        if p.exists():
            targets.append(p)
    targets.extend((REPO_ROOT / "docs" / "assets").rglob("*.svg"))
    targets.extend((REPO_ROOT / ".agents" / "skills").rglob("*.md"))
    targets.extend((REPO_ROOT / "docs").glob("*.md"))
    targets.extend((REPO_ROOT / "openspec" / "specs").rglob("*.md"))

    offenders: list[str] = []
    for path in sorted(set(targets)):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for line_no, raw_line in enumerate(text.splitlines(), 1):
            if _FORBIDDEN_PROSE_RE.search(raw_line):
                offenders.append(f"{path.relative_to(REPO_ROOT)}:{line_no}: {raw_line.strip()[:120]}")
    assert not offenders, f"Found retired Agno references in SVGs/skills/docs: {offenders[:25]}"


def test_all_25_registered_agents_use_adk_and_google_ecosystem_helpers() -> None:
    from google.adk.agents import LlmAgent

    from agents.adk.google_ecosystem import (
        build_celtic_adk_app,
        resolve_adk_model,
    )
    from agents.core.registry import AGENT_REGISTRY, framework_summary, verify_agents
    from agents.tools.curriculum import CurriculumSearchTools

    summary = framework_summary()
    assert "Agno" not in summary
    assert len(AGENT_REGISTRY) >= 25

    res = verify_agents()
    assert res["core_12_ok"] is True
    assert res["ncca_8_ok"] is True
    assert res["educational_3_ok"] is True
    assert res["importable_count"] == res["total_registered"], res["importable"]

    # Zone-B air-gap must strictly lock to local Tier-3 Gemma 4 (:8888)
    zone_b_model = resolve_adk_model("default", zone="zone_b")
    assert "gemma-4" in str(getattr(zone_b_model, "model", "")).lower()
    api_base = (
        getattr(zone_b_model, "api_base", None)
        or (getattr(zone_b_model, "_additional_args", {}) or {}).get("api_base", "")
    )
    assert ":8888" in str(api_base)

    # Native ADK App builder wraps root agent with plugins & caching
    dummy = LlmAgent(name="smoke_agent", model=zone_b_model, instruction="Smoke test.")
    app = build_celtic_adk_app("smoke_app", dummy)
    assert app.name == "smoke_app"
    assert len(app.plugins) >= 2

    # Lakehouse toolsets inherit native ADK BaseToolset
    from google.adk.tools.base_toolset import BaseToolset

    toolset = CurriculumSearchTools()
    assert isinstance(toolset, BaseToolset)
    assert len(toolset.functions) >= 5
