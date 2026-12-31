"""Permanent regression test guarding against repo-wide domain typos and path mashups.

Covers active monorepo surfaces while intentionally excluding:
- Frozen historical archives (`openspec/changes/archive/`, `_dormant_international/`, `bonneagar/audit/inventory/`)
- Read-only / air-gapped corpora (`leabharlann/`, `stedding/`)
- Explicit historical-typo documentation/assertions (`notebooks/_shared/db.py`, `tests/notebooks/test_workbench_and_ducklake_history.py`, `docs/HISTORY-AND-AUDITS.md`)
- Valid Irish & Scottish Gaelic grammatical inflections (`Ghaeilge`, `nGaeilge`, `foghlama`, `Foghlam`, `tuiseal ginideach uatha`, etc.)
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

SCAN_ROOTS = (
    "schemas_src",
    "sruth",
    "meaisinfhoghlaim",
    "notebooks",
    "orchestration",
    "bonneagar",
    "scripts",
    "web/apps/cianfhoghlaim-nua/src",
    "web/packages/contracts/src/generated",
    ".agents/skills",
    ".github/workflows",
    "docs",
    "openspec/specs",
    "openspec/plans",
    "openspec/sister-lifts",
)

SCAN_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".md",
    ".yaml",
    ".yml",
    ".toml",
    ".sh",
    ".json",
    ".ipynb",
}

EXCLUDE_PARTS = {
    "node_modules",
    ".venv",
    "dist",
    ".output",
    "__pycache__",
    ".cocoindex_code",
    "_dormant_international",
    "archive",
    "inventory",
    "leabharlann",
    "stedding",
}

ALLOWLIST_RELPATHS = {
    "notebooks/_shared/db.py",
    "notebooks/10_biep_pipeline_lakehouse_05_marking_scheme_analyzer.py",
    "notebooks/10_biep_pipeline_lakehouse_06_exam_papers_explorer.py",
    "tests/notebooks/test_workbench_and_ducklake_history.py",
    "tests/structured_output/test_domain_spelling_regression.py",
    "docs/HISTORY-AND-AUDITS.md",
}

BANNED_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ciansosaint", re.compile(r"ciansosaint", re.IGNORECASE)),
    ("ciandchosaint", re.compile(r"ciandchosaint", re.IGNORECASE)),
    ("cianchofghhlaim", re.compile(r"cianchofghhlaim", re.IGNORECASE)),
    ("cianhoghhlaim", re.compile(r"cianhoghhlaim", re.IGNORECASE)),
    ("cianhoghlaim", re.compile(r"cianhoghlaim", re.IGNORECASE)),
    ("cianchfhoghlaim", re.compile(r"cianchfhoghlaim", re.IGNORECASE)),
    ("ciandfhoghlaim", re.compile(r"ciandfhoghlaim", re.IGNORECASE)),
    ("cieanfhoghlaim", re.compile(r"cieanfhoghlaim", re.IGNORECASE)),
    ("ciandhoglaim", re.compile(r"ciandhoglaim", re.IGNORECASE)),
    ("cianfhloghlaim", re.compile(r"cianfhloghlaim", re.IGNORECASE)),
    ("ciianfhoghlaim", re.compile(r"ciianfhoghlaim", re.IGNORECASE)),
    ("cianhfhoghlaim", re.compile(r"cianhfhoghlaim", re.IGNORECASE)),
    ("ocianfhoghlaim", re.compile(r"ocianfhoghlaim", re.IGNORECASE)),
    ("cianfhglaim", re.compile(r"cianfhglaim", re.IGNORECASE)),
    ("cianfhoglam", re.compile(r"cianfhoglam", re.IGNORECASE)),
    ("CIANFHOGHLAIS_", re.compile(r"CIANFHOGHLAIS_")),
    ("PRIMARY_STAND_ALONE_GAELGE", re.compile(r"PRIMARY_STAND_ALONE_GAELGE")),
    ("meaisinfoghlaim", re.compile(r"meaisinfoghlaim|meaisinfoghhlaim", re.IGNORECASE)),
    ("bonnegar/bonneaagr", re.compile(r"bonnegar|bonneaagr", re.IGNORECASE)),
    ("oideachaim/oideachois", re.compile(r"oideachaim|oideachois", re.IGNORECASE)),
    ("leabharlarn", re.compile(r"leabharlarn", re.IGNORECASE)),
    ("cianmacadeisigh", re.compile(r"cianmacadeisigh", re.IGNORECASE)),
    ("uv run uv run", re.compile(r"uv run uv run")),
    (
        "schemas_src path mashup",
        re.compile(r"schemas_src/(?:types|extractors/[a-z_]+)\.py[a-z_]"),
    ),
]


def _iter_active_files():
    for root_rel in SCAN_ROOTS:
        root = REPO_ROOT / root_rel
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix not in SCAN_EXTENSIONS:
                continue
            rel = path.relative_to(REPO_ROOT)
            if any(part in EXCLUDE_PARTS for part in rel.parts):
                continue
            if rel.as_posix() in ALLOWLIST_RELPATHS:
                continue
            yield rel, path


def test_zero_active_domain_typos_and_path_mashups() -> None:
    hits: list[str] = []
    for rel, path in _iter_active_files():
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, pattern in BANNED_PATTERNS:
            for match in pattern.finditer(text):
                line_no = text.count("\n", 0, match.start()) + 1
                hits.append(f"{rel.as_posix()}:{line_no} [{label}] -> {match.group(0)!r}")
    assert not hits, (
        f"Found {len(hits)} domain typo / path mashup regression(s):\n"
        + "\n".join(hits[:50])
    )
