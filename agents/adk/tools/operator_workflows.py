"""Google ADK operator tools for centralized self-hosted workflow orchestration.

Exposes 5 safe, secret-redacted tools to `agents/adk/apps/operator_hub/`:
1. `list_operator_workflows`      — list all 12 registered interactive workflows
2. `inspect_workflow_readiness`   — check env/Infisical presence (never values), stedding files, DuckDB counts, local services
3. `check_ai_migration_readiness` — dedicated readiness dashboard for OpenAI & Anthropic -> Gemini -> Gated Erasure
4. `run_ai_migration_action`      — run safe AI migration steps (`export-api`, `ingest`, `prepare-gemini`, `erase-dry-run`) and guide Chrome CDP HITL steps; HARD-BLOCKS live destructive deletion
5. `run_operator_workflow`        — run allowlisted safe actions on any of the 12 registered workflows
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dlt_sources.infrastructure.interactive_workflows import (
    check_workflow_readiness,
    list_interactive_workflows,
    run_safe_workflow_action,
)
from dlt_sources.raw_files._ai_memory_handoff import (
    generate_gdpr_erasure_packet,
    prepare_gemini_handoff,
)
from dlt_sources.raw_files._ai_provider_api import (
    ErasureGateError,
    assert_erasure_gate,
)
from dlt_sources.raw_files._ai_provider_parsers import (
    RECEIPT_FILENAME,
    ExportVerificationReceipt,
    ProviderName,
)
from dlt_sources.raw_files.ai_provider_exports import (
    DEFAULT_AI_EXPORTS_DUCKDB,
    DEFAULT_AI_EXPORTS_ROOT,
    ai_provider_exports_source,
    create_ai_provider_exports_pipeline,
)


def list_operator_workflows(
    domain: str = "",
    privacy_tier: str = "",
) -> dict[str, Any]:
    """List all interactive scripts and personal/operational workflows in Cianfhoghlaim.

    Args:
        domain: Optional domain substring filter (e.g. 'personal', 'research', 'devops').
        privacy_tier: Optional filter ('zero_egress_vault', 'team_education', 'public_media').

    Returns:
        Dict with total count and workflow specifications.
    """
    workflows = list_interactive_workflows(domain=domain, privacy_tier=privacy_tier)
    return {
        "total": len(workflows),
        "workflows": [
            {
                "workflow_id": w["workflow_id"],
                "title": w["title"],
                "domain": w["domain"],
                "privacy_tier": w["privacy_tier"],
                "entrypoint": w["entrypoint"],
                "mise_tasks": w["mise_tasks"],
                "safe_actions": w["safe_actions"],
                "adk_app": w["adk_app"],
                "notebook": w["notebook"],
            }
            for w in workflows
        ],
    }


def inspect_workflow_readiness(
    workflow_id: str,
    check_services: bool = True,
) -> dict[str, Any]:
    """Check local readiness for a registered interactive workflow.

    Reports boolean presence of required/optional env vars (never secret values),
    local `stedding/` file counts, DuckDB table counts, and local service reachability.
    """
    return check_workflow_readiness(workflow_id, check_services=check_services)


def check_ai_migration_readiness(
    exports_root: str = "",
    duckdb_path: str = "",
) -> dict[str, Any]:
    """Return a step-by-step readiness dashboard for OpenAI & Anthropic -> Gemini migration.

    Never echoes API keys—only reports whether OPENAI_API_KEY and ANTHROPIC_API_KEY
    are present in the environment/Infisical, whether Chrome CDP (:9222) and local
    Gemma 4 (:8888) are reachable, and which `.zip` archives & SHA-256 receipts exist.
    """
    root = Path(exports_root) if exports_root else DEFAULT_AI_EXPORTS_ROOT
    db_path = Path(duckdb_path) if duckdb_path else DEFAULT_AI_EXPORTS_DUCKDB
    base = check_workflow_readiness("ai_provider_migration", check_services=True)

    providers_state: dict[str, Any] = {}
    for provider in ("openai", "anthropic"):
        pdir = root / provider
        zips = sorted(pdir.rglob("*.zip")) if pdir.exists() else []
        receipts = sorted(pdir.rglob(RECEIPT_FILENAME)) if pdir.exists() else []
        api_dumps = sorted(pdir.rglob("api_dump")) if pdir.exists() else []
        providers_state[provider] = {
            "api_key_present": bool(
                os.environ.get(
                    "OPENAI_API_KEY" if provider == "openai" else "ANTHROPIC_API_KEY",
                    "",
                ).strip()
            ),
            "zip_count": len(zips),
            "latest_zip": str(zips[-1]) if zips else None,
            "verified_receipt_count": len(receipts),
            "api_dump_count": len(api_dumps),
        }

    handoff_dir = root / "gemini_handoff"
    packets_dir = root / "erasure_packets"

    next_steps: list[str] = []
    if not providers_state["openai"]["zip_count"] and not providers_state["anthropic"]["zip_count"]:
        next_steps.append(
            "1. Start Chrome with `--remote-debugging-port=9222` (signed into chatgpt.com & claude.ai) "
            "and run `mise run ai-export:request` to trigger consumer `.zip` exports."
        )
    if providers_state["openai"]["api_key_present"] or providers_state["anthropic"]["api_key_present"]:
        next_steps.append(
            "2. Run `export-api` (via this agent or `mise run ai-export:api`) to snapshot Developer Platform objects."
        )
    else:
        next_steps.append(
            "2. Load `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` via Infisical (`infisical run -- ...`) or `.env` "
            "if you also want to export/delete Developer Platform API objects."
        )
    next_steps.append(
        "3. Once `.zip` archives are saved under `stedding/ai_provider_exports/{openai,anthropic}/<YYYY-MM-DD>/`, "
        "run `ingest` then `prepare-gemini`."
    )

    return {
        "workflow_id": "ai_provider_migration",
        "exports_root": str(root),
        "duckdb_path": str(db_path),
        "duckdb_exists": db_path.exists(),
        "services": base.get("services", {}),
        "providers": providers_state,
        "gemini_memory_summary_exists": (handoff_dir / "memory_summary.md").exists(),
        "erasure_packets": [str(p) for p in sorted(packets_dir.glob("*.md"))] if packets_dir.exists() else [],
        "recommended_next_steps": next_steps,
    }


def run_ai_migration_action(
    action: str,
    provider: str = "all",
    account_email: str = "",
    skip_llm: bool = False,
    exports_root: str = "",
    duckdb_path: str = "",
) -> dict[str, Any]:
    """Run a safe AI provider migration step or return exact guided commands.

    Supported safe actions:
    - `status`: return full readiness dashboard
    - `request-export`: return Chrome CDP launch & HITL command (requires interactive desktop Chrome)
    - `export-api`: snapshot OpenAI/Anthropic Developer API resources using env/Infisical keys
    - `ingest`: verify SHA-256 receipts & load local `.zip`/API dumps into local DuckDB
    - `prepare-gemini`: validate `.zip` (< 5 GB) & synthesize local Gemma 4 `:8888` memory summary
    - `assist-gemini-import`: return Chrome CDP command to guide upload to gemini.google.com
    - `erase-dry-run`: run verification gate & generate GDPR Art. 17 DSAR erasure packet (NO live deletes)

    Live deletion (`--confirm-delete`) is intentionally blocked from the agent tool and
    must be executed manually by the operator in a terminal.
    """
    root = Path(exports_root) if exports_root else DEFAULT_AI_EXPORTS_ROOT
    db_path = Path(duckdb_path) if duckdb_path else DEFAULT_AI_EXPORTS_DUCKDB

    if action in {"erase", "delete", "confirm-delete", "live-delete"}:
        email_arg = account_email or "<your-email>"
        prov_arg = provider if provider in {"openai", "anthropic"} else "openai"
        return {
            "ok": False,
            "blocked_by_safety_gate": True,
            "reason": "Live irreversible account/API deletion cannot be triggered by an LLM agent.",
            "manual_command": (
                f"uv run python scripts/ai_provider_migration.py erase "
                f"--provider {prov_arg} --email {email_arg} --confirm-delete"
            ),
        }

    if action == "status":
        return check_ai_migration_readiness(exports_root=str(root), duckdb_path=str(db_path))

    if action == "request-export":
        return {
            "ok": True,
            "interactive_desktop_step": True,
            "instructions": (
                "Launch Chrome with remote debugging enabled, sign into chatgpt.com and claude.ai, "
                "then run the command below in your terminal:"
            ),
            "commands": [
                '/Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222',
                f"mise run ai-export:request -- --provider {provider}",
            ],
        }

    if action == "assist-gemini-import":
        return {
            "ok": True,
            "interactive_desktop_step": True,
            "commands": [
                "mise run ai-export:assist-gemini",
            ],
        }

    if action == "ingest":
        pipeline = create_ai_provider_exports_pipeline(
            duckdb_path=db_path,
            pipelines_dir=db_path.parent / ".dlt_pipelines",
        )
        source = ai_provider_exports_source(exports_root=root, write_receipts=True)
        load_info = pipeline.run(source)
        return {
            "ok": True,
            "action": "ingest",
            "duckdb_path": str(db_path),
            "load_ids": [str(lid) for lid in load_info.loads_ids],
        }

    if action == "prepare-gemini":
        manifest = prepare_gemini_handoff(
            duckdb_path=db_path,
            out_dir=root / "gemini_handoff",
            use_local_llm=not skip_llm,
        )
        return {"ok": True, "action": "prepare-gemini", "manifest": manifest}

    if action == "erase-dry-run":
        if provider not in {"openai", "anthropic"}:
            return {"ok": False, "error": "Specify provider='openai' or provider='anthropic' for erase-dry-run."}
        if not account_email.strip():
            return {"ok": False, "error": "Provide `account_email` to generate the GDPR Art. 17 DSAR packet."}
        pdir = root / provider
        receipts = sorted(pdir.rglob(RECEIPT_FILENAME), reverse=True) if pdir.exists() else []
        if not receipts:
            return {
                "ok": False,
                "error": f"No verified receipt.json found under {pdir}. Run `ingest` first.",
            }
        receipt = ExportVerificationReceipt.model_validate_json(
            receipts[0].read_text(encoding="utf-8")
        )
        try:
            assert_erasure_gate(receipt, duckdb_path=db_path, require_duckdb_rows=True)
        except ErasureGateError as exc:
            return {"ok": False, "gate_failed": True, "error": str(exc)}

        prov: ProviderName = provider  # type: ignore[assignment]
        packet_path = generate_gdpr_erasure_packet(
            provider=prov,
            receipt=receipt,
            account_email=account_email.strip(),
            out_dir=root / "erasure_packets",
            audit_path=root / provider / "erasure_audit.jsonl",
        )
        return {
            "ok": True,
            "action": "erase-dry-run",
            "gate_verified": True,
            "gdpr_packet_path": str(packet_path),
            "manual_live_command": (
                f"uv run python scripts/ai_provider_migration.py erase "
                f"--provider {provider} --email {account_email.strip()} --confirm-delete"
            ),
        }

    if action == "export-api":
        return run_safe_workflow_action(
            "ai_provider_migration",
            "export-api",
            dry_run=True,
            extra_args=["--provider", provider],
        )

    return {
        "ok": False,
        "error": (
            f"Unknown action {action!r}. Valid safe actions: "
            "status, request-export, export-api, ingest, prepare-gemini, assist-gemini-import, erase-dry-run."
        ),
    }


def run_operator_workflow(
    workflow_id: str,
    action: str = "status",
    dry_run: bool = True,
) -> dict[str, Any]:
    """Run an allowlisted, non-destructive action on any registered repository workflow."""
    return run_safe_workflow_action(workflow_id, action=action, dry_run=dry_run)


OPERATOR_WORKFLOW_TOOLS = [
    list_operator_workflows,
    inspect_workflow_readiness,
    check_ai_migration_readiness,
    run_ai_migration_action,
    run_operator_workflow,
]

__all__ = [
    "OPERATOR_WORKFLOW_TOOLS",
    "check_ai_migration_readiness",
    "inspect_workflow_readiness",
    "list_operator_workflows",
    "run_ai_migration_action",
    "run_operator_workflow",
]
