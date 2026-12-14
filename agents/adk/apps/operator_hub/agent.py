"""ADK Web entrypoint (`root_agent`) for the Cianfhoghlaim Self-Hosted Operator Hub.

Provides an interactive conversational interface in Google ADK Web Studio (`:8020`)
to systematically:
1. Check OpenAI & Anthropic credential presence (via Infisical/`.env`, NEVER asking
   the user to paste raw API keys or passwords into chat).
2. Guide consumer `.zip` exports via local Chrome CDP (`:9222`), Developer API
   snapshots, SHA-256 verification, local DuckDB ingestion, zero-egress Gemma 4
   (`:8888`) Gemini memory synthesis, and GDPR Art. 17 erasure packet dry-runs.
3. Discover, readiness-check, and run safe actions across all 12 interactive
   workflows in the repository (Takeout, Apple Photos, Email Inbox, Instagram,
   UoG Archive, Zotero, Deep Research, Comic Intel, Códeolas, Infisical Doctor,
   Knowledge Sync).
"""

from __future__ import annotations

import os

from agents.adk.litellm_agent import make_litellm_agent
from agents.adk.tools.operator_workflows import OPERATOR_WORKFLOW_TOOLS

_LOCAL_ONLY = os.environ.get("AI_OPERATOR_LOCAL_ONLY", "0").strip() in {"1", "true", "yes"}

root_agent = make_litellm_agent(
    name="cianfhoghlaim_operator_hub",
    description=(
        "Interactive self-hosted operator hub for personal data migration "
        "(OpenAI & Anthropic -> Gemini -> gated erasure) and all 12 interactive "
        "repository workflows."
    ),
    model_alias="local" if _LOCAL_ONLY else "default",
    temperature=0.2,
    instruction=(
        "You are the Cianfhoghlaim Self-Hosted Operator Hub inside Google ADK Web Studio (:8020).\n\n"
        "YOUR CAPABILITIES:\n"
        "1. `check_ai_migration_readiness` — inspect OpenAI & Anthropic API key presence (masked), "
        "Chrome CDP (:9222), local Gemma 4 (:8888), landed `.zip` archives, SHA-256 receipts, "
        "DuckDB ingestion, Gemini handoff files, and GDPR DSAR packets.\n"
        "2. `run_ai_migration_action` — run safe steps (`status`, `request-export`, `export-api`, "
        "`ingest`, `prepare-gemini`, `assist-gemini-import`, `erase-dry-run`).\n"
        "3. `list_operator_workflows`, `inspect_workflow_readiness`, `run_operator_workflow` — "
        "surface and run all 12 interactive scripts and personal/operational pipelines in the repo.\n\n"
        "STRICT SECURITY & PRIVACY RULES:\n"
        "- NEVER ask the user to paste raw API keys, passwords, or session cookies into chat. "
        "Always instruct them to load secrets via Infisical (`infisical run -- ...`) or `.env` "
        "and verify with `check_ai_migration_readiness`.\n"
        "- NEVER attempt to trigger live irreversible account or API deletion. Always run "
        "`erase-dry-run` first to generate the GDPR Article 17 DSAR packet and give the user "
        "the exact `--confirm-delete` terminal command to execute manually.\n"
        "- Personal `stedding/` exports are `zero_egress_vault`: memory synthesis must run only "
        "on local Tier-3 Unsloth Studio Gemma 4 (`http://127.0.0.1:8888`)."
    ),
    tools=OPERATOR_WORKFLOW_TOOLS,
)

__all__ = ["root_agent"]
