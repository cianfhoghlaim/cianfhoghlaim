# CIANCHOSAINT — Investigator-side statutory platform production, F.O.U.R. SPO
# dossier builder, and Two-Stage Group-Topology ring stratifier.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)
# Zero auto-submission: every dossier requires sworn officer / SPOC / judicial review.

"""Pure-Python statutory gating and topology utilities for UK & ROI policing."""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime, timedelta
from typing import Any

# Legal-controller mapping for British Isles statutory production requests
PLATFORM_CONTROLLERS: dict[str, dict[str, Any]] = {
    "meta": {
        "eu_entity": "Meta Platforms Ireland Ltd. (Dublin, IE)",
        "us_entity": "Meta Platforms, Inc. (Menlo Park, US)",
        "uid_pattern": r"^\d{8,20}$",
        "supports_structural_group_stage1": True,
        "default_user_notice": "Notifies user on ToS actions or legal process absent valid NDO",
        "preservation_days": 90,
    },
    "tiktok": {
        "eu_entity": "TikTok Technology Limited (Dublin, IE)",
        "us_entity": "TikTok Inc. / USDS (US)",
        "uid_pattern": r"^\d{10,22}$",
        "supports_structural_group_stage1": False,
        "default_user_notice": "Uses Safety Enforcement Tool portal; notice applies absent NDO",
        "preservation_days": 90,
    },
    "discord": {
        "eu_entity": "Discord Netherlands BV (Amsterdam, NL)",
        "us_entity": "Discord Inc. (San Francisco, US)",
        "uid_pattern": r"^\d{17,19}$",
        "supports_structural_group_stage1": True,
        "default_user_notice": "Forwards legal process to user by default unless NDO / gag order attached",
        "preservation_days": 90,
    },
    "telegram": {
        "eu_entity": "EDSR (Brussels, BE — EU DSA / e-Evidence)",
        "us_entity": "Telegram Messenger Inc. (no UK-US DAA direct order route)",
        "uid_pattern": r"^\d{6,16}$",
        "supports_structural_group_stage1": False,
        "default_user_notice": "Limited IP/phone disclosure on valid judicial order; mirror channels common",
        "preservation_days": 90,
    },
}

SERIOUS_OFFENCE_KEYWORDS: frozenset[str] = frozenset(
    {
        "stalking",
        "coercive_control",
        "domestic_abuse",
        "laser_attack",
        "dangerous_driving",
        "organized_convoy",
        "cyber_extortion",
        "hate_crime",
        "fraud",
        "terrorism",
        "child_safety",
        "vigilante_violence",
    }
)

MINOR_SUMMARY_ONLY_OFFENCES: frozenset[str] = frozenset(
    {
        "minor_parking",
        "minor_fog_light",
        "minor_speeding_single",
        "littering",
        "minor_traffic_breach",
    }
)

GAG_ORDER_OFFENCES: frozenset[str] = frozenset(
    {
        "stalking",
        "coercive_control",
        "domestic_abuse",
        "cyber_extortion",
        "terrorism",
        "child_safety",
        "vigilante_violence",
    }
)


def _normalize_jurisdiction(jurisdiction: str) -> str:
    j = jurisdiction.strip().upper()
    aliases = {"UK": "EN", "ROI": "IE", "EW": "EN", "E&W": "EN", "SCOTLAND": "SC"}
    return aliases.get(j, j)


