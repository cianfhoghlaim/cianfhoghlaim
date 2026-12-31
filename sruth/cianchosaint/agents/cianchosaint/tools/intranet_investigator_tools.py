# CIANCHOSAINT — Google ADK Tools for Investigator Workbench, Oversight Sources &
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
    from ....meaisinfhoghlaim.apple_field_devices.terrestrial_5g_mast_and_jammer_analyzer import (
        analyze_terrestrial_5g_mast_and_jamming,
    )
    from ....meaisinfhoghlaim.investigator_workbench.serial_offender_location_wizard import (
        build_low_barrier_location_and_mast_request,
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
    from sruth.cianchosaint.meaisinfhoghlaim.apple_field_devices.terrestrial_5g_mast_and_jammer_analyzer import (
        analyze_terrestrial_5g_mast_and_jamming,
    )
    from sruth.cianchosaint.meaisinfhoghlaim.investigator_workbench.serial_offender_location_wizard import (
        build_low_barrier_location_and_mast_request,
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


def evaluate_checkpoint_safety_and_decay(
    lat: float,
    lon: float,
    jurisdiction: str,
    timestamp_utc: str,
    approach_speed_kmh: float,
    available_sightline_m: float,
    grade_pct: float = 0.0,
    unmonitored_secondary_bypass_count: int = 2,
) -> dict[str, Any]:
    """Zero-PII H3 checkpoint wet-HGV sightline safety, solar glare, alert decay & bypass check."""
    from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
        evaluate_checkpoint_location_safety_and_decay,
    )

    return evaluate_checkpoint_location_safety_and_decay(
        lat=lat,
        lon=lon,
        jurisdiction=jurisdiction,
        timestamp_utc=timestamp_utc,
        approach_speed_kmh=approach_speed_kmh,
        available_sightline_m=available_sightline_m,
        grade_pct=grade_pct,
        unmonitored_secondary_bypass_count=unmonitored_secondary_bypass_count,
    )


def analyze_public_checkpoint_group_h3(
    h3_alert_records: list[dict[str, Any]],
    serious_indictable_offence_nexus: bool = False,
) -> dict[str, Any]:
    """Zero-PII NPCC Level-1 analysis of public traffic-cam & checkpoint-sharing broadcasts."""
    from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
        analyze_public_traffic_cam_sharing_channel,
    )

    return analyze_public_traffic_cam_sharing_channel(
        h3_alert_records=h3_alert_records,
        serious_indictable_offence_nexus=serious_indictable_offence_nexus,
    )


def plan_cross_border_corridor_prevention(
    lat: float,
    lon: float,
    jurisdiction: str,
    timestamp_utc: str,
    upstream_speed_kmh: float,
    downstream_speed_kmh: float,
) -> dict[str, Any]:
    """Zero-PII 15-min H3 road-harm prediction with PCHIP speed transition & cross-border trauma routing."""
    from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
        predict_cross_border_corridor_prevention_plan,
    )

    return predict_cross_border_corridor_prevention_plan(
        lat=lat,
        lon=lon,
        jurisdiction=jurisdiction,
        timestamp_utc=timestamp_utc,
        upstream_speed_kmh=upstream_speed_kmh,
        downstream_speed_kmh=downstream_speed_kmh,
    )


