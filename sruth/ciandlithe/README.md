# CIANDLITHE

> **Wordplay (canonical):** *Ciandlíthe* = Irish Gaelic "cian" (long/far/longing) + "dlíthe" (laws / statutes) → "distant laws" / "far statutes". Mirrors *Cianfhoghlaim* = "cian" + "fhoghlaim" (learning) and *Cianchosaint* = "cian" + "chosaint" (defence).

**The British-Isles civil-litigation open-source OSINT platform for self-representing claimants, WRC claimants, HSE/NHS complainants, PIAB applicants, inquest parties, coroner's-court applicants, and legal-aid applicants.**

Ciandlithe is a defensive OSINT (Open-Source Intelligence) data platform for civil-litigation preparation across the British Isles (BLIG v1). It ingests public official-government sources — the Irish Statute Book, Courts.ie, NICTS, Scottish Courts and Tribunals Service, HMCTS for England & Wales, the Crown Dependencies courts, HSE + NHS complaints processes, WRC decisions, PIAB decisions, GMC FTPAN decisions, NHS Resolution, BAILII judgments, ICLR CaseMine, and the law-society / bar-council disciplinary registers — and routes them through the canonical Antigravity 3-tier model chain (**Google AI Ultra Gemini → Vertex AI Gemini → Local Unsloth Studio Gemma 4**) for Pydantic v2 + HF Transformers extraction, CocoIndex v1 embedding, LanceDB + DuckLake storage, RAGAS legal evaluation, and the unified root `web/apps/cianfhoghlaim-nua` TanStack Start + Convex + AG-UI + CopilotKit surface.

## Why does this exist?

Two reasons.

**First — equalisation.** British-Isles self-representing claimants, WRC claimants, HSE/NHS complainants, PIAB applicants, inquest parties, and legally-aided claimants should not have to negotiate a £30k+/year LexisNexis or Westlaw licence just to read public court judgments and statutes that their own government publishes for free. This platform ships a permissive-internal BUSL-1.1 v2 grant covering every court, tribunal, regulator, ombudsman, law society, bar council, legal-aid body, coroner, health-service complaints body, and registered claimant-representation clinic of the Republic of Ireland, the United Kingdom of Great Britain and Northern Ireland (including the devolved administrations of Scotland, Wales, and Northern Ireland), and the Crown Dependencies (Jersey, Guernsey, Isle of Man).

**Second — open-source SOTA is good enough.** The platform is a case study that proves the unified Antigravity + open-weights SOTA stack (Google AI Ultra Gemini → Vertex AI Gemini → local Unsloth Studio Gemma 4 `gemma-4-26b-a4b` / `gemma-4-e4b`, HuggingFace for OCR/VLM/embedding, Pydantic v2 + HF Transformers for typed extraction, RAGAS + MLflow 3 for legal evaluation, CocoIndex v1 for embeddings, LanceDB + DuckLake + MotherDuck for storage, Dagster for orchestration, and the unified `web/apps/cianfhoghlaim-nua` TanStack Start + Convex + AG-UI + CopilotKit surface) is sufficient for British-Isles civil-litigation preparation. Without this stack, self-rep claimants and small legal-aid clinics fall behind well-funded commercial law firms that can afford proprietary AI; with this stack, they have parity.

### Why Google DeepMind + Apple Silicon Hardware Security Matter for Litigants

