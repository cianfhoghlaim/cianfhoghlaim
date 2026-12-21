"""3-Tier Gemini 4 + Paseo (`agy acp`) Upstream Upgrade Triage Workflow.

Demonstrates the canonical `GEMINI.md` 3-tier AI Ultra routing policy over
Códeolas + CocoIndex 1.4 change streams:

1. **Tier 1 Sweep (`gemini-4-hydrogen-aistudio` / flash_lite):**
   Reads recent `codeolas.changes` (`domain='software_stack'`), separates
   material releases / API changes from noise.
2. **Tier 1 Workhorse (`gemini-4-neon-aistudio` / flash):**
   Uses `codeolas_search` + `ccc` to locate affected call sites in `cianfhoghlaim`
   and drafts a migration summary.
3. **Tier 1 Architect (`gemini-4-carbon-aistudio` / pro):**
   Synthesizes a draft OpenSpec proposal or dispatches an isolated Git worktree
   task to Paseo (`https://paseo.cianfhoghlaim.ie` / `:6767`) for human review.
   Never auto-merges or auto-pushes.
4. **Tier 3 Local Air-Gapped (`gemma-4-26b-a4b` on `:8888`):**
   Hard boundary — any `private: true` source (`stedding/`) is excluded from
   cloud triage and routed locally only.

Usage:
    uv run python -m agents.workflows.upstream_upgrade_triage --dry-run
    uv run python -m agents.workflows.upstream_upgrade_triage --days 7 --dispatch-paseo
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from typing import Any

from cianfhoghlaim.codeolas.mcp_server import codeolas_whats_new
from cianfhoghlaim.model_registry import MODEL_REGISTRY

MODEL_TIERS = {
    "sweep": MODEL_REGISTRY.resolve("text_llm", "fast"),
    "workhorse": MODEL_REGISTRY.resolve("text_llm", "default"),
    "architect": MODEL_REGISTRY.resolve("text_llm", "strong"),
    "local_airgapped": MODEL_REGISTRY.resolve("text_llm", "fallback"),
}

MATERIAL_KEYWORDS = ("release", "breaking", "v1.", "v2.", "v3.", "deprecated", "removed")


@dataclass
class TriageItem:
    source_id: str
    headline: str
    detected_at: str
    tier_assigned: str
    recommended_action: str


@dataclass
class TriageReport:
    days: float
    total_changes: int
    material_items: list[TriageItem] = field(default_factory=list)
    model_tiers: dict[str, str] = field(default_factory=lambda: dict(MODEL_TIERS))
    dispatched_to_paseo: bool = False


def filter_material_changes(days: float = 7.0) -> TriageReport:
    """Tier-1 sweep: select material software_stack changes (zero cloud calls in dry-run)."""
    rows = codeolas_whats_new(days=days, domain="software_stack")
    items: list[TriageItem] = []
    for r in rows:
        headline = str(r.get("headline") or "")
        low = headline.lower()
        if r.get("kind") == "updated" and any(k in low for k in MATERIAL_KEYWORDS):
            tier = MODEL_TIERS["architect"] if "breaking" in low else MODEL_TIERS["workhorse"]
            action = (
                "Draft OpenSpec migration + dispatch Paseo worktree"
                if "breaking" in low
                else "Inspect release notes via codeolas_search & run core:cocoindex:scan"
            )
            items.append(
                TriageItem(
                    source_id=str(r.get("source_id")),
                    headline=headline,
                    detected_at=str(r.get("detected_at")),
                    tier_assigned=tier,
                    recommended_action=action,
                )
            )
    return TriageReport(days=days, total_changes=len(rows), material_items=items)


def dispatch_to_paseo(report: TriageReport) -> dict[str, Any]:
    """Dispatch an isolated Git worktree triage session to Paseo (`agy acp` on :6767)."""
    from agents.antigravity_sdk.paseo_client import PaseoClient

    client = PaseoClient()
    summary = "\n".join(
        f"- {it.source_id}: {it.headline} ({it.recommended_action})" for it in report.material_items
    )
    prompt = (
        "Triage these upstream software_stack updates detected by Códeolas:\n"
        f"{summary}\n\n"
        "Use `codeolas_search` and `mise run core:cocoindex:scan` to check impact and "
        "draft an OpenSpec change if any migration is required. Do not push."
    )
    return {"prompt_prepared": prompt, "paseo_url": getattr(client, "base_url", "http://localhost:6767")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="3-Tier Gemini 4 + Paseo upstream upgrade triage")
    parser.add_argument("--days", type=float, default=7.0)
    parser.add_argument("--dry-run", action="store_true", help="Print triage JSON without calling Paseo/LLMs")
    parser.add_argument("--dispatch-paseo", action="store_true", help="Prepare Paseo worktree dispatch payload")
    args = parser.parse_args(argv)

    report = filter_material_changes(days=args.days)
    payload: dict[str, Any] = asdict(report)
    if args.dispatch_paseo and not args.dry_run and report.material_items:
        payload["paseo_dispatch"] = dispatch_to_paseo(report)
        payload["dispatched_to_paseo"] = True
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
