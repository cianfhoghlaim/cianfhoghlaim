# 05 — Agentic & Infrastructure-as-Code (`IaC`) Deep-Research Prompt Blueprint

> **Extends [`TANGENT-FORK-PROMPT-TEMPLATE.md`](../../TANGENT-FORK-PROMPT-TEMPLATE.md)**: Reproducible declarative architecture and prompt specification for extending this anonymised CTA disability, medical-device, and welfare-statistics pipeline to additional conditions or devolved British-Isles jurisdictions (`Scotland`, `Wales`, `Crown Dependencies`).

## 1. Declarative IaC & Data-Pipeline Topology

Every component in this vertical slice is reproducible from code with zero manual clicks, zero cloud PII egress, and deterministic `USE_LOCAL_SCRAPES=true` CI execution:

```yaml
vertical_slice: ciandlithe_cta_disability_vaporiser_neuropeptide_welfare_v1
licence_posture: BUSL-1.1-v2-CIANDLITHE (PoI-guarded, OSINT-allowlisted, no-auto-submit)
model_routing:
  zone_a_public_research:
    tier_1: gemini-4-carbon-aistudio / gemini-4-neon-aistudio
    tier_2: vertex-ai-gemini (ai.cianfhoghlaim.ie Pangolin Gateway)
  zone_b_private_local_drafting:
    tier_3_only: unsloth/gemma-4-26B-A4B-it-GGUF (http://127.0.0.1:8888/v1, zero cloud egress)
layers:
  openspec: openspec/changes/2026-12-30-ciandlithe-cta-disability-vaporiser-neuropeptide-welfare-v1/
  osint_allowlist: sruth/ciandlithe/dlt_sources/ciandlithe/common/osint_allowlist.yaml
  codeolas_catalog: packages/codeolas/catalog/law_statutes.yaml
  dlt_source: sruth/ciandlithe/dlt_sources/ciandlithe/cross/cta_disability_meds_and_welfare_stats.py
  pydantic_schemas: schemas_src/extractors/sruth_cta_disability_welfare.py
  duckdb_engine: sruth/ciandlithe/case_studies/cta_disability_welfare_engine.py
  adk_function_tool: sruth/ciandlithe/agents/ciandlithe/tools/cta_disability_welfare_tool.py
  marimo_workbench: sruth/ciandlithe/notebooks/06_cta_disability_vaporiser_neuropeptide_and_welfare_stats.py
  verification_suite: sruth/ciandlithe/tests/test_phase12_cta_disability_vaporiser_neuropeptide_welfare.py
```

## 2. Copy-Paste Agentic Deep-Research Meta-Prompt (Zero-PII)

Use the parameterized prompt below (or generate condition-specific variants programmatically via `render_agentic_iac_deep_research_prompt()` in [`cta_disability_welfare_engine.py`](../../../case_studies/cta_disability_welfare_engine.py)) to expand to **Wales**, **Scotland (`Social Security Scotland` Adult Disability Payment)**, or additional clinical archetypes:

```markdown
# Deep-Research & IaC Expansion Task — British Isles Disability Welfare, Medical Devices & Statutory Discretion

## Hard Governance Constraints
1. **Strict Anonymisation (`PoiAnonymisationGuard`)**: Never include personal names, dates of birth, Irish PPSNs, UK NINos, NHS/CHI numbers, or private addresses. Frame all clinical and procedural examples as generalised archetypes.
2. **Jurisdictional Statutory Fidelity**:
   - **Republic of Ireland (`ROI`)**: Cite `Social Welfare Consolidation Act 2005 (ss. 210, 301, 311)`, `Equal Status Acts 2000–2018`, `IHREC Act 2014 s. 42`, `Misuse of Drugs Act 1977 s. 14`, `S.I. No. 262/2019`, and `S.I. No. 540/2003` (`HPRA`).
   - **Northern Ireland (`NI`)**: Cite `Personal Independence Payment Regulations (NI) 2016 (S.R. 2016 No. 217)`, `S.R. 2016 No. 221`, `S.R. 2018 No. 183`, `S.R. 2019 No. 77`, and `Disability Discrimination Act 1995 (NI as amended)` — NEVER cite GB `Equality Act 2010` or GB DWP regulations for NI.
   - **England / Wales (`ENG` / `WL`)**: Cite `Social Security (PIP) Regulations 2013`, `Equality Act 2010`, `S.I. 2018/1055`, and `Human Medicines Regulations 2012 (S.I. 2012/1916)`.
   - **Scotland (`SC` Phase-2)**: Cite `Social Security (Scotland) Act 2018` and *Disability Assistance for Working Age People (Scotland) Regulations 2022* (`Adult Disability Payment`, administered by `Social Security Scotland` under statutory dignity/human-rights principles).
3. **OSINT Allowlist Ceiling**: Cite only official public-sector statutory, regulator (`MHRA`, `HPRA`, `CQC`, `RQIA`, `HIS`, `HIW`), tribunal/appeals (`SWAO`, `TAS NI`, `HMCTS`), ombudsman (`Ombudsman.ie`, `NIPSO`, `PHSO`, `SPSO`, `PSOW`), and statistical (`CSO`, `NISRA`, `ONS`) portals.
4. **No Automated Form Submission**: Every emitted schema and tool payload must set `osint_ceiling_enforced = True`, `analyst_review_required = True`, and `automated_submission_allowed = False`.

## Deliverables Required
1. **Trauma & Clinical-to-Descriptor Matrix**: Map `<TARGET_CONDITION_ICD10_ICD11>` and developmental/socioeconomic determinants (referencing Walker 2013, Chu 2011, and Read *Models of Madness* where trauma-linked) to exact statutory work-restriction / reliability descriptors.
2. **Cross-Border CTA Device & Medicine Compliance Table**: Separate Schedule 2 controlled CBPM rules from (a) medical-report-documented certified thermal vaporisers (`Storz & Bickel Medic` / `VENTY`) paired with non-controlled CBD hemp and (b) `HMR 2012` 3-month non-controlled POM personal import + physical CTA accompanied-baggage travel vs `ROI HPRA` postal prohibitions.
3. **Statistical Maladministration Time-Series (`2018–2026`)**: Tabulate initial refusal rates, internal review/revision overturn rates, paper vs oral appeal overturn rates, representation lift, and statutory poverty-mitigation mechanisms (`NI Welfare Supplementary Payments` / `Scottish Adult Disability Payment` automatic healthcare-evidence gathering).
4. **Dual Claimant & Deciding-Officer Remedial-Discretion Checklist**: Operationalise purposeful construction of remedial social-security legislation where statutory wording confers administrative discretion.
```

## 3. Running Locally in Zero-Egress Mode

```bash
# Validate OpenSpec & OSINT licence ceiling
openspec validate 2026-12-30-ciandlithe-cta-disability-vaporiser-neuropeptide-welfare-v1 --strict
uv run python -c "import sys; sys.path.insert(0, 'sruth/ciandlithe'); from dlt_sources.ciandlithe.common.osint_audit import osint_audit; raise SystemExit(osint_audit())"

# Run deterministic unit tests
uv run pytest -c sruth/ciandlithe/pyproject.toml --import-mode=importlib \
  sruth/ciandlithe/tests/test_phase12_cta_disability_vaporiser_neuropeptide_welfare.py

# Launch interactive 5-tab Marimo workbench
uv run marimo edit sruth/ciandlithe/notebooks/06_cta_disability_vaporiser_neuropeptide_and_welfare_stats.py
```
