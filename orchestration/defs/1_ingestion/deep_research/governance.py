"""Governance definitions for Deep Research: budget tracking, quality check,
and IaC prompt trigger sensor.

Deliberately NOT `from __future__ import annotations` — Dagster 1.13 inspects
real annotation objects on `context` parameters during `dg.load_defs()`.
"""

import hashlib
import importlib
import json
from pathlib import Path
from typing import Any

import dagster as dg
import duckdb
from dagster import AssetExecutionContext, SensorEvaluationContext

from cianfhoghlaim.model_registry.offline_registry import is_zone_b_private
from dlt_sources.local.gemini_deep_research import DEFAULT_DEEP_RESEARCH_DUCKDB
from scripts.deep_research.dispatch_registry import (
    compute_budget_summary,
    open_registry_con,
    record_dispatch,
    should_dispatch,
)
from scripts.deep_research.iac_queue import verify_prompt_file
from scripts.deep_research.recursive_prompt_generator import (
    generate_recursive_prompts,
)

try:
    _otel_bridge_mod = importlib.import_module(
        "orchestration.defs.5_agent_ops.adk_eval.otel_langfuse_bridge"
    )
    bridge_adk_span_to_langfuse = _otel_bridge_mod.bridge_adk_span_to_langfuse
except Exception:
    def bridge_adk_span_to_langfuse(**kwargs: Any) -> dict[str, Any]:
        return {"noop": True, **kwargs}

REPO_ROOT = Path(__file__).resolve().parents[4]
GROUP_GOVERNANCE = "4_budget_deep_research"
IAC_PROMPTS_DIR = REPO_ROOT / "docs" / "examples" / "antigravity" / "prompts" / "deep_research"


@dg.asset(
    group_name=GROUP_GOVERNANCE,
    description=(
        "Computes 24h & 30d Deep Research dispatch counts per tier from the local "
        "DuckDB registry and flags any tier exceeding 150% of its monthly allocation."
    ),
)
def deep_research_budget_asset(context: AssetExecutionContext) -> dict[str, Any]:
    con = open_registry_con(DEFAULT_DEEP_RESEARCH_DUCKDB)
    try:
        summary = compute_budget_summary(con)
    finally:
        con.close()

    if summary["over_budget_tiers"]:
        context.log.warning(
            "Deep Research tiers exceeding 150%% monthly allocation: %s",
            summary["over_budget_tiers"],
        )
    else:
        context.log.info("deep_research_budget_asset ok tiers=%s", list(summary["tiers"]))
    return summary


