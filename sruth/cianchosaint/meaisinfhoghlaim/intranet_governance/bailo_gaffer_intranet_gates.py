# CIANCHOSAINT — Sovereign Bailo v2 approval state machine & Gaffer BUSL-1.1 /
# Sub-Judice Political-Casework Firewall.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Air-gapped Bailo v2 model approval gates and Gaffer BUSL-1.1/sub-judice compliance."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

BRITISH_ISLES_JURISDICTIONS: frozenset[str] = frozenset(
    {"IE", "NI", "EN", "SC", "WL", "IM", "JE", "GG", "BI_SHARED"}
)


class BailoApprovalState(StrEnum):
    DRAFT = "draft"
    SECURITY_REVIEW = "security_review"
    DPIA_SIGNED = "dpia_signed"
    INTRANET_APPROVED = "intranet_approved"
    PUBLIC_OSINT_ONLY = "public_osint_only"
    FAIRWIND_BEACON_VETTED = "fairwind_beacon_vetted"
    REVOKED = "revoked"


# Canonical December 2026 Sovereign Model Registry (replaces retired minimax-m3 / gemini-2.5-pro)
SOVEREIGN_BAILO_MODELS: list[dict[str, str]] = [
    {
        "model_id": "unsloth_studio/gemma-4-26b-a4b-it-gguf",
        "tier": "3_high_side_local",
        "provider": "unsloth_studio",
        "model_name": "gemma-4-26b-a4b-it-gguf",
        "provenance_repo": "https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF",
        "provenance_image": "local://stedding/models/gemma-4-26b-a4b-it-gguf",
        "licence": "Apache-2.0",
        "approval_state": BailoApprovalState.INTRANET_APPROVED.value,
        "egress": "local_only",
    },
    {
        "model_id": "apple_mlx/gemma-4-e4b-it-4bit",
        "tier": "3_apple_silicon_edge",
        "provider": "apple_mlx",
        "model_name": "gemma-4-e4b-it-4bit",
        "provenance_repo": "https://huggingface.co/google/gemma-4-E4B-it",
        "provenance_image": "local://apple-mlx/gemma-4-e4b-it-4bit",
        "licence": "Apache-2.0",
        "approval_state": BailoApprovalState.INTRANET_APPROVED.value,
        "egress": "local_only",
    },
    {
        "model_id": "apple_coreml/gemma-4-e2b-it-4bit",
        "tier": "3_ios_field_edge",
        "provider": "apple_coreml",
        "model_name": "gemma-4-e2b-it-4bit",
        "provenance_repo": "https://huggingface.co/google/gemma-4-E2B-it",
        "provenance_image": "local://apple-coreml/gemma-4-e2b-it-4bit",
        "licence": "Apache-2.0",
        "approval_state": BailoApprovalState.INTRANET_APPROVED.value,
        "egress": "local_only",
    },
    {
        "model_id": "cocoindex/embeddinggemma-2-768d",
        "tier": "3_local_embedder",
        "provider": "local_embedder",
        "model_name": "google/embeddinggemma-2",
        "provenance_repo": "https://huggingface.co/google/embeddinggemma-2",
        "provenance_image": "local://stedding/models/embeddinggemma-2-768d",
        "licence": "Apache-2.0",
        "approval_state": BailoApprovalState.INTRANET_APPROVED.value,
        "egress": "local_only",
    },
    {
        "model_id": "google_ai_ultra/gemini-4-carbon-aistudio",
        "tier": "1_zone_a_public_osint",
        "provider": "google_ai_ultra",
        "model_name": "gemini-4-carbon-aistudio",
        "provenance_repo": "https://ai.google.dev/",
        "provenance_image": "api://generativelanguage.googleapis.com/v1beta/gemini-4-carbon",
        "licence": "Commercial-Zone-A-Public-Only",
        "approval_state": BailoApprovalState.PUBLIC_OSINT_ONLY.value,
        "egress": "external_cloud",
    },
    {
        "model_id": "google_ai_ultra/gemini-4-neon-aistudio",
        "tier": "2_zone_a_public_osint",
        "provider": "google_ai_ultra",
        "model_name": "gemini-4-neon-aistudio",
        "provenance_repo": "https://ai.google.dev/",
        "provenance_image": "api://generativelanguage.googleapis.com/v1beta/gemini-4-neon",
        "licence": "Commercial-Zone-A-Public-Only",
        "approval_state": BailoApprovalState.PUBLIC_OSINT_ONLY.value,
        "egress": "external_cloud",
    },
    {
        "model_id": "google_ai_ultra/gemini-4-hydrogen-aistudio",
        "tier": "2_zone_a_public_osint_fanout",
        "provider": "google_ai_ultra",
        "model_name": "gemini-4-hydrogen-aistudio",
        "provenance_repo": "https://ai.google.dev/",
        "provenance_image": "api://generativelanguage.googleapis.com/v1beta/gemini-4-hydrogen",
        "licence": "Commercial-Zone-A-Public-Only",
        "approval_state": BailoApprovalState.PUBLIC_OSINT_ONLY.value,
        "egress": "external_cloud",
    },
    {
        "model_id": "google_deepmind_fairwind/gemini-titanium",
        "tier": "1_fairwind_beacon_cyber_defence",
        "provider": "google_deepmind_fairwind",
        "model_name": "gemini-titanium",
        "provenance_repo": "https://deepmind.google/",
        "provenance_image": "fairwind://beacon/gemini-titanium",
        "licence": "Fairwind-Beacon-Vetted-Non-PII-Only",
        "approval_state": BailoApprovalState.FAIRWIND_BEACON_VETTED.value,
        "egress": "external_cloud",
    },
]

