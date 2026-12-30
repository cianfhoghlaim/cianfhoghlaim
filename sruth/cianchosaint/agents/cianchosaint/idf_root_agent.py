# CIANCHOSAINT — Irish Defence Forces (IDF) persona root agent.
#
# Operates strictly air-gapped (ClearanceScope.INTERNAL default, optional RESTRICTED)
# with Tier 3 local Unsloth Studio Gemma 4 and zero external cloud egress.
#
# Licence: BUSL-1.1 (per LICENSE.md)

"""IDF Root Agent — Irish Defence Forces (`CIANCHOSAINT-IDF`).

Enforces `ClearanceScope.INTERNAL` minimum clearance (refusing downgrade to
`ClearanceScope.PUBLIC`), local-only Unsloth Studio Gemma 4 execution, Agno 3.x
RBAC pre/tool hooks, and ADK 2.16 HITL confirmation checkpoints.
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
from .tools.cross_jurisdiction_query import (
    cross_jurisdiction_query,
    cross_jurisdiction_query_tool,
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
from .tools.pdf_reference_search import pdf_reference_search, pdf_reference_search_tool
from .tools.statute_lookup import statute_lookup, statute_lookup_tool
from .tools.stroom_query import stroom_query, stroom_query_tool

_IDF_BASE_ADK_TOOLS = [
    foia_request_tool,
    statute_lookup_tool,
    cross_jurisdiction_query_tool,
    inspect_datasite_mock_twin_tool,
    query_british_isles_cyber_lessons_tool,
    query_oversight_and_devolved_sources_tool,
    check_bailo_and_sub_judice_gate_tool,
    audit_british_isles_bastion_posture_tool,
    lookup_british_isles_stakeholder_bastion_playbook_tool,
    verify_titanium_and_carbon_post_hack_safety_tool,
    query_deepmind_uk_roi_summit_policy_alignment_tool,
]
_IDF_INTERNAL_ADK_TOOLS = [
    pdf_reference_search_tool,
    collaboration_workspace_tool,
    cyberchef_execute_tool,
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
_IDF_RESTRICTED_ADK_TOOLS = [
    stroom_query_tool,
    draft_platform_production_order_tool,
    build_spo_readiness_dossier_tool,
    verify_frontier_model_context_quorum_gate_tool,
]

_IDF_BASE_AGNO_TOOLS = [
    foia_request,
    statute_lookup,
    cross_jurisdiction_query,
    inspect_datasite_mock_twin,
    query_british_isles_cyber_lessons,
    query_oversight_and_devolved_sources,
    check_bailo_and_sub_judice_gate,
    audit_british_isles_bastion_posture,
    lookup_british_isles_stakeholder_bastion_playbook,
    verify_titanium_and_carbon_post_hack_safety,
    query_deepmind_uk_roi_summit_policy_alignment,
]
_IDF_INTERNAL_AGNO_TOOLS = [
    pdf_reference_search,
    collaboration_workspace_action,
    cyberchef_execute,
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
_IDF_RESTRICTED_AGNO_TOOLS = [
    stroom_query,
    draft_platform_production_order,
    build_spo_readiness_dossier,
    verify_frontier_model_context_quorum_gate,
]


def build_idf_root_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.INTERNAL,
    *,
    model_alias: str | None = None,
) -> Any:
    """Build an air-gapped ADK 2.16 Irish Defence Forces root agent (`INTERNAL` minimum)."""
    resolved = enforce_minimum_clearance(
        clearance_scope,
        ClearanceScope.INTERNAL,
        persona="idf_root_agent",
    )
    today = datetime.now(UTC).strftime("%Y-%m-%d")

    doctrine_specialist = make_cianchosaint_agent(
        name="idf_doctrine_specialist",
        description="Irish Defence Forces White Paper on Defence, capability & Defence Act statute specialist.",
        instruction=(
            "You are the IDF Doctrine Specialist operating air-gapped under "
            f"ClearanceScope.{resolved.name}. Consult Irish Defence Forces doctrine references "
            "and statutory Defence Acts without leaking queries to external cloud models."
        ),
        tools=[pdf_reference_search_tool, statute_lookup_tool],
        clearance_scope=resolved,
        model_alias=model_alias,
        output_key="idf_doctrine_output",
    )
    ops_tools = select_tools_for_clearance(
        resolved,
        public_tools=[],
        internal_tools=[collaboration_workspace_tool, cyberchef_execute_tool],
        restricted_tools=[stroom_query_tool],
    )
    operations_specialist = make_cianchosaint_agent(
        name="idf_joint_operations_specialist",
        description="IDF analyst workspace collaboration & document decoding specialist (HITL-gated).",
        instruction=(
            "You coordinate IDF internal analyst workspaces and decoding transforms under strict "
            "ADK 2.16 human-in-the-loop confirmation."
        ),
        tools=ops_tools,
        clearance_scope=resolved,
        model_alias=model_alias,
        output_key="idf_operations_output",
    )

    root_tools = select_tools_for_clearance(
        resolved,
        public_tools=_IDF_BASE_ADK_TOOLS,
        internal_tools=_IDF_INTERNAL_ADK_TOOLS,
        restricted_tools=_IDF_RESTRICTED_ADK_TOOLS,
    )
    name = "idf_root_agent" if resolved == ClearanceScope.INTERNAL else f"idf_{resolved.value}_root_agent"
    return make_cianchosaint_agent(
        name=name,
        description=(
            "IDF Root — Irish Defence Forces analyst root agent (White Paper on Defence, "
            "capability reviews, cross-border coordination, local Unsloth Gemma 4 only)."
        ),
        instruction=(
            f"You are the Irish Defence Forces Root Agent operating strictly air-gapped under "
            f"ClearanceScope.{resolved.name}.\n"
            "Enforce BUSL-1.1 British Isles public-sector boundaries, zero external cloud egress, "
            "and explicit HITL confirmation for workspace mutations, decoding, and FOIA drafts.\n"
            f"Current date: {today}"
        ),
        sub_agents=[doctrine_specialist, operations_specialist],
        tools=root_tools,
        model_alias=model_alias,
        clearance_scope=resolved,
        enable_thinking=True,
        output_key="idf_response" if resolved == ClearanceScope.INTERNAL else f"idf_{resolved.value}_response",
    )


def build_idf_agno_agent(
    clearance_scope: ClearanceScope | str = ClearanceScope.INTERNAL,
    *,
    role: str = "default",
    unsloth_base_url: str | None = None,
    **kwargs: Any,
) -> Any:
    """Build an Agno 3.x IDF agent enforcing `INTERNAL` minimum clearance and zero cloud egress."""
    resolved = enforce_minimum_clearance(
        clearance_scope,
        ClearanceScope.INTERNAL,
        persona="idf_agno_agent",
    )
    tools = select_tools_for_clearance(
        resolved,
        public_tools=_IDF_BASE_AGNO_TOOLS,
        internal_tools=_IDF_INTERNAL_AGNO_TOOLS,
        restricted_tools=_IDF_RESTRICTED_AGNO_TOOLS,
    )
    return make_clearance_scoped_agno_agent(
        name=f"idf_{resolved.value}_agno_agent",
        clearance_scope=resolved,
        role=role,
        description=f"Irish Defence Forces Agno specialist ({resolved.value} air-gapped tier).",
        instructions=(
            "You are the Irish Defence Forces analyst agent operating air-gapped on local Gemma 4. "
            "Enforce HITL approval before workspace writes, transforms, or statutory drafts."
        ),
        tools=tools,
        unsloth_base_url=unsloth_base_url,
        **kwargs,
    )


class IDFRootAgent(CianchosaintAgentBase):
    """Irish Defence Forces root agent — enforces air-gapped `INTERNAL` minimum clearance."""

    def __init__(
        self,
        provider_router: Any | None = None,
        *,
        clearance_scope: ClearanceScope | str = ClearanceScope.INTERNAL,
    ) -> None:
        resolved = enforce_minimum_clearance(
            clearance_scope,
            ClearanceScope.INTERNAL,
            persona="IDFRootAgent",
        )
        super().__init__(provider_router=provider_router, clearance_scope=resolved)
        self.root_agent = (
            idf_root_agent
            if resolved == ClearanceScope.INTERNAL
            else idf_restricted_root_agent
        )

    def as_agno_agent(self, **kwargs: Any) -> Any:
        """Instantiate the Agno 3.x persona agent bound to this instance's clearance scope."""
        return build_idf_agno_agent(clearance_scope=self.clearance_scope, **kwargs)


idf_root_agent = build_idf_root_agent(ClearanceScope.INTERNAL)
idf_restricted_root_agent = build_idf_root_agent(ClearanceScope.RESTRICTED)


__all__ = [
    "IDFRootAgent",
    "build_idf_agno_agent",
    "build_idf_root_agent",
    "idf_restricted_root_agent",
    "idf_root_agent",
]
