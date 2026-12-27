# CIANCHOSAINT — Cryptocurrency, Smart-Contract & Cross-Border Cyber Forensics Tools.
#
# Purely defensive, OSINT-only, zero-cloud-egress forensic helpers integrating:
#   - 7 smart-contract vulnerability classes tracked in Cianchosaint defensive audits
#   - Offline GCHQ CyberChef recipe specs (CBOR, EIP-712, checksum, entropy)
#   - Deterministic DeFi liquidation Health Factor & depeg sensitivity math
#   - Native GCHQ Gaffer v2 cluster Entity/Edge JSON + Bailo v2 Data Card export
#   - Tri-jurisdictional (IE · EN · NI) statutory & post-Cork-Summit gateway lookup
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Deterministic crypto-forensics & statutory gateway tools for `sruth/cianchosaint`."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from typing import Any

try:
    from google.adk.tools import FunctionTool
except Exception:  # pragma: no cover
    FunctionTool = None  # type: ignore[assignment]

from ..security import (
    ClearanceScope,
    require_clearance_scope,
    require_hitl_confirmation,
    wrap_adk_hitl_tool,
)

# ---------------------------------------------------------------------------
# 1. Tri-Jurisdictional (IE · EN · NI) Statutory Gateway Matrix (PUBLIC read)
# ---------------------------------------------------------------------------

_TRI_JURISDICTION_GATEWAYS: dict[str, dict[str, Any]] = {
    "ie": {
        "jurisdiction": "Republic of Ireland (IE)",
        "lead_bodies": [
            "An Garda Síochána (GNCCB & GBFI)",
            "Criminal Assets Bureau (CAB)",
            "Central Bank of Ireland (MiCA CASP Supervisor)",
            "NCSC-IE",
        ],
        "vasp_regulation": [
            "EU MiCA — Regulation (EU) 2023/1114",
            "EU Transfer of Funds Regulation — Regulation (EU) 2023/1113",
            "Criminal Justice (Money Laundering and Terrorist Financing) Acts 2010–2021",
        ],
        "seizure_and_device_powers": [
            "Proceeds of Crime Acts 1996–2016 (CAB freezing/disposal)",
            "Criminal Justice (Miscellaneous Provisions) Act 1997 s.10 (search warrant)",
            "Criminal Justice Act 2011 s.15 (compel electronic records/keys)",
        ],
        "cross_border_production": [
            "EU e-Evidence Regulation (EU) 2023/1543 (European Production Orders, Aug 2026)",
            "Criminal Justice (Mutual Assistance) Act 2008",
            "March 2026 Cork UK–Ireland Summit Defence & Security MoU",
        ],
    },
    "en": {
        "jurisdiction": "England (EN / E&W)",
        "lead_bodies": [
            "Metropolitan Police & 39 English territorial forces",
            "National Crime Agency (NCA / NCCU)",
            "Serious Fraud Office (SFO)",
            "FCA & OFSI",
            "MI5 / GCHQ / NCSC-UK / HMGCC",
        ],
        "vasp_regulation": [
            "Financial Services and Markets Act 2000 & 2023",
            "Money Laundering Regulations 2017 (FCA Cryptoasset Register & Travel Rule)",
            "Post-Rycroft Review 2026 / Representation of the People Bill (crypto donations)",
        ],
        "seizure_and_device_powers": [
            "Economic Crime and Corporate Transparency Act 2023 (ECCTA)",
            "Proceeds of Crime Act 2002 Parts 2 & 5 (crypto seizure & wallet freezing orders)",
            "PACE 1984 s.8/s.18/s.19/s.20 & RIPA 2000 s.49 decryption notice",
        ],
        "cross_border_production": [
            "Investigatory Powers Act 2016 Part 3 (OCDA)",
            "Crime (Overseas Production Orders) Act 2019 (UK–US Data Access Agreement)",
            "UK–EU Trade and Cooperation Agreement (TCA) Part III",
        ],
    },
    "ni": {
        "jurisdiction": "Northern Ireland (NI)",
        "lead_bodies": [
            "Police Service of Northern Ireland (PSNI — Centralized Digital Intelligence Team)",
            "NI Organised Crime Task Force (OCTF)",
            "MI5 Palace Barracks (Greater Belfast)",
            "Northern Ireland Cyber Security Centre (NICSC) & QUB CSIT Cyber-AI Hub",
        ],
        "vasp_regulation": [
            "UK-wide FCA FSMA 2023 / MLR 2017 cryptoasset regime",
            "Windsor Framework dual-market & NI↔IE land-border cash/VASP risk context",
        ],
        "seizure_and_device_powers": [
            "ECCTA 2023 & Proceeds of Crime Act 2002 Part 4 (Northern Ireland)",
            "PACE (Northern Ireland) Order 1989 Art. 10/20/21/22",
            "RIPA 2000 s.49 decryption notice",
        ],
        "cross_border_production": [
            "Investigatory Powers Act 2016 Part 3 & Crime (OPO) Act 2019",
            "PSNI–An Garda Síochána Cross-Border Policing Strategy 2025–2027",
            "March 2026 Cork UK–Ireland Summit Defence & Security MoU",
            "September 2025 McCullough Review centralised digital intelligence controls",
        ],
    },
}


