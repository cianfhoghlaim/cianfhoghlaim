"""Zero-Jargon Statutory Location & OS/Telecom Request Wizard (PSNI NI & An Garda Síochána ROI).

Eliminates legal/technical guesswork by encoding 2026 platform location realities:
- Google Maps Timeline migrated to local on-device storage (bulk cloud geofence requests yield null).
- Apple Advanced Data Protection (ADP): E2EE blocks iCloud content recovery in ROI/EU,
  whereas in UK/NI Apple withdrew ADP following IPA 2016 s.253 TCN proceedings.
- MNO 5G/LTE Cell-Site Timing-Advance (TA) & handover records remain the highest-reliability
  historic and live location anchor in both jurisdictions (immune to ADP & Timeline settings).

Strictly non-auto-submitting (`auto_submitted: False`, `human_review_required: True`).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any


def build_low_barrier_location_and_mast_request(
    *,
    case_ref: str,
    force: str,
    offence_summary: str,
    serial_or_serious_threshold_met: bool,
    urgency: str = "STANDARD",
    known_identifiers: Sequence[str] = ("msisdn_phone",),
    cross_border_ocg_or_natsec_nexus: bool = False,
) -> dict[str, Any]:
    """Build a plain-English, non-auto-submitting location & telecom data request packet."""
    f_norm = force.strip().upper()
    if f_norm in {"GARDA", "AGS", "IE", "ROI"}:
        jur = "IE"
    elif f_norm in {"PSNI", "NI", "UK-NIR"}:
        jur = "NI"
    else:
        raise ValueError(f"Unsupported force={force!r}; expected 'PSNI' or 'GARDA'.")

    urg = urgency.strip().upper()
    if urg not in {"IMMEDIATE_THREAT_TO_LIFE", "URGENT_8H", "STANDARD"}:
        raise ValueError(f"Unsupported urgency={urgency!r}.")

    ids = sorted({str(i).strip().lower() for i in known_identifiers if str(i).strip()})
    threat_to_life = urg == "IMMEDIATE_THREAT_TO_LIFE"
    proportionality_passed = bool(serial_or_serious_threshold_met or threat_to_life)

    platform_reality_advisories: list[dict[str, str]] = [
        {
            "provider": "Mobile Network Operators (5G/LTE MNO)",
            "priority": "1_PRIMARY_MOST_RELIABLE",
            "guidance": (
                "Request Cell-Site Timing-Advance (TA), sector azimuth, and handover records. "
                "Immune to Apple ADP and Google on-device Timeline migration."
            ),
        }
    ]
    if any("google" in i or "android" in i for i in ids):
        platform_reality_advisories.append(
            {
                "provider": "Google Ireland Ltd. (Dublin)",
                "priority": "2_SECONDARY_ACCOUNT_AND_IP",
                "guidance": (
                    "CRITICAL 2026 REALITY: Google Maps Timeline moved to local ON-DEVICE storage; "
                    "do NOT expect bulk cloud geofence dumps. Pair physical device seizure with "
                    "account/IP/opt-in backup queries."
                ),
            }
        )
    if any("apple" in i or "icloud" in i or "ios" in i for i in ids):
        if jur == "IE":
            platform_reality_advisories.append(
                {
                    "provider": "Apple Distribution International Ltd. (Hollyhill, Cork)",
                    "priority": "2_SECONDARY_NON_ADP_ONLY",
                    "guidance": (
                        "In ROI/EU, Apple Advanced Data Protection (ADP) uses user-held E2EE keys; "
                        "EU e-Evidence EPO recovers subscriber/non-ADP metadata only."
                    ),
                }
            )
        else:
            platform_reality_advisories.append(
                {
                    "provider": "Apple Inc. / UK Law Enforcement Portal",
                    "priority": "2_SECONDARY_UK_NON_ADP",
                    "guidance": (
                        "Following UK IPA 2016 s.253 TCN proceedings, ADP was withdrawn for UK accounts; "
                        "eligible iCloud metadata/backups require PACE Sch. 1 or COPO 2019 judicial order."
                    ),
                }
            )

    if jur == "IE":
        routing_chain = [
            "Garda Telecoms Liaison Unit (TLU) / GNCCB",
            "District or High Court Authorisation (Communications (Retention of Data) (Amendment) Act 2022)",
            "EU e-Evidence Reg. (EU) 2023/1543 EPO (8h emergency / 10d standard) directly to Dublin/Cork legal reps",
        ]
        compliance_window = "8 hours (emergency EPO / threat-to-life)" if urg in {"IMMEDIATE_THREAT_TO_LIFE", "URGENT_8H"} else "10 days (standard EPO)"
    else:
        routing_chain = [
            "PSNI Communications Data SPOC",
            "OCDA (IPA 2016 Part 3 Events Data — serious crime or immediate threat-to-life)",
            "PACE (NI) Sch. 1 / COPO 2019 (UK-US DAA) for US-held platform records",
        ]
        compliance_window = "Immediate emergency life-at-risk channel" if threat_to_life else "OCDA / statutory order return"

    ukic_nca_liaison = (
        "RECOMMENDED_JOINT_TASKING: Escalate via NCA / JATF / UKIC Joint Operations Cell (strictly for cross-border OCG or national-security nexus)."
        if cross_border_ocg_or_natsec_nexus
        else "NOT_REQUIRED: Route through standard police SPOC/TLU & judicial channels (MI5/GCHQ cannot bypass warrants for routine traffic crime)."
    )

    warnings: list[str] = []
    if not proportionality_passed:
        warnings.append(
            "BLOCKED: Isolated minor traffic infraction does not meet statutory serious-crime or "
            "threat-to-life thresholds for historic/live location production."
        )

    packet_hash = hashlib.sha256(
        f"{case_ref}|{jur}|{urg}|{proportionality_passed}|{datetime.now(UTC).date().isoformat()}".encode()
    ).hexdigest()

    return {
        "packet_sha256": packet_hash,
        "case_ref": case_ref,
        "jurisdiction": jur,
        "force": "An Garda Síochána" if jur == "IE" else "PSNI",
        "offence_summary": offence_summary,
        "urgency": urg,
        "proportionality_passed": proportionality_passed,
        "ready_for_spoc_or_tlu_review": proportionality_passed,
        "known_identifiers": ids,
        "platform_reality_advisories": platform_reality_advisories,
        "statutory_routing_chain": routing_chain,
        "compliance_window": compliance_window,
        "ukic_nca_liaison_guidance": ukic_nca_liaison,
        "warnings": warnings,
        "auto_submitted": False,
        "human_review_required": True,
        "clearance_scope": "RESTRICTED",
    }


__all__ = ["build_low_barrier_location_and_mast_request"]
