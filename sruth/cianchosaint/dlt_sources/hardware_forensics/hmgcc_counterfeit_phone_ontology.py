"""HMGCC Co-Creation Counterfeit Phone Hardware Anomaly Detection Ontology (Case Study 8).

Grounded in the synced Google Docs Deep Research report
`Counterfeit Phone Hardware Anomaly Detection` (`gdrive_doc_id: 1CxW3pe7JTGS08peUU2dsY7PTasYsx60g2hTEUJR8TC0`).

Hydrates three normalized DuckLake tables for the HMGCC Counterfeit Phone Finder
Co-Creation bid ("Physics-Guided Procedural Threat-Mutation & Macro-Topological
X-Ray Verification Engine"):
  1. `counterfeit_phone_dataset_licensing` — strict IP separation between
     benchmark-only academic scans and royalty-free deliverable assets (Cranfield
     University / HMGCC Co-Creation dual-use commercial exploitation terms).
  2. `hardware_implant_signature_taxonomy` — RF (Bluetooth/Wi-Fi), optical
     (LED/laser), and platform security silicon / battery-chip shift signatures.
  3. `hmgcc_counterfeit_phone_bid_milestones` — Stage 1 & Stage 2 submission
     gates and technical verification targets.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

SOURCE_GDRIVE_DOC_ID = "1CxW3pe7JTGS08peUU2dsY7PTasYsx60g2hTEUJR8TC0"
SOURCE_GDRIVE_URL = (
    f"https://docs.google.com/document/d/{SOURCE_GDRIVE_DOC_ID}/edit?usp=drivesdk"
)
# Companion Dec 17 export: Counterfeit Phone X-Ray Datasets (supersedes Dec 13 export).
XRAY_DATASETS_GDRIVE_DOC_ID = "1nKW4PiuKyeVYmon61Ym5-noZga2qyJYhegIoULxswCE"
XRAY_DATASETS_GDRIVE_URL = (
    f"https://docs.google.com/document/d/{XRAY_DATASETS_GDRIVE_DOC_ID}/edit?usp=drivesdk"
)
SUPERSEDED_XRAY_DOC_IDS: tuple[str, ...] = (
    "1pKB6xtnrlLAnuvujBTso1cVhS_3cXzVJyfEsfy--1ro",
)


@dlt.source(name="hmgcc_counterfeit_phone_ontology")
def hmgcc_counterfeit_phone_ontology_source():
    """DLT source for HMGCC Counterfeit Phone Hardware Anomaly Detection ontology."""
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="counterfeit_phone_dataset_licensing",
        write_disposition="merge",
        primary_key=["asset_class_id"],
    )
    def counterfeit_phone_dataset_licensing() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "asset_class_id": "academic_xray_benchmarks_non_deliverable",
                "license_tier": "benchmark_only",
                "deliverable_to_hmgcc": False,
                "description": "Academic X-ray / CT smartphone scan benchmarks retained strictly for internal evaluation; excluded from royalty-free deliverable training dataset handover.",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "asset_class_id": "open_ecad_3d_component_geometries",
                "license_tier": "permissive_royalty_free",
                "deliverable_to_hmgcc": True,
                "description": "Public 3D ECAD libraries, open schematics, and regulatory teardown photos for miniature Bluetooth, Wi-Fi, LED, and laser implant procedural threat mutation.",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "asset_class_id": "physics_guided_synthetic_xray_mutations",
                "license_tier": "generated_royalty_free",
                "deliverable_to_hmgcc": True,
                "description": "Physics-guided procedural threat-mutation X-ray training pairs generated from permissive CAD/ECAD geometries for royalty-free Cranfield/HMGCC handover.",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "asset_class_id": "gvirtualxray_physics_synthesis",
                "license_tier": "permissive_royalty_free",
                "deliverable_to_hmgcc": True,
                "description": "Permissive BSD-3-Clause gVirtualXRay physics synthesis engine and open X-ray dataset catalog reconciled from the Dec 17 X-Ray Datasets report.",
                "source_gdrive_doc_id": XRAY_DATASETS_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
        ]

    @dlt.resource(
        name="hardware_implant_signature_taxonomy",
        write_disposition="merge",
        primary_key=["signature_id"],
    )
    def hardware_implant_signature_taxonomy() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "signature_id": "rf_miniature_ble_wifi_implant",
                "modality": "x_ray_and_rf",
                "category": "miniature_wireless_implant",
                "description": "Covert miniature Bluetooth/Wi-Fi transceiver additions detected via macro-topological X-ray board layout deviations and uncharacteristic passive/antenna traces.",
                "detection_pipeline": "Macro-Topological X-Ray Verification Engine + Unsloth Gemma 4 E4B / Gemini 4 Neon",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "signature_id": "optical_led_laser_implant",
                "modality": "x_ray_and_optical",
                "category": "miniature_optical_implant",
                "description": "Covert miniature LED or laser optical exfiltration emitters identified via 3D ECAD package geometry priors and anomalous optical-path routing.",
                "detection_pipeline": "Procedural Threat-Mutation Detector + BAML HardwareAnomalySchema",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "signature_id": "platform_security_silicon_battery_shift_2026_2027",
                "modality": "hardware_attestation_and_xray",
                "category": "platform_security_evolution",
                "description": "2026-2027 Android flagship/mid-range security silicon & battery-chip shift (Google Titan M2 Pixel 6-10 Pro Fold, Samsung Knox Vault EAL5+ down to Galaxy A27 5G).",
                "detection_pipeline": "Cross-generation reference topology baseline in DuckLake + CocoIndex 1.4",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
        ]

    @dlt.resource(
        name="hmgcc_counterfeit_phone_bid_milestones",
        write_disposition="merge",
        primary_key=["milestone_id"],
    )
    def hmgcc_counterfeit_phone_bid_milestones() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "milestone_id": "hmgcc_counterfeit_phone_stage1_pitch",
                "stage": "Stage 1 — Desirability",
                "due_date": "2027-01-14",
                "deliverable": "1-page or 1-slide pitch framing the Physics-Guided Procedural Threat-Mutation & Macro-Topological X-Ray Verification Engine.",
                "contracting_body": "HMGCC Co-Creation / Cranfield University",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "milestone_id": "hmgcc_counterfeit_phone_stage2_proposal",
                "stage": "Stage 2 — Feasibility, Desirability, Viability & Budget",
                "due_date": "2027-02-04",
                "deliverable": "6-page full technical & commercial proposal with royalty-free training dataset separation and dual-use exploitation plan.",
                "contracting_body": "HMGCC Co-Creation / Cranfield University",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
        ]

    return (
        counterfeit_phone_dataset_licensing,
        hardware_implant_signature_taxonomy,
        hmgcc_counterfeit_phone_bid_milestones,
    )


__all__ = [
    "SOURCE_GDRIVE_DOC_ID",
    "SOURCE_GDRIVE_URL",
    "SUPERSEDED_XRAY_DOC_IDS",
    "XRAY_DATASETS_GDRIVE_DOC_ID",
    "XRAY_DATASETS_GDRIVE_URL",
    "hmgcc_counterfeit_phone_ontology_source",
]
