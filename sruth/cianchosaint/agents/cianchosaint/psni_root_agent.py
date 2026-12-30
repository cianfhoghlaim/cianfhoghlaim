# CIANCHOSAINT — Police Service of Northern Ireland (PSNI) root agent.
#
# Per `cianchosaint-per-constituency-agents-v1` + the
# `cianchosaint-agent-factory-v1` refactor.
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""PSNI Root Agent — Police Service of Northern Ireland.

Orchestrates 5 specialist agents:
- psni_crime_statistics_agent (PSNI crime statistics)
- psni_press_releases_agent (psni.police.uk press releases)
- psni_public_contact_agent (PSNI non-emergency form filler)
- ni_justice_agent (justice-ni.gov.uk NI legislation)
- policing_board_agent (NI Policing Board oversight reports)
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from ._base import CianchosaintAgentBase
from ._factory import (
    AGENT_FACTORY_REGISTRY,
    make_cianchosaint_agent,
)
from .psni_specialists.crime_statistics_agent import psni_crime_statistics_agent
from .psni_specialists.ni_justice_agent import ni_justice_agent
from .psni_specialists.policing_board_agent import policing_board_agent
from .psni_specialists.psni_press_releases_agent import psni_press_releases_agent
from .psni_specialists.psni_public_contact_agent import psni_public_contact_agent
from .road_policing_specialist import (
    build_internal_force_road_intel_agent,
    psni_roads_policing_agent,
)
from .security import (
    ClearanceScope,
    make_clearance_scoped_agno_agent,
    normalize_clearance_scope,
    select_tools_for_clearance,
)
from .tools.collaboration_workspace import (
    collaboration_workspace_action,
    collaboration_workspace_tool,
)
from .tools.cross_jurisdiction_query import (
    cross_jurisdiction_query,
    cross_jurisdiction_query_tool,
)
from .tools.crypto_cyber_forensics import (
    audit_smart_contract_patterns,
    audit_smart_contract_patterns_tool,
    build_cyberchef_crypto_recipe,
    build_cyberchef_crypto_recipe_tool,
    evaluate_defi_liquidation_fragility,
    evaluate_defi_liquidation_fragility_tool,
    export_gaffer_crypto_cluster_elements,
    export_gaffer_crypto_cluster_elements_tool,
    lookup_tri_jurisdiction_crypto_statutes,
    lookup_tri_jurisdiction_crypto_statutes_tool,
)
from .tools.cyber_multimodal_field_tools import (
    analyze_nearby_device_certs_and_rf,
    analyze_nearby_device_certs_and_rf_tool,
    query_british_isles_cyber_lessons,
    query_british_isles_cyber_lessons_tool,
    scrub_release_spreadsheet,
    scrub_release_spreadsheet_tool,
    verify_multimodal_media_authenticity,
    verify_multimodal_media_authenticity_tool,
)
from .tools.cyberchef_execute import cyberchef_execute, cyberchef_execute_tool
from .tools.federated_datasite_tools import (
    approve_cross_agency_rds_job,
    approve_cross_agency_rds_job_tool,
    inspect_datasite_mock_twin,
    inspect_datasite_mock_twin_tool,
    propose_cross_agency_rds_job,
    propose_cross_agency_rds_job_tool,
    run_federated_cross_agency_training,
    run_federated_cross_agency_training_tool,
)
from .tools.foia_request import foia_request, foia_request_tool
from .tools.intranet_investigator_tools import (
    analyze_public_checkpoint_group_h3,
    analyze_public_checkpoint_group_h3_tool,
    build_spo_readiness_dossier,
    build_spo_readiness_dossier_tool,
    check_bailo_and_sub_judice_gate,
    check_bailo_and_sub_judice_gate_tool,
    draft_platform_production_order,
    draft_platform_production_order_tool,
    evaluate_checkpoint_safety_and_decay,
    evaluate_checkpoint_safety_and_decay_tool,
    intersect_cross_border_h3_trajectories,
    intersect_cross_border_h3_trajectories_tool,
    plan_cross_border_corridor_prevention,
    plan_cross_border_corridor_prevention_tool,
    query_oversight_and_devolved_sources,
    query_oversight_and_devolved_sources_tool,
    sanitize_chat_export,
    sanitize_chat_export_tool,
    stratify_group_topology,
    stratify_group_topology_tool,
    triage_suspected_counterfeit_device,
    triage_suspected_counterfeit_device_tool,
    verify_driver_phone_forensics,
    verify_driver_phone_forensics_tool,
    audit_british_isles_bastion_posture,
    audit_british_isles_bastion_posture_tool,
    evaluate_subsea_and_control_plane_resilience,
    evaluate_subsea_and_control_plane_resilience_tool,
    lookup_british_isles_stakeholder_bastion_playbook,
    lookup_british_isles_stakeholder_bastion_playbook_tool,
    verify_frontier_model_context_quorum_gate,
    verify_frontier_model_context_quorum_gate_tool,
    audit_aisi_camel_apple_and_training_posture,
    audit_aisi_camel_apple_and_training_posture_tool,
    query_deepmind_uk_roi_summit_policy_alignment,
    query_deepmind_uk_roi_summit_policy_alignment_tool,
    verify_titanium_and_carbon_post_hack_safety,
    verify_titanium_and_carbon_post_hack_safety_tool,
)
from .tools.pdf_reference_search import pdf_reference_search, pdf_reference_search_tool
from .tools.psni_form_fill import psni_form_fill, psni_form_fill_tool
from .tools.road_traffic_report_tools import ingest_force_watchlist_observation
from .tools.statute_lookup import statute_lookup, statute_lookup_tool
from .tools.stroom_query import stroom_query, stroom_query_tool

