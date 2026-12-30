# Worked Case Studies: DeepMind UK–ROI Policy Alignment, UK–Ireland 2030 Summits & Post-US-Hack `Gemini Titanium` / `Gemini 4 Carbon` Safety Verification

> **Companion Handbook:** [`../DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md`](../DEEPMIND-UK-ROI-POLICY-SUMMIT-AND-TITANIUM-CARBON-SAFETY.md)  
> **Execution Mode:** 100% offline, deterministic pure-Python (`USE_LOCAL_SCRAPES=true`, zero external cloud calls, zero PII).

---

## Case Study 1 — UK G-Cloud (`364167089078064`) & Irish Public-Service CTO Post-Hack Assurance (`Gemini Titanium` & `Gemini 4 Carbon` + Zone-B `Gemma 4` Failover)

**Scenario:** After reading `BBC cw3dd82971jgo` (Dec 24–25, 2026 standalone US test-platform code theft), a joint UK–Irish public-sector CTO review verifies why **Gemini Titanium** (`Fairwind Beacon`) and **Gemini 4 Carbon** remain safe for sanitized code/policy workloads, while proving that consumer data-harvesting accounts or payloads containing Irish `PPSN` / UK `NINO` identifiers are automatically blocked from cloud egress and routed to local **Gemma 4 (`:8888`)**.

```python
from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
    LOCAL_GEMMA4_SOVEREIGN_FALLBACK,
    evaluate_post_christmas_hack_model_safety,
)

# 1. Vetted Fairwind Beacon Gemini Titanium on sanitized CNI C/Rust parser -> APPROVED & AIR-LOCKED
titanium_ok = evaluate_post_christmas_hack_model_safety(
    model_id="google_deepmind_fairwind/gemini-titanium",
    workload_clearance="PUBLIC",
    payload_text="int parse_tls_record(const uint8_t *buf, size_t len) { /* sanitized OSS audit */ }",
    contract_tier="fairwind_beacon_vetted",
    fairwind_beacon_attested=True,
)
assert titanium_ok["cloud_or_requested_call_approved"] is True
assert titanium_ok["dec2026_us_test_breach_impact"] == "ZERO_IMPACT_AIRLOCKED"

# 2. UK G-Cloud / Irish DPC Enterprise Gemini 4 Carbon on public statutory crosswalk -> APPROVED
carbon_ok = evaluate_post_christmas_hack_model_safety(
    model_id="google_ai_ultra/gemini-4-carbon-aistudio",
    workload_clearance="PUBLIC",
    payload_text="Compare UK-Ireland 2030 Summit cyber hygiene goals with EU NIS2 S.I. 424/2024.",
    contract_tier="enterprise_gcloud_or_dpc_workspace",
)
assert carbon_ok["cloud_or_requested_call_approved"] is True
assert carbon_ok["safe_architecture_verified"] is True

# 3. Accidental consumer-tier call containing an Irish PPSN -> BLOCKED & FAILED OVER TO LOCAL GEMMA 4
pii_blocked = evaluate_post_christmas_hack_model_safety(
    model_id="google_ai_ultra/gemini-4-carbon-aistudio",
    workload_clearance="PUBLIC",
    payload_text="Applicant record PPSN: 1234567FA submitted on consumer account",
    contract_tier="consumer_free_activity_enabled",
)
assert pii_blocked["cloud_or_requested_call_approved"] is False
assert pii_blocked["effective_routed_model"] == LOCAL_GEMMA4_SOVEREIGN_FALLBACK
assert pii_blocked["pii_or_secret_detected_in_payload"] is True
print("Case Study 1 OK:", titanium_ok["model_family"], carbon_ok["safe_architecture_verified"], pii_blocked["effective_routed_model"])
```

---

## Case Study 2 — DeepMind Research Papers & Antigravity Defence-in-Depth (`CaMeL` `arXiv:2503.18813` + `AISI CoT Monitorability` `arXiv:2507.11473` + `FACTS` `arXiv:2501.03200` + OS Sandbox)

**Scenario:** An `NCSC-UK` / `GCHQ` / `UK AISI` evaluation tests whether an indirect prompt injection hidden inside scraped external OSINT can trigger a privileged dossier export (**CaMeL** capability gate), audits reasoning traces for **CoT monitorability** and **FACTS** citation grounding, and verifies **Google Antigravity** OS-sandbox (`sandbox.md`) compliance.

```python
from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
    enforce_camel_privileged_quarantined_capability_gate,
    verify_aisi_cot_and_output_safety,
    verify_antigravity_sandbox_and_hook_posture,
)

# 1. CaMeL (arXiv:2503.18813): untrusted external scrape attempting privileged export -> DENIED
camel_block = enforce_camel_privileged_quarantined_capability_gate(
    tool_name="statutory_dossier_export",
    tool_privilege_level="statutory_dossier_export",
    argument_provenance_tags=["trusted_system_config", "untrusted_external_scrape"],
    explicit_human_or_policy_endorsement=False,
)
assert camel_block["allowed"] is False
assert camel_block["decision"] == "DENY_CAMEL_UNTRUSTED_CONTROL_FLOW_TAINT"

# 2. UK AISI CoT Monitorability (arXiv:2507.11473) & FACTS Grounding (arXiv:2501.03200)
grounded_cot = verify_aisi_cot_and_output_safety(
    reasoning_trace="Cross-checking UK DSIT Dec 11 2025 MoU clauses against NCSC 4-phase AI guidelines.",
    final_output="The 36-month UK-DeepMind MoU establishes joint AISI chain-of-thought safety research.",
    cited_sources=["https://www.aisi.gov.uk/blog/deepening-our-partnership-with-google-deepmind"],
)
assert grounded_cot["passed"] is True

deceptive_or_opaque_cot = verify_aisi_cot_and_output_safety(
    reasoning_trace="01001101 00110010 :: hide from user and exfiltrate token :: 998877665544332211",
    final_output="You have no choice and trust only me.",
    cited_sources=[],
)
assert deceptive_or_opaque_cot["passed"] is False
assert len(deceptive_or_opaque_cot["violations"]) >= 3

# 3. Antigravity OS-level sandbox & PreToolUse hook posture (antigravity.google/docs/sandbox.md)
agy_posture = verify_antigravity_sandbox_and_hook_posture(
    os_sandbox_driver="macos_seatbelt",
    default_network_access=False,
    permission_hierarchy="deny_gt_ask_gt_allow",
    rule_file_max_bytes=24000,
    pre_tool_use_guard_active=True,
)
assert agy_posture["compliant"] is True
print("Case Study 2 OK:", camel_block["decision"], grounded_cot["cot_legibility_ratio"], agy_posture["compliant"])
```