def draft_lawful_platform_production_dossier(
    *,
    case_ref: str,
    jurisdiction: str,
    platform: str,
    target_uid: str,
    offence_category: str,
    max_custodial_months: int = 0,
    emergency: bool = False,
    corroborated_serial_or_group_risk: bool = False,
    facts_summary: str = "",
    observed_handle: str | None = None,
) -> dict[str, Any]:
    """Draft a non-auto-submitting statutory platform production dossier (CASE/UCO-aligned).

    Encodes UK (`EN`, `NI`, `SC`, `WL`: IPA 2016 / PACE Sch. 1 / COPO 2019 >= 12m gate)
    versus ROI (`IE`: Communications (Retention of Data) Act 2011/2022, EU e-Evidence
    Reg. (EU) 2023/1543, and *Dwyer*/*Quirke* specificity).
    """
    jur = _normalize_jurisdiction(jurisdiction)
    plat = platform.strip().lower()
    offence = offence_category.strip().lower()

    if plat not in PLATFORM_CONTROLLERS:
        raise ValueError(f"Unsupported platform={platform!r}; expected one of {sorted(PLATFORM_CONTROLLERS)}")
    if jur not in {"IE", "NI", "EN", "SC", "WL", "IM", "JE", "GG"}:
        raise ValueError(f"Unsupported British Isles jurisdiction={jurisdiction!r}")

    ctrl = PLATFORM_CONTROLLERS[plat]
    uid_clean = target_uid.strip()
    uid_valid = bool(re.match(ctrl["uid_pattern"], uid_clean))

    # Proportionality gate
    is_minor_only = offence in MINOR_SUMMARY_ONLY_OFFENCES and not corroborated_serial_or_group_risk
    is_serious = (
        offence in SERIOUS_OFFENCE_KEYWORDS
        or max_custodial_months >= 12
        or corroborated_serial_or_group_risk
    )
    proportionality_passed = (not is_minor_only) and is_serious

    # Non-disclosure / gag order requirement
    non_disclosure_order_required = offence in GAG_ORDER_OFFENCES or corroborated_serial_or_group_risk

    if jur == "IE":
        statutory_instruments = [
            "Communications (Retention of Data) Act 2011 (as amended 2022) — Judicial Authorisation",
            "EU e-Evidence Regulation (EU) 2023/1543 — European Production Order (EPO)",
            "Directive (EU) 2023/1544 — Designated Legal Representative Service",
            "Irish Supreme Court Dwyer / Quirke Specificity & Admissibility Checklist",
        ]
        compliance_deadline = "8 hours (emergency EPO)" if emergency else "10 days (standard EPO)"
        target_entity = ctrl["eu_entity"]
        copo_eligible = False
    else:
        statutory_instruments = [
            "Investigatory Powers Act 2016 Part 3 (OCDA SPOC Events/Subscriber Data)",
            "PACE 1984 / PACE (NI) Order 1989 Schedule 1 Production Order",
            "Online Safety Act 2023 & UK Crime and Policing Act 2026 c. 20",
        ]
        copo_eligible = (max_custodial_months >= 12 or is_serious) and plat != "telegram"
        if copo_eligible:
            statutory_instruments.append(
                "Crime (Overseas Production Orders) Act 2019 (UK-US Data Access Agreement, >=12m custodial gate)"
            )
        compliance_deadline = "Emergency life/safety channel" if emergency else "Statutory order return date"
        target_entity = ctrl["us_entity"] if copo_eligible else ctrl["eu_entity"]

    now = datetime.now(UTC)
    preservation_expiry = (now + timedelta(days=ctrl["preservation_days"])).date().isoformat()

    warnings: list[str] = []
    if not uid_valid:
        warnings.append(
            f"Target UID {uid_clean!r} does not match immutable numeric format {ctrl['uid_pattern']} "
            f"for {plat}; mutable handles risk deletion-illusion loss."
        )
    if not proportionality_passed:
        warnings.append(
            "Blocked from invasive content production: standalone minor summary offence fails "
            "Article 8 ECHR / statutory seriousness proportionality gate."
        )
    if non_disclosure_order_required:
        warnings.append(
            "MANDATORY NON-DISCLOSURE ORDER (GAG ORDER): attach NDO to prevent automated "
            "platform notice tipping off perpetrator."
        )
    if jur == "IE" and not facts_summary.strip():
        warnings.append("Dwyer/Quirke specificity requires explicit factual nexus tying UID to offence dates.")

    dossier_hash = hashlib.sha256(
        f"{case_ref}|{jur}|{plat}|{uid_clean}|{offence}|{now.date().isoformat()}".encode()
    ).hexdigest()

    return {
        "@context": "https://ontology.caseontology.org/case/case.jsonld",
        "@type": "PlatformProductionDossier",
        "dossier_sha256": dossier_hash,
        "case_ref": case_ref,
        "jurisdiction": jur,
        "platform": plat,
        "target_controller": target_entity,
        "target_immutable_uid": uid_clean,
        "uid_format_valid": uid_valid,
        "observed_handle": observed_handle,
        "offence_category": offence,
        "max_custodial_months": max_custodial_months,
        "proportionality_passed": proportionality_passed,
        "content_production_allowed": proportionality_passed and uid_valid,
        "copo_2019_eligible": copo_eligible,
        "preservation_hold_days": ctrl["preservation_days"],
        "preservation_hold_expiry_utc": preservation_expiry,
        "compliance_deadline": compliance_deadline,
        "non_disclosure_order_required": non_disclosure_order_required,
        "default_user_notice_risk": ctrl["default_user_notice"],
        "supports_stage1_structural_group_order": ctrl["supports_structural_group_stage1"],
        "statutory_instruments": statutory_instruments,
        "warnings": warnings,
        "auto_submitted": False,
        "human_review_required": True,
        "clearance_scope": "RESTRICTED",
    }


