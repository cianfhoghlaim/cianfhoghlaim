"""PSNI & All-Island Road-Harm Bi-Temporal Intelligence Pipeline (Case Study 2).

Sourced from `CIANCHOSAINT And PSNI Road Safety(1).docx`.
Ingests public all-island road-collision baselines (PSNI / NISRA OpenDataNI &
RSA Ireland), traffic-engineering amber-phase dilemma parameters, statutory NI
ICO/DPIA/RIPA guardrails, and the 4-phase Prepare / Avoid / Prevent / Recover
bi-temporal lifecycle around major external temporal anchors (e.g. `2026-11-19`
GTA VI console launch and future GTA Online window).

Conservative OSINT posture: public aggregate statistics and statutory guardrails
only (`osint_ceiling_enforced=True`, `analyst_review_required=True`).
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt


@dlt.source(name="psni_all_island_road_harm")
def psni_all_island_road_harm_source():
    """DLT source hydrating PSNI / All-Island road-harm baselines & statutory guardrails."""
    now = datetime.now(UTC).isoformat()

    @dlt.resource(
        name="road_harm_collision_baselines",
        write_disposition="merge",
        primary_key=["series_id"],
    )
    def road_harm_collision_baselines() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "series_id": "ni_psni_2025_fatalities",
                "jurisdiction": "NI",
                "authority": "PSNI / NISRA",
                "period": "2025",
                "metric_name": "road_fatalities_total",
                "metric_value": 56.0,
                "source_url": "https://www.nisra.gov.uk/news/fifty-six-people-died-northern-irelands-roads-2025",
                "valid_at": "2025-12-31",
                "ingested_at": now,
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
            },
            {
                "series_id": "ni_psni_rtc_injury_dataset",
                "jurisdiction": "NI",
                "authority": "PSNI OpenDataNI / data.gov.uk",
                "period": "2025-2026",
                "metric_name": "injury_rtc_register_active",
                "metric_value": 1.0,
                "source_url": "https://www.data.gov.uk/dataset/e5ad2f7f-091b-4a9f-b563-e2291cadd464/police-recorded-injury-road-traffic-collision-statistics-northern-ireland",
                "valid_at": "2026-03-01",
                "ingested_at": now,
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
            },
            {
                "series_id": "ie_rsa_all_island_corridor",
                "jurisdiction": "IE",
                "authority": "Road Safety Authority (Ireland) / An Garda Síochána",
                "period": "2025-2026",
                "metric_name": "cross_border_corridor_baseline",
                "metric_value": 1.0,
                "source_url": "https://www.rsa.ie/road-safety/statistics",
                "valid_at": "2026-01-01",
                "ingested_at": now,
                "osint_ceiling_enforced": True,
                "analyst_review_required": True,
            },
        ]

    @dlt.resource(
        name="road_harm_lifecycle_phases",
        write_disposition="merge",
        primary_key=["phase_id"],
    )
    def road_harm_lifecycle_phases() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "phase_id": "prepare_pre_launch_2026_11_19",
                "phase": "PREPARE",
                "temporal_anchor": "2026-11-19",
                "objective": "Establish pre-launch RTC, amber-phase dilemma, and stimulant/HHC baselines ahead of GTA VI Online.",
                "target_jurisdictions": "NI,IE",
                "ingested_at": now,
            },
            {
                "phase_id": "avoid_pursuit_and_unlawful_surveillance",
                "phase": "AVOID",
                "temporal_anchor": "2026-11-19",
                "objective": "Enforce ICO/DPIA/RIPA statutory ceilings; avoid pursuit escalation and counterproductive fear messaging.",
                "target_jurisdictions": "NI",
                "ingested_at": now,
            },
            {
                "phase_id": "prevent_targeted_engineering_and_peer_inoculation",
                "phase": "PREVENT",
                "temporal_anchor": "2026-11-19",
                "objective": "Pair signal-timing engineering remediation with targeted pharmacological impairment interception.",
                "target_jurisdictions": "NI,IE",
                "ingested_at": now,
            },
            {
                "phase_id": "recover_bitemporal_graphiti_reconstruction",
                "phase": "RECOVER",
                "temporal_anchor": "2026-12-01",
                "objective": "Bi-temporal Graphiti reconstruction of incidents, signal interventions, and institutional learning.",
                "target_jurisdictions": "NI,IE",
                "ingested_at": now,
            },
        ]

    @dlt.resource(
        name="statutory_ni_guardrails",
        write_disposition="merge",
        primary_key=["guardrail_id"],
    )
    def statutory_ni_guardrails() -> Iterator[dict[str, Any]]:
        yield from [
            {
                "guardrail_id": "uk_ico_psni_data_protection",
                "authority": "UK ICO / UK GDPR / DPA 2018 Part 3",
                "requirement": "Mandatory DPIA, strict data minimization, zero bulk unlawful PII scraping, and zero-egress vault handling.",
                "reference_url": "https://ico.org.uk/media2/migrated/4031177/psni-penalty-notice.pdf",
                "ingested_at": now,
            },
            {
                "guardrail_id": "ni_policing_board_human_rights",
                "authority": "Northern Ireland Policing Board / Human Rights Act 1998",
                "requirement": "Proportionate, transparent, human-in-the-loop analyst sign-off on all operational recommendations.",
                "reference_url": "https://www.nipolicingboard.org.uk/",
                "ingested_at": now,
            },
        ]

    return (
        road_harm_collision_baselines,
        road_harm_lifecycle_phases,
        statutory_ni_guardrails,
    )


__all__ = ["psni_all_island_road_harm_source"]
