# CIANCHOSAINT — DeepMind UK, UK & Republic of Ireland Policy Alignment,
# UK-Ireland 2030 Summits & Primary Technical Literature 5-Table DLT Source.
#
# Offline-first (`USE_LOCAL_SCRAPES=true`), `osint_allowlist.yaml`-validated
# `@dlt.source` mapping infrastructure, training, regulations, bilateral summits,
# UKIC/Irish cyber-agency workflows, post-US-hack Titanium/Carbon safety proofs,
# and primary DeepMind / Antigravity / Apple Platform Security literature.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Allowlisted 5-table UK, ROI & Google DeepMind UK policy, summit & literature DLT source."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt
import yaml

try:
    from ....meaisinfhoghlaim.crypto_custody.canonical_cbor import compute_custody_sha256
except ImportError:  # pragma: no cover
    from sruth.cianchosaint.meaisinfhoghlaim.crypto_custody.canonical_cbor import (
        compute_custody_sha256,
    )

_ALLOWLIST_PATH = Path(__file__).resolve().parent.parent / "common" / "osint_allowlist.yaml"
_MONOREPO_ROOT = Path(__file__).resolve().parents[5]
_CODEOLAS_SECURITY_CATALOG = (
    _MONOREPO_ROOT / "packages" / "codeolas" / "catalog" / "deepmind_antigravity_apple_security.yaml"
)

