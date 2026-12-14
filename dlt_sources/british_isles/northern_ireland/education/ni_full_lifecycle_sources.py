"""Northern Ireland Full-Lifecycle Education Lakehouse Sources (Case Study 4).

Sourced from `Northern Ireland Education Pipeline and Open-Sourc....docx`.
Extends BIEP v3 Northern Ireland (`cianfhoghlaim.education.ni`) beyond GCSE/A-Level
to cover all 4 statutory stages plus cross-sector operational tables:
  1. `ni_curriculum_stages`        — Stages A–D (Early Years/Foundation, KS1/KS2, KS3, KS4 GCSE & Post-16 GCE AS/A2)
  2. `ni_grants_and_etini`         — DE-NI circulars, ETI inspection frameworks, RAISE / Extended Schools / NICVA grants
  3. `fact_directed_time_ledger`   — NITC (INTO/UTU/NEU) 1,265-hour Directed Time & 10% PPA teacher-workload ledger
  4. `ni_ea_connect_sen_schemas`   — Single-entry SEN evidence schema metadata (EA Connect alignment)
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt


@dlt.source(name="ni_full_lifecycle_education")
def ni_full_lifecycle_education_source():
    """Full-lifecycle Northern Ireland education lakehouse source (`cianfhoghlaim.education.ni`)."""
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="ni_curriculum_stages",
        write_disposition="merge",
        primary_key=["stage_id"],
    )
    def ni_curriculum_stages() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "stage_id": "ni_stage_a_early_years",
                "stage_code": "STAGE_A",
                "label": "Early Years (Nursery & Foundation Stage — Years 1-2, Ages 3-6)",
                "authority": "CCEA / DE-NI",
                "languages": "en,ga,sco",
                "digital_infra": "C2k / EdIS",
                "ingested_at": now,
            },
            {
                "stage_id": "ni_stage_b_primary",
                "stage_code": "STAGE_B",
                "label": "Primary Education (KS1 Years 3-4 & KS2 Years 5-7, Ages 6-11)",
                "authority": "CCEA / DE-NI",
                "languages": "en,ga,sco",
                "digital_infra": "C2k / EdIS / Project ALBUS",
                "ingested_at": now,
            },
            {
                "stage_id": "ni_stage_c_ks3",
                "stage_code": "STAGE_C",
                "label": "Post-Primary Non-Exam Cycle (Key Stage 3 — Years 8-10, Ages 11-14)",
                "authority": "CCEA",
                "languages": "en,ga,sco",
                "digital_infra": "C2k / EdIS",
                "ingested_at": now,
            },
            {
                "stage_id": "ni_stage_d_qualifications",
                "stage_code": "STAGE_D",
                "label": "Post-Primary Qualification Cycles (KS4 GCSE Years 11-12 & Post-16 GCE AS/A2 Years 13-14)",
                "authority": "CCEA",
                "languages": "en,ga",
                "digital_infra": "C2k / EdIS",
                "ingested_at": now,
            },
        ]

    @dlt.resource(
        name="ni_grants_and_etini",
        write_disposition="merge",
        primary_key=["programme_id"],
    )
    def ni_grants_and_etini() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "programme_id": "deni_raise_programme",
                "body": "Department of Education NI (DE-NI)",
                "title": "RAISE Programme (Raising Achievement in Schools)",
                "category": "grant_scheme",
                "source_url": "https://www.education-ni.gov.uk/",
                "ingested_at": now,
            },
            {
                "programme_id": "deni_extended_schools",
                "body": "Department of Education NI (DE-NI)",
                "title": "Extended Schools Programme",
                "category": "grant_scheme",
                "source_url": "https://www.education-ni.gov.uk/articles/extended-schools-programme",
                "ingested_at": now,
            },
            {
                "programme_id": "etini_inspection_framework",
                "body": "Education and Training Inspectorate (ETI NI)",
                "title": "ETI Inspection & Self-Evaluation Framework",
                "category": "inspection",
                "source_url": "https://www.etini.gov.uk/",
                "ingested_at": now,
            },
            {
                "programme_id": "nicva_funding_ni",
                "body": "NICVA",
                "title": "Funding NI Charitable & School Grant Index",
                "category": "charitable_grants",
                "source_url": "https://www.fundingni.org/",
                "ingested_at": now,
            },
        ]

    @dlt.resource(
        name="fact_directed_time_ledger",
        write_disposition="merge",
        primary_key=["ledger_id"],
    )
    def fact_directed_time_ledger() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "ledger_id": "nitc_annual_cap_1265",
                "union_framework": "NITC (INTO / UTU / NEU / NASUWT / NAHT)",
                "policy_rule": "Annual Directed Time Statutory Ceiling",
                "annual_hours_cap": 1265.0,
                "ppa_minimum_pct": 10.0,
                "baker_days": 5,
                "workload_impact_status": "enforced_guardrail",
                "ingested_at": now,
            },
            {
                "ledger_id": "ea_connect_single_entry_sen",
                "union_framework": "EA Connect / DE-NI Workload Review",
                "policy_rule": "Single-Entry SEN Evidence Export (Zero Double-Keying)",
                "annual_hours_cap": 1265.0,
                "ppa_minimum_pct": 10.0,
                "baker_days": 5,
                "workload_impact_status": "automated_reduction",
                "ingested_at": now,
            },
        ]

    return (ni_curriculum_stages, ni_grants_and_etini, fact_directed_time_ledger)


__all__ = ["ni_full_lifecycle_education_source"]
