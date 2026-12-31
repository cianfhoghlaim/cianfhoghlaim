# `sruth/ciandlithe/` — British Isles Law Intelligence Graph (`BLIG v1`) & Civil-Litigation OSINT

> **Wordplay:** *Ciandlíthe* = Irish *cian* (distant/enduring) + *dlíthe* (laws/statutes).
> Bounded legal-OSINT vertical (`sruth/ciandlithe/`, zero cross-`sruth` imports) equalising statutory, precedent, and procedural preparation for self-representing claimants, WRC/ET claimants, HSE/NHS complainants, PIAB applicants, coroner/inquest parties, and legal-aid clinics across all **8 British Isles jurisdictions** (`IE`, `NI`, `SC`, `WL`, `EN`, `IM`, `JE`, `GG`) under [`LICENSE.md`](LICENSE.md) (`BUSL-1.1 v2`).

![Ciandlithe Fail-Closed OSINT Ceiling and Air-Gapped Case Vault Architecture](../../docs/assets/architecture/cianchosaint-ciandlithe-airgap-split.svg)

---

## 1. Why Ciandlíthe Exists & Why Its 4-Axis Software Stack Works

Self-representing claimants and legal-aid clinics should not face a **£30,000+/year** commercial legal-AI paywall to search public statutes, tribunal decisions, and court forms published by their own governments — nor should they ever have to upload private medical or employment records to external SaaS clouds.

| Axis | Key Third-Party Packages Combined | Compounding Architectural Benefit |
|:--|:--|:--|
| **1. Data Engineering (`BLIP v1` — 7 Cohorts × 8 Nations)** | **`dlt 1.33+`** (`osint_allowlist.yaml`) + **`Docling` / `PyMuPDF4LLM`** + **`Pydantic v2`** (`osint_ceiling_enforced=True`) + **`CocoIndex 1.4` (`EmbeddingGemma-2` `768-d`)** + **`DuckLake 1.5.5`** + **`LanceDB`** + **`Cognee` / `Graphiti`** | Ingests official statutes (`Irish Statute Book`, `legislation.gov.uk`), judgments (`Courts.ie`, `NICTS`, `SCTS`, `HMCTS`, `BAILII`), tribunal rulings (`WRC`, `ET`, `PIAB`), and regulator/complaints procedures (`HSE`, `NHS Resolution`, `GMC`) into a bi-temporal knowledge graph tracking statutory amendments and judicial citations over time. |
| **2. Web, Dossier Generation & Fillable Court Forms** | **14-Library `TanStack Start 1.0`** (`/ciandlithe/*` in [`web/apps/cianfhoghlaim-nua/`](../../web/apps/cianfhoghlaim-nua/README.md)) + **Self-Hosted `Convex`** + **`Hono 4.13` / `oRPC`** + **`BetterAuth ^1.7.30`** + **`DocuSeal 2.1`** + **`Stirling-PDF 1.2`** + **`Paperless-ngx`** | Consolidates all 7 litigant/counsel personas into one role-scoped web surface while pairing public statutory search with self-hosted one-button fillable PDF court forms (`DocuSeal` + `Stirling-PDF` Apple Pencil flattening) that **never** auto-submit to any court portal. |
| **3. Infra & Zero-Egress Apple Silicon Case Vaults** | **`Apple SEP` + `FileVault`** (`bunchloch` M4 Max) + **`Unsloth Gemma 4` (`:8888`)** + **`Pangolin EE 1.29.1`** + **`Pocket ID v3.0.0`** + **`TinyAuth v5.2.0`** + **Multi-Provider `Locket v0.4.0`** + **`rclone` (`XSalsa20+Poly1305`)** | Public precedents sync via `arm1-oci` DuckLake, whereas personal medical, employment, and affidavit bundles remain strictly inside gitignored `stedding/dlithe_vault/` on local Apple Silicon — processed exclusively by `:8888` Gemma 4 and backed up only as `archive-crypt:` ciphertext. |
| **4. Dev Stack, Grounding & Legal Evaluation** | **`Google ADK 2.16+`** + **`DeepMind FACTS` Grounding** + **`RAGAS` Legal Evals** + **`MLflow 3.18`** + **`OpenSpec v2.3`** (`opsx-ni-enforce` lexical firewall) | Enforces span-level statutory citation verification (`FACTS` + `RAGAS` faithfulness), non-accusatory evidentiary probity lint gates (`opsx-ni-enforce`), and strict `openspec validate --strict` governance before any schema or prompt ships. |

---

## 2. Fail-Closed 3-Gate OSINT Ceiling & Zero-Auto-Submit State Machine