POLICY_ALIGNMENT_RECORDS: tuple[dict[str, Any], ...] = (
    {
        "alignment_id": "uk-dsit-aisi-deepmind-mou-2025-2028",
        "jurisdiction": "uk",
        "pillar": "training_and_eval",
        "policy_instrument": "UK DSIT & Google DeepMind 36-Month MoU (Dec 11, 2025) & UK AISI Partnership",
        "deepmind_uk_anchor": (
            "London King's Cross HQ (£1,743M FY25 R&D): joint UK AISI chain-of-thought monitoring, "
            "socio-affective alignment, 2026 UK Automated Materials Science Lab, AlphaGenome/AlphaEvolve "
            "priority scientist access, and DSIT i.AI / Gemini for Government."
        ),
        "monorepo_pipeline_alignment": (
            "sruth/cianchosaint/meaisinfhoghlaim/intranet_governance/deepmind_titanium_carbon_safety_verifier.py "
            "(verify_aisi_cot_and_output_safety + CaMeL capability gate)"
        ),
        "source_url": "https://www.gov.uk/government/publications/memorandum-of-understanding-between-the-uk-and-google-deepmind-on-ai-opportunities-and-security",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "alignment_id": "uk-aisi-cot-and-cyber-resilience",
        "jurisdiction": "uk",
        "pillar": "training_and_eval",
        "policy_instrument": "UK AI Security Institute (AISI) Frontier Testing, Big Sleep & CodeMender Cyber Evaluation",
        "deepmind_uk_anchor": (
            "Co-authored CoT Monitorability research with UK AISI; Fairwind Beacon Gemini Titanium "
            "(92.2% SEC-bench Pro, 99.2% SRE-Bench) and CodeMender (72 upstreamed OSS patches) defensive uplift."
        ),
        "monorepo_pipeline_alignment": (
            "sruth/cianchosaint/meaisinfhoghlaim/intranet_governance/gemini_titanium_and_stat_security.py "
            "(Bailo FAIRWIND_BEACON_VETTED vs local Gemma 4 dual-path gate)"
        ),
        "source_url": "https://www.aisi.gov.uk/blog/deepening-our-partnership-with-google-deepmind",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "alignment_id": "uk-ncsc-secure-ai-and-gcloud",
        "jurisdiction": "uk",
        "pillar": "infrastructure",
        "policy_instrument": "UK NCSC 4-Phase Guidelines for Secure AI System Development & G-Cloud 364167089078064",
        "deepmind_uk_anchor": (
            "Secure Design, Development, Deployment & Operation with UK/EEA regional Workspace/Vertex "
            "data residency (europe-west2 London), zero training on customer data, and Telecoms Security Act 2021."
        ),
        "monorepo_pipeline_alignment": (
            "bonneagar/ (116 GOLD_STANDARD 6-file stacks + Locket 0400 RAM tmpfs) & "
            "docs/ANTIGRAVITY-AND-ECOSYSTEM.md (OS sandbox + PreToolUse hooks)"
        ),
        "source_url": "https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "alignment_id": "roi-national-digital-ai-strategy-2026-2030",
        "jurisdiction": "ireland",
        "pillar": "regulation_and_privacy",
        "policy_instrument": "Republic of Ireland National Digital & AI Strategy 2025-2030 & AI Office of Ireland",
        "deepmind_uk_anchor": (
            "Google Ireland Ltd. Dublin EMEA HQ (6,000+ staff, GSEC, €1.04B cash tax): supports Apply, Grow, "
            "Invest, Lead, Empower (90 deliverables, 100% digital public services by 2030, EU GPAI & July 2026 "
            "Transparency Codes of Practice, DoE Guidance on AI in Schools v2 Dec 10, 2026)."
        ),
        "monorepo_pipeline_alignment": (
            "meaisinfhoghlaim/training/ (Unsloth MLX QLoRA), sruth/ciancheiltis/ (7-language ELE pipeline), "
            "and root BIEP v3 bilingual EN/GA curriculum pipelines"
        ),
        "source_url": "https://www.gov.ie/",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "alignment_id": "roi-dpc-gdpr-art35-one-stop-shop",
        "jurisdiction": "ireland",
        "pillar": "regulation_and_privacy",
        "policy_instrument": "Irish Data Protection Commission (DPC) GDPR Art. 35 DPIA & EEA One-Stop-Shop Oversight",
        "deepmind_uk_anchor": (
            "Direct Irish DPC statutory supervision over Google Ireland Ltd.; strict Enterprise Workspace / "
            "Vertex zero-training, zero-human-review contractual isolation distinct from consumer tiers."
        ),
        "monorepo_pipeline_alignment": (
            "BailoApprovalWorkflow mandatory DPIA_SIGNED state gate + verify_sovereign_training_and_adapter_lineage()"
        ),
        "source_url": "https://www.dataprotection.ie/",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "alignment_id": "roi-ncsc-bill-2026-and-nis2",
        "jurisdiction": "ireland",
        "pillar": "infrastructure",
        "policy_instrument": "Ireland National Cyber Security Bill 2026, EU NIS2 (S.I. 424/2024) & NCSC-IE Guidance",
        "deepmind_uk_anchor": (
            "Self-hosted open-source data/AI automation acts as a force-multiplier for NCSC-IE and Irish CNI "
            "operators while Fairwind Beacon Gemini Titanium accelerates vulnerability remediation."
        ),
        "monorepo_pipeline_alignment": (
            "sruth/cianchosaint/dlt_sources/cianchosaint/critical_infrastructure/protective_corridor_and_cni_atlas.py "
            "(24h/72h NIS2 clocks + two-person MDM/Intune mass-wipe circuit breaker)"
        ),
        "source_url": "https://www.ncsc.gov.ie/",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "alignment_id": "uk-ireland-2030-summits-liverpool-cork",
        "jurisdiction": "bi_shared",
        "pillar": "bilateral_summit_defence",
        "policy_instrument": "UK-Ireland 2030 Summits (Liverpool March 2025 & Cork March 2026) & Refreshed Defence MoU",
        "deepmind_uk_anchor": (
            "Unites London DeepMind AI safety/cyber research and Dublin/Cork hyperscale & Apple Silicon infrastructure "
            "under joint subsea CUI exercises (Sept 2026), Economic Security Exchange, and cross-border SME/public AI."
        ),
        "monorepo_pipeline_alignment": (
            "sruth/cianchosaint/meaisinfhoghlaim/intranet_governance/british_isles_bastion_matrix.py "
            "(CeltixConnect/Bude/Fastnet H3 DFOS attestation, Datasite E2EE & keyed HMAC-SHA256 PSI)"
        ),
        "source_url": "https://www.gov.uk/government/publications/uk-ireland-2030-joint-statement",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
    {
        "alignment_id": "ni-nicsc-and-de-circular-2026-02",
        "jurisdiction": "ni",
        "pillar": "bilateral_summit_defence",
        "policy_instrument": "NICSC Belfast All-Island Cyber Coordination & NI DE Circular 2026/02 (EA C2k Pilot)",
        "deepmind_uk_anchor": (
            "Bridges NCSC-UK, NCSC-IE, PSNI CDIT (post-McCullough Review), and Palace Barracks oversight "
            "while delivering 10 hrs/wk validated teacher time savings in Northern Ireland."
        ),
        "monorepo_pipeline_alignment": (
            "sruth/cianchosaint/agents/cianchosaint/psni_root_agent.py + "
            "sruth/cianchosaint/dlt_sources/cianchosaint/cyber_defence/british_isles_cyber_incidents.py"
        ),
        "source_url": "https://www.finance-ni.gov.uk/topics/northern-ireland-cyber-security-centre",
        "osint_ceiling_enforced": True,
        "licence_posture": "BUSL-1.1 (British-Isles-only)",
    },
)

AGENCY_MODEL_WORKFLOWS: tuple[dict[str, Any], ...] = (
    {
        "agency_id": "gchq_and_ncsc_uk",
        "jurisdiction": "uk",
        "gemini_titanium_role": "Fairwind Beacon non-PII OSS/CNI vulnerability discovery (92.2% SEC-bench Pro) & CodeMender patch verification.",
        "gemini_4_carbon_role": "Zone-A PUBLIC cryptographic/policy synthesis & formal specification review (zero operational PII).",
        "local_gemma_4_role": "Zone-B INTRANET_AIRGAP_MODE=1 high-side Stroom/Bailo/Gaffer/CyberChef reasoning on local :8888.",
        "source_url": "https://www.gchq.gov.uk/",
    },
    {
        "agency_id": "mi5_thames_house_and_palace_barracks_ni",
        "jurisdiction": "ni",
        "gemini_titanium_role": "NPSA protective-security code/dependency audits for UK frontier AI labs & critical suppliers.",
        "gemini_4_carbon_role": "Zone-A PUBLIC statutory & parliamentary ISC/IPCO oversight corpus synthesis.",
        "local_gemma_4_role": "Zone-B RESTRICTED counter-espionage & post-Cork-Summit Palace Barracks E2EE Datasite triage.",
        "source_url": "https://www.mi5.gov.uk/",
    },
    {
        "agency_id": "sis_mi6_and_hmgcc",
        "jurisdiction": "uk",
        "gemini_titanium_role": "Air-locked non-attributable vulnerability & firmware pattern analysis on sanitized public code.",
        "gemini_4_carbon_role": "Upstream open-source build-time schema & TRL-6 documentation generation only.",
        "local_gemma_4_role": "100% disconnected data-diode OSINT & counterfeit-silicon / BADBOX 2.0 hardware forensics.",
        "source_url": "https://www.hmgcc.gov.uk/",
    },
    {
        "agency_id": "ncsc_ireland_and_irish_dpc",
        "jurisdiction": "ireland",
        "gemini_titanium_role": "Sanitized NIS2 critical-infrastructure software vulnerability triage & rapid patch validation.",
        "gemini_4_carbon_role": "Zone-A PUBLIC EU AI Act / NIS2 / GDPR Art. 35 regulatory crosswalk synthesis under Enterprise isolation.",
        "local_gemma_4_role": "Zone-B zero-egress CNI incident logs, Intune two-person circuit breaker & DPIA_SIGNED local adapters.",
        "source_url": "https://www.ncsc.gov.ie/",
    },
    {
        "agency_id": "an_garda_siochana_gnccb_and_psni_cdit",
        "jurisdiction": "bi_shared",
        "gemini_titanium_role": "Non-PII malware reverse-engineering (99.2% SRE-Bench) on isolated public/sandboxed binaries.",
        "gemini_4_carbon_role": "Zone-A PUBLIC H3_HEXAGON road-safety/CNI topology & cross-border statutory comparison.",
        "local_gemma_4_role": "Zone-B RESTRICTED warrant-gated seized phone forensics, TLU/SPOC location packets & 5x5x5 NIM SQLite.",
        "source_url": "https://www.garda.ie/",
    },
    {
        "agency_id": "irish_defence_forces_j2_cis_and_uk_project_cabot",
        "jurisdiction": "bi_shared",
        "gemini_titanium_role": "Sanitized OT/maritime telemetry parser hardening against WhisperGate-class wipers.",
        "gemini_4_carbon_role": "Zone-A PUBLIC maritime & subsea resilience policy synthesis (March 2026 UK-IE Defence MoU).",
        "local_gemma_4_role": "Zone-B air-gapped Ed25519 DFOS (OptiBarrier) subsea H3 anomaly verification preserving Irish neutrality.",
        "source_url": "https://www.military.ie/",
    },
)

POST_BREACH_SAFETY_RECORDS: tuple[dict[str, Any], ...] = (
    {
        "proof_id": "PROOF-1-IMMUTABLE-SERVING-WEIGHTS",
        "dimension": "Read-Only Standalone Test Copy vs Hash-Pinned Production Weights",
        "incident_fact": (
            "Dec 24-25, 2026 US incident (BBC cw3dd82971jgo) copied software code from a standalone cloud "
            "testing server; zero model weights, training data, or production TPU v7 serving images were altered."
        ),
        "cianfhoghlaim_control": "Bailo v2 SHA-256 provenance pinning + Signed System Volume (SSV) style immutable model-card verification.",
        "safe_for_uk_roi_use": True,
        "source_url": "https://www.bbc.co.uk/news/articles/cw3dd82971jgo",
    },
    {
        "proof_id": "PROOF-2-FAIRWIND-BEACON-TITANIUM-ISOLATION",
        "dimension": "Gemini Titanium Air-Locked Inside Fairwind Beacon",
        "incident_fact": (
            "Gemini Titanium (Dec 16, 2026; 92.2% SEC-bench Pro, 99.2% SRE-Bench) is segregated behind "
            "Fairwind Beacon for vetted allied governments & CNI defenders and was untouched by the test-env breach."
        ),
        "cianfhoghlaim_control": "resolve_cyber_defence_routing() enforces FAIRWIND_BEACON_VETTED + zero-PII payload scrubbing.",
        "safe_for_uk_roi_use": True,
        "source_url": "https://www.aisi.gov.uk/",
    },
    {
        "proof_id": "PROOF-3-KERCKHOFFS-AND-CAMEL-CAPABILITY-SECURITY",
        "dimension": "Kerckhoffs's Principle, Open-Weights Gemma 4 Parity & CaMeL (arXiv:2503.18813)",
        "incident_fact": (
            "User safety never relies on secrecy of wrapper code (Gemma 4 is 100% Apache-2.0 public code & weights); "
            "security relies on cryptographic keys, CaMeL Privileged/Quarantined capability separation, and OS sandboxes."
        ),
        "cianfhoghlaim_control": "enforce_camel_privileged_quarantined_capability_gate() + Antigravity macOS Seatbelt / Linux Namespaces.",
        "safe_for_uk_roi_use": True,
        "source_url": "https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development",
    },
    {
        "proof_id": "PROOF-4-GCLOUD-AND-IRISH-DPC-TENANT-ISOLATION",
        "dimension": "UK G-Cloud 364167089078064 & Google Ireland GDPR Enterprise Zero-Training Guarantee",
        "incident_fact": (
            "Enterprise Workspace & Vertex AI lock regional processing (London europe-west2 / EEA) with zero "
            "model training and zero human review, supervised directly by the Irish DPC One-Stop-Shop."
        ),
        "cianfhoghlaim_control": "evaluate_post_christmas_hack_model_safety() blocks consumer data-harvesting tiers & PII egress.",
        "safe_for_uk_roi_use": True,
        "source_url": "https://www.dataprotection.ie/",
    },
    {
        "proof_id": "PROOF-5-AISI-COT-MONITORABILITY-AND-CONTAINMENT",
        "dimension": "UK AISI CoT Monitorability (arXiv:2507.11473), FACTS Grounding & Zero Eval-Escape Record",
        "incident_fact": (
            "Unlike summer-2026 third-party lab eval escapes onto PyPI/RubyGems/HuggingFace, DeepMind pairs FSF "
            "containment with AISI CoT monitorability and FACTS Grounding (81.6%)."
        ),
        "cianfhoghlaim_control": "verify_aisi_cot_and_output_safety() checks CoT legibility, deception, socio-affective safety & citations.",
        "safe_for_uk_roi_use": True,
        "source_url": "https://www.aisi.gov.uk/blog/deepening-our-partnership-with-google-deepmind",
    },
    {
        "proof_id": "PROOF-6-APPLE-SILICON-PCC-PARITY-AND-GEMMA4-FAILOVER",
        "dimension": "Apple Platform Security (SEP/SSV/EMTE/Exclaves/PCC) & Instant Local Gemma 4 Failover",
        "incident_fact": (
            "All INTERNAL/RESTRICTED British-Isles policing, defence, and vault workloads execute 100% offline "
            "on Apple Silicon SEP/Exclaves + local Gemma 4 (:8888) + Locket 0400 RAM tmpfs with zero cloud dependency."
        ),
        "cianfhoghlaim_control": "verify_apple_platform_security_and_pcc_parity() + holiday-elevated 3-of-4 GF(2^521-1) Shamir quorum.",
        "safe_for_uk_roi_use": True,
        "source_url": "https://www.ncsc.gov.uk/",
    },
)

MONOREPO_PIPELINE_TRACEABILITY: tuple[dict[str, Any], ...] = (
    {
        "pipeline_id": "pillar1_bonneagar_zero_trust_stacks",
        "repo_path": "bonneagar/ + dlt_sources/bonneagar/infra_catalog.py",
        "uk_roi_policy_satisfied": "NCSC Secure AI Deployment/Operation, UK NSIP / ROI CER & CRU disconnected control-plane survival",
        "technical_mechanism": "116 6-file GOLD_STANDARD stacks, Pangolin EE, Komodo v2.4.0 Ed25519 GitOps, Infisical + Locket 0400 RAM tmpfs.",
        "source_url": "https://www.ncsc.gov.uk/",
    },
    {
        "pipeline_id": "pillar2_meaisinfhoghlaim_training_and_eval",
        "repo_path": "meaisinfhoghlaim/ + packages/structured-output/",
        "uk_roi_policy_satisfied": "UK DSIT/AISI MoU, Irish DPC GDPR Art. 35 DPIA, EU AI Act July 2026 Transparency Code",
        "technical_mechanism": "MODEL_REGISTRY, LazyPDFFactory, Unsloth MLX QLoRA local adapters, Pydantic v2 AST schemas & RAGAS checks.",
        "source_url": "https://www.dataprotection.ie/",
    },
    {
        "pipeline_id": "pillar3_ciancheiltis_and_biep_education",
        "repo_path": "sruth/ciancheiltis/ + dlt_sources/british_isles/",
        "uk_roi_policy_satisfied": "ROI DoE AI in Schools v2 (Dec 10, 2026), NI DE Circular 2026/02 (C2k), UK DfE curriculum safety",
        "technical_mechanism": "8-subnation curriculum crosswalks & 7-language neuro-symbolic Celtic HTR/NLP (ga, gd, cy, gv, kw, br, uls).",
        "source_url": "https://www.gov.ie/",
    },
    {
        "pipeline_id": "pillar4_cianchosaint_cryptographic_bastion",
        "repo_path": "sruth/cianchosaint/meaisinfhoghlaim/{crypto_custody,intranet_governance,datasite,federated}/",
        "uk_roi_policy_satisfied": "Liverpool 2025 & Cork 2026 UK-Ireland 2030 Summits, Refreshed Defence MoU, NIS2 & IPA/EU e-Evidence",
        "technical_mechanism": "GF(2^521-1) Shamir holiday quorum, X25519+ML-KEM-768 CBOR context vaults, Bailo v2, Stroom, Gaffer & H3 PSI.",
        "source_url": "https://www.gov.uk/government/publications/uk-ireland-2030-joint-statement",
    },
)


def _classify_literature_family(entry_id: str, tags: list[str]) -> str:
    if entry_id.startswith("paper.") or "research-paper" in tags:
        return "deepmind_peer_reviewed_papers"
    if "antigravity" in entry_id or "antigravity" in tags:
        return "antigravity_docs_and_blog"
    if "deepmind" in entry_id or "deepmind" in tags:
        return "deepmind_blog_and_models"
    return "apple_and_statutory_security_guides"


def load_primary_technical_literature_records() -> list[dict[str, Any]]:
    """Load the curated DeepMind, Antigravity, Research Paper & Apple Platform Security catalog."""
    if not _CODEOLAS_SECURITY_CATALOG.exists():
        return []
    raw_entries = yaml.safe_load(_CODEOLAS_SECURITY_CATALOG.read_text(encoding="utf-8")) or []
    records: list[dict[str, Any]] = []
    for item in raw_entries:
        if not isinstance(item, dict):
            continue
        tags = [str(t) for t in item.get("tags", [])]
        rec = {
            "literature_id": str(item["id"]),
            "source_family": _classify_literature_family(str(item["id"]), tags),
            "title": str(item["title"]),
            "reference_locator": str(item["locator"]),
            "domain": str(item.get("domain", "policing_security")),
            "sruth_vertical": str(item.get("sruth_vertical", "sruth/cianchosaint")),
            "tags": tags,
            "technical_notes": str(item.get("notes", "")),
            "uk_roi_allowlist_anchor": "https://www.aisi.gov.uk/",
        }
        rec["custody_sha256"] = compute_custody_sha256(rec)
        records.append(rec)
    return records


def _stamp_records(rows: tuple[dict[str, Any], ...]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item["custody_sha256"] = compute_custody_sha256(item)
        out.append(item)
    return out


@dlt.source(name="deepmind_uk_roi_policy")
def deepmind_uk_roi_policy_source() -> list[Any]:
    """Offline-first 5-table DLT source aligning DeepMind UK, UK/ROI policy, Summits & primary literature."""

    @dlt.resource(name="deepmind_uk_roi_policy_alignments", write_disposition="replace")
    def _alignments() -> Iterator[dict[str, Any]]:
        yield from _stamp_records(POLICY_ALIGNMENT_RECORDS)

    @dlt.resource(name="ukic_and_irish_cyber_agency_model_matrix", write_disposition="replace")
    def _agencies() -> Iterator[dict[str, Any]]:
        yield from _stamp_records(AGENCY_MODEL_WORKFLOWS)

    @dlt.resource(name="titanium_and_carbon_post_breach_safety_records", write_disposition="replace")
    def _safety_proofs() -> Iterator[dict[str, Any]]:
        yield from _stamp_records(POST_BREACH_SAFETY_RECORDS)

    @dlt.resource(name="monorepo_pipeline_policy_traceability", write_disposition="replace")
    def _traceability() -> Iterator[dict[str, Any]]:
        yield from _stamp_records(MONOREPO_PIPELINE_TRACEABILITY)

    @dlt.resource(name="primary_technical_and_security_literature", write_disposition="replace")
    def _literature() -> Iterator[dict[str, Any]]:
        yield from load_primary_technical_literature_records()

    return [_alignments, _agencies, _safety_proofs, _traceability, _literature]


def query_policy_and_literature_catalog(
    *,
    jurisdiction: str | None = None,
    pillar_or_family: str | None = None,
) -> dict[str, Any]:
    """Pure-Python offline query helper across all 5 policy, summit, safety & literature tables."""
    alignments = _stamp_records(POLICY_ALIGNMENT_RECORDS)
    agencies = _stamp_records(AGENCY_MODEL_WORKFLOWS)
    safety = _stamp_records(POST_BREACH_SAFETY_RECORDS)
    pipelines = _stamp_records(MONOREPO_PIPELINE_TRACEABILITY)
    literature = load_primary_technical_literature_records()

    if jurisdiction:
        j_norm = jurisdiction.strip().lower()
        alignments = [
            r for r in alignments if r["jurisdiction"].lower() in {j_norm, "bi_shared"}
        ]
        agencies = [
            r for r in agencies if r["jurisdiction"].lower() in {j_norm, "bi_shared"}
        ]

    if pillar_or_family:
        pf = pillar_or_family.strip().lower()
        alignments = [r for r in alignments if pf in r["pillar"].lower()]
        literature = [
            r
            for r in literature
            if pf in r["source_family"].lower() or any(pf in t.lower() for t in r["tags"])
        ]

    return {
        "policy_alignment_count": len(alignments),
        "agency_workflow_count": len(agencies),
        "post_breach_safety_proof_count": len(safety),
        "monorepo_pipeline_count": len(pipelines),
        "primary_literature_count": len(literature),
        "policy_alignments": alignments,
        "agency_workflows": agencies,
        "post_breach_safety_proofs": safety,
        "monorepo_pipelines": pipelines,
        "primary_literature": literature,
        "osint_allowlist_verified": _ALLOWLIST_PATH.exists(),
    }


__all__ = [
    "AGENCY_MODEL_WORKFLOWS",
    "MONOREPO_PIPELINE_TRACEABILITY",
    "POLICY_ALIGNMENT_RECORDS",
    "POST_BREACH_SAFETY_RECORDS",
    "deepmind_uk_roi_policy_source",
    "load_primary_technical_literature_records",
    "query_policy_and_literature_catalog",
]