@require_clearance_scope(ClearanceScope.RESTRICTED)
@require_hitl_confirmation(
    action_label="Verify Warrant-Bounded Seized Driver Phone Software & Distraction",
    reason=(
        "Offline local Gemma 4 forensic check of app code-signatures and [-15m, +5m] active vs "
        "passive distraction timeline under PACE+PCSC 2022 (NI) or CJ(MP)A 1997/Landeck (IE)."
    ),
)
def verify_driver_phone_forensics(
    case_ref: str,
    jurisdiction: str,
    warrant_or_seizure_ref: str,
    statutory_authority_verified: bool,
    offence_threshold: str,
    incident_timestamp_utc: str,
    installed_packages: list[dict[str, Any]],
    system_events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Warrant-gated offline verification of seized phone software and collision-window activity."""
    from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
        verify_seized_driver_phone_software_and_activity,
    )

    return verify_seized_driver_phone_software_and_activity(
        case_ref=case_ref,
        jurisdiction=jurisdiction,
        warrant_or_seizure_ref=warrant_or_seizure_ref,
        statutory_authority_verified=statutory_authority_verified,
        offence_threshold=offence_threshold,
        incident_timestamp_utc=incident_timestamp_utc,
        installed_packages=installed_packages,
        system_events=system_events,
    )


@require_clearance_scope(ClearanceScope.RESTRICTED)
@require_hitl_confirmation(
    action_label="Intersect Cross-Border H3 Trajectories (TCA Part III PSI)",
    reason=(
        "Computes keyed HMAC-SHA256 (H3, 15m_epoch) intersections between Garda and PSNI "
        "without disclosing unmatched trajectory points."
    ),
)
def intersect_cross_border_h3_trajectories(
    cooperation_instrument_ref: str,
    session_shared_key_hex: str,
    garda_points: list[dict[str, Any]],
    psni_points: list[dict[str, Any]],
    h3_resolution: int = 8,
) -> dict[str, Any]:
    """Privacy-preserving cross-border H3 15-minute epoch trajectory PSI."""
    from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
        compute_cross_border_h3_trajectory_psi,
    )

    return compute_cross_border_h3_trajectory_psi(
        cooperation_instrument_ref=cooperation_instrument_ref,
        session_shared_key=bytes.fromhex(session_shared_key_hex),
        garda_points=garda_points,
        psni_points=psni_points,
        h3_resolution=h3_resolution,
    )


def predict_epicentre_cascade(
    address_query: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
    jurisdiction: str | None = None,
    news_or_police_appeal_published: bool = True,
    night_or_weekend_window: bool = True,
) -> dict[str, Any]:
    """Zero-PII 3-ring H3 seismic displacement forecast from a collision/appeal address."""
    from sruth.cianchosaint.meaisinfhoghlaim.road_policing_forensics import (
        predict_epicentre_cascade_and_adrenaline_displacement,
    )

    return predict_epicentre_cascade_and_adrenaline_displacement(
        address_query=address_query,
        lat=lat,
        lon=lon,
        jurisdiction=jurisdiction,
        news_or_police_appeal_published=news_or_police_appeal_published,
        night_or_weekend_window=night_or_weekend_window,
    )


def build_cni_protective_atlas(
    dropin_text: str | None = None,
    dropin_format: str = "csv",
    active_road_epicentre_h3: list[str] | None = None,
    active_5g_jamming_h3: list[str] | None = None,
) -> dict[str, Any]:
    """Zero-code CSV/YAML Critical National Infrastructure protective situational atlas."""
    from sruth.cianchosaint.dlt_sources.cianchosaint.critical_infrastructure import (
        build_protective_situational_atlas,
    )

    return build_protective_situational_atlas(
        dropin_text=dropin_text,
        dropin_format=dropin_format,
        active_road_epicentre_h3=active_road_epicentre_h3 or (),
        active_5g_jamming_h3=active_5g_jamming_h3 or (),
    )


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Analyze Terrestrial 5G Mast / SMS Blaster & Jamming",
    reason="Offline baseband/RF check for 5G->2G SUCI bidding-down, TAC/PCI spoofs & GNSS jamming.",
)
def analyze_5g_mast_interference(
    observations: list[dict[str, Any]],
    allowed_tacs: list[int] | None = None,
) -> dict[str, Any]:
    """Offline detection of car-boot SMS blasters, spoofed masts & wideband jammers."""
    return analyze_terrestrial_5g_mast_and_jamming(
        observations,
        allowed_tacs=allowed_tacs or (),
    )


@require_clearance_scope(ClearanceScope.RESTRICTED)
@require_hitl_confirmation(
    action_label="Build Statutory Location & 5G Mast Request Packet",
    reason=(
        "Plain-English 2026 location wizard encoding Google On-Device Timeline, Apple ADP/TCN, "
        "and MNO 5G Timing-Advance under PSNI SPOC/OCDA or Garda TLU/EU e-Evidence. Never auto-submits."
    ),
)
def build_statutory_location_request_wizard(
    case_ref: str,
    force: str,
    offence_summary: str,
    serial_or_serious_threshold_met: bool,
    urgency: str = "STANDARD",
    known_identifiers: list[str] | None = None,
    cross_border_ocg_or_natsec_nexus: bool = False,
) -> dict[str, Any]:
    """Build a zero-jargon statutory location & mast-data request dossier."""
    return build_low_barrier_location_and_mast_request(
        case_ref=case_ref,
        force=force,
        offence_summary=offence_summary,
        serial_or_serious_threshold_met=serial_or_serious_threshold_met,
        urgency=urgency,
        known_identifiers=known_identifiers or ("msisdn_phone",),
        cross_border_ocg_or_natsec_nexus=cross_border_ocg_or_natsec_nexus,
    )


def audit_british_isles_bastion_posture(
    deployment_posture: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Audit deployment posture against the 5 systemic US cyber breach classes."""
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
        audit_us_breach_class_countermeasures,
    )

    return audit_us_breach_class_countermeasures(deployment_posture)


