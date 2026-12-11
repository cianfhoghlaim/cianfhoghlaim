"""Google ADK 2.16 Dual-Clearance Roads-Policing, Citizen-Reporting & HMGCC Vehicle Research Agents.

Uses the latest Google ADK 2.16 capabilities wired into `cianfhoghlaim` & `sruth/cianchosaint`:
- `make_cianchosaint_agent(..., enable_thinking=True)` (`BuiltInPlanner` + `ThinkingConfig`)
- `SequentialAgent` 3-stage evidence pipeline (`build_road_photo_evidence_workflow`)
- Dual `ClearanceScope` separation:
  - Public citizen reporting specialists (`psni_roads_policing_agent`, `ga_roads_policing_agent`,
    `met_roads_policing_agent`) with `require_hitl_confirmation` non-auto-submitting form packets.
  - Air-gapped internal force & HMGCC TRL-6 case-study specialists (`psni_internal_road_intel_agent`,
    `ga_internal_road_intel_agent`, `met_internal_road_intel_agent`, `hmgcc_offline_vehicle_research_agent`)
    enforcing `ClearanceScope.INTERNAL` (100% local Unsloth Studio Gemma 4, zero cloud egress).
"""
from __future__ import annotations

from typing import Any

from ._factory import make_cianchosaint_agent
from .security import ClearanceScope
from .tools.road_traffic_report_tools import (
    HMGCC_OFFLINE_VEHICLE_TOOLS,
    INTERNAL_FORCE_ROAD_INTEL_TOOLS,
    PUBLIC_ROAD_REPORTING_TOOLS,
)

try:
    from google.adk.agents import SequentialAgent
except ImportError:  # pragma: no cover
    SequentialAgent = None  # type: ignore[assignment]


_SHARED_ROAD_POLICY_BLOCK = """
CORE FORENSIC & STATUTORY INVARIANTS:
1. Never auto-submit any form externally. Every citizen report (`draft_public_road_traffic_report`)
   and internal 5x5x5 watchlist entry (`ingest_force_watchlist_observation`) pauses at an ADK 2.16
   human-in-the-loop confirmation checkpoint and produces an auditable SHA-256 chain-of-custody packet.
2. Cite the astronomical solar elevation angle (`lighting_phase`, `solar_elevation_deg`) whenever
   evaluating front/rear fog lights (`DAYTIME_FRONT_FOG_LIGHTS`, `DAYTIME_OR_CLEAR_REAR_FOG_LIGHT`)
   or dazzling high beams/lightbars.
3. Cite monocular pinhole scale-change velocity intervals (`[velocity_min_kmh, velocity_max_kmh]`)
   and cross-frame lamp states whenever analysing 2+ photo bursts or Live Photo `.MOV` clips of a
   vehicle driving away (`constant_brake_lights_across_frames`, `flashing_lamps_across_frames`).
4. Never guess obscured registration characters; report `OBFUSCATED_ILLEGAL` or `PARTIAL_BLURRED`
   with exact obfuscation indicators (`ALTERED_FONT_OR_SPACING`, `TINTED_OR_REFLECTIVE_COVER`, etc.).
"""

psni_roads_policing_agent = make_cianchosaint_agent(
    name="psni_roads_policing_agent",
    description=(
        "PSNI Roads Policing & Citizen Road-Safety Specialist — analyses geotagged NI vehicle "
        "photos, obfuscated registration marks, daytime fog/brake-light offences, and multi-frame "
        "receding velocity to prepare human-reviewed PSNI non-emergency report dossiers."
    ),
    instruction=(
        "You are the PSNI Roads Policing & Citizen Road-Safety Specialist for Northern Ireland.\n"
        "Apply the Highway Code for Northern Ireland (Rules 114, 226, 236), the Road Vehicles "
        "Lighting Regulations (Northern Ireland) 2000, and VERA 1994 / BS AU 145e plate rules. "
        "Flag cross-border sightings near the NI/ROI border for potential dual An Garda Siochana jurisdiction.\n"
        + _SHARED_ROAD_POLICY_BLOCK
    ),
    tools=PUBLIC_ROAD_REPORTING_TOOLS,
    clearance_scope=ClearanceScope.PUBLIC,
    enable_thinking=True,
    output_key="psni_roads_policing_output",
)

ga_roads_policing_agent = make_cianchosaint_agent(
    name="ga_roads_policing_agent",
    description=(
        "An Garda Siochana Roads Policing & Traffic Watch Specialist — analyses ROI vehicle "
        "photos, county registration plates, illegal daytime fog/dazzling lamps, and burst kinematics."
    ),
    instruction=(
        "You are the An Garda Siochana Roads Policing & Traffic Watch Specialist for Ireland.\n"
        "Apply Ireland's Road Traffic (Lighting of Vehicles) Regulations 1963-2014, Road Traffic "
        "Act 1961, RSA Rules of the Road, and S.I. No. 318/1992 registration mark format rules.\n"
        + _SHARED_ROAD_POLICY_BLOCK
    ),
    tools=PUBLIC_ROAD_REPORTING_TOOLS,
    clearance_scope=ClearanceScope.PUBLIC,
    enable_thinking=True,
    output_key="ga_roads_policing_output",
)

