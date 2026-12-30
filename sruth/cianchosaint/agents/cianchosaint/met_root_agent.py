# CIANCHOSAINT — Metropolitan Police + 43 UK forces root agent.
#
# NEW-BUILD code (not wholesale-copied). Authored per the
# `cianchosaint-per-constituency-agents-v1` change.
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""
MET Root Agent — Metropolitan Police + 43 UK forces.

Orchestrates 5 specialist agents:
- crime_statistics_agent (data.police.uk crime stats)
- stop_and_search_agent (data.police.uk stop & search)
- met_press_releases_agent (met.police.uk press releases)
- met_public_contact_agent (MET non-emergency form filler)
- crime_prevention_agent (NPCC crime prevention advice)
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from ._base import CianchosaintAgentBase
from ._factory import AGENT_FACTORY_REGISTRY, make_cianchosaint_agent
from .met_specialists.crime_prevention_agent import met_crime_prevention_agent
from .met_specialists.crime_statistics_agent import met_crime_statistics_agent
from .met_specialists.met_press_releases_agent import met_press_releases_agent
from .met_specialists.met_public_contact_agent import met_public_contact_agent
from .met_specialists.stop_and_search_agent import met_stop_and_search_agent
from .road_policing_specialist import (
    build_internal_force_road_intel_agent,
    met_roads_policing_agent,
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
from .tools.force_lookup import force_lookup, force_lookup_tool
from .tools.intranet_investigator_tools import (
    build_spo_readiness_dossier,
    build_spo_readiness_dossier_tool,
    check_bailo_and_sub_judice_gate,
    check_bailo_and_sub_judice_gate_tool,
    draft_platform_production_order,
    draft_platform_production_order_tool,
    query_oversight_and_devolved_sources,
    query_oversight_and_devolved_sources_tool,
    sanitize_chat_export,
    sanitize_chat_export_tool,
    stratify_group_topology,
    stratify_group_topology_tool,
    triage_suspected_counterfeit_device,
    triage_suspected_counterfeit_device_tool,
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
from .tools.met_form_fill import met_form_fill, met_form_fill_tool
from .tools.pdf_reference_search import pdf_reference_search, pdf_reference_search_tool
from .tools.road_traffic_report_tools import ingest_force_watchlist_observation
from .tools.statute_lookup import statute_lookup, statute_lookup_tool
from .tools.stroom_query import stroom_query, stroom_query_tool

_MET_PUBLIC_ADK_TOOLS = [
    met_form_fill_tool,
    foia_request_tool,
    force_lookup_tool,
    statute_lookup_tool,
    cross_jurisdiction_query_tool,
    lookup_tri_jurisdiction_crypto_statutes_tool,
    evaluate_defi_liquidation_fragility_tool,
    inspect_datasite_mock_twin_tool,
    query_british_isles_cyber_lessons_tool,
    query_oversight_and_devolved_sources_tool,
    check_bailo_and_sub_judice_gate_tool,
    audit_british_isles_bastion_posture_tool,
    lookup_british_isles_stakeholder_bastion_playbook_tool,
    verify_titanium_and_carbon_post_hack_safety_tool,
    query_deepmind_uk_roi_summit_policy_alignment_tool,
]
_MET_INTERNAL_ADK_TOOLS = [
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
_MET_RESTRICTED_ADK_TOOLS = [
    stroom_query_tool,
    draft_platform_production_order_tool,
    build_spo_readiness_dossier_tool,
    verify_frontier_model_context_quorum_gate_tool,
]

_MET_PUBLIC_AGNO_TOOLS = [
    met_form_fill,
    foia_request,
    force_lookup,
    statute_lookup,
    cross_jurisdiction_query,
    lookup_tri_jurisdiction_crypto_statutes,
    evaluate_defi_liquidation_fragility,
    inspect_datasite_mock_twin,
    query_british_isles_cyber_lessons,
    query_oversight_and_devolved_sources,
    check_bailo_and_sub_judice_gate,
    audit_british_isles_bastion_posture,
    lookup_british_isles_stakeholder_bastion_playbook,
    verify_titanium_and_carbon_post_hack_safety,
    query_deepmind_uk_roi_summit_policy_alignment,
]
_MET_INTERNAL_AGNO_TOOLS = [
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
_MET_RESTRICTED_AGNO_TOOLS = [
    stroom_query,
    draft_platform_production_order,
    build_spo_readiness_dossier,
    verify_frontier_model_context_quorum_gate,
]


def build_met_root_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
    *,
    model_alias: str | None = None,
) -> Any:
    """Build an ADK 2.16 Metropolitan Police + 43 UK forces root agent scoped to `clearance_scope`."""
    resolved = normalize_clearance_scope(clearance_scope)
    tools = select_tools_for_clearance(
        resolved,
        public_tools=_MET_PUBLIC_ADK_TOOLS,
        internal_tools=_MET_INTERNAL_ADK_TOOLS,
        restricted_tools=_MET_RESTRICTED_ADK_TOOLS,
    )
    sub_agents = (
        [build_internal_force_road_intel_agent("MET")]
        if resolved in (ClearanceScope.INTERNAL, ClearanceScope.RESTRICTED)
        else []
    )
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    scope_suffix = "" if resolved == ClearanceScope.PUBLIC else f"_{resolved.value}"
    return make_cianchosaint_agent(
        name=f"met{scope_suffix}_root_agent",
        description=AGENT_FACTORY_REGISTRY["met_root_agent"].description,
        instruction=(
            f"You are the MET Root Agent operating under ClearanceScope.{resolved.name} "
            "for the Metropolitan Police Service and the 43 UK territorial forces.\n"
            "Enforce NPCC OSINT guardrails, the British Isles allowlist, and ADK 2.16 HITL "
            "confirmation gates.\n"
            f"Current date: {today}"
        ),
        sub_agents=sub_agents,
        tools=tools,
        model_alias=model_alias,
        clearance_scope=resolved,
        enable_thinking=resolved != ClearanceScope.PUBLIC,
        output_key=f"met{scope_suffix}_response",
    )


def build_met_agno_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
    *,
    role: str = "default",
    unsloth_base_url: str | None = None,
    **kwargs: Any,
) -> Any:
    """Build an Agno 3.x MET agent with RBAC pre_hooks and tool_hooks."""
    resolved = normalize_clearance_scope(clearance_scope)
    tools = select_tools_for_clearance(
        resolved,
        public_tools=_MET_PUBLIC_AGNO_TOOLS,
        internal_tools=_MET_INTERNAL_AGNO_TOOLS,
        restricted_tools=_MET_RESTRICTED_AGNO_TOOLS,
    )
    return make_clearance_scoped_agno_agent(
        name=f"met_{resolved.value}_agno_agent",
        clearance_scope=resolved,
        role=role,
        description=f"MET + 43 UK forces Agno specialist ({resolved.value} tier).",
        instructions=(
            f"You are the Metropolitan Police analyst agent ({resolved.value} clearance). "
            "Require explicit human confirmation before drafting MET forms or watchlist entries."
        ),
        tools=tools,
        unsloth_base_url=unsloth_base_url,
        **kwargs,
    )


class METRootAgent(CianchosaintAgentBase):
    """Metropolitan Police + 43 UK forces root agent — public and air-gapped tiers."""

    def __init__(
        self,
        provider_router: Any | None = None,
        *,
        clearance_scope: ClearanceScope | str = ClearanceScope.PUBLIC,
    ) -> None:
        super().__init__(provider_router=provider_router, clearance_scope=clearance_scope)
        self.root_agent = (
            met_root_agent
            if self.clearance_scope == ClearanceScope.PUBLIC
            else build_met_root_agent(clearance_scope=self.clearance_scope)
        )

    def as_agno_agent(self, **kwargs: Any) -> Any:
        """Instantiate the Agno 3.x persona agent bound to this instance's clearance scope."""
        return build_met_agno_agent(clearance_scope=self.clearance_scope, **kwargs)


met_root_agent = make_cianchosaint_agent(
    name="met_root_agent",
    description=AGENT_FACTORY_REGISTRY["met_root_agent"].description,
    instruction=AGENT_FACTORY_REGISTRY["met_root_agent"].instruction,
    sub_agents=[
        met_crime_statistics_agent,
        met_stop_and_search_agent,
        met_press_releases_agent,
        met_public_contact_agent,
        met_crime_prevention_agent,
        met_roads_policing_agent,
    ],
    tools=_MET_PUBLIC_ADK_TOOLS,
    clearance_scope=ClearanceScope.PUBLIC,
    output_key="met_response",
)

met_internal_root_agent = build_met_root_agent(ClearanceScope.INTERNAL)


__all__ = [
    "METRootAgent",
    "build_met_agno_agent",
    "build_met_root_agent",
    "met_internal_root_agent",
    "met_root_agent",
]