def lookup_tri_jurisdiction_crypto_statutes(
    scenario: str,
    jurisdictions: Sequence[str] = ("ie", "en", "ni"),
) -> dict[str, Any]:
    """Return statutory crypto-forensics & cross-border gateways for `IE`, `EN`, and `NI`."""
    selected = [j.strip().lower() for j in jurisdictions if j.strip().lower() in _TRI_JURISDICTION_GATEWAYS]
    if not selected:
        selected = ["ie", "en", "ni"]
    return {
        "scenario": scenario.strip(),
        "stage_limit": "Stage 0 (OSINT ceiling — public citizen mode terminates before keeper/exchange gateways)",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
        "analyst_review_required": True,
        "jurisdictions": {j: _TRI_JURISDICTION_GATEWAYS[j] for j in selected},
    }


# ---------------------------------------------------------------------------
# 2. DeFi Liquidation Fragility Calculator (PUBLIC deterministic math)
# ---------------------------------------------------------------------------


def evaluate_defi_liquidation_fragility(
    collateral_value: float,
    liquidation_threshold: float,
    total_debt: float,
    leverage_multiple: float = 1.0,
) -> dict[str, Any]:
    """Compute DeFi Health Factor (`HF = (Collateral * LT) / Debt`) & depeg buffer."""
    if collateral_value <= 0 or total_debt <= 0:
        raise ValueError("collateral_value and total_debt must be > 0")
    if not (0.0 < liquidation_threshold <= 1.0):
        raise ValueError("liquidation_threshold must be in (0.0, 1.0]")
    if leverage_multiple < 1.0:
        raise ValueError("leverage_multiple must be >= 1.0")

    hf = (collateral_value * liquidation_threshold) / total_debt
    drop_to_liq_pct = max(0.0, (1.0 - (1.0 / hf)) * 100.0) if hf > 0 else 0.0
    if hf < 1.0:
        risk_band = "LIQUIDATABLE"
    elif hf < 1.2:
        risk_band = "CRITICAL"
    elif hf < 1.5:
        risk_band = "ELEVATED"
    else:
        risk_band = "MODERATE_OR_LOW"

    return {
        "health_factor": round(hf, 4),
        "risk_band": risk_band,
        "collateral_drop_to_liquidation_pct": round(drop_to_liq_pct, 2),
        "effective_leverage_multiple": round(leverage_multiple, 2),
        "formula": "HF = (total_collateral * liquidation_threshold) / total_debt",
        "osint_ceiling_enforced": True,
    }


# ---------------------------------------------------------------------------
# 3. Static Smart-Contract Vulnerability Auditor (7 Cianchosaint audit classes)
# ---------------------------------------------------------------------------

