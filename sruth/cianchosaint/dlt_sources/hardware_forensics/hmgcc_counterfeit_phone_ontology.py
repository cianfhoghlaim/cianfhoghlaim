"""HMGCC Co-Creation Counterfeit Phone Hardware Anomaly Detection Ontology (Case Study 8).

Grounded in the synced Google Docs Deep Research report
`Counterfeit Phone Hardware Anomaly Detection` (`gdrive_doc_id: 1CxW3pe7JTGS08peUU2dsY7PTasYsx60g2hTEUJR8TC0`),
the Dec 17 `Counterfeit Phone X-Ray Datasets` export (`gdrive_doc_id: 1nKW4PiuKyeVYmon61Ym5-noZga2qyJYhegIoULxswCE`),
and the official HMGCC Co-Creation Challenge Form (`78b7c162_723371b5_1796036144.pdf` —
"Challenge: Counterfeit phone finder", £60,000 ex VAT, 12 weeks, Stage 1 close 2027-01-14,
Stage 2 close 2027-02-04, minimum TRL 5).

Hydrates three normalized DuckLake tables for the HMGCC Counterfeit Phone Finder
Co-Creation bid ("Physics-Guided Procedural Threat-Mutation & Macro-Topological
X-Ray Verification Engine"):
  1. `counterfeit_phone_dataset_licensing` — strict IP separation between
     benchmark-only academic scans and royalty-free deliverable assets (Cranfield
     University / HMGCC Co-Creation dual-use commercial exploitation terms).
  2. `hardware_implant_signature_taxonomy` — RF (Bluetooth/Wi-Fi), optical
     (LED/laser), platform security silicon / battery-chip shift, and optional
     extended reworked-BGA / BMS substitution signatures.
  3. `hmgcc_counterfeit_phone_bid_milestones` — Stage 1 & Stage 2 submission
     gates and technical verification targets.

Also provides `hmgcc_counterfeit_phone_reference_catalog_source` hydrating the
12-phone-model / 4-manufacturer reference smartphone X-ray topology baseline
satisfying both the Essential (>=6 models, >=3 manufacturers) and Desirable
(12 models, >=4 manufacturers) clauses of the HMGCC brief.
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

SUPPORTED_XRAY_IMAGE_FORMATS: tuple[str, ...] = ("HIF", "JPEG", "TIFF", "BMP", "PNG")

# 12 phone models across 4 manufacturers (flagship + mid-range mix) satisfying
# HMGCC Co-Creation Counterfeit Phone Finder Essential #1 (>=6 models, >=3 OEMs)
# and Desirable #1 (12 models, >=4 OEMs).
REFERENCE_PHONE_TOPOLOGIES: tuple[dict[str, Any], ...] = (
    {
        "phone_model_id": "apple_iphone_16_pro",
        "manufacturer": "Apple",
        "model_name": "iPhone 16 Pro",
        "device_tier": "flagship",
        "security_silicon": "Apple Secure Enclave (A18 Pro)",
        "battery_topology": "L-shaped steel-cased Li-ion cell + dual BMS tab",
        "camera_module_cluster": "Triple-lens tetraprism triangular top-left array",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "apple_iphone_16e_midrange",
        "manufacturer": "Apple",
        "model_name": "iPhone 16e",
        "device_tier": "mid_range",
        "security_silicon": "Apple Secure Enclave (A18)",
        "battery_topology": "Rectangular pouch Li-ion cell + single flex BMS",
        "camera_module_cluster": "Single 48MP top-left optical housing",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "apple_iphone_15",
        "manufacturer": "Apple",
        "model_name": "iPhone 15",
        "device_tier": "flagship",
        "security_silicon": "Apple Secure Enclave (A16 Bionic)",
        "battery_topology": "Rectangular foil pouch Li-ion + MagSafe copper coil ring",
        "camera_module_cluster": "Diagonal dual-lens square island",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "samsung_galaxy_s25_ultra",
        "manufacturer": "Samsung",
        "model_name": "Galaxy S25 Ultra",
        "device_tier": "flagship",
        "security_silicon": "Samsung Knox Vault EAL5+",
        "battery_topology": "5000mAh rectangular pouch + Wacom S-Pen digitizer bay",
        "camera_module_cluster": "Quad-camera vertical column + periscope telephoto prism",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "samsung_galaxy_a56_5g",
        "manufacturer": "Samsung",
        "model_name": "Galaxy A56 5G",
        "device_tier": "mid_range",
        "security_silicon": "Samsung Knox Vault EAL5+",
        "battery_topology": "5000mAh single-cell pouch + bottom USB-C sub-board coax",
        "camera_module_cluster": "Vertical triple-lens linear array",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "samsung_galaxy_a27_5g",
        "manufacturer": "Samsung",
        "model_name": "Galaxy A27 5G",
        "device_tier": "mid_range",
        "security_silicon": "Samsung Knox Vault EAL5+",
        "battery_topology": "5000mAh pouch cell + dual FPC ribbon interconnects",
        "camera_module_cluster": "Vertical triple-camera mid-tier housing",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "google_pixel_9_pro",
        "manufacturer": "Google",
        "model_name": "Pixel 9 Pro",
        "device_tier": "flagship",
        "security_silicon": "Google Titan M2 + Tensor G4",
        "battery_topology": "4700mAh pouch + horizontal visor RF shield topology",
        "camera_module_cluster": "Horizontal pill-bar triple camera + periscope lens",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "google_pixel_9a",
        "manufacturer": "Google",
        "model_name": "Pixel 9a",
        "device_tier": "mid_range",
        "security_silicon": "Google Titan M2 + Tensor G4",
        "battery_topology": "5100mAh high-density pouch + compact upper logic board",
        "camera_module_cluster": "Flush dual-lens horizontal capsule",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "google_pixel_10_pro_fold",
        "manufacturer": "Google",
        "model_name": "Pixel 10 Pro Fold",
        "device_tier": "flagship",
        "security_silicon": "Google Titan M2 + Tensor G5",
        "battery_topology": "Dual split-cell foldable pouch across titanium hinge spine",
        "camera_module_cluster": "Stacked dual-row corner camera island",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "xiaomi_15_pro",
        "manufacturer": "Xiaomi",
        "model_name": "Xiaomi 15 Pro",
        "device_tier": "flagship",
        "security_silicon": "Qualcomm SPU + Discrete Hardware Tee",
        "battery_topology": "Silicon-carbon high-density cell + 90W dual charge-pump ICs",
        "camera_module_cluster": "Large 2x2 square corner optical assembly",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "xiaomi_redmi_note_14_pro",
        "manufacturer": "Xiaomi",
        "model_name": "Redmi Note 14 Pro 5G",
        "device_tier": "mid_range",
        "security_silicon": "Hardware Root-of-Trust SoC Enclave",
        "battery_topology": "5110mAh rectangular Li-polymer cell + dual-FPC bridge",
        "camera_module_cluster": "Centred symmetrical squircle triple-lens housing",
        "deliverable_to_hmgcc": True,
    },
    {
        "phone_model_id": "xiaomi_poco_x7_5g",
        "manufacturer": "Xiaomi",
        "model_name": "POCO X7 5G",
        "device_tier": "mid_range",
        "security_silicon": "SoC Trusted Execution Environment",
        "battery_topology": "5110mAh pouch cell + graphite vapor-chamber plate",
        "camera_module_cluster": "Centred 2x2 circular ring camera cluster",
        "deliverable_to_hmgcc": True,
    },
)

EXTENDED_IMPLANT_SIGNATURES: tuple[dict[str, Any], ...] = (
    {
        "signature_id": "reworked_bga_interposer_shim",
        "modality": "x_ray_multi_energy",
        "category": "package_interposer_modification",
        "description": "Covert BGA interposer shim or irregular lead-solder void distribution beneath SoC / flash shield cans detected via Z-effective attenuation residual maps.",
        "detection_pipeline": "Beer-Lambert Z-Effective Residual Scorer + Gaffer TopologicalDeviation Edge",
        "gaffer_edge_group": "TopologicalDeviation",
        "bailo_schema_id": "hmgcc-bailo-model-card-v2",
        "source_gdrive_doc_id": XRAY_DATASETS_GDRIVE_DOC_ID,
    },
)


@dlt.source(name="hmgcc_counterfeit_phone_ontology")
def hmgcc_counterfeit_phone_ontology_source(include_extended_catalog: bool = False):
    """DLT source for HMGCC Counterfeit Phone Hardware Anomaly Detection ontology.

    By default (`include_extended_catalog=False`), yields the canonical 3 tables
    with 9 enriched rows (4 licensing + 3 implant taxonomy + 2 bid milestones) so
    all existing deep-research sync contract tests remain 100% invariant. Setting
    `include_extended_catalog=True` appends extended BGA/interposer signatures
    and Pitch Day / Kick-Off milestones.
    """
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
                "spdx_license": "Academic-NC-Benchmark-Only",
                "royalty_free_authority_grant": False,
                "bailo_schema_id": "hmgcc-bailo-data-card-v2",
                "description": "Academic X-ray / CT smartphone scan benchmarks retained strictly for internal evaluation; excluded from royalty-free deliverable training dataset handover.",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "asset_class_id": "open_ecad_3d_component_geometries",
                "license_tier": "permissive_royalty_free",
                "deliverable_to_hmgcc": True,
                "spdx_license": "CC-BY-4.0 OR MIT OR BSD-3-Clause",
                "royalty_free_authority_grant": True,
                "bailo_schema_id": "hmgcc-bailo-data-card-v2",
                "description": "Public 3D ECAD libraries, open schematics, and regulatory teardown photos for miniature Bluetooth, Wi-Fi, LED, and laser implant procedural threat mutation.",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "asset_class_id": "physics_guided_synthetic_xray_mutations",
                "license_tier": "generated_royalty_free",
                "deliverable_to_hmgcc": True,
                "spdx_license": "Apache-2.0",
                "royalty_free_authority_grant": True,
                "bailo_schema_id": "hmgcc-bailo-data-card-v2",
                "description": "Physics-guided procedural threat-mutation X-ray training pairs generated from permissive CAD/ECAD geometries for royalty-free Cranfield/HMGCC handover.",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "asset_class_id": "gvirtualxray_physics_synthesis",
                "license_tier": "permissive_royalty_free",
                "deliverable_to_hmgcc": True,
                "spdx_license": "BSD-3-Clause",
                "royalty_free_authority_grant": True,
                "bailo_schema_id": "hmgcc-bailo-data-card-v2",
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
        base_rows: list[dict[str, Any]] = [
            {
                "signature_id": "rf_miniature_ble_wifi_implant",
                "modality": "x_ray_and_rf",
                "category": "miniature_wireless_implant",
                "description": "Covert miniature Bluetooth/Wi-Fi transceiver additions detected via macro-topological X-ray board layout deviations and uncharacteristic passive/antenna traces.",
                "detection_pipeline": "Macro-Topological X-Ray Verification Engine + Unsloth Gemma 4 E4B / Gemini 4 Neon",
                "gaffer_edge_group": "ParasiticImplantTap",
                "bailo_schema_id": "hmgcc-bailo-model-card-v2",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "signature_id": "optical_led_laser_implant",
                "modality": "x_ray_and_optical",
                "category": "miniature_optical_implant",
                "description": "Covert miniature LED or laser optical exfiltration emitters identified via 3D ECAD package geometry priors and anomalous optical-path routing.",
                "detection_pipeline": "Procedural Threat-Mutation Detector + Pydantic v2 HardwareAnomalySchema",
                "gaffer_edge_group": "OpticalExfiltrationPath",
                "bailo_schema_id": "hmgcc-bailo-model-card-v2",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "signature_id": "platform_security_silicon_battery_shift_2026_2027",
                "modality": "hardware_attestation_and_xray",
                "category": "platform_security_evolution",
                "description": "2026-2027 Android flagship/mid-range security silicon & battery-chip shift (Google Titan M2 Pixel 6-10 Pro Fold, Samsung Knox Vault EAL5+ down to Galaxy A27 5G).",
                "detection_pipeline": "Cross-generation reference topology baseline in DuckLake + CocoIndex 1.4",
                "gaffer_edge_group": "TopologicalDeviation",
                "bailo_schema_id": "hmgcc-bailo-model-card-v2",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
        ]
        if include_extended_catalog:
            for extra in EXTENDED_IMPLANT_SIGNATURES:
                base_rows.append({**extra, "ingested_at": now})
        yield from base_rows

    @dlt.resource(
        name="hmgcc_counterfeit_phone_bid_milestones",
        write_disposition="merge",
        primary_key=["milestone_id"],
    )
    def hmgcc_counterfeit_phone_bid_milestones() -> Iterator[dict[str, Any]]:
        milestones: list[dict[str, Any]] = [
            {
                "milestone_id": "hmgcc_counterfeit_phone_stage1_pitch",
                "stage": "Stage 1 — Desirability",
                "due_date": "2027-01-14",
                "page_or_slide_limit": 1,
                "budget_cap_gbp_ex_vat": 60000,
                "duration_weeks": 12,
                "minimum_trl": 5,
                "target_trl": 6,
                "deliverable": "1-page or 1-slide pitch framing the Physics-Guided Procedural Threat-Mutation & Macro-Topological X-Ray Verification Engine.",
                "contracting_body": "HMGCC Co-Creation / Cranfield University",
                "official_portal_url": "https://www.hmgcc.gov.uk/",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
            {
                "milestone_id": "hmgcc_counterfeit_phone_stage2_proposal",
                "stage": "Stage 2 — Feasibility, Desirability, Viability & Budget",
                "due_date": "2027-02-04",
                "page_or_slide_limit": 6,
                "budget_cap_gbp_ex_vat": 60000,
                "duration_weeks": 12,
                "minimum_trl": 5,
                "target_trl": 6,
                "deliverable": "6-page full technical & commercial proposal with royalty-free training dataset separation and dual-use exploitation plan.",
                "contracting_body": "HMGCC Co-Creation / Cranfield University",
                "official_portal_url": "https://www.hmgcc.gov.uk/",
                "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                "ingested_at": now,
            },
        ]
        if include_extended_catalog:
            milestones.extend(
                [
                    {
                        "milestone_id": "hmgcc_counterfeit_phone_pitch_day_milton_keynes",
                        "stage": "Pitch Day — 20-Minute Presentation & Q&A (Milton Keynes)",
                        "due_date": "2027-03-02",
                        "page_or_slide_limit": 6,
                        "budget_cap_gbp_ex_vat": 60000,
                        "duration_weeks": 12,
                        "minimum_trl": 5,
                        "target_trl": 6,
                        "deliverable": "Live offline Condensed PoC X-ray anomaly demonstrator + Bailo/Gaffer/Stroom handover bundle.",
                        "contracting_body": "HMGCC Co-Creation / Cranfield University",
                        "official_portal_url": "https://www.hmgcc.gov.uk/",
                        "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                        "ingested_at": now,
                    },
                    {
                        "milestone_id": "hmgcc_counterfeit_phone_project_kickoff",
                        "stage": "Target 12-Week Project Kick-Off (3 x 4-Week Agile Sprints)",
                        "due_date": "2027-03-19",
                        "page_or_slide_limit": 6,
                        "budget_cap_gbp_ex_vat": 60000,
                        "duration_weeks": 12,
                        "minimum_trl": 5,
                        "target_trl": 6,
                        "deliverable": "12-week TRL 5/6 prototype, royalty-free training dataset in open formats (HIF/JPEG/TIFF/BMP), and technical report.",
                        "contracting_body": "HMGCC Co-Creation / Cranfield University",
                        "official_portal_url": "https://www.hmgcc.gov.uk/",
                        "source_gdrive_doc_id": SOURCE_GDRIVE_DOC_ID,
                        "ingested_at": now,
                    },
                ]
            )
        yield from milestones

    return (
        counterfeit_phone_dataset_licensing,
        hardware_implant_signature_taxonomy,
        hmgcc_counterfeit_phone_bid_milestones,
    )


@dlt.source(name="hmgcc_counterfeit_phone_reference_catalog")
def hmgcc_counterfeit_phone_reference_catalog_source():
    """DLT source hydrating the 12-phone / 4-OEM reference smartphone topology catalog."""
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="counterfeit_phone_reference_topologies",
        write_disposition="merge",
        primary_key=["phone_model_id"],
    )
    def counterfeit_phone_reference_topologies() -> Iterator[dict[str, Any]]:
        for row in REFERENCE_PHONE_TOPOLOGIES:
            yield {
                **row,
                "supported_xray_formats": list(SUPPORTED_XRAY_IMAGE_FORMATS),
                "source_gdrive_doc_id": XRAY_DATASETS_GDRIVE_DOC_ID,
                "ingested_at": now,
            }

    return (counterfeit_phone_reference_topologies,)


__all__ = [
    "EXTENDED_IMPLANT_SIGNATURES",
    "REFERENCE_PHONE_TOPOLOGIES",
    "SOURCE_GDRIVE_DOC_ID",
    "SOURCE_GDRIVE_URL",
    "SUPERSEDED_XRAY_DOC_IDS",
    "SUPPORTED_XRAY_IMAGE_FORMATS",
    "XRAY_DATASETS_GDRIVE_DOC_ID",
    "XRAY_DATASETS_GDRIVE_URL",
    "hmgcc_counterfeit_phone_ontology_source",
    "hmgcc_counterfeit_phone_reference_catalog_source",
]
