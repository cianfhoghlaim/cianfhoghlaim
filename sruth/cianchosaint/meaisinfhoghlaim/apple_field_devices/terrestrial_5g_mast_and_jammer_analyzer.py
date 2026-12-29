"""Offline Terrestrial 5G/LTE Mast Interference, SMS Blaster & GNSS-Jammer Analyzer.

Detects physical-layer and signalling anomalies observed in 2025-2026 UK DCPCU/Ofcom/NCSC
vehicle-mounted fake base-station prosecutions and ComReg (IE) spectrum enforcement:
  1. SUCI_BIDDING_DOWN_TO_2G_GSM (forced 5G NR / 4G LTE -> unauthenticated 2G GSM downgrade)
  2. UNLICENSED_ARFCN_PCI_OR_TAC_SPOOF (rogue MCC/MNC/TAC/PCI or RSSI vs Timing-Advance mismatch)
  3. TERRESTRIAL_WIDEBAND_5G_AND_GNSS_JAMMING (simultaneous GNSS C/N0 + 5G SINR collapse)

Strictly offline/local (zero cloud egress).

Licence: BUSL-1.1-v2-cianchosaint (per sruth/cianchosaint/LICENSE.md)
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

APPROVED_BRITISH_ISLES_MCCS: frozenset[str] = frozenset({"272", "234", "235"})


def analyze_terrestrial_5g_mast_and_jamming(
    observations: Sequence[dict[str, Any]],
    *,
    expected_mccs: Sequence[str] = ("272", "234", "235"),
    allowed_tacs: Sequence[int] = (),
) -> dict[str, Any]:
    """Evaluate offline baseband/SDR scanner observations for fake base stations & jammers."""
    if not observations:
        raise ValueError("observations must be non-empty")

    findings: list[dict[str, Any]] = []
    mcc_set = {str(m).strip() for m in expected_mccs}
    tac_set = {int(t) for t in allowed_tacs}

    for idx, obs in enumerate(observations):
        downgraded_2g = bool(obs.get("downgraded_to_2g_gsm", False))
        imsi_req = bool(obs.get("imsi_identity_request_seen", False))
        smishing_burst = bool(obs.get("unsolicited_smishing_burst", False))
        mcc = str(obs.get("mcc", "")).strip()
        tac = obs.get("tac")
        rssi_dbm = obs.get("rssi_dbm")
        timing_advance = obs.get("timing_advance_steps")
        gnss_cn0 = obs.get("gnss_cn0_dbhz")
        nr_sinr = obs.get("nr_5g_sinr_db")
        noise_floor = obs.get("rf_noise_floor_dbm")

        if downgraded_2g and (imsi_req or smishing_burst):
            findings.append(
                {
                    "observation_index": idx,
                    "code": "SUCI_BIDDING_DOWN_TO_2G_GSM",
                    "severity": "CRITICAL",
                    "detail": (
                        "Forced 5G NR / 4G LTE downgrade to unauthenticated 2G GSM with "
                        "IMSI capture or smishing burst (car-boot SMS blaster signature)."
                    ),
                }
            )

        if mcc and mcc not in mcc_set:
            findings.append(
                {
                    "observation_index": idx,
                    "code": "UNLICENSED_MCC_BROADCAST",
                    "severity": "HIGH",
                    "detail": f"Unexpected MCC={mcc!r} outside authorized British Isles set {sorted(mcc_set)}.",
                }
            )

        if tac_set and tac is not None and int(tac) not in tac_set:
            findings.append(
                {
                    "observation_index": idx,
                    "code": "UNLICENSED_ARFCN_PCI_OR_TAC_SPOOF",
                    "severity": "HIGH",
                    "detail": f"Tracking Area Code TAC={tac} absent from registered operator mast baseline.",
                }
            )

        if rssi_dbm is not None and timing_advance is not None:
            if float(rssi_dbm) > -50.0 and int(timing_advance) > 15:
                findings.append(
                    {
                        "observation_index": idx,
                        "code": "UNLICENSED_ARFCN_PCI_OR_TAC_SPOOF",
                        "severity": "CRITICAL",
                        "detail": (
                            f"Physical contradiction: extreme proximity RSSI={rssi_dbm} dBm "
                            f"with distant Timing Advance={timing_advance} steps."
                        ),
                    }
                )

        if (
            gnss_cn0 is not None
            and nr_sinr is not None
            and float(gnss_cn0) < 18.0
            and float(nr_sinr) < -5.0
        ) or (noise_floor is not None and float(noise_floor) > -80.0):
            findings.append(
                {
                    "observation_index": idx,
                    "code": "TERRESTRIAL_WIDEBAND_5G_AND_GNSS_JAMMING",
                    "severity": "CRITICAL",
                    "detail": (
                        f"RF jamming signature detected (GNSS C/N0={gnss_cn0} dB-Hz, "
                        f"5G SINR={nr_sinr} dB, noise floor={noise_floor} dBm)."
                    ),
                }
            )

    codes = sorted({f["code"] for f in findings})
    risk_level = (
        "CRITICAL"
        if any(f["severity"] == "CRITICAL" for f in findings)
        else "HIGH"
        if any(f["severity"] == "HIGH" for f in findings)
        else "LOW"
    )
    return {
        "observation_count": len(observations),
        "risk_level": risk_level,
        "finding_codes": codes,
        "findings": findings,
        "escalation_authorities": [
            "ComReg (IE — Wireless Telegraphy & Spectrum Interference)",
            "Ofcom / NCSC / DCPCU (UK & NI — Wireless Telegraphy & Fraud Acts)",
        ],
        "offline_local_analysis": True,
        "human_review_required": True,
    }


__all__ = ["APPROVED_BRITISH_ISLES_MCCS", "analyze_terrestrial_5g_mast_and_jamming"]