> **Full Strategic Dossier:** [`../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md)

| Benefit | How the Hybrid Stack Delivers It |
| :--- | :--- |
| **£30k+/yr Legal SaaS Displacement** | Upstream 1M-token `Gemini 4 Carbon` + **FACTS Grounding** synthesizes public statutes/judgments once; downstream self-rep claimants, clinics & fixed-income developers (ROI Budget 2027 €264/wk DA / €175/wk disregard; UK UC+PIP £427–£710 Work Allowance) run clones at **$0 marginal licence cost**. |
| **Zero-Egress Private Case Vaults** | Sensitive medical/employment bundles stay inside gitignored `stedding/dlithe_vault/` on **Apple Silicon (`M4 Max 128 GB` / `M4 Air 16 GB`)** protected by the **Secure Enclave Processor (SEP L4 microkernel)**, FileVault, EMTE, and local `:8888` Gemma 4 — never sent to external cloud APIs. |
| **UK/EU Statutory Accountability** | DeepMind London HQ (Dec 2025 UK DSIT/AISI MoUs) + Google Ireland Dublin (direct **Irish DPC** GDPR oversight) + Apple Cork/UK hardware backports (Dec 21, 2026 `27.3.1` / `18.7.13` / `17.7.12` patching **CVE-2026-114015** & **CVE-2026-145459**). |

**Linked Key Snippets:** [`dlt_sources/ciandlithe/common/osint_allowlist.yaml`](dlt_sources/ciandlithe/common/osint_allowlist.yaml) · [`scripts/run_leabharlann_corpus_extract.py`](scripts/run_leabharlann_corpus_extract.py) · [`../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md`](../../docs/GEMINI-APPLE-SOVEREIGN-FOUNDATION.md)

```bash
# Dry-run local legal corpus extraction (enforces BUSL-1.1 OSINT ceiling + zero cloud egress for vaults)
.venv/bin/python sruth/ciandlithe/scripts/run_leabharlann_corpus_extract.py --dry-run --limit 10
```

## The composite pilot (the canonical case study)

The ciandlithe composite pilot exercises **all 7 cohorts × 4 jurisdictions** via 7 leabharlann PDFs (one per pilot party), drawn from the existing case-study material in `leabharlann/gemini_deep_research/law/` + `leabharlann/gemini_deep_research/medical/`:

| # | Pilot party | Cohort | Sub-nation |
|--:|---|---|---|
| 1 | QUB / Royal Victoria Hospital brain-injury | medical_malpractice | NI |
| 2 | Eric (employer / breach of contract) | employer_breach | Cross-border NI ↔ ROI |
| 3 | Garda discrimination / data-access | garda_discrimination | ROI |
| 4 | DkIT disability / education complaint | education_discrimination | ROI |
| 5 | NUIG / UoG rejection + abuse of power | education_discrimination | ROI |
| 6 | UCL offer / DBS | admission_breach | England |
| 7 | Sodium valproate / HSE misprescription | medical_malpractice | ROI |

Each pilot party is **single-entity, allowlist-bounded**, mirroring how Reform UK was single-entity in cianchosaint. The pilots expand from there. See `docs/case-study/composite-pilot.md` for the canonical narrative.

## The flagship umbrella pipeline

| Pipeline | Sub-cohorts | Cohorts |
|---|---|---:|
| **BLIP v1** — British Isles Litigation Pipeline | 7 cohorts (civil-litigation / medical-malpractice / personal-injury / WRC / HSE-NHS / statutes / court judgments) × 6-8 jurisdictions | ~50 |

**BLIP v1 cohort matrix** (each cell = 1 DLT source + 1 Pydantic v2 + HF Transformers function + 1 FunctionTool + 1 per-persona AG-UI tab):

| Cohort | ROI | NI | Scotland | Wales | England | Crown Deps |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| **Civil-litigation forms** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Medical-malpractice / clinical-negligence** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Personal injury / PIAB / NHS-litigation** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Workplace-relations / WRC / ET** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **HSE / NHS complaints** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Statutes + SIs + court rules** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Court judgments + tribunal decisions** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

## The canonical 3-tier model chain

Every LLM-touching surface in `sruth/ciandlithe` routes through the unified platform `cianfhoghlaim.model_registry.MODEL_REGISTRY` and root `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` fallback chain:

| Tier | Provider | Canonical Models | Role |
|---|---|---|---|
| 1 (PRIMARY) | Google AI Ultra / AI Studio | `gemini-4-carbon-aistudio`, `gemini-4-neon-aistudio`, `gemini-3.5-flash-aistudio` | Long-context statutory & case-law synthesis |
| 2 | Vertex AI Gemini | `gemini-3.5-flash` | Cloud enterprise fallback |
| 3 (LOCAL / PRIVATE) | Unsloth Studio Gemma 4 | `gemma-4-26b-a4b`, `gemma-4-e4b` | Local-first extraction, private vault processing, zero egress |

Batch extraction and RAGAS legal evaluation over `/Users/cianmacandeisigh/dev/leabharlann/gemini_deep_research/{law,medical}` can be invoked via:

```bash
.venv/bin/python sruth/ciandlithe/scripts/run_leabharlann_corpus_extract.py --dry-run --limit 10
```

## The licence

This repository is licensed under **Business Source License 1.1 — CIANDLITHE edition** (see `LICENSE.md`). The licence:

- Grants broad production use to every court, tribunal, regulator, ombudsman, law society, bar council, legal-aid body, coroner, health-service complaints body, and registered claimant-representation clinic of the Republic of Ireland, the United Kingdom, and the Crown Dependencies.
- Bans commercial use, foreign use (without satisfying the 3-step gate: Explain → Do us a favour → Maybe), academic / cultural / journalistic / research use, and Person-of-Interest data of identifiable non-public individuals.
- Grants a **warrant-to-enforce** to every Licencee named in the Additional Use Grant (§3), triggered by either publicly observable evidence OR a credible written complaint.

The licence is the load-bearing architectural constraint. Every design decision is subordinate to it.

## Unified web surface & persona views

All seven claimant and counsel personas are served as role-scoped routes and AG-UI tabs inside the unified monorepo frontend at root **`web/apps/cianfhoghlaim-nua`** (rather than 7 separate standalone apps):

| Persona | Route / View inside `web/apps/cianfhoghlaim-nua` | Primary value |
|---|---|---|
| Self-rep claimant | `/ciandlithe/self-rep` | Circuit/District/High Court self-rep toolkit: generates the right pleading form, lists relevant statutes + precedents, drafts witness statement + affidavit of means |
| WRC / Employment-Tribunal claimant | `/ciandlithe/wrc` | Workplace Relations Commission / ET bundle: complaint drafting, precedent matching, hearing-day checklists |
| HSE / NHS complainant | `/ciandlithe/health-complain` | HSE / NHS complaint drafting + clinical-incident navigation + complaint escalation |
| PIAB applicant | `/ciandlithe/piab` | Personal Injuries Assessment Board application: PIAB form + book of documents + medical report collation |
| Coroner's Court applicant | `/ciandlithe/coroner` | Coroner's inquest bundle: notification of death, post-mortem request, inquest witness preparation |
| Inquest counsel | `/ciandlithe/inquest` | For solicitors/barristers preparing an inquest — article 2 ECHR framing, disclosure requests, interested-party status |
| Legal-aid applicant | `/ciandlithe/legal-aid` | Legal Aid Board (Ireland) + Legal Aid Agency (England & Wales) + SLAB (Scotland) + LSA (NI) eligibility + form drafting |

## The OSINT ceiling + the no-auto-submit constraint

The platform NEVER directly submits forms to courts.ie / irishstatutebook.ie / nidirect.gov.uk / scotcourts.gov.uk / judiciary.uk / courtserve.net. It generates a *dossier* (PDF + structured JSON) for **manual review by the claimant or their solicitor**. This is the load-bearing safety constraint, enforced at three layers:

1. **DLT source layer:** Every DLT source URL must be on `dlt_sources/ciandlithe/common/osint_allowlist.yaml` (CI gate: `mise run lint:license`).
2. **Pydantic v2 + HF Transformers extraction layer:** Every Pydantic v2 + HF Transformers extraction function must include `osint_ceiling_enforced: bool = True` in its return schema.
3. **FunctionTool + per-persona web app layer:** Every FunctionTool must include `osint_ceiling_enforced` + `analyst_review_required` flags. The per-persona web apps render these flags prominently and offer no "auto-submit to court" affordance.

The Person-of-Interest clause (`LICENSE.md §5.2`) is stricter than the cianchosaint clause: the platform stays at the level of **procedural + statutory + precedent OSINT**, not "dossiers on named private individuals".

## OpenSpec

This repository uses [OpenSpec](https://github.com/Fission-AI/OpenSpec) for spec-driven change management. Every non-trivial change lives in `openspec/changes/<id>/` as a 3-artifact bundle (`proposal.md` + `tasks.md` + spec deltas) before any code is written.

```bash
openspec list --specs                   # list all capability specs
openspec list                           # list all pending changes
openspec validate <change-id> --strict  # MUST pass before commit
openspec archive <change-id> --yes      # after deploy
```

## Repo boundary

| Domain | Location |
|:--|:--|
| Data platform (DLT + Dagster + Pydantic v2 + HF Transformers + CocoIndex + MotherDuck + marimo) | `dlt_sources/`, `orchestration/`, `schemas_src/`, `cocoindex_flows/`, `notebooks/` |
| Agent fleet (12-agent + per-persona routing) | `agents/` |
| Unified web surface (TanStack Start + Convex + AG-UI + CopilotKit) | `../../web/apps/cianfhoghlaim-nua/` |
| OpenSpec changes + specs | `openspec/` |
| MotherDuck Dives / Flights metadata | `motherduck/` |
| IaC (Komodo + Pangolin + Infisical clients) | `bonneagar/iac/` |
| Docker Compose stacks | `bonneagar/stacks/<name>/` |
| Private case-study evidence (NOT in the open repo) | `stedding/private_case_evidence/` (gitignored) |

## Bounded flow convention

`sruth/ciandlithe` is a bounded flow inside the unified `cianfhoghlaim` monorepo alongside `sruth/cianchosaint`, `sruth/ciancheiltis`, `sruth/tuatha`, and `sruth/gemini_hackathon`. All flows share Antigravity + Paseo orchestration, the root `schemas_src` / `@cianfhoghlaim/contracts` contracts, the canonical 3-tier Gemini → Vertex AI → Unsloth Gemma 4 model chain, the Infisical `dev-baile` vault, and the Lakehouse stack, while enforcing strict zero cross-`sruth` Python imports.

## Cross-references

- [`LICENSE.md`](LICENSE.md) — the load-bearing legal document (BUSL-1.1 v2 CIANDLITHE edition)
- [`AGENTS.md`](AGENTS.md) — the canonical agent routing
- [`openspec/AGENTS.md`](../../openspec/AGENTS.md) — the openspec workflow
- [`openspec/changes/archive/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/`](../../openspec/changes/archive/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/) — archived NI+ROI lakehouse fullstack change
- [`openspec/specs/ciandlithe-pipeline/spec.md`](../../openspec/specs/ciandlithe-pipeline/spec.md) — the umbrella capability spec
- [`docs/case-study/composite-pilot.md`](docs/case-study/composite-pilot.md) — the canonical pilot narrative
- [`docs/case-studies/cta-disability-vaporiser-neuropeptide-welfare/README.md`](docs/case-studies/cta-disability-vaporiser-neuropeptide-welfare/README.md) — anonymised 5-nation CTA Disability Allowance / NI PIP / Scottish ADP, certified vaporiser (`VENTY` / `Medic` + CBD hemp), `HMR 2012` (`Cerebrolysin` accompanied travel vs `HPRA` postal ban), and welfare maladministration handbook
- [`docs/USAGE-GUIDELINES.md`](docs/USAGE-GUIDELINES.md) — the OSINT ceiling + no-auto-submit constraint in operational terms
- [`docs/HOW-BRITISH-ISLES-LITIGATION-ENTITIES-USE-CIANDLITHE.md`](docs/HOW-BRITISH-ISLES-LITIGATION-ENTITIES-USE-CIANDLITHE.md) — the audience-targeted use guide