def lookup_british_isles_stakeholder_bastion_playbook(
    stakeholder_id: str,
) -> dict[str, Any]:
    """Return the cryptographic bastion playbook for DeepMind, UKIC, or ROI partners."""
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
        get_british_isles_stakeholder_bastion_profile,
    )

    return get_british_isles_stakeholder_bastion_profile(stakeholder_id)


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Evaluate Subsea Corridors, Disconnected Control Plane & MDM Circuit Breaker",
    reason=(
        "Audits zero-PII H3 subsea corridors (CeltixConnect, Bude, Fastnet), disconnected local "
        "Bailo/Gemma 4 control-plane survival, and two-person MDM/5G-MEC mass-wipe circuit breakers."
    ),
)
def evaluate_subsea_and_control_plane_resilience(
    airgap_mode: bool = True,
    local_bailo_and_gemma4_ready: bool = True,
    local_locket_ram_tmpfs_ready: bool = True,
    foreign_cloud_iam_heartbeat_required: bool = False,
    dfos_signed_observations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Evaluate zero-PII H3 subsea cable corridors and disconnected sovereign control-plane readiness."""
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
        evaluate_subsea_and_disconnected_control_plane_bastion,
    )

    return evaluate_subsea_and_disconnected_control_plane_bastion(
        airgap_mode=airgap_mode,
        local_bailo_and_gemma4_ready=local_bailo_and_gemma4_ready,
        local_locket_ram_tmpfs_ready=local_locket_ram_tmpfs_ready,
        foreign_cloud_iam_heartbeat_required=foreign_cloud_iam_heartbeat_required,
        dfos_signed_observations=dfos_signed_observations or (),
    )


@require_clearance_scope(ClearanceScope.RESTRICTED)
@require_hitl_confirmation(
    action_label="Verify Frontier Model-Context Shamir Quorum & Holiday Bastion Gate",
    reason=(
        "Enforces GF(2^521-1) Shamir t-of-n quorum and automatic holiday/nocturnal 3-of-4 elevation "
        "before standalone cloud test-platform code or 1M-token context unsealing (BBC cw3dd82971jgo defence)."
    ),
)
def verify_frontier_model_context_quorum_gate(
    model_family: str,
    environment_id: str,
    operation: str,
    timestamp_utc: str,
    approver_attestations: list[dict[str, Any]],
    shamir_shares: list[dict[str, Any]],
    locket_tmpfs_lease_ttl_seconds: int = 600,
    base_threshold_t: int = 2,
) -> dict[str, Any]:
    """Verify multi-custodian Shamir quorum & holiday freeze rules for frontier AI test environments."""
    from sruth.cianchosaint.meaisinfhoghlaim.crypto_custody import (
        evaluate_test_env_quorum_and_holiday_gate,
    )

    return evaluate_test_env_quorum_and_holiday_gate(
        model_family=model_family,
        environment_id=environment_id,
        operation=operation,
        timestamp_utc=timestamp_utc,
        approver_attestations=approver_attestations,
        shamir_shares=shamir_shares,
        locket_tmpfs_lease_ttl_seconds=locket_tmpfs_lease_ttl_seconds,
        base_threshold_t=base_threshold_t,
    )


def verify_titanium_and_carbon_post_hack_safety(
    model_id: str = "google_ai_ultra/gemini-4-carbon-aistudio",
    workload_clearance: str = "PUBLIC",
    payload_text: str = "",
    contract_tier: str = "enterprise_gcloud_or_dpc_workspace",
    airgap_mode: bool = False,
    fairwind_beacon_attested: bool = True,
) -> dict[str, Any]:
    """Verify 6 post-US-hack safety dimensions for Gemini Titanium & Gemini 4 Carbon + PII/tier gate."""
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
        evaluate_post_christmas_hack_model_safety,
    )

    return evaluate_post_christmas_hack_model_safety(
        model_id=model_id,
        workload_clearance=workload_clearance,
        payload_text=payload_text,
        contract_tier=contract_tier,
        airgap_mode=airgap_mode,
        fairwind_beacon_attested=fairwind_beacon_attested,
    )


def query_deepmind_uk_roi_summit_policy_alignment(
    jurisdiction: str | None = None,
    pillar_or_family: str | None = None,
) -> dict[str, Any]:
    """Query the 5-table DeepMind UK, UK/ROI policy, Liverpool/Cork Summit & primary literature catalog."""
    from sruth.cianchosaint.dlt_sources.cianchosaint.policy_alignment import (
        query_policy_and_literature_catalog,
    )

    return query_policy_and_literature_catalog(
        jurisdiction=jurisdiction,
        pillar_or_family=pillar_or_family,
    )


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Audit CaMeL Capability, AISI CoT, Antigravity Sandbox, Apple Security & DPIA Training",
    reason=(
        "Evaluates CaMeL (arXiv:2503.18813), UK AISI CoT monitorability (arXiv:2507.11473), Antigravity "
        "sandbox/hooks, Apple Platform Security Guide (SEP/SSV/EMTE/Exclaves/PCC), and Irish DPC Art. 35 lineage."
    ),
)
def audit_aisi_camel_apple_and_training_posture(
    reasoning_trace: str,
    final_output: str,
    cited_sources: list[str] | None = None,
    tool_name: str = "read_only_summary",
    tool_privilege_level: str = "low",
    argument_provenance_tags: list[str] | None = None,
    apple_os_version: str = "27.3.1",
    apple_platform: str = "macos",
    adapter_id: str = "local-gemma4-british-isles-qlora",
    dpia_reference: str = "DPC-IE-ART35-2026-01",
    dataset_sha256: str = "a" * 64,
    adapter_weights_sha256: str = "b" * 64,
) -> dict[str, Any]:
    """Combined AISI CoT, CaMeL, Antigravity sandbox, Apple Platform Security & Bailo DPIA verifier."""
    from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
        enforce_camel_privileged_quarantined_capability_gate,
        verify_aisi_cot_and_output_safety,
        verify_antigravity_sandbox_and_hook_posture,
        verify_apple_platform_security_and_pcc_parity,
        verify_sovereign_training_and_adapter_lineage,
    )

    cot = verify_aisi_cot_and_output_safety(
        reasoning_trace=reasoning_trace,
        final_output=final_output,
        cited_sources=cited_sources or ("https://www.aisi.gov.uk/",),
    )
    camel = enforce_camel_privileged_quarantined_capability_gate(
        tool_name=tool_name,
        tool_privilege_level=tool_privilege_level,
        argument_provenance_tags=argument_provenance_tags or ("trusted_operator_intent",),
    )
    agy = verify_antigravity_sandbox_and_hook_posture()
    apple = verify_apple_platform_security_and_pcc_parity(
        os_version=apple_os_version,
        platform=apple_platform,
    )
    training = verify_sovereign_training_and_adapter_lineage(
        adapter_id=adapter_id,
        base_model_id="unsloth_studio/gemma-4-26b-a4b-it-gguf",
        bailo_approval_state="dpia_signed",
        dpia_reference=dpia_reference,
        dataset_sha256=dataset_sha256,
        adapter_weights_sha256=adapter_weights_sha256,
    )
    return {
        "all_checks_passed": bool(
            cot["passed"]
            and camel["allowed"]
            and agy["compliant"]
            and apple["silicon_fortress_compliant"]
            and training["approved"]
        ),
        "aisi_cot_and_facts": cot,
        "camel_capability_gate": camel,
        "antigravity_sandbox_posture": agy,
        "apple_platform_security_and_pcc": apple,
        "sovereign_training_lineage": training,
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
evaluate_checkpoint_safety_and_decay_tool = _wrap_public(evaluate_checkpoint_safety_and_decay)
analyze_public_checkpoint_group_h3_tool = _wrap_public(analyze_public_checkpoint_group_h3)
plan_cross_border_corridor_prevention_tool = _wrap_public(plan_cross_border_corridor_prevention)
verify_driver_phone_forensics_tool = _wrap_scoped(verify_driver_phone_forensics, ClearanceScope.RESTRICTED)
intersect_cross_border_h3_trajectories_tool = _wrap_scoped(intersect_cross_border_h3_trajectories, ClearanceScope.RESTRICTED)
predict_epicentre_cascade_tool = _wrap_public(predict_epicentre_cascade)
build_cni_protective_atlas_tool = _wrap_public(build_cni_protective_atlas)
analyze_5g_mast_interference_tool = _wrap_scoped(analyze_5g_mast_interference, ClearanceScope.INTERNAL)
build_statutory_location_request_wizard_tool = _wrap_scoped(build_statutory_location_request_wizard, ClearanceScope.RESTRICTED)
audit_british_isles_bastion_posture_tool = _wrap_public(audit_british_isles_bastion_posture)
lookup_british_isles_stakeholder_bastion_playbook_tool = _wrap_public(lookup_british_isles_stakeholder_bastion_playbook)
evaluate_subsea_and_control_plane_resilience_tool = _wrap_scoped(
    evaluate_subsea_and_control_plane_resilience, ClearanceScope.INTERNAL
)
verify_frontier_model_context_quorum_gate_tool = _wrap_scoped(
    verify_frontier_model_context_quorum_gate, ClearanceScope.RESTRICTED
)
verify_titanium_and_carbon_post_hack_safety_tool = _wrap_public(
    verify_titanium_and_carbon_post_hack_safety
)
query_deepmind_uk_roi_summit_policy_alignment_tool = _wrap_public(
    query_deepmind_uk_roi_summit_policy_alignment
)
audit_aisi_camel_apple_and_training_posture_tool = _wrap_scoped(
    audit_aisi_camel_apple_and_training_posture, ClearanceScope.INTERNAL
)
draft_platform_production_order_tool = _wrap_scoped(draft_platform_production_order, ClearanceScope.RESTRICTED)
build_spo_readiness_dossier_tool = _wrap_scoped(build_spo_readiness_dossier, ClearanceScope.RESTRICTED)
stratify_group_topology_tool = _wrap_scoped(stratify_group_topology, ClearanceScope.INTERNAL)
sanitize_chat_export_tool = _wrap_scoped(sanitize_chat_export, ClearanceScope.INTERNAL)
triage_suspected_counterfeit_device_tool = _wrap_scoped(triage_suspected_counterfeit_device, ClearanceScope.INTERNAL)

__all__ = [
    "analyze_5g_mast_interference",
    "analyze_5g_mast_interference_tool",
    "analyze_public_checkpoint_group_h3",
    "analyze_public_checkpoint_group_h3_tool",
    "audit_aisi_camel_apple_and_training_posture",
    "audit_aisi_camel_apple_and_training_posture_tool",
    "audit_british_isles_bastion_posture",
    "audit_british_isles_bastion_posture_tool",
    "build_cni_protective_atlas",
    "build_cni_protective_atlas_tool",
    "build_spo_readiness_dossier",
    "build_spo_readiness_dossier_tool",
    "build_statutory_location_request_wizard",
    "build_statutory_location_request_wizard_tool",
    "check_bailo_and_sub_judice_gate",
    "check_bailo_and_sub_judice_gate_tool",
    "draft_platform_production_order",
    "draft_platform_production_order_tool",
    "evaluate_checkpoint_safety_and_decay",
    "evaluate_checkpoint_safety_and_decay_tool",
    "evaluate_subsea_and_control_plane_resilience",
    "evaluate_subsea_and_control_plane_resilience_tool",
    "intersect_cross_border_h3_trajectories",
    "intersect_cross_border_h3_trajectories_tool",
    "lookup_british_isles_stakeholder_bastion_playbook",
    "lookup_british_isles_stakeholder_bastion_playbook_tool",
    "plan_cross_border_corridor_prevention",
    "plan_cross_border_corridor_prevention_tool",
    "predict_epicentre_cascade",
    "predict_epicentre_cascade_tool",
    "query_deepmind_uk_roi_summit_policy_alignment",
    "query_deepmind_uk_roi_summit_policy_alignment_tool",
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
    "verify_driver_phone_forensics",
    "verify_driver_phone_forensics_tool",
    "verify_frontier_model_context_quorum_gate",
    "verify_frontier_model_context_quorum_gate_tool",
    "verify_titanium_and_carbon_post_hack_safety",
    "verify_titanium_and_carbon_post_hack_safety_tool",
]