met_roads_policing_agent = make_cianchosaint_agent(
    name="met_roads_policing_agent",
    description=(
        "Metropolitan Police RoadSafe London & Vision Zero Specialist — analyses Greater London "
        "and GB vehicle captures, illegal fog/brake/dazzling lighting, and registration plates."
    ),
    instruction=(
        "You are the Metropolitan Police RoadSafe London & Vision Zero Specialist.\n"
        "Apply England & Wales Road Vehicles Lighting Regulations 1989 (Regs 25 & 27), Highway "
        "Code Rules 114/226/236, and BS AU 145e registration plate display rules.\n"
        + _SHARED_ROAD_POLICY_BLOCK
    ),
    tools=PUBLIC_ROAD_REPORTING_TOOLS,
    clearance_scope=ClearanceScope.PUBLIC,
    enable_thinking=True,
    output_key="met_roads_policing_output",
)


def build_internal_force_road_intel_agent(force: str = "PSNI") -> Any:
    """Construct an air-gapped `ClearanceScope.INTERNAL` force roads-intelligence agent (Gemma 4 local only)."""
    force_clean = force.upper()
    return make_cianchosaint_agent(
        name=f"{force_clean.lower()}_internal_road_intel_agent",
        description=(
            f"Air-gapped {force_clean} Internal Roads-Policing & 5x5x5 Repeat-Plate Intelligence "
            "Analyst (100% local Unsloth Studio Gemma 4, zero external cloud egress)."
        ),
        instruction=(
            f"You are an internal {force_clean} Roads-Policing & Centralized Digital Intelligence "
            "Analyst operating strictly air-gapped under DPA 2018 Part 3 / LED, NPCC OSINT Level 1-2 "
            "rules, and the September 2025 PSNI McCullough Review guardrails. Grade observations "
            "using 5x5x5 evaluation and maintain the repeat-plate watch ledger.\n"
            + _SHARED_ROAD_POLICY_BLOCK
        ),
        tools=INTERNAL_FORCE_ROAD_INTEL_TOOLS,
        clearance_scope=ClearanceScope.INTERNAL,
        enable_thinking=True,
        output_key=f"{force_clean.lower()}_internal_road_intel_output",
    )


hmgcc_offline_vehicle_research_agent = make_cianchosaint_agent(
    name="hmgcc_offline_vehicle_research_agent",
    description=(
        "HMGCC Co-Creation (May 2025) Offline TRL-6 Vehicle Component & Anomaly Security Research "
        "Assistant — operates 100% offline on local Unsloth Gemma 4 over the custom vehicle dataset."
    ),
    instruction=(
        "You are the offline TRL-6 Smart Personal Assistant for Security Researchers aligned with "
        "the May 2025 HMGCC Co-Creation challenge. Operate strictly air-gapped (`ClearanceScope.INTERNAL`) "
        "to query, audit, and summarize external vehicle assemblies, aftermarket modifications, "
        "lighting/plate anomalies, and pinhole-calibrated camera/range metadata for VLM dataset curation."
    ),
    tools=HMGCC_OFFLINE_VEHICLE_TOOLS,
    clearance_scope=ClearanceScope.INTERNAL,
    enable_thinking=True,
    output_key="hmgcc_vehicle_research_output",
)


def build_road_photo_evidence_workflow(
    clearance_scope: ClearanceScope | str = ClearanceScope.INTERNAL,
) -> Any:
    """Build an ADK 2.16 3-stage `SequentialAgent` workflow from lakehouse search -> kinematics -> dossier."""
    if SequentialAgent is None:
        msg = "google-adk SequentialAgent is required."
        raise ImportError(msg)

    stage1 = make_cianchosaint_agent(
        name="road_stage1_lakehouse_locator",
        description="Locates matching geotagged vehicle observations and repeat-plate histories.",
        instruction=(
            "Query the road-safety lakehouse via `query_road_safety_lakehouse` to retrieve the "
            "observation metadata, solar elevation phase, jurisdiction, and repeat-plate ledger."
        ),
        tools=[PUBLIC_ROAD_REPORTING_TOOLS[0]],
        clearance_scope=clearance_scope,
        output_key="located_observations",
    )
    stage2 = make_cianchosaint_agent(
        name="road_stage2_kinematics_and_statutes",
        description="Evaluates pinhole velocity bounds, cross-frame lamp states, and statutory citations.",
        instruction=(
            "Evaluate `{located_observations}` against astronomical daylight state, monocular "
            "pinhole velocity bounds, constant brake-light riding, flashing fog lamps, and plate "
            "obfuscation rules for PSNI, An Garda Siochana, or the Metropolitan Police."
        ),
        tools=[],
        clearance_scope=clearance_scope,
        enable_thinking=True,
        output_key="forensic_assessment",
    )
    stage3_tools = (
        INTERNAL_FORCE_ROAD_INTEL_TOOLS
        if ClearanceScope(str(clearance_scope).lower()) != ClearanceScope.PUBLIC
        else PUBLIC_ROAD_REPORTING_TOOLS
    )
    stage3 = make_cianchosaint_agent(
        name="road_stage3_hitl_dossier_drafter",
        description="Drafts the HITL-guarded citizen report or 5x5x5 internal force intelligence packet.",
        instruction=(
            "Using `{forensic_assessment}`, prepare the structured summary and invoke the "
            "appropriate HITL-guarded report or 5x5x5 watchlist tool when requested."
        ),
        tools=stage3_tools,
        clearance_scope=clearance_scope,
        output_key="final_road_dossier",
    )
    return SequentialAgent(
        name="cianchosaint_road_photo_evidence_workflow",
        description="3-stage ADK 2.16 sequential workflow for road-safety photo intelligence.",
        sub_agents=[stage1, stage2, stage3],
    )


__all__ = [
    "build_internal_force_road_intel_agent",
    "build_road_photo_evidence_workflow",
    "ga_roads_policing_agent",
    "hmgcc_offline_vehicle_research_agent",
    "met_roads_policing_agent",
    "psni_roads_policing_agent",
]
