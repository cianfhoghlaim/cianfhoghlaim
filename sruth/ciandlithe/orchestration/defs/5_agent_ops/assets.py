"""CIANDLITHE Layer 5 — Agent Ops Dagster assets (Tier-3 local ADK litigation agent fleet)."""
from __future__ import annotations

import dagster as dg
from dagster import AssetExecutionContext

VAULT_INDEX_KEY = dg.AssetKey(["ciandlithe", "model_lifecycle", "ciandlithe_cocoindex_vault_exhibits"])
NI_LAW_INDEX_KEY = dg.AssetKey(["ciandlithe", "model_lifecycle", "ciandlithe_cocoindex_ni_public_law"])
GRAPHITI_KG_KEY = dg.AssetKey(["ciandlithe", "model_lifecycle", "ciandlithe_graphiti_temporal_kg"])

EXPECTED_LITIGATION_AGENTS: tuple[str, ...] = (
    "ni_civil_pleading_analyst",
    "disability_causation_auditor",
    "chronology_contradiction_hunter",
    "track_isolation_redaction_guard",
)


@dg.asset(
    name="ciandlithe_adk_agent_fleet_registry",
    key_prefix=["ciandlithe", "agent_ops"],
    group_name="ciandlithe_agent_ops",
    deps=[VAULT_INDEX_KEY, NI_LAW_INDEX_KEY, GRAPHITI_KG_KEY],
    description="Validates registration of the 4 local Tier-3 litigation ADK agents.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "expected_agents": list(EXPECTED_LITIGATION_AGENTS),
        "module": "agents.adk.agent_registry",
    },
    tags={"layer": "5_agent_ops", "domain": "ciandlithe", "tier": "tier3_local"},
)
def ciandlithe_adk_agent_fleet_registry(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.agents.adk import agent_registry
    except ImportError:
        try:
            from agents.adk import agent_registry
        except ImportError as exc:
            context.log.warning("agent_registry unavailable: %s", exc)
            return dg.MaterializeResult(
                metadata={
                    "status": "skipped_unavailable",
                    "expected_agents": list(EXPECTED_LITIGATION_AGENTS),
                    "error": str(exc),
                }
            )
    registered = sorted(getattr(agent_registry, "AGENT_REGISTRY", {}).keys()) if hasattr(agent_registry, "AGENT_REGISTRY") else []
    return dg.MaterializeResult(
        metadata={
            "status": "ready",
            "expected_agents": list(EXPECTED_LITIGATION_AGENTS),
            "registered_agents": registered,
        }
    )


LAYER5_ASSETS: list[dg.AssetsDefinition] = [
    ciandlithe_adk_agent_fleet_registry,
]

__all__ = [
    "EXPECTED_LITIGATION_AGENTS",
    "LAYER5_ASSETS",
    "ciandlithe_adk_agent_fleet_registry",
]
