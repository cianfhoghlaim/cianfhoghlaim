"""DLT source linking `bonneagar/stacks/*/` to `codeolas` catalog & Prompt-as-IaC metadata.

Read-only, zero-network scanner cross-referencing local Docker Compose stacks
against `packages/codeolas/catalog/software_stack.yaml` so DuckLake / MLflow /
Komodo can track which stacks have OCI compose manifests, Pangolin routing,
GOLD_STANDARD completeness, and matching `codeolas` upstream sources.

Usage:
    .venv/bin/python dlt_sources/bonneagar/stack_source_plans.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STACKS_ROOT = REPO_ROOT / "bonneagar" / "stacks"
DEFAULT_CODEOLAS_CATALOG = REPO_ROOT / "packages" / "codeolas" / "catalog" / "software_stack.yaml"
DEFAULT_MLFLOW_PROMPT_URI = "prompts:/codeolas-deep-research-source-planner@production"

IGNORED_DIRS: frozenset[str] = frozenset({"_archived", "_shared", "__pycache__"})
GOLD_STANDARD_FILES: tuple[str, ...] = (
    "compose.yaml",
    "sidecar.yaml",
    "secrets.env",
    "pangolin.yaml",
    "blueprint.yaml",
    ".env.example",
)

# Stacks that use headless/HITL browser tiers for verification or scraping
_TIER1_BROWSER_STACKS: frozenset[str] = frozenset({"browser", "pangolin", "mlflow", "romm", "pinchflat"})
_TIER2_CRAWL4AI_STACKS: frozenset[str] = frozenset({"crawl4ai", "firecrawl", "changedetection"})


def _load_codeolas_entries(catalog_path: Path) -> list[dict[str, Any]]:
    if not catalog_path.is_file():
        return []
    raw = yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return []
    return [entry for entry in raw if isinstance(entry, dict) and entry.get("id")]


def _match_codeolas_ids(stack_name: str, entries: list[dict[str, Any]]) -> list[str]:
    slug = stack_name.lower().replace("_", "-")
    tokens = {slug, stack_name.lower()}
    matched: list[str] = []
    for entry in entries:
        entry_id = str(entry["id"])
        eid_low = entry_id.lower()
        title_low = str(entry.get("title") or "").lower()
        tags = {str(t).lower() for t in (entry.get("tags") or [])}
        if any(tok and (tok in eid_low or tok in title_low or tok in tags) for tok in tokens):
            matched.append(entry_id)
    return sorted(set(matched))


def _infer_modalities(stack_name: str, matched_entries: list[dict[str, Any]]) -> list[str]:
    modalities: set[str] = set()
    for entry in matched_entries:
        kind = str(entry.get("kind") or "")
        if kind:
            modalities.add(kind)
    if stack_name in _TIER2_CRAWL4AI_STACKS:
        modalities.add("docs_site")
    if stack_name in _TIER1_BROWSER_STACKS:
        modalities.add("browser_mcp_visual")
    if not modalities:
        modalities.add("github_repo")
    return sorted(modalities)


def _infer_browser_tier(stack_name: str) -> str:
    if stack_name in _TIER2_CRAWL4AI_STACKS:
        return "tier2_crawl4ai_mcp"
    if stack_name in _TIER1_BROWSER_STACKS:
        return "tier1_chrome_cdp"
    return "tier3_api_probe"


def build_stack_source_plans(
    stacks_root: Path = DEFAULT_STACKS_ROOT,
    catalog_path: Path = DEFAULT_CODEOLAS_CATALOG,
    mlflow_prompt_uri: str = DEFAULT_MLFLOW_PROMPT_URI,
) -> list[dict[str, Any]]:
    """Scan `bonneagar/stacks/*/` and return normalized source-plan rows."""
    if not stacks_root.is_dir():
        return []

    catalog_entries = _load_codeolas_entries(catalog_path)
    entry_by_id = {str(e["id"]): e for e in catalog_entries}
    rows: list[dict[str, Any]] = []

    for child in sorted(stacks_root.iterdir()):
        if not child.is_dir() or child.name.startswith(".") or child.name in IGNORED_DIRS:
            continue
        stack_name = child.name
        has_compose_oci = (child / "compose.oci.yaml").is_file()
        has_pangolin_yaml = (child / "pangolin.yaml").is_file()
        has_blueprint_yaml = (child / "blueprint.yaml").is_file()
        gold_standard_ok = all((child / fname).is_file() for fname in GOLD_STANDARD_FILES)
        codeolas_ids = _match_codeolas_ids(stack_name, catalog_entries)
        matched_entries = [entry_by_id[cid] for cid in codeolas_ids if cid in entry_by_id]
        plan_id = hashlib.sha256(f"bonneagar:{stack_name}".encode()).hexdigest()[:16]

        rows.append(
            {
                "plan_id": plan_id,
                "stack_name": stack_name,
                "has_compose_oci": has_compose_oci,
                "has_pangolin_yaml": has_pangolin_yaml,
                "has_blueprint_yaml": has_blueprint_yaml,
                "gold_standard_ok": gold_standard_ok,
                "codeolas_source_ids": codeolas_ids,
                "recommended_modalities": _infer_modalities(stack_name, matched_entries),
                "browser_tier": _infer_browser_tier(stack_name),
                "mlflow_prompt_uri": mlflow_prompt_uri,
            }
        )
    return rows


@dlt.source(name="bonneagar_stack_source_plans")
def stack_source_plans_source(
    stacks_root: Path = DEFAULT_STACKS_ROOT,
    catalog_path: Path = DEFAULT_CODEOLAS_CATALOG,
) -> list[Any]:
    """DLT source emitting `stack_source_plans` rows for lakehouse/GitOps tracking."""

    @dlt.resource(
        name="stack_source_plans",
        primary_key="plan_id",
        write_disposition="merge",
    )
    def stack_source_plans() -> Iterator[dict[str, Any]]:
        yield from build_stack_source_plans(stacks_root=stacks_root, catalog_path=catalog_path)

    return [stack_source_plans]


def main() -> int:
    rows = build_stack_source_plans()
    summary = {
        "total_stacks": len(rows),
        "oci_ready": sum(1 for r in rows if r["has_compose_oci"]),
        "gold_standard_ok": sum(1 for r in rows if r["gold_standard_ok"]),
        "with_pangolin_yaml": sum(1 for r in rows if r["has_pangolin_yaml"]),
        "with_blueprint_yaml": sum(1 for r in rows if r["has_blueprint_yaml"]),
        "matched_to_codeolas": sum(1 for r in rows if r["codeolas_source_ids"]),
        "mlflow_prompt_uri": DEFAULT_MLFLOW_PROMPT_URI,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