def build_multi_locus_spo_dossier(
    *,
    case_ref: str,
    jurisdiction: str,
    incidents: list[dict[str, Any]],
    victim_vulnerability_known_to_suspect: bool = False,
    hostility_aggravators: list[str] | None = None,
    suspect_identified: bool = False,
) -> dict[str, Any]:
    """Build a multi-locus F.O.U.R. Stalking Protection Order (SPO) readiness dossier.

    Implements *Protection from Stalking Act (NI) 2022* s.1 F.O.U.R. scoring
    (`Location_A -> Location_B` recurrence), s.1(1)(b)(ii) particular-knowledge
    vulnerability flags, s.14 3-day alias-notification checklist, and *UK Crime and
    Policing Act 2026 c. 20* Part 6 court-made SPO references.
    """
    jur = _normalize_jurisdiction(jurisdiction)
    locations = sorted({str(i.get("location_id", "")).strip() for i in incidents if i.get("location_id")})
    multi_locus = len(locations) >= 2
    repeated = len(incidents) >= 2
    unwanted = any(bool(i.get("unwanted", True)) for i in incidents)
    fixated = any(
        str(i.get("channel", "")).lower()
        in {"following", "watching", "acoustic_targeted", "proxy_contact", "online_publication", "vrm_sighting"}
        for i in incidents
    )
    obsessive = repeated and (multi_locus or len({str(i.get("channel", "")) for i in incidents}) >= 2)

    four_flags = {
        "fixated": fixated,
        "obsessive": obsessive,
        "unwanted": unwanted,
        "repeated": repeated,
    }
    four_score = sum(1 for v in four_flags.values() if v)
    aggravators = sorted({a.strip().lower() for a in (hostility_aggravators or []) if a.strip()})

    if jur == "NI":
        statutes = [
            "Protection from Stalking Act (NI) 2022 (s.1 stalking; s.6-16 SPOs; s.14 3-day alias notice)",
            "Criminal Justice (No. 2) (NI) Order 2004 Art. 2 (statutory hostility aggravation)",
            "Crime and Policing Act 2026 c. 20 Part 6 (court-made SPOs & s.17/s.133 police disclosure guidance)",
        ]
    elif jur == "IE":
        statutes = [
            "Criminal Justice (Miscellaneous Provisions) Act 2023 Part 5 (Stalking & Civil Restraining Orders)",
            "Non-Fatal Offences Against the Person Act 1997 s.10 (as amended)",
        ]
    else:
        statutes = [
            "Protection from Harassment Act 1997 ss.2A/4A & Stalking Protection Act 2019",
            "Crime and Policing Act 2026 c. 20 Part 6 (expanded court-made SPOs & s.132 guidance)",
        ]

    spo_ready = repeated and unwanted and four_score >= 3
    alias_checklist = (
        [
            "Require legal name, all aliases/handles, and home address within 3 days of SPO service (s.14(1)-(2))",
            "Require notification of any new alias or address within 3 days (s.14(3)-(4))",
        ]
        if suspect_identified and jur == "NI"
        else ["Pending suspect identification (DVA/DVLA VRM lookup or statutory digital order required)"]
    )

    return {
        "case_ref": case_ref,
        "jurisdiction": jur,
        "incident_count": len(incidents),
        "distinct_locations": locations,
        "multi_locus_transition": multi_locus,
        "four_criteria": four_flags,
        "four_score": four_score,
        "particular_knowledge_vulnerability_engaged": victim_vulnerability_known_to_suspect,
        "hostility_aggravators": aggravators,
        "spo_application_ready": spo_ready,
        "non_disclosure_order_required": True,
        "alias_notification_checklist": alias_checklist,
        "applicable_statutes": statutes,
        "auto_submitted": False,
        "human_review_required": True,
        "clearance_scope": "RESTRICTED",
    }


