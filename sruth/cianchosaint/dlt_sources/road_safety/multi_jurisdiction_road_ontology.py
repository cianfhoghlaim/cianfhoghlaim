"""HMGCC Co-Creation CH-2026-001 Multi-Jurisdictional Road-Forensics Ontology (Case Study 3).

Sourced from `HMGCC Apple Gemma 4 System.docx`.
Hydrates comparative statutory road-safety rules across Galway City (IE),
Belfast City (NI), and London (EN) — speed limits, registration plate dimensions,
tyre tread-depth thresholds, and HMGCC TRL-6 Apple-native Edge Gemma 4 / LiteRT-LM
compliance requirements into DuckLake.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt


@dlt.source(name="hmgcc_road_forensics_ontology")
def hmgcc_road_forensics_ontology_source():
    """DLT source for Galway/Belfast/London road-forensics rules & CH-2026-001 matrix."""
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="road_forensics_statutory_rules",
        write_disposition="merge",
        primary_key=["rule_id"],
    )
    def road_forensics_statutory_rules() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "rule_id": "ie_galway_2026_30kmh_byelaws",
                "city": "Galway City",
                "jurisdiction": "IE",
                "category": "speed_limit",
                "specification": "Galway City Draft Special Speed Limit Bye-Laws 2026 (Phase 2: 30 km/h housing estates & urban local roads).",
                "threshold_metric": "30 km/h",
                "ingested_at": now,
            },
            {
                "rule_id": "uk_ni_plate_geometry_bs_au_145e",
                "city": "Belfast / London",
                "jurisdiction": "GB,NI",
                "category": "registration_plate",
                "specification": "Standard car plate 520 x 111 mm; rear motorcycle plate 228-229 x 178 mm (BS AU 145e retroreflective compliance).",
                "threshold_metric": "520x111mm / 228x178mm",
                "ingested_at": now,
            },
            {
                "rule_id": "bi_tyre_tread_depth_minimums",
                "city": "Galway / Belfast / London",
                "jurisdiction": "IE,NI,EN",
                "category": "tyre_condition",
                "specification": "Minimum central 3/4 tread depth: 1.6 mm passenger cars, 1.0 mm motorcycles/buses; zero exposed cords.",
                "threshold_metric": "1.6mm car / 1.0mm moto",
                "ingested_at": now,
            },
        ]

    @dlt.resource(
        name="hmgcc_ch2026_001_compliance_matrix",
        write_disposition="merge",
        primary_key=["req_id"],
    )
    def hmgcc_ch2026_001_compliance_matrix() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "req_id": "ch_2026_001_trl6_edge",
                "challenge_code": "CH-2026-001",
                "requirement_tier": "essential",
                "description": "Air-gapped Apple-native edge pipeline (MacBook Pro M4 Max analytical hub + iPhone 16e field node) delivering TRL 6 within 12 weeks.",
                "model_stack": "Unsloth Gemma 4 (26B-A4B / E4B) + LiteRT-LM / CoreML + Google ADK",
                "verification_status": "mapped",
                "ingested_at": now,
            },
            {
                "req_id": "ch_2026_001_3photo_kinematics",
                "challenge_code": "CH-2026-001",
                "requirement_tier": "essential",
                "description": "Pedestrian-POV 3-photo kinematic photogrammetry velocity estimation with PhotoKit/EXIF cryptographic integrity.",
                "model_stack": "sruth/cianchosaint/dlt_sources/road_safety/kinematics.py",
                "verification_status": "mapped",
                "ingested_at": now,
            },
            {
                "req_id": "ch_2026_001_synthetic_fibo",
                "challenge_code": "CH-2026-001",
                "requirement_tier": "desirable",
                "description": "Balanced synthetic training set for tyre classes, illegal modifications, and cross-border plates via Gemini API + FIBO.",
                "model_stack": "MODEL_REGISTRY(image_gen) + schemas_src",
                "verification_status": "mapped",
                "ingested_at": now,
            },
        ]

    return (road_forensics_statutory_rules, hmgcc_ch2026_001_compliance_matrix)


__all__ = ["hmgcc_road_forensics_ontology_source"]
