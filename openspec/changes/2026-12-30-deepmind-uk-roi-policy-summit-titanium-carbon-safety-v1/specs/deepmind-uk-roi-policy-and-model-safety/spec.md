## ADDED Requirements

### Requirement: Five-Table Allowlisted DeepMind UK, UK-ROI Policy, Summit, and Primary Literature DLT Pipeline
Cianchosaint SHALL provide an offline-first, allowlisted 5-table DLT source and Códeolas catalog indexing UK DSIT/AISI, ROI AI/Cyber/DPC, Liverpool/Cork Summit, UKIC/Irish agency workflows, and DeepMind/Antigravity/Apple Platform Security literature.

#### Scenario: Five policy and literature tables materialize offline with allowlisted URLs
- **WHEN** `deepmind_uk_roi_policy_source()` runs offline with `USE_LOCAL_SCRAPES=true`
- **THEN** all 5 resources yield custody-hashed records whose `source_url` entries pass `osint_allowlist.yaml` with 0 `lint_license.py` violations

### Requirement: Six-Dimension Post-Breach Titanium and Carbon Safety Gate and Zone-B Failover
Cianchosaint SHALL deterministically evaluate why `Gemini Titanium` (`Fairwind Beacon`) and `Gemini 4 Carbon` remain safe after the Dec 2026 US standalone test breach while blocking consumer tiers, PII payloads, and `INTERNAL`/`RESTRICTED` cloud egress.

#### Scenario: Sanitized Enterprise or Fairwind Beacon workload passes six safety dimensions
- **WHEN** `evaluate_post_christmas_hack_model_safety` audits a non-PII `PUBLIC` workload on `gemini-titanium` or `gemini-4-carbon` under an Enterprise G-Cloud or DPC-segregated contract
- **THEN** all 6 safety proofs pass and cloud invocation is permitted

#### Scenario: Consumer tier, PII payload, or INTERNAL clearance routes strictly to local Gemma 4
- **WHEN** `evaluate_post_christmas_hack_model_safety` detects consumer data-harvesting settings, PII headers, or `INTERNAL`/`RESTRICTED` clearance
- **THEN** external cloud egress is blocked and routing fails over to local `unsloth_studio/gemma-4-26b-a4b-it-gguf`

### Requirement: CaMeL Capability Isolation, AISI CoT Monitorability, Antigravity Sandbox, and Apple Platform Security Verification
Cianchosaint SHALL enforce CaMeL (`arXiv:2503.18813`) capability separation, UK AISI CoT monitorability (`arXiv:2507.11473`) and FACTS citation grounding (`arXiv:2501.03200`), Antigravity OS-sandbox/hook rules, and Apple Platform Security Guide / Bailo DPIA checks.

#### Scenario: Untrusted external OSINT cannot invoke privileged tools under CaMeL
- **WHEN** `enforce_camel_privileged_quarantined_capability_gate` inspects a privileged tool call derived from `untrusted_external_osint` without human/policy capability elevation
- **THEN** execution is blocked fail-closed as an indirect prompt-injection risk

#### Scenario: Apple Platform Security Guide pillars and Bailo DPIA training lineage are verified
- **WHEN** `verify_apple_platform_security_and_pcc_parity` and `verify_sovereign_training_and_adapter_lineage` audit a patched `27.3.1` Apple Silicon node and a `DPIA_SIGNED` local adapter
- **THEN** SEP/SSV/EMTE/Exclaves/PCC parity passes while consumer-chat-harvested or DPIA-unsigned adapters are rejected