def stratify_group_topology_rings(
    members: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    *,
    min_inner_ring_score: float = 2.5,
) -> dict[str, Any]:
    """Two-Stage Group-Topology Protocol separating core organisers from bystanders.

    Computes weighted degree + administrative-role + cross-group relay score so
    Stage-2 targeted warrants focus strictly on inner-ring organisers while
    explicitly excluding passive/unwitting outer-ring members (Art. 8 ECHR).
    """
    degree: dict[str, int] = {str(m["uid"]): 0 for m in members if "uid" in m}
    for edge in edges:
        src = str(edge.get("source_uid", ""))
        dst = str(edge.get("target_uid", ""))
        if src in degree:
            degree[src] += 1
        if dst in degree:
            degree[dst] += 1

    role_weights = {
        "owner": 4.0,
        "admin": 3.0,
        "moderator": 2.0,
        "bot_operator": 2.5,
        "relay": 1.5,
        "member": 0.0,
    }

    inner_ring: list[dict[str, Any]] = []
    outer_ring_excluded: list[dict[str, Any]] = []

    for m in members:
        uid = str(m.get("uid", ""))
        role = str(m.get("role", "member")).strip().lower()
        cross_group_links = int(m.get("cross_group_count", 0))
        deg = degree.get(uid, 0)
        score = round(role_weights.get(role, 0.0) + (0.5 * deg) + (1.0 * cross_group_links), 2)
        entry = {
            "uid": uid,
            "role": role,
            "degree": deg,
            "cross_group_count": cross_group_links,
            "centrality_score": score,
        }
        if score >= min_inner_ring_score:
            entry["stage2_scope"] = "inner_ring_target_eligible"
            inner_ring.append(entry)
        else:
            entry["stage2_scope"] = "outer_ring_excluded"
            outer_ring_excluded.append(entry)

    inner_ring.sort(key=lambda x: (-x["centrality_score"], x["uid"]))
    outer_ring_excluded.sort(key=lambda x: (x["centrality_score"], x["uid"]))

    return {
        "protocol": "two_stage_group_topology_v1",
        "min_inner_ring_score": min_inner_ring_score,
        "total_members": len(members),
        "inner_ring_count": len(inner_ring),
        "outer_ring_excluded_count": len(outer_ring_excluded),
        "inner_ring_targets": inner_ring,
        "outer_ring_excluded": outer_ring_excluded,
        "art8_proportionality_filter_applied": True,
        "human_review_required": True,
    }


__all__ = [
    "PLATFORM_CONTROLLERS",
    "build_multi_locus_spo_dossier",
    "draft_lawful_platform_production_dossier",
    "stratify_group_topology_rings",
]
