# CIANCHOSAINT — ADK/Agno Tools for Investigator Workbench, Oversight Sources &
# Intranet Governance (5x5x5 NIM, Bailo v2, Sub-Judice Firewall, Chat Sanitizer).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""HITL-gated ADK FunctionTools for investigator-side statutory workflows & oversight."""

from __future__ import annotations

from typing import Any

try:
    from ....dlt_sources.cianchosaint.oversight_and_devolved.british_isles_oversight_and_devolved_sources import (
        DEVOLVED_AND_SPECIALIST_FORCES,
        STATUTORY_OVERSIGHT_BODIES,
        UK_ROI_ASYMMETRIC_SEAMS,
    )
    from ....meaisinfhoghlaim.intranet_governance.bailo_gaffer_intranet_gates import (
        BailoApprovalWorkflow,
        GafferBuslAndSubJudiceGate,
    )
    from ....meaisinfhoghlaim.intranet_governance.gemini_titanium_and_stat_security import (
        resolve_cyber_defence_routing,
        run_repository_statistical_security_audit,
    )
    from ....meaisinfhoghlaim.investigator_workbench.chat_and_device_sanitizer import (
        sanitize_suspect_chat_export,
        triage_counterfeit_or_implanted_device,
    )
    from ....meaisinfhoghlaim.investigator_workbench.platform_production_and_spo import (
        build_multi_locus_spo_dossier,
        draft_lawful_platform_production_dossier,
        stratify_group_topology_rings,
    )