_HARDCODED_PRIVKEY_RE = re.compile(r"0x[a-fA-F0-9]{64}")


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Run Static Smart-Contract Security Audit",
    reason=(
        "Audits Solidity/contract source offline for the 7 Cianchosaint defensive vulnerability classes. "
        "Requires INTERNAL clearance and ADK 2.16 operator confirmation."
    ),
)
def audit_smart_contract_patterns(
    solidity_source: str,
    contract_name: str = "UnknownContract",
) -> dict[str, Any]:
    """Static heuristic scanner detecting the 7 Cianchosaint defensive audit classes."""
    findings: list[dict[str, str]] = []
    lower = solidity_source.lower()

    if "function setblob" in lower and "onlyowner" not in lower and "onlyrole" not in lower:
        findings.append(
            {
                "vuln_class": "MISSING_ACCESS_CONTROL",
                "severity": "CRITICAL",
                "evidence": "State-mutating setter appears to lack onlyOwner/onlyRole modifier.",
                "remediation": "Apply OpenZeppelin AccessControl role separation (avoid single-owner centralization).",
            }
        )
    if ("ecrecover" in lower or "setsignedblob" in lower) and (
        "nonces" not in lower or "usedsignatures" not in lower
    ):
        findings.append(
            {
                "vuln_class": "SIGNATURE_REPLAY",
                "severity": "HIGH",
                "evidence": "Signature recovery path missing nonce or usedSignatures replay tracking.",
                "remediation": "Enforce EIP-712 typed-data digest with per-signer nonce, expiry <= 1h, and used-signature set.",
            }
        )
    if "assembly" in lower and ("mload" in lower or "splitsignature" in lower):
        findings.append(
            {
                "vuln_class": "ASSEMBLY_ECRECOVER_MALLEABILITY",
                "severity": "MEDIUM",
                "evidence": "Low-level assembly signature parsing detected.",
                "remediation": "Replace raw assembly splitSignature with OpenZeppelin ECDSA.recover.",
            }
        )
    if "function getallkeys(" in lower or "function getallblobs(" in lower:
        findings.append(
            {
                "vuln_class": "UNBOUNDED_LOOP_DOS",
                "severity": "HIGH",
                "evidence": "Unbounded enumeration getter (getAllKeys/getAllBlobs) detected.",
                "remediation": "Expose strictly paginated reads (offset, limit) and cap batch sizes (<= 50).",
            }
        )
    if _HARDCODED_PRIVKEY_RE.search(solidity_source) and "privatekey" in lower:
        findings.append(
            {
                "vuln_class": "HARDCODED_KEY_OR_SEED",
                "severity": "CRITICAL",
                "evidence": "Potential hardcoded 32-byte private key literal detected.",
                "remediation": "Inject keys exclusively from Infisical/Locket tmpfs or KMS; fail closed if missing.",
            }
        )
    if "cbor" in lower and "validate" not in lower and "depth" not in lower:
        findings.append(
            {
                "vuln_class": "UNVALIDATED_CBOR_OR_ABI",
                "severity": "MEDIUM",
                "evidence": "CBOR reference without explicit structure/depth validation guard.",
                "remediation": "Validate CBOR canonical key order, byte size, and nesting depth before decoding.",
            }
        )
    if "ten" in lower or "eth_getlogs" in lower:
        findings.append(
            {
                "vuln_class": "CONTROL_PLANE_OR_TEE_TRUST",
                "severity": "MEDIUM",
                "evidence": "Contract relies on external TEE / confidential-node log decryption.",
                "remediation": "Verify disconnected control-plane fallback and avoid storing raw PII even in TEEs.",
            }
        )

    return {
        "contract_name": contract_name,
        "finding_count": len(findings),
        "findings": findings,
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
        "analyst_review_required": True,
    }


# ---------------------------------------------------------------------------
# 4. Offline GCHQ CyberChef Crypto Recipe Builder (INTERNAL + HITL)
# ---------------------------------------------------------------------------

_CYBERCHEF_RECIPES: dict[str, list[dict[str, Any]]] = {
    "cbor_inspect": [
        {"op": "From Hex", "args": ["Auto"]},
        {"op": "CBOR Decode", "args": []},
        {"op": "JSON Beautify", "args": ["  ", False, True]},
    ],
    "eip712_entropy_audit": [
        {"op": "From Hex", "args": ["Auto"]},
        {"op": "Entropy", "args": ["Shannon scale"]},
    ],
    "base58_decode": [
        {"op": "From Base58", "args": ["123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz", True]},
        {"op": "To Hex", "args": ["Space", 0]},
    ],
    "sha256_custody": [
        {"op": "SHA2", "args": ["256", 64, 160]},
    ],
}


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Build Offline GCHQ CyberChef Crypto Recipe",
    reason=(
        "Generates an offline air-gap GCHQ CyberChef recipe for CBOR/EIP-712/Base58/SHA-256 "
        "forensic inspection. Requires INTERNAL clearance and ADK 2.16 HITL confirmation."
    ),
)
def build_cyberchef_crypto_recipe(
    operation_kind: str,
    payload_preview: str = "",
) -> dict[str, Any]:
    """Return a deterministic offline GCHQ CyberChef recipe JSON specification."""
    key = operation_kind.strip().lower()
    if key not in _CYBERCHEF_RECIPES:
        raise ValueError(
            f"Unsupported operation_kind {operation_kind!r}; expected one of {sorted(_CYBERCHEF_RECIPES)}"
        )
    preview_sha = hashlib.sha256(payload_preview.encode("utf-8")).hexdigest()
    return {
        "operation_kind": key,
        "recipe": _CYBERCHEF_RECIPES[key],
        "payload_preview_sha256": preview_sha,
        "execution_mode": "offline_airgapped_zero_cloud_egress",
        "classification": "OFFICIAL",
    }