```mermaid
stateDiagram-v2
    [*] --> AllowlistGate: Public Statute / Judgment URL
    AllowlistGate --> TypedExtraction: URL in osint_allowlist.yaml
    AllowlistGate --> Rejected: Unlisted or Private PII Target

    TypedExtraction --> RAGASProbityGate: Pydantic v2 (osint_ceiling_enforced = true)
    RAGASProbityGate --> PublicLakehouse: FACTS & RAGAS Faithfulness Pass
    RAGASProbityGate --> Quarantined: Unverified Citation / Hallucination

    PublicLakehouse --> LocalVaultJoin: Claimant Joins Private Evidence Locally (:8888 Gemma 4)
    LocalVaultJoin --> HumanReviewPacket: Structured JSON + DocuSeal/PDF Dossier (analyst_review_required = true)
    HumanReviewPacket --> [*]: Manual Claimant or Solicitor Filing (Zero Auto-Submit)
```

---

## 3. `BLIP v1` Coverage Matrix & Unified Persona Routes

Every cell in the **7-cohort × 6–8-jurisdiction** matrix maps an allowlisted `dlt` source → `Pydantic v2` extractor → `CocoIndex` LanceDB index → `ADK` `FunctionTool` → unified route in [`web/apps/cianfhoghlaim-nua/`](../../web/apps/cianfhoghlaim-nua/README.md):

| Persona | Unified Web Route | Cohorts Covered (`ROI` · `NI` · `SC` · `WL` · `EN` · `IM/JE/GG`) |
|:--|:--|:--|
| **Self-Representing Claimant** | `/ciandlithe/self-rep` | Circuit/District/High/County Court civil-litigation forms, limitation clocks, witness statements & affidavits |
| **WRC / Employment Tribunal Claimant** | `/ciandlithe/wrc` | Workplace Relations Commission (`IE`), Industrial/Fair Employment Tribunals (`NI`), Employment Tribunals (`GB`) |
| **HSE / NHS Complainant** | `/ciandlithe/health-complain` | HSE `Your Service Your Say`, NI HSC / RQIA, NHS Resolution, GMC/NMBI clinical-negligence & redress pathways |
| **PIAB / Personal-Injury Applicant** | `/ciandlithe/piab` | Injuries Resolution Board / PIAB (`IE`), NI Green Book & Judicial College personal-injury document collation |
| **Coroner's Court Applicant** | `/ciandlithe/coroner` | Notification, post-mortem disclosure, and coroner's-court procedural checklists |
| **Inquest Counsel** | `/ciandlithe/inquest` | Article 2 ECHR framing, interested-party submissions, and multi-agency disclosure trackers |
| **Legal-Aid Applicant & Clinic** | `/ciandlithe/legal-aid` | Legal Aid Board (`IE`), LSA (`NI`), LAA (`EN`/`WL`), and SLAB (`SC`) means/merits eligibility & form packets |

---

## 4. Quick Verification & Read-Only `leabharlann` Extraction

```bash
# Dry-run read-only legal/medical corpus extraction (enforces OSINT ceiling & zero vault egress)
.venv/bin/python sruth/ciandlithe/scripts/run_leabharlann_corpus_extract.py --dry-run --limit 10

# Validate OpenSpec legal pipeline specs
openspec validate --strict
```

---

## 5. Handbooks, Composite Pilot & Case Studies

- **Governance & Operational Guides:** [`LICENSE.md`](LICENSE.md) (`BUSL-1.1 v2` warrant-to-enforce & Person-of-Interest ceiling) · [`AGENTS.md`](AGENTS.md) · [`docs/USAGE-GUIDELINES.md`](docs/USAGE-GUIDELINES.md) · [`docs/HOW-BRITISH-ISLES-LITIGATION-ENTITIES-USE-CIANDLITHE.md`](docs/HOW-BRITISH-ISLES-LITIGATION-ENTITIES-USE-CIANDLITHE.md)
- **Domain Architecture & Discovery:** [`docs/architecture.md`](docs/architecture.md) · [`docs/BANGOR-NI-HEALTHCARE-REDRESS-ARCHITECTURE.md`](docs/BANGOR-NI-HEALTHCARE-REDRESS-ARCHITECTURE.md) · [`docs/EMAIL-EVIDENCE-DISCOVERY-LOOP.md`](docs/EMAIL-EVIDENCE-DISCOVERY-LOOP.md) · [`docs/TANGENT-FORK-PROMPT-TEMPLATE.md`](docs/TANGENT-FORK-PROMPT-TEMPLATE.md)
- **Worked Case Studies:** [`docs/case-study/composite-pilot.md`](docs/case-study/composite-pilot.md) (7-cohort × 4-jurisdiction pilot) · [`docs/case-studies/cta-disability-vaporiser-neuropeptide-welfare/README.md`](docs/case-studies/cta-disability-vaporiser-neuropeptide-welfare/README.md) (anonymised 5-nation CTA Disability Allowance / NI PIP / Scottish ADP & `HMR 2012` comparative analysis)