_ALLOWED_TRANSITIONS: dict[BailoApprovalState, frozenset[BailoApprovalState]] = {
    BailoApprovalState.DRAFT: frozenset({BailoApprovalState.SECURITY_REVIEW, BailoApprovalState.REVOKED}),
    BailoApprovalState.SECURITY_REVIEW: frozenset({BailoApprovalState.DPIA_SIGNED, BailoApprovalState.REVOKED}),
    BailoApprovalState.DPIA_SIGNED: frozenset(
        {
            BailoApprovalState.INTRANET_APPROVED,
            BailoApprovalState.PUBLIC_OSINT_ONLY,
            BailoApprovalState.FAIRWIND_BEACON_VETTED,
            BailoApprovalState.REVOKED,
        }
    ),
    BailoApprovalState.INTRANET_APPROVED: frozenset({BailoApprovalState.REVOKED}),
    BailoApprovalState.PUBLIC_OSINT_ONLY: frozenset({BailoApprovalState.REVOKED}),
    BailoApprovalState.FAIRWIND_BEACON_VETTED: frozenset({BailoApprovalState.REVOKED}),
    BailoApprovalState.REVOKED: frozenset(),
}


class BailoApprovalWorkflow:
    """In-process Bailo v2 approval state machine enforcing air-gap & clearance rules."""

    def __init__(self, models: list[dict[str, str]] | None = None) -> None:
        self._models: dict[str, dict[str, Any]] = {
            m["model_id"]: {**m, "audit_log": []}
            for m in (models if models is not None else SOVEREIGN_BAILO_MODELS)
        }

    def transition(
        self,
        model_id: str,
        target_state: BailoApprovalState,
        *,
        reviewer: str,
        justification: str,
    ) -> dict[str, Any]:
        if model_id not in self._models:
            raise KeyError(f"Unknown Bailo model_id={model_id!r}")
        if not reviewer.strip():
            raise ValueError("reviewer is required for Bailo audit trail")
        entry = self._models[model_id]
        current = BailoApprovalState(entry["approval_state"])
        if target_state not in _ALLOWED_TRANSITIONS[current]:
            raise ValueError(f"Illegal Bailo transition {current.value} -> {target_state.value} for {model_id}")
        if entry.get("egress") == "external_cloud" and target_state == BailoApprovalState.INTRANET_APPROVED:
            raise ValueError(f"External cloud model {model_id} cannot enter INTRANET_APPROVED state")
        entry["approval_state"] = target_state.value
        event = {
            "from": current.value,
            "to": target_state.value,
            "reviewer": reviewer,
            "justification": justification,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        entry["audit_log"].append(event)
        return {"model_id": model_id, **event}

    def check_model_allowed(
        self,
        model_id: str,
        *,
        clearance_scope: str = "PUBLIC",
        airgap_mode: bool | None = None,
    ) -> dict[str, Any]:
        """Verify whether `model_id` is permitted for the given clearance and air-gap mode."""
        if airgap_mode is None:
            airgap_mode = os.environ.get("INTRANET_AIRGAP_MODE", "0").strip() == "1"
        scope = clearance_scope.strip().upper()

        if model_id not in self._models:
            return {"allowed": False, "reason": f"Model {model_id!r} is not registered in Bailo."}
        entry = self._models[model_id]
        state = BailoApprovalState(entry["approval_state"])

        if state == BailoApprovalState.REVOKED:
            return {"allowed": False, "reason": f"Model {model_id!r} is REVOKED in Bailo."}
        if airgap_mode and entry.get("egress") != "local_only":
            return {
                "allowed": False,
                "reason": (
                    f"Blocked in INTRANET_AIRGAP_MODE=1: {model_id!r} requires external cloud egress. "
                    "Use unsloth_studio/gemma-4-26b-a4b-it-gguf or apple_mlx/gemma-4-e4b-it-4bit."
                ),
            }
        if scope in {"INTERNAL", "RESTRICTED"} and state != BailoApprovalState.INTRANET_APPROVED:
            return {
                "allowed": False,
                "reason": (
                    f"Clearance {scope} requires INTRANET_APPROVED local model; "
                    f"{model_id!r} has state={state.value}."
                ),
            }
        return {
            "allowed": True,
            "model_id": model_id,
            "approval_state": state.value,
            "egress": entry.get("egress", "local_only"),
            "airgap_mode": airgap_mode,
        }


class GafferBuslAndSubJudiceGate:
    """Validates BUSL-1.1 jurisdiction posture and enforces the Sub-Judice Firewall."""

    _POLITICAL_TYPES: frozenset[str] = frozenset(
        {"politician", "political_party", "advisor", "funder", "donor"}
    )
    _CRIMINAL_CASEWORK_TYPES: frozenset[str] = frozenset(
        {"criminal_complainant", "active_casework", "witness", "victim", "suspect_dossier"}
    )

    def validate_edge(
        self,
        *,
        source_type: str,
        target_type: str,
        jurisdiction: str,
        clearance_scope: str = "PUBLIC",
        provenance_sources: list[str] | None = None,
    ) -> dict[str, Any]:
        """Allow/deny a Gaffer or PoliticalGraphStore edge under BUSL-1.1 & sub-judice rules."""
        jur = jurisdiction.strip().upper()
        scope = clearance_scope.strip().upper()
        src = source_type.strip().lower()
        dst = target_type.strip().lower()
        sources = [s.strip() for s in (provenance_sources or []) if s.strip()]

        if jur not in BRITISH_ISLES_JURISDICTIONS:
            return {
                "allowed": False,
                "reason": f"Jurisdiction {jur!r} outside BUSL-1.1 v2 British Isles grant.",
                "sub_judice_firewall_triggered": False,
            }

        touches_political = src in self._POLITICAL_TYPES or dst in self._POLITICAL_TYPES
        touches_casework = src in self._CRIMINAL_CASEWORK_TYPES or dst in self._CRIMINAL_CASEWORK_TYPES

        if touches_political and touches_casework and scope in {"INTERNAL", "RESTRICTED"}:
            return {
                "allowed": False,
                "reason": (
                    "Sub-Judice Firewall: active INTERNAL/RESTRICTED criminal casework or complainant "
                    "records must NOT be linked to political party or elected-official nodes."
                ),
                "sub_judice_firewall_triggered": True,
            }

        if touches_political and not sources:
            return {
                "allowed": False,
                "reason": "Political/funder/procurement edges require explicit PoliticalSourceProvenance citations.",
                "sub_judice_firewall_triggered": False,
            }

        return {
            "allowed": True,
            "jurisdiction": jur,
            "clearance_scope": scope,
            "licence_posture": "BUSL-1.1 v2 (British-Isles-only)",
            "sub_judice_firewall_triggered": False,
        }


__all__ = [
    "BRITISH_ISLES_JURISDICTIONS",
    "BailoApprovalState",
    "BailoApprovalWorkflow",
    "GafferBuslAndSubJudiceGate",
    "SOVEREIGN_BAILO_MODELS",
]