_PSNI_PUBLIC_ADK_TOOLS = [
    psni_form_fill_tool,
    foia_request_tool,
    statute_lookup_tool,
    cross_jurisdiction_query_tool,
    lookup_tri_jurisdiction_crypto_statutes_tool,
    evaluate_defi_liquidation_fragility_tool,
    inspect_datasite_mock_twin_tool,
    query_british_isles_cyber_lessons_tool,
    query_oversight_and_devolved_sources_tool,
    check_bailo_and_sub_judice_gate_tool,
    evaluate_checkpoint_safety_and_decay_tool,
    analyze_public_checkpoint_group_h3_tool,
    plan_cross_border_corridor_prevention_tool,
    audit_british_isles_bastion_posture_tool,
    lookup_british_isles_stakeholder_bastion_playbook_tool,
    verify_titanium_and_carbon_post_hack_safety_tool,
    query_deepmind_uk_roi_summit_policy_alignment_tool,
]
_PSNI_INTERNAL_ADK_TOOLS = [
    cyberchef_execute_tool,
    pdf_reference_search_tool,
    collaboration_workspace_tool,
    audit_smart_contract_patterns_tool,
    build_cyberchef_crypto_recipe_tool,
    export_gaffer_crypto_cluster_elements_tool,
    propose_cross_agency_rds_job_tool,
    approve_cross_agency_rds_job_tool,
    run_federated_cross_agency_training_tool,
    scrub_release_spreadsheet_tool,
    analyze_nearby_device_certs_and_rf_tool,
    verify_multimodal_media_authenticity_tool,
    stratify_group_topology_tool,
    sanitize_chat_export_tool,
    triage_suspected_counterfeit_device_tool,
    evaluate_subsea_and_control_plane_resilience_tool,
    audit_aisi_camel_apple_and_training_posture_tool,
]
_PSNI_RESTRICTED_ADK_TOOLS = [
    stroom_query_tool,
    draft_platform_production_order_tool,
    build_spo_readiness_dossier_tool,
    verify_driver_phone_forensics_tool,
    intersect_cross_border_h3_trajectories_tool,
    verify_frontier_model_context_quorum_gate_tool,
]

_PSNI_PUBLIC_AGNO_TOOLS = [
    psni_form_fill,
    foia_request,
    statute_lookup,
    cross_jurisdiction_query,
    lookup_tri_jurisdiction_crypto_statutes,
    evaluate_defi_liquidation_fragility,
    inspect_datasite_mock_twin,
    query_british_isles_cyber_lessons,
    query_oversight_and_devolved_sources,
    check_bailo_and_sub_judice_gate,
    evaluate_checkpoint_safety_and_decay,
    analyze_public_checkpoint_group_h3,
    plan_cross_border_corridor_prevention,
    audit_british_isles_bastion_posture,
    lookup_british_isles_stakeholder_bastion_playbook,
    verify_titanium_and_carbon_post_hack_safety,
    query_deepmind_uk_roi_summit_policy_alignment,
]
_PSNI_INTERNAL_AGNO_TOOLS = [
    cyberchef_execute,
    pdf_reference_search,
    collaboration_workspace_action,
    ingest_force_watchlist_observation,
    audit_smart_contract_patterns,
    build_cyberchef_crypto_recipe,
    export_gaffer_crypto_cluster_elements,
    propose_cross_agency_rds_job,
    approve_cross_agency_rds_job,
    run_federated_cross_agency_training,
    scrub_release_spreadsheet,
    analyze_nearby_device_certs_and_rf,
    verify_multimodal_media_authenticity,
    stratify_group_topology,
    sanitize_chat_export,
    triage_suspected_counterfeit_device,
    evaluate_subsea_and_control_plane_resilience,
    audit_aisi_camel_apple_and_training_posture,
]
_PSNI_RESTRICTED_AGNO_TOOLS = [
    stroom_query,
    draft_platform_production_order,
    build_spo_readiness_dossier,
    verify_driver_phone_forensics,
    intersect_cross_border_h3_trajectories,
    verify_frontier_model_context_quorum_gate,
]


