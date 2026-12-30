# CIANCHOSAINT — UK Intelligence Oversight & Agencies (MI5 / SIS / GCHQ) root agent.
#
# Operates strictly air-gapped (ClearanceScope.RESTRICTED default, INTERNAL allowed
# without Stroom telemetry) using Tier 3 local Unsloth Studio Gemma 4 only.
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""Intel Root Agent — MI5 / SIS / GCHQ Oversight & Telemetry Engineer (`CIANCHOSAINT-INTEL`).

Defaults to `ClearanceScope.RESTRICTED` (refusing downgrade to `ClearanceScope.PUBLIC`),
wiring GCHQ Stroom queries, CyberChef transforms, PDF Purview reference retrieval,
NCSC host compliance checks, and ADK 2.16 HITL confirmation checkpoints.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from ._base import CianchosaintAgentBase
from ._factory import make_cianchosaint_agent
from .security import (
    ClearanceScope,
    enforce_minimum_clearance,
    make_clearance_scoped_agno_agent,
    select_tools_for_clearance,
)
from .tools.collaboration_workspace import (
    collaboration_workspace_action,
    collaboration_workspace_tool,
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
from .tools.ncsc_device_security_status import (
    ncsc_device_security_status,
    ncsc_device_security_status_tool,
)
from .tools.pdf_reference_search import pdf_reference_search, pdf_reference_search_tool
from .tools.reform_uk_pilot import reform_uk_pilot, reform_uk_pilot_tool
from .tools.statute_lookup import statute_lookup, statute_lookup_tool
from .tools.stroom_query import stroom_query, stroom_query_tool

_INTEL_BASE_ADK_TOOLS = [
    foia_request_tool,
    statute_lookup_tool,
    ncsc_device_security_status_tool,
    reform_uk_pilot_tool,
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
_INTEL_INTERNAL_ADK_TOOLS = [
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
_INTEL_RESTRICTED_ADK_TOOLS = [
    stroom_query_tool,
    draft_platform_production_order_tool,
    build_spo_readiness_dossier_tool,
    verify_frontier_model_context_quorum_gate_tool,
]

_INTEL_BASE_AGNO_TOOLS = [
    foia_request,
    statute_lookup,
    ncsc_device_security_status,
    reform_uk_pilot,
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
_INTEL_INTERNAL_AGNO_TOOLS = [
    cyberchef_execute,
    pdf_reference_search,
    collaboration_workspace_action,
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
_INTEL_RESTRICTED_AGNO_TOOLS = [
    stroom_query,
    draft_platform_production_order,
    build_spo_readiness_dossier,
    verify_frontier_model_context_quorum_gate,
]


def build_intel_root_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.RESTRICTED,
    *,
    model_alias: str | None = None,
) -> Any:
    """Build an air-gapped ADK 2.16 Intelligence Oversight root agent (`RESTRICTED` default)."""
    resolved = enforce_minimum_clearance(
        clearance_scope,
        ClearanceScope.INTERNAL,
        persona="intel_root_agent",
    )
    today = datetime.now(UTC).strftime("%Y-%m-%d")

    oversight_specialist = make_cianchosaint_agent(
        name="intel_oversight_specialist",
        description="ISC, IPCO, IPT & Investigatory Powers Act statutory oversight specialist.",
        instruction=(
            "You are the UK Intelligence Oversight Specialist (ISC/IPCO/IPT/RIPA) operating "
            f"air-gapped under ClearanceScope.{resolved.name}. Cite statutory Investigatory "
            "Powers Act 2016 sections and Purview-labelled HMGCC reference material accurately."
        ),
        tools=[pdf_reference_search_tool, statute_lookup_tool, reform_uk_pilot_tool],
        clearance_scope=resolved,
        model_alias=model_alias,
        output_key="intel_oversight_output",
    )
    telemetry_tools = select_tools_for_clearance(
        resolved,
        public_tools=[ncsc_device_security_status_tool],
        internal_tools=[cyberchef_execute_tool, collaboration_workspace_tool],
        restricted_tools=[stroom_query_tool],
    )
    telemetry_specialist = make_cianchosaint_agent(
        name="intel_stroom_telemetry_specialist",
        description="GCHQ Stroom SIEM telemetry, CyberChef decoding & NCSC device assurance specialist.",
        instruction=(
            "You operate GCHQ Stroom queries and CyberChef recipes strictly air-gapped. "
            "Every Stroom query, CyberChef transform, and workspace action MUST obtain explicit "
            "ADK 2.16 human-in-the-loop operator confirmation before executing."
        ),
        tools=telemetry_tools,
        clearance_scope=resolved,
        model_alias=model_alias,
        output_key="intel_telemetry_output",
    )

    root_tools = select_tools_for_clearance(
        resolved,
        public_tools=_INTEL_BASE_ADK_TOOLS,
        internal_tools=_INTEL_INTERNAL_ADK_TOOLS,
        restricted_tools=_INTEL_RESTRICTED_ADK_TOOLS,
    )
    name = (
        "intel_root_agent"
        if resolved == ClearanceScope.RESTRICTED
        else f"intel_{resolved.value}_root_agent"
    )
    return make_cianchosaint_agent(
        name=name,
        description=(
            "Intel Root — MI5 / SIS / GCHQ oversight, Stroom telemetry, CyberChef, and NCSC "
            "assurance root agent (local Unsloth Gemma 4 only)."
        ),
        instruction=(
            f"You are the UK Intelligence Oversight Root Agent operating strictly air-gapped under "
            f"ClearanceScope.{resolved.name}.\n"
            "Enforce BUSL-1.1 UK intelligence oversight rules, zero external cloud egress, and "
            "ADK 2.16 HITL confirmation before Stroom queries, CyberChef transforms, or workspace writes.\n"
            f"Current date: {today}"
        ),
        sub_agents=[oversight_specialist, telemetry_specialist],
        tools=root_tools,
        model_alias=model_alias,
        clearance_scope=resolved,
        enable_thinking=True,
        output_key=(
            "intel_response"
            if resolved == ClearanceScope.RESTRICTED
            else f"intel_{resolved.value}_response"
        ),
    )


def build_intel_agno_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.RESTRICTED,
    *,
    role: str = "default",
    unsloth_base_url: str | None = None,
    **kwargs: Any,
) -> Any:
    """Build an Agno 3.x Intel agent enforcing local Gemma 4 zero cloud egress and HITL."""
    resolved = enforce_minimum_clearance(
        clearance_scope,
        ClearanceScope.INTERNAL,
        persona="intel_agno_agent",
    )
    tools = select_tools_for_clearance(
        resolved,
        public_tools=_INTEL_BASE_AGNO_TOOLS,
        internal_tools=_INTEL_INTERNAL_AGNO_TOOLS,
        restricted_tools=_INTEL_RESTRICTED_AGNO_TOOLS,
    )
    return make_clearance_scoped_agno_agent(
        name=f"intel_{resolved.value}_agno_agent",
        clearance_scope=resolved,
        role=role,
        description=f"UK Intelligence Oversight Agno specialist ({resolved.value} air-gapped tier).",
        instructions=(
            "You are the MI5/SIS/GCHQ analyst agent operating strictly air-gapped on local Gemma 4. "
            "Require explicit human confirmation before Stroom queries, CyberChef transforms, or workspace writes."
        ),
        tools=tools,
        unsloth_base_url=unsloth_base_url,
        **kwargs,
    )


class IntelRootAgent(CianchosaintAgentBase):
    """UK Intelligence Oversight root agent — defaults to `ClearanceScope.RESTRICTED`."""

    def __init__(
        self,
        provider_router: Any | None = None,
        *,
        clearance_scope: ClearanceScope | str = ClearanceScope.RESTRICTED,
    ) -> None:
        resolved = enforce_minimum_clearance(
            clearance_scope,
            ClearanceScope.INTERNAL,
            persona="IntelRootAgent",
        )
        super().__init__(provider_router=provider_router, clearance_scope=resolved)
        self.root_agent = (
            intel_root_agent
            if resolved == ClearanceScope.RESTRICTED
            else intel_internal_root_agent
        )

    def as_agno_agent(self, **kwargs: Any) -> Any:
        """Instantiate the Agno 3.x persona agent bound to this instance's clearance scope."""
        return build_intel_agno_agent(clearance_scope=self.clearance_scope, **kwargs)


intel_root_agent = build_intel_root_agent(ClearanceScope.RESTRICTED)
intel_internal_root_agent = build_intel_root_agent(ClearanceScope.INTERNAL)


__all__ = [
    "IntelRootAgent",
    "build_intel_agno_agent",
    "build_intel_root_agent",
    "intel_internal_root_agent",
    "intel_root_agent",
]