except ImportError:  # pragma: no cover - when sruth/cianchosaint is top-level on sys.path
    from sruth.cianchosaint.dlt_sources.cianchosaint.oversight_and_devolved.british_isles_oversight_and_devolved_sources import (
        DEVOLVED_AND_SPECIALIST_FORCES,
        STATUTORY_OVERSIGHT_BODIES,
        UK_ROI_ASYMMETRIC_SEAMS,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance.bailo_gaffer_intranet_gates import (
        BailoApprovalWorkflow,
        GafferBuslAndSubJudiceGate,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance.gemini_titanium_and_stat_security import (
        resolve_cyber_defence_routing,
        run_repository_statistical_security_audit,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench.chat_and_device_sanitizer import (
        sanitize_suspect_chat_export,
        triage_counterfeit_or_implanted_device,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench.platform_production_and_spo import (
        build_multi_locus_spo_dossier,
        draft_lawful_platform_production_dossier,
        stratify_group_topology_rings,
    )

from ..security import (
    ClearanceScope,
    require_clearance_scope,
    require_hitl_confirmation,
    wrap_adk_hitl_tool,
)


def query_oversight_and_devolved_sources(jurisdiction: str | None = None) -> dict[str, Any]:
    """Query Police Scotland, MDP, Crown Dependencies CTA, Fiosrú, PONI, IOPC, NPCC, JIO & UK-ROI seams."""
    forces = list(DEVOLVED_AND_SPECIALIST_FORCES)
    oversight = list(STATUTORY_OVERSIGHT_BODIES)
    if jurisdiction:
        jur = jurisdiction.strip().upper()
        forces = [r for r in forces if r["jurisdiction"] == jur or r["jurisdiction"] == "BI_SHARED" or jur in r.get("covered_subnations", [])]
        oversight = [r for r in oversight if r["jurisdiction"] == jur]
    return {
        "devolved_and_specialist_forces": forces,
        "statutory_oversight_bodies": oversight,
        "uk_roi_asymmetric_seams": list(UK_ROI_ASYMMETRIC_SEAMS),
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 v2 (British-Isles-only)",
    }


@require_clearance_scope(ClearanceScope.RESTRICTED)
@require_hitl_confirmation(
    action_label="Draft Statutory Platform Production Dossier",
    reason=(
        "Applies UK IPA/PACE/COPO or ROI EU e-Evidence/Dwyer-Quirke proportionality gates and "
        "Non-Disclosure Order flags. Never auto-submits externally."
    ),
)
def draft_platform_production_order(
    case_ref: str,
    jurisdiction: str,
    platform: str,
    target_uid: str,
    offence_category: str,
    max_custodial_months: int = 0,
    emergency: bool = False,
    corroborated_serial_or_group_risk: bool = False,
    facts_summary: str = "",
) -> dict[str, Any]:
    """Generate a non-auto-submitting statutory platform production dossier."""
    return draft_lawful_platform_production_dossier(
        case_ref=case_ref,
        jurisdiction=jurisdiction,
        platform=platform,
        target_uid=target_uid,
        offence_category=offence_category,
        max_custodial_months=max_custodial_months,
        emergency=emergency,
        corroborated_serial_or_group_risk=corroborated_serial_or_group_risk,
        facts_summary=facts_summary,
    )


@require_clearance_scope(ClearanceScope.RESTRICTED)
@require_hitl_confirmation(
    action_label="Build Multi-Locus F.O.U.R. SPO Dossier",
    reason="Evaluates stalking course-of-conduct criteria offline for officer/PPS review.",
)
def build_spo_readiness_dossier(
    case_ref: str,
    jurisdiction: str,
    incidents: list[dict[str, Any]],
    victim_vulnerability_known_to_suspect: bool = False,
    hostility_aggravators: list[str] | None = None,
    suspect_identified: bool = False,
) -> dict[str, Any]:
    """Build a multi-locus F.O.U.R. Stalking Protection Order readiness dossier."""
    return build_multi_locus_spo_dossier(
        case_ref=case_ref,
        jurisdiction=jurisdiction,
        incidents=incidents,
        victim_vulnerability_known_to_suspect=victim_vulnerability_known_to_suspect,
        hostility_aggravators=hostility_aggravators,
        suspect_identified=suspect_identified,
    )


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Stratify Group Topology & Sanitize Export",
    reason="Separates inner-ring organisers from outer-ring bystanders under Art. 8 ECHR proportionality.",
)
def stratify_group_topology(
    members: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    min_inner_ring_score: float = 2.5,
) -> dict[str, Any]:
    """Run the Two-Stage Group-Topology Protocol."""
    return stratify_group_topology_rings(members, edges, min_inner_ring_score=min_inner_ring_score)


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Sanitize Suspect Chat Export (XSS / CVE-2026-107181)",
    reason="Defangs seized HTML/text chat exports offline before analyst inspection.",
)
def sanitize_chat_export(raw_content: str, filename: str = "messages.html") -> dict[str, Any]:
    """Offline XSS & session-URI sanitization for suspect chat exports."""
    return sanitize_suspect_chat_export(raw_content, filename=filename)


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Triage Counterfeit / Implanted Device Telemetry",
    reason="Checks Huaqiangbei clone and BADBOX 2.0 indicators locally before X-ray lab escalation.",
)
def triage_suspected_counterfeit_device(telemetry: dict[str, Any]) -> dict[str, Any]:
    """Offline hardware counterfeit & firmware backdoor triage."""
    return triage_counterfeit_or_implanted_device(telemetry)


def check_bailo_and_sub_judice_gate(
    *,
    model_id: str,
    clearance_scope: str = "PUBLIC",
    airgap_mode: bool | None = None,
    edge_check: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify Bailo v2 Sovereign model eligibility and optional Gaffer Sub-Judice edge gate."""
    bailo = BailoApprovalWorkflow().check_model_allowed(
        model_id, clearance_scope=clearance_scope, airgap_mode=airgap_mode
    )
    edge = GafferBuslAndSubJudiceGate().validate_edge(**edge_check) if edge_check else None
    return {"bailo": bailo, "gaffer_edge_gate": edge}


def run_statistical_security_and_titanium_audit(
    security_domain: str = "vulnerability_discovery",
    contains_pii_or_casework: bool = False,
    clearance_scope: str = "PUBLIC",
    airgap_mode: bool | None = None,
    fairwind_beacon_attested: bool | None = None,
) -> dict[str, Any]:
    """Run live statistical security verification and resolve Gemini Titanium vs Gemma 4 routing."""
    return {
        "routing": resolve_cyber_defence_routing(
            security_domain=security_domain,
            contains_pii_or_casework=contains_pii_or_casework,
            clearance_scope=clearance_scope,
            airgap_mode=airgap_mode,
            fairwind_beacon_attested=fairwind_beacon_attested,
        ),
        "statistical_security_audit": run_repository_statistical_security_audit(),
    }


def _wrap_public(fn: Any) -> Any:
    try:
        from google.adk.tools import FunctionTool

        return FunctionTool(func=fn)
    except Exception:  # pragma: no cover
        return fn


def _wrap_scoped(fn: Any, scope: ClearanceScope) -> Any:
    try:
        return wrap_adk_hitl_tool(fn, clearance_scope=scope)
    except Exception:  # pragma: no cover
        return fn


query_oversight_and_devolved_sources_tool = _wrap_public(query_oversight_and_devolved_sources)
check_bailo_and_sub_judice_gate_tool = _wrap_public(check_bailo_and_sub_judice_gate)
run_statistical_security_and_titanium_audit_tool = _wrap_public(run_statistical_security_and_titanium_audit)
draft_platform_production_order_tool = _wrap_scoped(draft_platform_production_order, ClearanceScope.RESTRICTED)
build_spo_readiness_dossier_tool = _wrap_scoped(build_spo_readiness_dossier, ClearanceScope.RESTRICTED)
stratify_group_topology_tool = _wrap_scoped(stratify_group_topology, ClearanceScope.INTERNAL)
sanitize_chat_export_tool = _wrap_scoped(sanitize_chat_export, ClearanceScope.INTERNAL)
triage_suspected_counterfeit_device_tool = _wrap_scoped(triage_suspected_counterfeit_device, ClearanceScope.INTERNAL)

__all__ = [
    "build_spo_readiness_dossier",
    "build_spo_readiness_dossier_tool",
    "check_bailo_and_sub_judice_gate",
    "check_bailo_and_sub_judice_gate_tool",
    "draft_platform_production_order",
    "draft_platform_production_order_tool",
    "query_oversight_and_devolved_sources",
    "query_oversight_and_devolved_sources_tool",
    "run_statistical_security_and_titanium_audit",
    "run_statistical_security_and_titanium_audit_tool",
    "sanitize_chat_export",
    "sanitize_chat_export_tool",
    "stratify_group_topology",
    "stratify_group_topology_tool",
    "triage_suspected_counterfeit_device",
    "triage_suspected_counterfeit_device_tool",
]