@dg.asset_check(
    asset="deep_research_lakehouse",
    description=(
        "Verifies local Deep Research DuckDB table integrity (documents, sections, "
        "citations) and bridges the quality score to Langfuse (graceful offline no-op)."
    ),
)
def deep_research_quality_check() -> dg.AssetCheckResult:
    db_path = Path(DEFAULT_DEEP_RESEARCH_DUCKDB)
    if not db_path.is_file():
        return dg.AssetCheckResult(
            passed=True,
            severity=dg.AssetCheckSeverity.WARN,
            description=f"Local Deep Research DuckDB not yet created at {db_path}",
            metadata={"score": 0.0, "exists": False},
        )

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        tables = {row[0] for row in con.execute("SHOW TABLES").fetchall()}
        counts: dict[str, int] = {}
        for tbl in (
            "deep_research_documents",
            "deep_research_sections",
            "deep_research_citations",
            "deep_research_work_items",
        ):
            if tbl in tables:
                counts[tbl] = int(con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
            else:
                counts[tbl] = 0
    finally:
        con.close()

    docs = counts["deep_research_documents"]
    sections = counts["deep_research_sections"]
    citations = counts["deep_research_citations"]
    score = 1.0 if (docs > 0 and sections > 0 and citations > 0) else (0.5 if docs > 0 else 0.0)
    passed = docs == 0 or sections > 0

    langfuse_res = bridge_adk_span_to_langfuse(
        eval_set_name="deep_research_lakehouse",
        case_name="integrity",
        score=score,
        threshold=0.5,
        passed=passed,
    )
    return dg.AssetCheckResult(
        passed=passed,
        description=f"docs={docs} sections={sections} citations={citations} score={score:.2f}",
        metadata={
            **counts,
            "score": score,
            "langfuse_noop": bool(langfuse_res.get("noop", False)),
        },
    )


@dg.asset(
    group_name=GROUP_GOVERNANCE,
    description=(
        "Scans public lakehouse drift/stale_refs and Códeolas upstream changes to "
        "propose deduplicated, egress-verified IaC Deep Research prompts (dry-run by default)."
    ),
)
def deep_research_recursive_prompts(context: AssetExecutionContext) -> dict[str, Any]:
    import os

    write_files = os.getenv("DEEP_RESEARCH_WRITE_PROMPTS", "false").lower() == "true"
    proposals = generate_recursive_prompts(
        duckdb_path=Path(DEFAULT_DEEP_RESEARCH_DUCKDB),
        prompts_dir=IAC_PROMPTS_DIR,
        write_files=write_files,
    )
    context.log.info(
        "deep_research_recursive_prompts count=%s write_files=%s",
        len(proposals),
        write_files,
    )
    return {"count": len(proposals), "write_files": write_files, "proposals": proposals}


@dg.op
def dispatch_pending_iac_prompts_op(context: dg.OpExecutionContext) -> dict[str, Any]:
    """Queue Tier-1 (`gemini.google.com` HITL) or execute opt-in Tier-2 (`Interactions API`) prompts."""
    tier1_queue_path = REPO_ROOT / "stedding" / "deep_research" / "tier1_hitl_queue.json"
    tier1_queue: list[dict[str, Any]] = []
    if tier1_queue_path.is_file():
        try:
            loaded = json.loads(tier1_queue_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                tier1_queue = loaded
        except json.JSONDecodeError:
            tier1_queue = []

    con = open_registry_con(DEFAULT_DEEP_RESEARCH_DUCKDB)
    dispatched: list[dict[str, Any]] = []
    try:
        budget = compute_budget_summary(con)
        for path in sorted(IAC_PROMPTS_DIR.glob("*.md")):
            if path.name.lower() in {"readme.md", "runbook.md"}:
                continue
            info = verify_prompt_file(path)
            if not should_dispatch(con, prompt_sha256=info["prompt_sha256"]):
                continue
            raw_text = path.read_text(encoding="utf-8")
            is_tier2 = "execution_tier: tier2_interactions_api" in raw_text
            tier = "tier2_interactions_api" if is_tier2 else "tier1_web_ultra"
            if tier in budget.get("over_budget_tiers", []):
                context.log.warning("Skipping %s: tier %s over monthly budget cap", info["prompt_id"], tier)
                continue
            record_dispatch(
                con,
                prompt_id=info["prompt_id"],
                prompt_sha256=info["prompt_sha256"],
                target_surface=info["target_surface"],
                tier=tier,
                status="queued",
            )
            entry = {
                "prompt_id": info["prompt_id"],
                "prompt_sha256": info["prompt_sha256"],
                "tier": tier,
                "file": info["file"],
                "target_surface": info["target_surface"],
            }
            dispatched.append(entry)
            if tier == "tier1_web_ultra" and all(q.get("prompt_sha256") != info["prompt_sha256"] for q in tier1_queue):
                tier1_queue.append(entry)
    finally:
        con.close()

    if tier1_queue:
        tier1_queue_path.parent.mkdir(parents=True, exist_ok=True)
        tier1_queue_path.write_text(json.dumps(tier1_queue, indent=2), encoding="utf-8")

    context.log.info("dispatch_pending_iac_prompts_op dispatched=%s", len(dispatched))
    return {"dispatched_count": len(dispatched), "dispatched": dispatched}


@dg.job(
    description=(
        "Executes egress-verified, TTL-deduplicated IaC Deep Research prompt dispatch "
        "(Tier-1 AI Ultra queue default; Tier-2 Interactions API opt-in)."
    )
)
def deep_research_iac_dispatch_job() -> None:
    dispatch_pending_iac_prompts_op()


def _scan_iac_prompt_hashes(prompts_dir: Path) -> dict[str, str]:
    """Return `{relative_path: sha256}` for public IaC prompt files (excluding README/RUNBOOK)."""
    if not prompts_dir.is_dir():
        return {}
    hashes: dict[str, str] = {}
    for path in sorted(prompts_dir.glob("*.md")):
        if path.name.lower() in {"readme.md", "runbook.md"}:
            continue
        if is_zone_b_private(path):
            continue
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


@dg.sensor(
    job=deep_research_iac_dispatch_job,
    minimum_interval_seconds=300,
    default_status=dg.DefaultSensorStatus.STOPPED,
    description=(
        "Watches `docs/examples/antigravity/prompts/deep_research/*.md` for new or "
        "modified public IaC prompts and emits deduplicated dispatch RunRequests "
        "(respects Zone-B exclusion and TTL dedup in `deep_research_dispatch_registry`)."
    ),
)
def deep_research_trigger_sensor(context: SensorEvaluationContext) -> Any:
    current = _scan_iac_prompt_hashes(IAC_PROMPTS_DIR)
    if not current:
        return dg.SkipReason(f"No IaC prompt specs found in {IAC_PROMPTS_DIR}")

    try:
        prev: dict[str, str] = json.loads(context.cursor) if context.cursor else {}
    except json.JSONDecodeError:
        prev = {}

    changed = {name: sha for name, sha in current.items() if prev.get(name) != sha}
    if not changed:
        return dg.SkipReason("No new or modified Deep Research IaC prompts")

    con = open_registry_con(DEFAULT_DEEP_RESEARCH_DUCKDB)
    run_requests: list[dg.RunRequest] = []
    try:
        for name, sha in changed.items():
            if should_dispatch(con, prompt_sha256=sha):
                run_requests.append(
                    dg.RunRequest(
                        run_key=f"dr_prompt_{sha[:16]}",
                        tags={
                            "prompt_file": name,
                            "prompt_sha256": sha,
                            "egress_classification": "PUBLIC_REPO_ONLY",
                        },
                    )
                )
    finally:
        con.close()

    context.update_cursor(json.dumps(current, sort_keys=True))
    if not run_requests:
        return dg.SkipReason("All changed IaC prompts already dispatched within TTL window")
    return run_requests


__all__ = [
    "deep_research_budget_asset",
    "deep_research_iac_dispatch_job",
    "deep_research_quality_check",
    "deep_research_recursive_prompts",
    "deep_research_trigger_sensor",
]
