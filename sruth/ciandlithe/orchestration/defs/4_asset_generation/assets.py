"""CIANDLITHE Layer 4 — Asset Generation Dagster assets (Marimo audit notebooks & dual-bundle specs)."""
from __future__ import annotations

import dagster as dg

STRUCTURED_LABELS_KEY = dg.AssetKey(["ciandlithe", "materials", "ciandlithe_structured_vault_labels"])
VAULT_INDEX_KEY = dg.AssetKey(["ciandlithe", "model_lifecycle", "ciandlithe_cocoindex_vault_exhibits"])
GRAPHITI_KG_KEY = dg.AssetKey(["ciandlithe", "model_lifecycle", "ciandlithe_graphiti_temporal_kg"])

AUDIT_NOTEBOOKS: tuple[str, ...] = (
    "notebooks/01_vault_intake_and_backlog_audit.py",
    "notebooks/02_ni_roi_chronology_and_contradictions.py",
    "notebooks/03_disability_causation_and_damages_calculator.py",
)


@dg.asset(
    name="ciandlithe_marimo_audit_notebooks",
    key_prefix=["ciandlithe", "asset_generation"],
    group_name="ciandlithe_asset_generation",
    deps=[VAULT_INDEX_KEY, GRAPHITI_KG_KEY],
    description="Tracks reactive Marimo audit notebooks for vault intake, chronology/contradictions, and damages.",
    metadata={
        "zone": "B_private_vault",
        "egress_policy": "zero_egress_tier3_only",
        "notebooks": list(AUDIT_NOTEBOOKS),
    },
    tags={"layer": "4_asset_generation", "domain": "ciandlithe", "surface": "marimo"},
)
def ciandlithe_marimo_audit_notebooks() -> dg.MaterializeResult:
    return dg.MaterializeResult(metadata={"status": "registered", "notebooks": list(AUDIT_NOTEBOOKS)})


@dg.asset(
    name="ciandlithe_civil_order24_bundle_spec",
    key_prefix=["ciandlithe", "asset_generation"],
    group_name="ciandlithe_asset_generation",
    deps=[STRUCTURED_LABELS_KEY],
    description="NI RCJ (NI) 1980 Order 24 List of Documents (Part I Disclosed / Part II Privileged) bundle specification.",
    metadata={
        "zone": "B_private_vault",
        "bundle_track": "civil_order24",
        "excludes_track": "CRIMINAL_HOLD",
        "automated_court_submission": False,
    },
    tags={"layer": "4_asset_generation", "domain": "ciandlithe", "track": "civil"},
)
def ciandlithe_civil_order24_bundle_spec() -> dg.MaterializeResult:
    return dg.MaterializeResult(
        metadata={
            "status": "ready",
            "bundle_track": "civil_order24",
            "parts": ["CIVIL_PART_I_REVIEW", "CIVIL_PART_II_PRIVILEGED"],
            "excludes_track": "CRIMINAL_HOLD",
        }
    )


@dg.asset(
    name="ciandlithe_criminal_sealed_pack_spec",
    key_prefix=["ciandlithe", "asset_generation"],
    group_name="ciandlithe_asset_generation",
    deps=[STRUCTURED_LABELS_KEY],
    description="One-way sealed PSNI/PPS (or Garda) criminal-referral pack specification (CRIMINAL_HOLD only).",
    metadata={
        "zone": "B_private_vault",
        "bundle_track": "criminal_sealed_pack",
        "includes_track_only": "CRIMINAL_HOLD",
        "automated_court_submission": False,
    },
    tags={"layer": "4_asset_generation", "domain": "ciandlithe", "track": "criminal_hold"},
)
def ciandlithe_criminal_sealed_pack_spec() -> dg.MaterializeResult:
    return dg.MaterializeResult(
        metadata={
            "status": "ready",
            "bundle_track": "criminal_sealed_pack",
            "includes_track_only": "CRIMINAL_HOLD",
        }
    )


LAYER4_ASSETS: list[dg.AssetsDefinition] = [
    ciandlithe_marimo_audit_notebooks,
    ciandlithe_civil_order24_bundle_spec,
    ciandlithe_criminal_sealed_pack_spec,
]

__all__ = [
    "AUDIT_NOTEBOOKS",
    "LAYER4_ASSETS",
    "ciandlithe_civil_order24_bundle_spec",
    "ciandlithe_criminal_sealed_pack_spec",
    "ciandlithe_marimo_audit_notebooks",
]
