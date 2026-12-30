# Change: DeepMind UK, UK & Republic of Ireland Policy Alignment, UK-Ireland 2030 Summits & Post-US-Hack Titanium/Carbon Safety

## Why
Following the Dec 24–25, 2026 standalone US cloud testing-platform breach (`BBC cw3dd82971jgo`), UK and Irish public-sector CTOs, intelligence/cyber agencies (`UKIC` + `NCSC-IE` / `GNCCB` / `NICSC`), educators, and regulators need a reproducible data-engineering and governance pipeline demonstrating: (1) how **Google DeepMind UK (London HQ)** and **Google Ireland (Dublin GSEC)** align across **infrastructure, training, regulations, and bilateral policy** with UK Government policy (*Dec 11, 2025 DSIT/AISI 36-Month MoU*, *AI Opportunities Action Plan*, *NCSC Secure AI Guidelines*, *G-Cloud 364167089078064*), Republic of Ireland policy (*National Digital & AI Strategy 2025–2030*, *AI Office of Ireland*, *EU AI Act Codes*, *Irish DPC GDPR Art. 35*, *National Cyber Security Bill 2026* / NIS2), and the **Liverpool 2025 & Cork 2026 UK–Ireland 2030 Summits**; and (2) why **Gemini Titanium** (`Fairwind Beacon`) and **Gemini 4 Carbon** remain verifiably safe to use across 6 architectural, Kerckhoffs, **CaMeL** (`arXiv:2503.18813`), **AISI CoT Monitorability** (`arXiv:2507.11473`), **Antigravity OS sandbox**, and **Apple Platform Security Guide** (`apple-platform-security-guide.pdf`) dimensions.

## What Changes
- **Códeolas Catalog & Ecosystem Docs**: `packages/codeolas/catalog/deepmind_antigravity_apple_security.yaml` (28+ primary `deepmind.google/blog`, `antigravity.google/docs`, DeepMind arXiv/*Nature* papers, `apple-platform-security-guide.pdf`, and UK/ROI statutory guides) + extended `dlt_sources/google_ai_ecosystem_docs.py` + `osint_allowlist.yaml`.
- **5-Table Allowlisted Policy & Literature DLT Source**: `sruth/cianchosaint/dlt_sources/cianchosaint/policy_alignment/deepmind_uk_roi_policy_pipeline.py`.
- **Executable Post-Hack Safety, CaMeL, AISI CoT, Antigravity Sandbox & Apple Platform Security Verifier**: `sruth/cianchosaint/meaisinfhoghlaim/intranet_governance/deepmind_titanium_carbon_safety_verifier.py`.
- **Agent Tools, Authoritative Handbook, 4 Case Studies & READMEs**: Wired across all 6 Cianchosaint root agents with ADK 2.16 HITL + clearance gates, full handbook, 4 offline-runnable case studies, README integration, and pytest coverage.

## Impact
- Affected specs: `deepmind-uk-roi-policy-and-model-safety`
- Affected code: `packages/codeolas/catalog/`, `dlt_sources/google_ai_ecosystem_docs.py`, `sruth/cianchosaint/dlt_sources/cianchosaint/{common,policy_alignment}/`, `sruth/cianchosaint/meaisinfhoghlaim/intranet_governance/`, `sruth/cianchosaint/agents/cianchosaint/`, `sruth/cianchosaint/docs/`, `sruth/cianchosaint/tests/intranet_governance/`, `README.md`, `sruth/cianchosaint/README.md`
- Strict invariants: `BUSL-1.1 v2`, zero cross-`sruth` imports, `leabharlann/` read-only, local Zone-B air-gapped state untouched, zero personal/vault references, `allow_cloud_egress: False` on `INTERNAL`/`RESTRICTED` tiers.
