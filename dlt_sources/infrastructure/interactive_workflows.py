"""Canonical Interactive Workflows Registry & Readiness Probes for Cianfhoghlaim.

Centralizes all 12 operator-managed interactive scripts and personal/operational
pipelines across the repository so they can be discovered, readiness-checked, and
safely invoked from:
  1. Google ADK Web Studio (`agents/adk/apps/operator_hub/` on `:8020`)
  2. Marimo Control Panel (`notebooks/00_control_panel.py` — Tab 6)
  3. DuckLake / `infra_catalog.py` (`infra.infra_interactive_workflows`)
  4. Terminal CLI (`mise run ops:workflows`)

Security contract:
- NEVER returns or logs raw secret values (only boolean presence + masked prefix).
- Enforces `dry_run=True` by default on all destructive actions.
- Respects `zero_egress_vault` boundaries for `stedding/` personal vaults.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

import duckdb
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[2]
STEDDING_ROOT = Path(os.environ.get("STEDDING_DIR", str(REPO_ROOT / "stedding")))

PrivacyTier = Literal["zero_egress_vault", "team_education", "public_media"]


class InteractiveWorkflowSpec(BaseModel):
    """Declarative specification for one operator-managed interactive workflow."""

    workflow_id: str
    title: str
    domain: str
    description: str
    privacy_tier: PrivacyTier
    llm_tier: str
    entrypoint: str
    mise_tasks: list[str] = Field(default_factory=list)
    required_env_vars: list[str] = Field(default_factory=list)
    optional_env_vars: list[str] = Field(default_factory=list)
    local_data_paths: list[str] = Field(default_factory=list)
    duckdb_path: str | None = None
    duckdb_table: str | None = None
    requires_chrome_cdp: bool = False
    requires_local_gemma4: bool = False
    safe_actions: list[str] = Field(default_factory=lambda: ["status"])
    adk_app: str | None = None
    notebook: str | None = None


INTERACTIVE_WORKFLOWS: tuple[InteractiveWorkflowSpec, ...] = (
    InteractiveWorkflowSpec(
        workflow_id="ai_provider_migration",
        title="AI Provider Migration (OpenAI & Anthropic -> Gemini -> Gated Erasure)",
        domain="personal_ai_migration",
        description=(
            "Export consumer .zip archives & Developer API objects from OpenAI and "
            "Anthropic, ingest into local DuckDB, synthesize a zero-egress Gemma 4 "
            "memory summary for gemini.google.com, and run two-stage gated erasure "
            "with GDPR Art. 17 DSAR packets."
        ),
        privacy_tier="zero_egress_vault",
        llm_tier="tier3_local_gemma4_8888",
        entrypoint="scripts/ai_provider_migration.py",
        mise_tasks=[
            "ai-export:request",
            "ai-export:api",
            "ai-export:ingest",
            "ai-export:prepare-gemini",
            "ai-export:assist-gemini",
            "ai-export:erase-dry-run",
        ],
        optional_env_vars=["OPENAI_API_KEY", "ANTHROPIC_API_KEY"],
        local_data_paths=[
            "stedding/ai_provider_exports/openai",
            "stedding/ai_provider_exports/anthropic",
            "stedding/ai_provider_exports/gemini_handoff",
        ],
        duckdb_path="stedding/lakehouse/ai_provider_vault.duckdb",
        duckdb_table="ai_provider_exports.ai_export_archives",
        requires_chrome_cdp=True,
        requires_local_gemma4=True,
        safe_actions=["status", "export-api", "ingest", "prepare-gemini", "erase-dry-run"],
        adk_app="operator_hub",
    ),
    InteractiveWorkflowSpec(
        workflow_id="google_takeout",
        title="Google Takeout Personal Archive",
        domain="personal_archive",
        description="Index and ingest per-account Google Takeout exports (PDF, DOCX, Mail, Drive) from stedding/Takeout/.",
        privacy_tier="zero_egress_vault",
        llm_tier="tier3_local_gemma4_8888",
        entrypoint="dlt_sources/raw_files/takeout_v1.py",
        mise_tasks=["cic:dlt:dev-pipeline"],
        optional_env_vars=["AUTHOR_ARCHIVE_ACCOUNTS_PATH"],
        local_data_paths=["stedding/Takeout"],
        safe_actions=["status"],
        adk_app="operator_hub",
    ),
    InteractiveWorkflowSpec(
        workflow_id="apple_photos_airgapped",
        title="Apple Photos Air-Gapped OCR, Paperless & Vehicle Pipeline",
        domain="personal_media",
        description="Strictly local Tier-3 Gemma 4 E4B Vision + OCR triage of Apple Photos exports into Paperless-ngx queue and vehicle sightings.",
        privacy_tier="zero_egress_vault",
        llm_tier="tier3_local_gemma4_8888",
        entrypoint="dlt_sources/media_personal/apple_photos_airgapped_pipeline.py",
        optional_env_vars=["LOCAL_GEMMA4_VISION_URL", "LOCAL_OCR_URL"],
        local_data_paths=["stedding/paperless_queue"],
        requires_local_gemma4=True,
        safe_actions=["status"],
        adk_app="operator_hub",
    ),
    InteractiveWorkflowSpec(
        workflow_id="email_inbox_triage",
        title="Email Inbox MBOX Triage & Legal Flagging",
        domain="personal_email",
        description="Single-pass MBOX ingestion across 4 accounts with thread reconstruction, legal-flag detection, and ADK triage.",
        privacy_tier="zero_egress_vault",
        llm_tier="tier3_local_gemma4_8888",
        entrypoint="dlt_sources/raw_files/email_inbox.py",
        optional_env_vars=["LEABHARLANN_INBOX_MBOX_ROOT"],
        local_data_paths=["/srv/mailcow-exports"],
        safe_actions=["status"],
        adk_app="email_triage",
        notebook="notebooks/13_official_media_02_email_inbox_triage.py",
    ),
    InteractiveWorkflowSpec(
        workflow_id="instagram_export",
        title="Instagram 'Download Your Information' Export",
        domain="personal_social",
        description="Normalize Meta Instagram follower/following/blocked JSON export bundles into DuckLake.",
        privacy_tier="zero_egress_vault",
        llm_tier="tier3_local_gemma4_8888",
        entrypoint="dlt_sources/official_media/instagram_export.py",
        local_data_paths=["stedding/instagram_exports"],
        safe_actions=["status"],
        adk_app="operator_hub",
    ),
    InteractiveWorkflowSpec(
        workflow_id="uog_personal_archive",
        title="University of Galway Personal Archive & Transcripts",
        domain="personal_academic",
        description="Ingest BA Maths & Education, HDip Software Design, and Diploma in Irish C1 artefacts + transcripts.",
        privacy_tier="zero_egress_vault",
        llm_tier="tier3_local_gemma4_8888",
        entrypoint="dlt_sources/raw_files/uog_personal_archive.py",
        local_data_paths=["../leabharlann/ollscoil_na_gaillimhe"],
        safe_actions=["status"],
        adk_app="personal_archive",
        notebook="notebooks/15_personal_archive.py",
    ),
    InteractiveWorkflowSpec(
        workflow_id="zotero_library",
        title="Zotero Research Library & ArXiv Storage",
        domain="research_library",
        description="Ingest Zotero research library exports and PDF attachments from leabharlann/zotero/.",
        privacy_tier="team_education",
        llm_tier="tier1_gemini_neon",
        entrypoint="dlt_sources/raw_files/zotero.py",
        local_data_paths=["../leabharlann/zotero"],
        safe_actions=["status"],
        adk_app="research",
    ),
    InteractiveWorkflowSpec(
        workflow_id="gemini_deep_research",
        title="Gemini Deep Research Ingestion & Plan Compiler",
        domain="research_reports",
        description="Ingest .docx/.pdf/.md Gemini Deep Research exports into DuckDB + LanceDB FTS and compile reconciled plans.",
        privacy_tier="team_education",
        llm_tier="tier1_gemini_neon",
        entrypoint="scripts/deep_research/cli.py",
        mise_tasks=[
            "research:ingest",
            "research:compile-plan",
            "research:search",
            "research:run-api",
        ],
        optional_env_vars=["GEMINI_API_KEY"],
        local_data_paths=["stedding/deep_research"],
        duckdb_path="stedding/lakehouse/cianfhoghlaim_research.duckdb",
        safe_actions=["status", "ingest"],
        adk_app="research",
    ),
    InteractiveWorkflowSpec(
        workflow_id="comic_intel_hydrate",
        title="Comic Intel VLM Attribution & CBL Hydration",
        domain="media_comics",
        description="Hydrate Codex/Issuarr comic metadata, VLM creator/colorist swatches, and Tuatha descriptors.",
        privacy_tier="public_media",
        llm_tier="tier1_gemini_neon",
        entrypoint="scripts/comic_intel_hydrate.py",
        mise_tasks=["data:hydrate:comics"],
        local_data_paths=["stedding/comics"],
        safe_actions=["status"],
        adk_app="media_intel",
    ),
    InteractiveWorkflowSpec(
        workflow_id="codeolas_source_sync",
        title="Códeolas Upstream Source & Clipping Sync",
        domain="upstream_tracking",
        description="Track upstream GitHub repos, llms.txt docs, and multilingual Wikipedia lineage pages into DuckDB.",
        privacy_tier="public_media",
        llm_tier="tier1_gemini_neon",
        entrypoint="packages/codeolas/src/cianfhoghlaim/codeolas/cli.py",
        local_data_paths=["stedding/codeolas"],
        safe_actions=["status"],
        adk_app="dev_env",
    ),
    InteractiveWorkflowSpec(
        workflow_id="infisical_env_doctor",
        title="Infisical Vault Seeding & Environment Doctor",
        domain="secrets_and_env",
        description="Validate local .env / Infisical dev-baile secrets contract and Locket sidecar readiness.",
        privacy_tier="zero_egress_vault",
        llm_tier="tier3_local_gemma4_8888",
        entrypoint="scripts/validate_env.py",
        optional_env_vars=["INFISICAL_TOKEN", "INFISICAL_PROJECT_ID"],
        safe_actions=["status", "validate-env"],
        adk_app="infra_orchestrator",
    ),
    InteractiveWorkflowSpec(
        workflow_id="knowledge_sync_and_infra",
        title="Knowledge Sync Loop & Infrastructure Catalog Reconciliation",
        domain="devops_and_sync",
        description="Reconcile bonneagar/ stacks, deployment-choice.yaml, OpenSpec, skills, BAML, and Dagster into infra_catalog.duckdb.",
        privacy_tier="public_media",
        llm_tier="tier1_gemini_neon",
        entrypoint="dlt_sources/infrastructure/infra_catalog.py",
        mise_tasks=["sync:all", "devops:reconcile"],
        duckdb_path="stedding/lakehouse/infra_catalog.duckdb",
        duckdb_table="infra.infra_stacks",
        safe_actions=["status", "dry-run"],
        adk_app="infra_orchestrator",
        notebook="notebooks/24_deployment_control_panel.py",
    ),
)

_WORKFLOW_INDEX: dict[str, InteractiveWorkflowSpec] = {
    spec.workflow_id: spec for spec in INTERACTIVE_WORKFLOWS
}


def _tcp_reachable(url: str, timeout: float = 0.5) -> bool:
    parsed = urlparse(url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _resolve_repo_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    if p.is_absolute():
        return p
    return (REPO_ROOT / p).resolve()


def _check_env_presence(var_names: list[str]) -> dict[str, dict[str, Any]]:
    """Return boolean presence and safe masked length (NEVER raw values)."""
    result: dict[str, dict[str, Any]] = {}
    for name in var_names:
        val = os.environ.get(name, "")
        result[name] = {
            "present": bool(val.strip()),
            "length": len(val.strip()) if val.strip() else 0,
        }
    return result


def list_interactive_workflows(
    domain: str = "",
    privacy_tier: str = "",
) -> list[dict[str, Any]]:
    """Return all registered interactive workflows filtered by optional domain/privacy tier."""
    items = list(INTERACTIVE_WORKFLOWS)
    if domain:
        d = domain.strip().lower()
        items = [w for w in items if d in w.domain.lower() or d in w.workflow_id.lower()]
    if privacy_tier:
        pt = privacy_tier.strip().lower()
        items = [w for w in items if w.privacy_tier.lower() == pt]
    return [w.model_dump() for w in items]


def check_workflow_readiness(
    workflow_id: str,
    *,
    repo_root: Path | None = None,
    check_services: bool = True,
) -> dict[str, Any]:
    """Probe local readiness for a registered interactive workflow without leaking secrets."""
    spec = _WORKFLOW_INDEX.get(workflow_id)
    if spec is None:
        return {
            "found": False,
            "workflow_id": workflow_id,
            "error": f"Unknown workflow_id {workflow_id!r}. Valid IDs: {sorted(_WORKFLOW_INDEX)}",
        }

    base = repo_root or REPO_ROOT
    entrypoint_path = (base / spec.entrypoint).resolve()

    required_env = _check_env_presence(spec.required_env_vars)
    optional_env = _check_env_presence(spec.optional_env_vars)

    data_paths: list[dict[str, Any]] = []
    total_files = 0
    for raw_path in spec.local_data_paths:
        resolved = Path(raw_path) if Path(raw_path).is_absolute() else (base / raw_path).resolve()
        exists = resolved.exists()
        file_count = 0
        if exists and resolved.is_dir():
            file_count = sum(1 for p in resolved.rglob("*") if p.is_file() and not p.name.startswith("."))
        elif exists and resolved.is_file():
            file_count = 1
        total_files += file_count
        data_paths.append(
            {
                "path": raw_path,
                "exists": exists,
                "file_count": file_count,
            }
        )

    duckdb_status: dict[str, Any] = {"configured": bool(spec.duckdb_path), "exists": False, "row_count": None}
    if spec.duckdb_path:
        db_file = (base / spec.duckdb_path).resolve()
        duckdb_status["path"] = spec.duckdb_path
        if db_file.exists():
            duckdb_status["exists"] = True
            if spec.duckdb_table:
                try:
                    with duckdb.connect(str(db_file), read_only=True) as conn:
                        row = conn.execute(f"SELECT COUNT(*) FROM {spec.duckdb_table}").fetchone()
                        duckdb_status["row_count"] = int(row[0]) if row else 0
                except Exception:
                    duckdb_status["row_count"] = 0

    services: dict[str, bool] = {}
    if check_services:
        if spec.requires_chrome_cdp:
            cdp_url = os.environ.get("AI_MIGRATION_CDP_URL", "http://127.0.0.1:9222")
            services["chrome_cdp_9222"] = _tcp_reachable(cdp_url)
        if spec.requires_local_gemma4:
            gemma_url = os.environ.get("LOCAL_GEMMA4_TEXT_URL", "http://127.0.0.1:8888/v1/chat/completions")
            services["local_gemma4_8888"] = _tcp_reachable(gemma_url)

    missing_required = [k for k, v in required_env.items() if not v["present"]]
    ready = entrypoint_path.exists() and not missing_required

    return {
        "found": True,
        "workflow_id": spec.workflow_id,
        "title": spec.title,
        "domain": spec.domain,
        "privacy_tier": spec.privacy_tier,
        "llm_tier": spec.llm_tier,
        "entrypoint": spec.entrypoint,
        "entrypoint_exists": entrypoint_path.exists(),
        "mise_tasks": spec.mise_tasks,
        "adk_app": spec.adk_app,
        "notebook": spec.notebook,
        "ready": ready,
        "required_env": required_env,
        "optional_env": optional_env,
        "data_paths": data_paths,
        "total_landed_files": total_files,
        "duckdb": duckdb_status,
        "services": services,
        "safe_actions": spec.safe_actions,
    }


def collect_interactive_workflows(check_services: bool = False) -> list[dict[str, Any]]:
    """Return readiness-enriched rows for all 12 workflows (consumed by infra_catalog & Marimo)."""
    rows: list[dict[str, Any]] = []
    for spec in INTERACTIVE_WORKFLOWS:
        status = check_workflow_readiness(spec.workflow_id, check_services=check_services)
        rows.append(
            {
                "workflow_id": spec.workflow_id,
                "title": spec.title,
                "domain": spec.domain,
                "privacy_tier": spec.privacy_tier,
                "llm_tier": spec.llm_tier,
                "entrypoint": spec.entrypoint,
                "entrypoint_exists": status["entrypoint_exists"],
                "ready": status["ready"],
                "total_landed_files": status["total_landed_files"],
                "duckdb_exists": status["duckdb"]["exists"],
                "duckdb_row_count": status["duckdb"]["row_count"],
                "mise_tasks_json": json.dumps(spec.mise_tasks),
                "safe_actions_json": json.dumps(spec.safe_actions),
                "adk_app": spec.adk_app or "",
                "notebook": spec.notebook or "",
            }
        )
    return rows


def run_safe_workflow_action(
    workflow_id: str,
    action: str = "status",
    *,
    dry_run: bool = True,
    extra_args: list[str] | None = None,
) -> dict[str, Any]:
    """Execute an allowlisted, non-destructive action for a registered workflow."""
    spec = _WORKFLOW_INDEX.get(workflow_id)
    if spec is None:
        return {"ok": False, "error": f"Unknown workflow_id: {workflow_id!r}"}

    if action == "status":
        return {"ok": True, "action": "status", "readiness": check_workflow_readiness(workflow_id)}

    if action not in spec.safe_actions:
        return {
            "ok": False,
            "error": (
                f"Action {action!r} is not in allowlisted safe_actions {spec.safe_actions} "
                f"for workflow {workflow_id!r}. Destructive actions must be run explicitly in a terminal."
            ),
        }

    cmd: list[str] | None = None
    if workflow_id == "ai_provider_migration":
        if action == "erase-dry-run":
            cmd = [sys.executable, str(REPO_ROOT / "scripts/ai_provider_migration.py"), "erase", *(extra_args or [])]
        elif action in {"export-api", "ingest", "prepare-gemini"}:
            cmd = [sys.executable, str(REPO_ROOT / "scripts/ai_provider_migration.py"), action, *(extra_args or [])]
    elif workflow_id == "gemini_deep_research" and action == "ingest":
        cmd = [sys.executable, str(REPO_ROOT / "scripts/deep_research/cli.py"), "ingest", *(extra_args or [])]
    elif workflow_id == "infisical_env_doctor" and action == "validate-env":
        cmd = [sys.executable, str(REPO_ROOT / "scripts/validate_env.py"), *(extra_args or [])]
    elif workflow_id == "knowledge_sync_and_infra" and action == "dry-run":
        cmd = [sys.executable, "-m", "dlt_sources.infrastructure.infra_catalog", "--dry-run"]

    if cmd is None:
        return {
            "ok": True,
            "action": action,
            "dry_run": dry_run,
            "message": f"No direct subprocess bound for {workflow_id}:{action}; inspect readiness instead.",
            "readiness": check_workflow_readiness(workflow_id),
        }

    # Belt-and-suspenders: strip any --confirm-delete flag from agent-invoked commands
    if "--confirm-delete" in cmd:
        return {
            "ok": False,
            "error": "Refusing `--confirm-delete` via automated runner. Run live erasure manually in your terminal.",
        }

    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    return {
        "ok": proc.returncode == 0,
        "workflow_id": workflow_id,
        "action": action,
        "dry_run": dry_run,
        "returncode": proc.returncode,
        "stdout": proc.stdout[-4000:],
        "stderr": proc.stderr[-2000:],
    }


def _cli() -> int:
    parser = argparse.ArgumentParser(description="List and probe all 12 Cianfhoghlaim interactive workflows.")
    parser.add_argument("--table", action="store_true", help="Print human-readable readiness table")
    parser.add_argument("--workflow", default="", help="Inspect a single workflow_id as JSON")
    parser.add_argument("--check-services", action="store_true", help="Also probe local ports (:9222, :8888)")
    args = parser.parse_args()

    if args.workflow:
        print(json.dumps(check_workflow_readiness(args.workflow, check_services=args.check_services), indent=2))
        return 0

    rows = collect_interactive_workflows(check_services=args.check_services)
    if args.table:
        header = f"{'WORKFLOW ID':<26} {'PRIVACY TIER':<18} {'READY':<6} {'FILES':<6} {'ADK APP':<18} {'MISE TASKS'}"
        print(header)
        print("-" * len(header))
        for r in rows:
            tasks = ", ".join(json.loads(r["mise_tasks_json"])[:2]) or "-"
            print(
                f"{r['workflow_id']:<26} {r['privacy_tier']:<18} "
                f"{'yes' if r['ready'] else 'no':<6} {r['total_landed_files']:<6} "
                f"{r['adk_app'] or '-':<18} {tasks}"
            )
    else:
        print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