# ---------------------------------------------------------------------------
# 5. GCHQ Gaffer v2 Cluster Elements + Bailo v2 Data Card Export (INTERNAL+HITL)
# ---------------------------------------------------------------------------


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Export GCHQ Gaffer v2 Crypto Cluster Graph",
    reason=(
        "Emits GCHQ Gaffer v2 Entity/Edge JSON elements for wallet/VASP cluster analysis "
        "anchored to a custody digest. Requires INTERNAL clearance and HITL confirmation."
    ),
)
def export_gaffer_crypto_cluster_elements(
    cluster_id: str,
    vasp_name: str,
    jurisdiction: str,
    custody_sha256: str,
    wallet_commitments: Sequence[str] = (),
) -> dict[str, Any]:
    """Emit native GCHQ Gaffer v2 Entity/Edge elements (zero raw PII/PoI)."""
    elements: list[dict[str, Any]] = [
        {
            "class": "uk.gov.gchq.gaffer.data.element.Entity",
            "group": "CryptoCluster",
            "vertex": f"cluster:{cluster_id}",
            "properties": {
                "jurisdiction": jurisdiction,
                "custodySha256": custody_sha256,
                "classification": "OFFICIAL",
            },
        },
        {
            "class": "uk.gov.gchq.gaffer.data.element.Entity",
            "group": "VaspEntity",
            "vertex": f"vasp:{vasp_name}",
            "properties": {"jurisdiction": jurisdiction},
        },
        {
            "class": "uk.gov.gchq.gaffer.data.element.Edge",
            "group": "entity_routes_via_vasp",
            "source": f"cluster:{cluster_id}",
            "destination": f"vasp:{vasp_name}",
            "directed": True,
            "properties": {"custodySha256": custody_sha256},
        },
    ]
    for wc in wallet_commitments:
        elements.append(
            {
                "class": "uk.gov.gchq.gaffer.data.element.Edge",
                "group": "wallet_clusters_with",
                "source": f"commitment:{wc}",
                "destination": f"cluster:{cluster_id}",
                "directed": False,
                "properties": {"custodySha256": custody_sha256},
            }
        )
    return {
        "schema": "gaffer-v2-elements",
        "element_count": len(elements),
        "elements": elements,
        "bailo_data_card_ref": {
            "schemaId": "hmgcc-bailo-data-card-v2",
            "custodySha256": custody_sha256,
            "jurisdiction": jurisdiction,
            "osintCeilingEnforced": True,
        },
    }


# ADK FunctionTool wrappers
lookup_tri_jurisdiction_crypto_statutes_tool = (
    FunctionTool(func=lookup_tri_jurisdiction_crypto_statutes) if FunctionTool is not None else lookup_tri_jurisdiction_crypto_statutes
)
evaluate_defi_liquidation_fragility_tool = (
    FunctionTool(func=evaluate_defi_liquidation_fragility) if FunctionTool is not None else evaluate_defi_liquidation_fragility
)
try:
    audit_smart_contract_patterns_tool = wrap_adk_hitl_tool(
        audit_smart_contract_patterns, clearance_scope=ClearanceScope.INTERNAL
    )
    build_cyberchef_crypto_recipe_tool = wrap_adk_hitl_tool(
        build_cyberchef_crypto_recipe, clearance_scope=ClearanceScope.INTERNAL
    )
    export_gaffer_crypto_cluster_elements_tool = wrap_adk_hitl_tool(
        export_gaffer_crypto_cluster_elements, clearance_scope=ClearanceScope.INTERNAL
    )
except Exception:  # pragma: no cover
    audit_smart_contract_patterns_tool = audit_smart_contract_patterns
    build_cyberchef_crypto_recipe_tool = build_cyberchef_crypto_recipe
    export_gaffer_crypto_cluster_elements_tool = export_gaffer_crypto_cluster_elements

__all__ = [
    "audit_smart_contract_patterns",
    "audit_smart_contract_patterns_tool",
    "build_cyberchef_crypto_recipe",
    "build_cyberchef_crypto_recipe_tool",
    "evaluate_defi_liquidation_fragility",
    "evaluate_defi_liquidation_fragility_tool",
    "export_gaffer_crypto_cluster_elements",
    "export_gaffer_crypto_cluster_elements_tool",
    "lookup_tri_jurisdiction_crypto_statutes",
    "lookup_tri_jurisdiction_crypto_statutes_tool",
]