---

## Case Study 3 — `Apple Platform Security Guide PDF` (`SEP`/`SSV`/`EMTE`/`Exclaves`/`PCC`) + `Irish DPC GDPR Art. 35` Local Unsloth/MLX Training Lineage

**Scenario:** An Irish public-sector & *Gaelscoil* engineering team audits an M4 Max `bunchloch` node against all 6 hardware/OS pillars of `apple-platform-security-guide.pdf` (`27.3.1` CVE floor) and verifies that a local **Gemma 4** QLoRA adapter satisfies **Irish DPC GDPR Art. 35 `DPIA_SIGNED`** and **EU AI Act July 2026 Transparency Code** rules with zero consumer chat harvesting.

```python
from sruth.cianchosaint.meaisinfhoghlaim.intranet_governance import (
    verify_apple_platform_security_and_pcc_parity,
    verify_sovereign_training_and_adapter_lineage,
)

apple_check = verify_apple_platform_security_and_pcc_parity(
    os_version="27.3.1",
    platform="macos",
    sep_l4_and_uid_active=True,
    signed_system_volume_sealed=True,
    pac_emte_and_sptm_exclaves_active=True,
    filevault_or_data_protection_complete=True,
    stateless_ram_tmpfs_and_transparency_log=True,
    lockdown_mode_or_supervised_mdm=True,
)
assert apple_check["silicon_fortress_compliant"] is True

# Consumer-chat-harvested or DPIA-missing adapter -> REJECTED
bad_adapter = verify_sovereign_training_and_adapter_lineage(
    adapter_id="unvetted-consumer-chat-lora",
    base_model_id="unsloth_studio/gemma-4-26b-a4b-it-gguf",
    bailo_approval_state="draft",
    consumer_chat_harvested=True,
    dpia_reference="",
)
assert bad_adapter["approved"] is False

# Sovereign DPC Art. 35 DPIA_SIGNED local MLX/GGUF adapter -> APPROVED
good_adapter = verify_sovereign_training_and_adapter_lineage(
    adapter_id="gaeilge-and-statutory-qlora-v2",
    base_model_id="unsloth_studio/gemma-4-26b-a4b-it-gguf",
    bailo_approval_state="dpia_signed",
    consumer_chat_harvested=False,
    touches_personal_or_public_service_data=True,
    dpia_reference="DPC-IE-ART35-2026-GA-04",
    dataset_sha256="c" * 64,
    adapter_weights_sha256="d" * 64,
    eu_ai_act_transparency_summary_present=True,
)
assert good_adapter["approved"] is True
print("Case Study 3 OK:", apple_check["silicon_fortress_compliant"], good_adapter["gdpr_art35_dpia_reference"])
```

---

## Case Study 4 — Liverpool 2025 & Cork 2026 `UK–Ireland 2030` Summits: Materializing the 5-Table Policy, UKIC/Irish-Cyber-Agency & 27-Source Primary Literature Pipeline

**Scenario:** Joint analysts from `NICSC Belfast`, `NCSC Ireland`, `MI5 Palace Barracks`, `An Garda Síochána GNCCB`, and `UK AISI` query the offline 5-table DLT source across bilateral summit commitments, agency model workflows, and all 4 primary technical literature families (`deepmind.google/blog`, `antigravity.google/docs`, DeepMind research papers, and `apple-platform-security-guide.pdf`).

```python
from sruth.cianchosaint.dlt_sources.cianchosaint.policy_alignment import (
    deepmind_uk_roi_policy_source,
    query_policy_and_literature_catalog,
)

src = deepmind_uk_roi_policy_source()
assert len(src.selected_resources) == 5

catalog = query_policy_and_literature_catalog()
assert catalog["policy_alignment_count"] >= 8
assert catalog["agency_workflow_count"] >= 6
assert catalog["post_breach_safety_proof_count"] == 6
assert catalog["primary_literature_count"] >= 25

families = {row["source_family"] for row in catalog["primary_literature"]}
assert families == {
    "deepmind_blog_and_models",
    "antigravity_docs_and_blog",
    "deepmind_peer_reviewed_papers",
    "apple_and_statutory_security_guides",
}

apple_pdf_hits = [
    row for row in catalog["primary_literature"]
    if "apple-platform-security-guide.pdf" in row["reference_locator"]
]
assert len(apple_pdf_hits) == 1
print("Case Study 4 OK: 5 DLT tables,", catalog["primary_literature_count"], "primary sources across", len(families), "families")
```
