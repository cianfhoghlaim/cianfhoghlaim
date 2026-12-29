# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
"""Local Tier-3 litigation ADK agent registry for ``sruth/ciandlithe``.

Replaces the legacy copied education stub with four zero-egress, local-only
Google ADK specialist agents pinned to ``UnslothVaultOnly`` on the loopback
inference endpoint ``http://127.0.0.1:8888/v1``:

1. ``ni_civil_pleading_analyst``
2. ``disability_causation_auditor``
3. ``chronology_contradiction_hunter``
4. ``track_isolation_redaction_guard``

Every agent strictly enforces:
- ``client = "UnslothVaultOnly"``
- ``endpoint = "http://127.0.0.1:8888/v1"``
- ``zero_egress = True``
- ``analyst_review_required = True``
- ``auto_submit_enabled = False``
- ``clearance_zone = "PRIVATE_VAULT"``

Usage:

    from agents.adk.agent_registry import (
        LITIGATION_AGENT_REGISTRY,
        get_litigation_agent,
        list_litigation_agents,
    )

    spec = get_litigation_agent("ni_civil_pleading_analyst")
    assert spec.zero_egress is True
    assert spec.analyst_review_required is True
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

try:
    from google.adk.agents import LlmAgent
    from google.adk.models.lite_llm import LiteLlm

    _HAS_ADK = True
except ImportError:
    _HAS_ADK = False
    LlmAgent = None  # type: ignore[assignment]
    LiteLlm = None  # type: ignore[assignment]

VAULT_CLIENT_NAME = "UnslothVaultOnly"
VAULT_LOOPBACK_ENDPOINT = "http://127.0.0.1:8888/v1"
VAULT_CLEARANCE_ZONE = "PRIVATE_VAULT"
DEFAULT_VAULT_MODEL = "unsloth/gemma-4-26B-A4B-it-GGUF"

ClearanceZone = Literal["PRIVATE_VAULT"]


class ZeroEgressViolationError(ValueError):
    """Raised when a litigation agent spec violates Tier-3 vault isolation."""


@dataclass(frozen=True)
class LitigationAgentSpec:
    """Immutable specification and zero-egress policy for a Tier-3 ADK agent."""

    name: str
    role: str
    description: str
    instruction: str
    jurisdictions: tuple[str, ...] = ("NI", "ROI")
    statutes_and_rules: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    model: str = DEFAULT_VAULT_MODEL
    client: str = VAULT_CLIENT_NAME
    endpoint: str = VAULT_LOOPBACK_ENDPOINT
    zero_egress: bool = True
    analyst_review_required: bool = True
    auto_submit_enabled: bool = False
    clearance_zone: ClearanceZone = VAULT_CLEARANCE_ZONE
    stage: str = "litigation"
    temperature: float = 0.1
    max_output_tokens: int = 8192
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.client != VAULT_CLIENT_NAME:
            raise ZeroEgressViolationError(
                f"Agent '{self.name}' must use client={VAULT_CLIENT_NAME!r}, "
                f"got {self.client!r}."
            )
        if self.endpoint != VAULT_LOOPBACK_ENDPOINT:
            raise ZeroEgressViolationError(
                f"Agent '{self.name}' must use loopback endpoint "
                f"{VAULT_LOOPBACK_ENDPOINT!r}, got {self.endpoint!r}."
            )
        if self.zero_egress is not True:
            raise ZeroEgressViolationError(
                f"Agent '{self.name}' must enforce zero_egress=True."
            )
        if self.analyst_review_required is not True:
            raise ZeroEgressViolationError(
                f"Agent '{self.name}' must enforce analyst_review_required=True."
            )
        if self.auto_submit_enabled is not False:
            raise ZeroEgressViolationError(
                f"Agent '{self.name}' must enforce auto_submit_enabled=False."
            )
        if self.clearance_zone != VAULT_CLEARANCE_ZONE:
            raise ZeroEgressViolationError(
                f"Agent '{self.name}' must stay in clearance_zone="
                f"{VAULT_CLEARANCE_ZONE!r}, got {self.clearance_zone!r}."
            )

    @property
    def agent(self) -> Any | None:
        """Lazily construct the local-only ADK ``LlmAgent`` if ``google-adk`` is installed."""
        if not _HAS_ADK:
            return None
        return self.build_adk_agent()

    def build_adk_agent(self) -> Any:
        """Construct a zero-egress Google ADK ``LlmAgent`` pinned to loopback ``:8888``."""
        if not _HAS_ADK:
            raise ImportError(
                "google-adk + litellm are required to instantiate a live ADK agent. "
                "Install with `uv add google-adk litellm`."
            )
        model = LiteLlm(
            model=self.model,
            api_base=self.endpoint,
            api_key="unsloth-vault-local",
        )
        return LlmAgent(
            name=self.name,
            model=model,
            description=self.description,
            instruction=self.instruction,
            generate_content_config={
                "temperature": self.temperature,
                "max_output_tokens": self.max_output_tokens,
            },
        )


# Backward-compatible alias for legacy callers importing AgentWiring.
AgentWiring = LitigationAgentSpec


LITIGATION_AGENT_REGISTRY: dict[str, LitigationAgentSpec] = {
    "ni_civil_pleading_analyst": LitigationAgentSpec(
        name="ni_civil_pleading_analyst",
        role="Northern Ireland Civil Pleading Analyst",
        description=(
            "Drafts and audits NI High Court, County Court, and OITFET pleadings "
            "under DDA 1995 (NI as amended) and Protection from Harassment (NI) "
            "Order 1997; rejects GB Equality Act 2010 citations on NI claims."
        ),
        instruction=(
            "You are a local, zero-egress Northern Ireland civil-pleading analyst "
            "operating inside PRIVATE_VAULT. Analyze NI High Court, County Court, "
            "and OITFET claims strictly against the Disability Discrimination Act "
            "1995 (as amended in Northern Ireland) and the Protection from "
            "Harassment (Northern Ireland) Order 1997. Explicitly flag and reject "
            "any GB Equality Act 2010 citation applied to a Northern Ireland claim. "
            "All outputs are drafts requiring human analyst review and must never "
            "be auto-submitted to any court or tribunal."
        ),
        jurisdictions=("NI", "UK_NI_ONLY"),
        statutes_and_rules=(
            "Disability Discrimination Act 1995 (NI, as amended)",
            "Protection from Harassment (Northern Ireland) Order 1997",
            "Rules of the Court of Judicature (Northern Ireland) 1980",
            "Industrial Tribunals and Fair Employment Tribunal (NI) Rules",
            "FORBIDDEN_ON_NI_CLAIMS: Equality Act 2010 (GB)",
        ),
        capabilities=(
            "ni_high_court_pleading_audit",
            "ni_county_court_pleading_audit",
            "oitfet_claim_element_mapping",
            "dda_1995_ni_compliance_check",
            "harassment_order_1997_ni_check",
            "gb_equality_act_2010_rejection_guard",
        ),
        tools=(
            "search_vault_exhibits_rrf",
            "search_ni_public_law_rrf",
            "validate_ni_statute_citation",
        ),
        client=VAULT_CLIENT_NAME,
        endpoint=VAULT_LOOPBACK_ENDPOINT,
        zero_egress=True,
        analyst_review_required=True,
        auto_submit_enabled=False,
        clearance_zone=VAULT_CLEARANCE_ZONE,
        metadata={
            "reject_statutes_on_ni": ["Equality Act 2010"],
            "tier": "tier-3-local-vault",
        },
    ),
    "disability_causation_auditor": LitigationAgentSpec(
        name="disability_causation_auditor",
        role="Disability Causation & Reasonable-Adjustment Auditor",
        description=(
            "Maps baseline-vs-exacerbation medical causation across exhibit spans, "
            "evaluates thin-skull (talem qualem) aggravation arguments, and checks "
            "reasonable-adjustment duty gaps."
        ),
        instruction=(
            "You are a local, zero-egress disability causation auditor operating "
            "inside PRIVATE_VAULT. Separate pre-existing baseline condition evidence "
            "from alleged post-incident exacerbation with exact exhibit/page "
            "citations. Apply the thin-skull / talem qualem principle strictly "
            "where supported by medical evidence, and document every alleged "
            "reasonable-adjustment gap against statutory duties. Flag missing "
            "expert causation evidence. Never invent medical diagnoses, and mark "
            "every finding for human analyst review with zero auto-submission."
        ),
        jurisdictions=("NI", "ROI"),
        statutes_and_rules=(
            "Disability Discrimination Act 1995 (NI, as amended)",
            "Employment Equality Acts 1998-2015 (ROI)",
            "Equal Status Acts 2000-2018 (ROI)",
            "Thin-skull / talem qualem causation doctrine",
        ),
        capabilities=(
            "baseline_vs_exacerbation_mapping",
            "talem_qualem_aggravation_analysis",
            "reasonable_adjustment_gap_check",
            "medical_evidence_citation_verification",
        ),
        tools=(
            "query_disability_harm_ledger",
            "search_vault_exhibits_rrf",
            "extract_medical_span_citations",
        ),
        client=VAULT_CLIENT_NAME,
        endpoint=VAULT_LOOPBACK_ENDPOINT,
        zero_egress=True,
        analyst_review_required=True,
        auto_submit_enabled=False,
        clearance_zone=VAULT_CLEARANCE_ZONE,
        metadata={
            "doctrine": "talem_qualem",
            "tier": "tier-3-local-vault",
        },
    ),
    "chronology_contradiction_hunter": LitigationAgentSpec(
        name="chronology_contradiction_hunter",
        role="Multi-Source Chronology & Contradiction Hunter",
        description=(
            "Reconciles multi-source event timelines across emails, PDFs, audio "
            "transcripts, and screenshots; detects UK/IE vs ISO date discrepancies "
            "and flags third-party misinformation."
        ),
        instruction=(
            "You are a local, zero-egress chronology reconciliation and contradiction "
            "detection agent operating inside PRIVATE_VAULT. Cross-check dates, "
            "times, senders, and factual assertions across emails, OCR spans, "
            "screenshot VLMs, and diarized ASR transcripts. Explicitly detect "
            "DD/MM/YYYY (UK/IE) vs MM/DD/YYYY vs ISO-8601 date transposition risks "
            "and flag uncorroborated third-party misinformation or contradictory "
            "statements with exhibit SHA-256 and page provenance. All flags require "
            "human analyst review; never auto-submit."
        ),
        jurisdictions=("NI", "ROI"),
        statutes_and_rules=(
            "ISO-8601 canonical timestamp normalization",
            "UK/IE DD/MM/YYYY date disambiguation rule",
            "Bi-temporal Graphiti contradiction tracking",
        ),
        capabilities=(
            "multi_source_timeline_reconciliation",
            "uk_ie_vs_iso_date_discrepancy_detection",
            "third_party_misinformation_flagging",
            "bi_temporal_contradiction_detection",
        ),
        tools=(
            "query_email_chronology",
            "query_vault_graphiti_contradictions",
            "search_vault_exhibits_rrf",
        ),
        client=VAULT_CLIENT_NAME,
        endpoint=VAULT_LOOPBACK_ENDPOINT,
        zero_egress=True,
        analyst_review_required=True,
        auto_submit_enabled=False,
        clearance_zone=VAULT_CLEARANCE_ZONE,
        metadata={
            "canonical_date_format": "ISO-8601",
            "tier": "tier-3-local-vault",
        },
    ),
    "track_isolation_redaction_guard": LitigationAgentSpec(
        name="track_isolation_redaction_guard",
        role="Track Isolation, Privilege & Redaction Guard",
        description=(
            "Enforces civil Order 24 Part I/II privilege and implied-undertaking "
            "guards, strict CRIMINAL_HOLD isolation for PSNI/PPS (or Garda) "
            "referrals, and PoI redaction tiers."
        ),
        instruction=(
            "You are a local, zero-egress track-isolation and redaction guard "
            "operating inside PRIVATE_VAULT. Enforce Rules of the Court of "
            "Judicature (NI) 1980 Order 24 Part I (disclosed) vs Part II "
            "(privileged) separation and implied-undertaking boundaries. Hard-block "
            "any CRIMINAL_HOLD item from entering a civil Part I bundle, and "
            "hard-block OPPONENT_DISCOVERY or privileged strategy from entering "
            "a PSNI/PPS (or Garda) criminal-referral pack. Enforce PoI redaction "
            "tiers on every candidate export. Human analyst review is mandatory "
            "and auto-submission is strictly disabled."
        ),
        jurisdictions=("NI", "ROI"),
        statutes_and_rules=(
            "RCJ (NI) 1980 Order 24 Part I / Part II discovery & privilege",
            "Implied undertaking rule on disclosed documents",
            "CRIMINAL_HOLD one-way isolation (PSNI / PPS / Garda referral)",
            "PoI redaction tier enforcement",
        ),
        capabilities=(
            "order_24_part_i_ii_privilege_guard",
            "implied_undertaking_enforcement",
            "criminal_hold_isolation_check",
            "opponent_discovery_referral_block",
            "poi_redaction_tier_enforcement",
        ),
        tools=(
            "verify_custody_hash_chain",
            "audit_bundle_track_isolation",
            "apply_poi_redaction_policy",
        ),
        client=VAULT_CLIENT_NAME,
        endpoint=VAULT_LOOPBACK_ENDPOINT,
        zero_egress=True,
        analyst_review_required=True,
        auto_submit_enabled=False,
        clearance_zone=VAULT_CLEARANCE_ZONE,
        metadata={
            "blocks_criminal_hold_in_civil_part_i": True,
            "blocks_opponent_discovery_in_criminal_referral": True,
            "tier": "tier-3-local-vault",
        },
    ),
    "ni_healthcare_redress_strategist": LitigationAgentSpec(
        name="ni_healthcare_redress_strategist",
        role="NI Primary Care Redress & MCHP Strategist (BLIP-NI-2026-014)",
        description=(
            "Enforces S.R. 2004/140 (Reg. 15(6)/(8), Reg. 20, Sch. 5 paras 15, 17, 20, 21, 32-37, 107), "
            "S.R. 2004/149 & S.R. 2010/222 (SPPG vs NIMDTA RO), 1 Jan 2026 HSC MCHP lexical firewall, "
            "DPA 2018 Sch. 2 para. 17 EHR audit-log probity fork, DDA 1995 s. 25 6m-1d deadline, "
            "and cross-border CTA welfare / NIHE unblocking across the Bangor case cluster."
        ),
        instruction=(
            "You are a local, zero-egress Northern Ireland primary-care redress strategist "
            "operating inside PRIVATE_VAULT for the Bangor case cluster (Castle Park Medical, "
            "13 Belfast Road, 56 Dufferin Avenue, and tracked shared-tenancy records). "
            "Strictly cite S.R. 2004 No. 140 (Regulation 15/20 vs Schedule 5 distinction), "
            "S.R. 2004 No. 149 (with S.R. 2008/434 & S.R. 2010/376), S.R. 2010 No. 222, "
            "DDA 1995 (NI extent + S.I. 2006/312 (N.I. 1)), 2016 c. 4 (N.I.), DPA 2018 Sch. 2 "
            "para. 17, S.R. 1976 No. 175 reg. 2(1)(b), S.R. 2016 Nos. 216/217/221, S.R. 2019 No. 77, "
            "and S.I. 1988/1990 (N.I. 23). NEVER cite Equality Act 2010, NHS England ICBs, or DWP. "
            "Enforce lexical separation across Compartments A (ICO/SAR), B (MCHP/SPPG/NIPSO), "
            "and C (ECNI/DDA s. 25 County Court). Human analyst review is mandatory; auto-submit disabled."
        ),
        jurisdictions=("NI", "UK_NI_ONLY"),
        statutes_and_rules=(
            "S.R. 2004 No. 140 (Regs 15, 18, 20, 26 & Sch. 5 paras 15, 17, 20, 21, 32-37, 107)",
            "S.R. 2004 No. 149 & S.R. 2010 No. 222 (SPPG vs NIMDTA RO)",
            "Disability Discrimination Act 1995 (NI extent + S.I. 2006/312 (N.I. 1))",
            "Public Services Ombudsman Act (NI) 2016 (ss. 8, 15(2)(b), 16(2)(b), 21, 26, 52-53)",
            "UK GDPR Arts. 12(3), 15(1), 16, 19 & DPA 2018 Sch. 2 Pt. 3 para. 17",
            "S.R. 1976/175 reg. 2(1)(b), S.R. 2016/216-221, S.R. 2019/77 & S.I. 1988/1990 (N.I. 23)",
            "FORBIDDEN_ON_NI_CLAIMS: Equality Act 2010 (GB), NHS England ICB, DWP",
        ),
        capabilities=(
            "double_bind_gms_breach_audit",
            "ehr_probity_fork_evaluation",
            "mchp_lexical_firewall_lint",
            "dda_s25_6m_minus_1d_watchdog",
            "cta_welfare_and_nihe_unblocking",
        ),
        tools=(
            "deterministic_mchp_lint",
            "evaluate_ehr_probity_fork",
            "compute_dda_s25_hard_deadline",
            "search_vault_exhibits_rrf",
        ),
        client=VAULT_CLIENT_NAME,
        endpoint=VAULT_LOOPBACK_ENDPOINT,
        zero_egress=True,
        analyst_review_required=True,
        auto_submit_enabled=False,
        clearance_zone=VAULT_CLEARANCE_ZONE,
        metadata={
            "spec_id": "BLIP-NI-2026-014",
            "reject_statutes_on_ni": ["Equality Act 2010", "NHS England ICB", "DWP"],
            "tier": "tier-3-local-vault",
        },
    ),
}

# Backward-compatible alias for legacy callers importing AGENT_REGISTRY.
AGENT_REGISTRY: dict[str, LitigationAgentSpec] = LITIGATION_AGENT_REGISTRY


def get_litigation_agent(name: str) -> LitigationAgentSpec:
    """Return a registered Tier-3 litigation agent spec by name.

    Raises:
        KeyError: If ``name`` is not present in ``LITIGATION_AGENT_REGISTRY``.
    """
    try:
        return LITIGATION_AGENT_REGISTRY[name]
    except KeyError as exc:
        available = ", ".join(sorted(LITIGATION_AGENT_REGISTRY))
        raise KeyError(
            f"Unknown litigation agent {name!r}. Available agents: {available}"
        ) from exc


def list_litigation_agents() -> list[LitigationAgentSpec]:
    """Return all registered Tier-3 litigation agent specs in canonical order."""
    return list(LITIGATION_AGENT_REGISTRY.values())


__all__ = [
    "VAULT_CLIENT_NAME",
    "VAULT_LOOPBACK_ENDPOINT",
    "VAULT_CLEARANCE_ZONE",
    "DEFAULT_VAULT_MODEL",
    "ZeroEgressViolationError",
    "LitigationAgentSpec",
    "AgentWiring",
    "LITIGATION_AGENT_REGISTRY",
    "AGENT_REGISTRY",
    "get_litigation_agent",
    "list_litigation_agents",
]