def build_psni_root_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
    *,
    model_alias: str | None = None,
) -> Any:
    """Build an ADK 2.16 PSNI root agent scoped to `clearance_scope`."""
    resolved = normalize_clearance_scope(clearance_scope)
    tools = select_tools_for_clearance(
        resolved,
        public_tools=_PSNI_PUBLIC_ADK_TOOLS,
        internal_tools=_PSNI_INTERNAL_ADK_TOOLS,
        restricted_tools=_PSNI_RESTRICTED_ADK_TOOLS,
    )
    sub_agents = (
        [build_internal_force_road_intel_agent("PSNI")]
        if resolved in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED)
        else []
    )
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    scope_suffix = "" if resolved == ClearanceScope.PUBLIC else f"_{resolved.value}"
    return make_cianchosaint_agent(
        name=f"psni{scope_suffix}_root_agent",
        description=AGENT_FACTORY_REGISTRY["psni_root_agent"].description,
        instruction=(
            f"You are the PSNI Root Agent operating under ClearanceScope.{resolved.name}.\n"
            "Enforce DPA 2018 Part 3 / September 2025 McCullough Review guardrails, the British "
            "Isles OSINT allowlist, and ADK 2.16 HITL confirmation gates.\n"
            f"Current date: {today}"
        ),
        sub_agents=sub_agents,
        tools=tools,
        model_alias=model_alias,
        clearance_scope=resolved,
        enable_thinking=resolved != ClearanceScope.PUBLIC,
        output_key=f"psni{scope_suffix}_response",
    )


def build_psni_agno_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
    *,
    role: str = "default",
    unsloth_base_url: str | None = None,
    **kwargs: Any,
) -> Any:
    """Build an Agno 3.x PSNI agent with RBAC pre_hooks and tool_hooks."""
    resolved = normalize_clearance_scope(clearance_scope)
    tools = select_tools_for_clearance(
        resolved,
        public_tools=_PSNI_PUBLIC_AGNO_TOOLS,
        internal_tools=_PSNI_INTERNAL_AGNO_TOOLS,
        restricted_tools=_PSNI_RESTRICTED_AGNO_TOOLS,
    )
    return make_clearance_scoped_agno_agent(
        name=f"psni_{resolved.value}_agno_agent",
        clearance_scope=resolved,
        role=role,
        description=f"PSNI Agno specialist ({resolved.value} tier).",
        instructions=(
            f"You are the PSNI analyst agent ({resolved.value} clearance). "
            "Require explicit human confirmation before drafting PSNI forms or 5x5x5 watchlist entries."
        ),
        tools=tools,
        unsloth_base_url=unsloth_base_url,
        **kwargs,
    )


class PSNIRootAgent(CianchosaintAgentBase):
    """Police Service of Northern Ireland root agent — public and air-gapped tiers."""

    def __init__(
        self,
        provider_router: Any | None = None,
        *,
        clearance_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
    ) -> None:
        super().__init__(provider_router=provider_router, clearance_scope=clearance_scope)
        self.root_agent = (
            psni_root_agent
            if self.clearance_scope == ClearanceScope.PUBLIC
            else build_psni_root_agent(clearance_scope=self.clearance_scope)
        )

    def as_agno_agent(self, **kwargs: Any) -> Any:
        """Instantiate the Agno 3.x persona agent bound to this instance's clearance scope."""
        return build_psni_agno_agent(clearance_scope=self.clearance_scope, **kwargs)


psni_root_agent = make_cianchosaint_agent(
    name="psni_root_agent",
    description=AGENT_FACTORY_REGISTRY["psni_root_agent"].description,
    instruction=AGENT_FACTORY_REGISTRY["psni_root_agent"].instruction,
    sub_agents=[
        psni_crime_statistics_agent,
        psni_press_releases_agent,
        psni_public_contact_agent,
        ni_justice_agent,
        policing_board_agent,
        psni_roads_policing_agent,
    ],
    tools=_PSNI_PUBLIC_ADK_TOOLS,
    clearance_scope=ClearanceScope.PUBLIC,
    output_key="psni_response",
)

psni_internal_root_agent = build_psni_root_agent(ClearanceScope.INTERNAL)


__all__ = [
    "PSNIRootAgent",
    "build_psni_agno_agent",
    "build_psni_root_agent",
    "psni_internal_root_agent",
    "psni_root_agent",
]
