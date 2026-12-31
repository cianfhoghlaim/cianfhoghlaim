"""CIANDLITHE Layer 3 — Model Lifecycle Dagster assets (CocoIndex v1.4 RRF flows & Graphiti bi-temporal KG)."""
from __future__ import annotations

import dagster as dg
from dagster import AssetExecutionContext

STRUCTURED_LABELS_KEY = dg.AssetKey(["ciandlithe", "materials", "ciandlithe_structured_vault_labels"])
EMAIL_BACKFILL_KEY = dg.AssetKey(["ciandlithe", "ingestion", "vault", "ciandlithe_email_chronology_backfill"])
NI_PUBLIC_LAW_KEYS: list[dg.AssetKey] = [
    dg.AssetKey(["ciandlithe", "ingestion", "ni_public_law", f"ciandlithe_ni_public_law_{name}"])
    for name in ("courtsni", "judiciaryni", "bailii_ni", "oitfet_ni", "equalityni_dda", "nipso_ni")
]


@dg.asset(
    name="ciandlithe_cocoindex_vault_exhibits",
    key_prefix=["ciandlithe", "model_lifecycle"],
    group_name="ciandlithe_model_lifecycle",
    deps=[STRUCTURED_LABELS_KEY],
    description="CocoIndex v1.4 zero-egress LanceDB hybrid vector/FTS RRF flow for private vault exhibits.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "embedder": "google/embeddinggemma-2",
        "module": "cocoindex_flows.ciandlithe.vault.dlithe_vault_exhibits_flow",
    },
    tags={"layer": "3_model_lifecycle", "domain": "ciandlithe", "vault": "private"},
)
def ciandlithe_cocoindex_vault_exhibits(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.cocoindex_flows.ciandlithe.vault import dlithe_vault_exhibits_flow
    except ImportError:
        try:
            from cocoindex_flows.ciandlithe.vault import dlithe_vault_exhibits_flow
        except ImportError as exc:
            context.log.warning("dlithe_vault_exhibits_flow unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_runner = callable(getattr(dlithe_vault_exhibits_flow, "run_vault_exhibits_flow", None))
    return dg.MaterializeResult(metadata={"status": "ready" if has_runner else "missing_entrypoint"})


@dg.asset(
    name="ciandlithe_cocoindex_ni_public_law",
    key_prefix=["ciandlithe", "model_lifecycle"],
    group_name="ciandlithe_model_lifecycle",
    deps=NI_PUBLIC_LAW_KEYS,
    description="CocoIndex v1.4 hybrid vector/FTS RRF flow for public NI courts/tribunals/statute corpus.",
    metadata={
        "zone": "A_public_osint",
        "embedder": "google/embeddinggemma-2",
        "module": "cocoindex_flows.ciandlithe.corpus.ni_public_law_flow",
    },
    tags={"layer": "3_model_lifecycle", "domain": "ciandlithe", "jurisdiction": "ni"},
)
def ciandlithe_cocoindex_ni_public_law(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.cocoindex_flows.ciandlithe.corpus import ni_public_law_flow
    except ImportError:
        try:
            from cocoindex_flows.ciandlithe.corpus import ni_public_law_flow
        except ImportError as exc:
            context.log.warning("ni_public_law_flow unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_runner = callable(getattr(ni_public_law_flow, "run_ni_public_law_flow", None))
    return dg.MaterializeResult(metadata={"status": "ready" if has_runner else "missing_entrypoint"})


@dg.asset(
    name="ciandlithe_graphiti_temporal_kg",
    key_prefix=["ciandlithe", "model_lifecycle"],
    group_name="ciandlithe_model_lifecycle",
    deps=[STRUCTURED_LABELS_KEY, EMAIL_BACKFILL_KEY],
    description="Local Graphiti bi-temporal knowledge graph and date-contradiction detector (zero cloud egress).",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "module": "agents.memory.vault_graphiti",
    },
    tags={"layer": "3_model_lifecycle", "domain": "ciandlithe", "vault": "private"},
)
def ciandlithe_graphiti_temporal_kg(context) -> dg.MaterializeResult:
    try:
        from sruth.ciandlithe.agents.memory import vault_graphiti
    except ImportError:
        try:
            from agents.memory import vault_graphiti
        except ImportError as exc:
            context.log.warning("vault_graphiti unavailable: %s", exc)
            return dg.MaterializeResult(metadata={"status": "skipped_unavailable", "error": str(exc)})
    has_client = getattr(vault_graphiti, "VaultGraphitiClient", None) is not None
    return dg.MaterializeResult(metadata={"status": "ready" if has_client else "missing_entrypoint"})


LAYER3_ASSETS: list[dg.AssetsDefinition] = [
    ciandlithe_cocoindex_vault_exhibits,
    ciandlithe_cocoindex_ni_public_law,
    ciandlithe_graphiti_temporal_kg,
]

__all__ = [
    "LAYER3_ASSETS",
    "ciandlithe_cocoindex_ni_public_law",
    "ciandlithe_cocoindex_vault_exhibits",
    "ciandlithe_graphiti_temporal_kg",
]
