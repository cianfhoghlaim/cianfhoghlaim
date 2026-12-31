# Academic Foundations, Software Engineering Schematics & 2012–2026 Intellectual Lineage

> **Canonical Handbook #17** — Demonstrates how Cian Mac an Déisigh / Cian Mac Liatháin's University of Galway (**Student ID `11476078`**) **Honours Mathematics (`mata/`)**, **Higher Diploma in Software Design & Development (`software_development/`)**, **Mathematics & Computing Education (`education/`)**, and **Gaeilge (`irish/`)** handwritten study plans, solved assignments, and schematic taxonomies directly inform the architecture of `cianfhoghlaim`, `meaisinfhoghlaim`, `bonneagar`, and `sruth/*`.
>
> **Machine-Readable Single Source of Truth:** [`schemas_src/academic_foundations/uog_handwritten_and_assignment_catalog.py`](../schemas_src/academic_foundations/uog_handwritten_and_assignment_catalog.py) · **DLT Pipeline (20 Collections):** [`dlt_sources/local/academic_context_source.py`](../dlt_sources/local/academic_context_source.py) · **MCP #9 Tools:** `design-system` (`list_se_schematics_and_org_models`, `search_academic_foundations`, `map_repo_path_to_academic_modules`) · **Turn-0 Hook Auto-Recall:** [`scripts/hooks/antigravity_context_inject.py`](../scripts/hooks/antigravity_context_inject.py).

---

## 1. Intellectual Lineage Timeline (`2012` → `2026`)

```mermaid
flowchart LR
    T1["2012–2013 · Early Law & Econ<br/>past/<br/>Bunreacht Child Protection<br/>EC422 Econometrics"]
    T2["2019–2020 · BME & Gaeilge<br/>education/ + irish/<br/>49+ Lesson Plans · GeoGebra .ggb<br/>Plickers · GA101–GF107"]
    T3["2020–2021 · Honours Maths<br/>mata/ (9 Collections)<br/>ST311/312 · CS402 Crypto<br/>CS4423 Networks · MP491/307<br/>MA378 Anailís Uimhriúil"]
    T4["2021–2022 · HDip Software Dev<br/>software_development/ (7 Modules)<br/>CT537 SE Methods · CT511 EERD<br/>CT861 Athbhreithniú CAOS<br/>CT853 · CT870 · CT874 · CT545"]
    T5["2026 · Cianfhoghlaim Monorepo<br/>7 Sagas · 2,000+ Commits<br/>BIEP v3 · meaisinfhoghlaim<br/>bonneagar · sruth/*"]

    T1 --> T2 --> T3 --> T4 --> T5
```

---

## 2. All 8 Canonical Software Engineering, Database & CAOS Schematics (`CT537` · `CT511` · `CT861`)

Generated deterministically via `uv run python scripts/docs/generate_se_schematics_svgs.py` — applying every formal schematic and project-organisation model from [`se_exam_prep_cian.pdf`](https://github.com/cianfhoghlaim/leabharlann/blob/leabharlann-main/ollscoil_na_gaillimhe/software_development/software_engineering_1/se_exam_prep_cian.pdf), [`eerd_ca2_3.pdf`](https://github.com/cianfhoghlaim/leabharlann/blob/leabharlann-main/ollscoil_na_gaillimhe/software_development/ct511_databases/assignment_2/eerd_ca2_3.pdf), and [`athbhreithni_caos.pdf`](https://github.com/cianfhoghlaim/leabharlann/blob/leabharlann-main/ollscoil_na_gaillimhe/software_development/ct861_computer_architecture_and_operating_systems/athbhreithni_caos.pdf) directly onto `cianfhoghlaim`:

### 2.1 SDLC, 7 Process Methodologies, PMBOK/PRINCE2, CMMI 1–5 & McCall Quality Atlas (`CT537` pp. 1–5)
![SDLC, 7 Process Methodologies, PMBOK, CMMI & McCall Quality Atlas](assets/schematics/01-se-sdlc-and-project-organisation-models.svg)

### 2.2 Formal UML 2.5 Class Diagram (`CT537` pp. 6, 8 — Library Class Diagram Pattern)
![Formal UML 2.5 Class Diagram — Core Domain Hierarchy](assets/schematics/02-uml-class-diagram-core-domain.svg)

### 2.3 Enhanced Entity-Relationship Diagram — Chen / Crow's-Foot EERD (`CT511` MOM&POP EERD Pattern)
![Enhanced Entity-Relationship Diagram — Unified Lakehouse](assets/schematics/03-chen-crowsfoot-eerd-lakehouse.svg)

### 2.4 Formal UML Use Case Diagram & Page-7 Specification Template (`CT537` pp. 6–7)
![Formal UML Use Case Diagram & Specification Template](assets/schematics/04-uml-use-case-diagram-actors-boundaries.svg)

### 2.5 Formal UML Activity Diagram with 5 Swimlanes & Parallel Fork/Join Bars (`CT537` p. 6)
![Formal UML Activity Diagram with Swimlanes](assets/schematics/05-uml-activity-swimlane-pipeline.svg)

### 2.6 Formal UML Sequence / Interaction Diagram (`CT537` p. 6 — Auth → ADK 2.16 → AG-UI SSE)
![Formal UML Sequence / Interaction Diagram](assets/schematics/06-uml-sequence-interaction-agui-auth.svg)

### 2.7 Formal Orthogonal UML Behavioral State Machine (`CT537` pp. 9–10 — Coffee-Maker / Car-Wash Pattern)
![Formal Orthogonal UML Behavioral State Machine](assets/schematics/07-uml-state-machine-airgap-and-tuatha.svg)

### 2.8 Data Flow Diagram (DFD L0/L1), UML Component Isolation, Deployment & `CT861` CAOS Memory Hierarchy
![DFD, UML Component, Deployment & CT861 CAOS Memory Hierarchy](assets/schematics/08-dfd-component-deployment-caos-hierarchy.svg)

---

## 3. Full 14-Module Personal Artefact → Abstract Principle → Repository Matrix

| Module Code | Programme & Year | Personal Handwritten / Authored Artefacts (`leabharlann/ollscoil_na_gaillimhe/`) | Abstract Principle Extracted | Concrete Realisation Across `cianfhoghlaim` |
| :--- | :--- | :--- | :--- | :--- |
| **`CT537`** | HDip CS (`2021–22`) | `se_exam_prep_cian.pdf` (10pp handwritten SDLC, 7 methodologies, PMBOK, CMMI, UML Class/State solutions), `software_eng13_14..19_20.PDF` | High cohesion / low coupling; Parallel Dev integration risk; Throwaway Prototyping; CASE codegen tradeoffs; full UML suite | [`docs/REPOSITORY-HISTORY-RETROSPECTIVE.md`](REPOSITORY-HISTORY-RETROSPECTIVE.md), `openspec/`, `schemas_src/`, `web/apps/cianfhoghlaim-nua/` |
| **`CT511`** | HDip CS (`2021–22`) | `assignment_2/eerd_ca2_3.pdf` (`MOM&POP EERD`), `ct511_databases_ca1_finished.docx`, `databases_ca2_3.docx`, `sql_test_cian.docx` | Weak entities, multivalued/derived attributes, disjoint (`d`) vs overlapping (`o`) specialization lattices, 3NF/BCNF | `schemas_src/` (`900` models), `dlt_sources/`, `bonneagar/stacks/lakehouse/`, `convex/` |
| **`CT861`** | HDip CS (`2021–22`) | `athbhreithni_caos.pdf` (8pp handwritten revision), `ct861_assignment_2_report.docx`, `capture1.pcapng`, `ping1.pcapng` | RISC energy efficiency, 6-tier memory hierarchy, locality of reference, interrupt-driven DMA vs polling, packet inspection | Apple Silicon M4 Max + ARM64 `arm1-oci`, `0400` RAM `tmpfs` Locket v0.4.0, Pangolin/Newt WireGuard, Dagster sensors |
| **`CT853`** | HDip CS (`2021–22`) | `CT853 Assignment Cian Mac Liatháin.pdf`, `Bubble Sort Correctness.pdf`, `algorithms-2 2.jpg` | Loop invariants, pre/postconditions, formal termination & correctness proofs | `web/apps/cianfhoghlaim-nua/tests/bombadil/` (LTL), Dagster R1–R6 conformance, PR-STV Droop termination |
| **`CT870` · `CT874` · `CT545`** | HDip CS (`2021–22`) | `ct870/Assignment 1..3.docx` + Firebase SPAs, `ct874/assignment_7/university_class.pdf`, `ct545/assignment2_cian_mac_liath_in/car_showroom.java` | Bounded generics, polymorphism, producer-consumer synchronization, static edge web hosting | `web/apps/cianfhoghlaim-nua/` (`<75 KiB` Workers), `web/hono-api/`, `meaisinfhoghlaim/document_factory/`, `cocoindex_flows/` |
| **`CS402`** | Hons Maths (`2020–21`) | `Cryptography Exam Prep.pdf`, `CS402- Past Paper 2019 Answers.pdf`, `Assignment 2/cs402.py`, `A2Q2-2.jpg`, `EllipticCurves.pdf` | Finite fields $GF(p)$, elliptic curves, ElGamal, number-theoretic hardness | `sruth/crypteolas/`, `packages/web3-credentials/`, Shamir $GF(2^{521}-1)$ & hybrid `X25519+ML-KEM-768` / `Ed25519+ML-DSA-65`, `Step-CA` |
| **`CS4423`** | Hons Maths (`2020–21`) | `CianMacLiatháin_Exam.pdf`, `CianMacLiatháin_Exam 2.pdf`, `Exam Prep.pdf`, `1ai-5.jpg`, `networks01..09.ipynb`, `ireland.adj` | Bipartite projections, BFS, degree/eigenvector/betweenness centrality, bow-tie graphs, hubs & authorities | 8-nation Curriculum Equivalency Sankey, `Cognee`/`Memgraph`/`FalkorDB`/`Graphiti` KGs, Garda/PSNI `H3` CNI cascades |
| **`ST311` · `ST312` · `ISLP`** | Hons Maths (`2020–21`) | `report1..9_cian_mac_liathain.Rmd`, `assignment_2_anova.Rmd`, `assignment_3_logistic_regression.Rmd`, `st312_11476078_cian_mac_liathain.pdf`, `ISLP_labs/Ch02..13.ipynb` | Non-parametric Wilcoxon/Sign tests, GLMs, ANOVA, logistic regression, diagnostics, resampling & regularization | `agents/adk/tools/party_discourse_statistics.py`, `british_isles_party_analytics.py`, `motherduck/`, `RAGAS` evals |
| **`MP491` · `MP307`** | Hons Maths (`2020–21`) | `cian_mac_liathain_assignment_1 & 2.pdf`, `summer_exam_11476078_cian_mac_liathain.pdf`, `2a2020.jpg`, `11476078 MP307.pdf`, `lab1_queue.ipynb` | Phase-plane stability, Hopf bifurcations, $M/M/1$ & $M/M/c$ queueing backpressure, feedback control loops | LiteLLM/Pangolin gateway rate queues, Tuatha adaptive difficulty, Sync Loop convergence, bi-temporal stock→UX feedback |
| **`MA378`** | Hons Maths (`2020–21`) | `11476078_ma378_exam.pdf`, **`Anailís Uimhriúil.pdf`**, `anail_s_numerical.pdf`, `11476078_problem_sheet_1_final.pdf`, `Lab1_CianMacLiathain.m` | Floating-point conditioning, spline/PCHIP interpolation, iterative convergence, **higher STEM through Gaeilge** | 4-bit/FP8 quantization error bounding (`Unsloth` Gemma 4), `768-d` cosine conditioning, bilingual EN/GA STEM mandate |
| **`BME` · `GA101–GF107` · `PAST`** | UoG (`2012–20`) | `11476078_educational_autobiography.docx`, 49+ lesson plans + `.ggb` GeoGebra applets, Plickers R data, `The Child agus Bunreacht na hÉireann.doc` | Formative assessment loops, visual mathematical scaffolding, academic Irish writing, constitutional child protection | `BIEP v3`, 12-principle NCCE overlay, Statutory Safeguarding Drawer, `sruth/ciancheiltis/`, `dev_pedagogy_source.py` |

---

## 4. Agentic Automation Loop (Zero-Prompt Recall)

Every new agent session now automatically receives these schematics and mathematical/CS bridges through **4 redundant layers**:
1. **Turn-0 `PreInvocation` Hook (`< 150 ms` SQLite FTS5):** [`scripts/hooks/antigravity_context_inject.py`](../scripts/hooks/antigravity_context_inject.py) queries `stedding/dev_telemetry/active_lessons_cache.db` (seeded via `dev_pedagogy_source.py` from `schemas_src/academic_foundations/`).
2. **MCP #9 (`design-system`):** [`scripts/mcp/design-system-server.py`](../scripts/mcp/design-system-server.py) exposes `list_se_schematics_and_org_models`, `search_academic_foundations`, and `map_repo_path_to_academic_modules`.
3. **Codebase Indexing (`ccc`):** [`.cocoindex_code/guides.yml`](../.cocoindex_code/guides.yml) and [`.cocoindex_code/settings.yml`](../.cocoindex_code/settings.yml) surface this handbook and `schemas_src/academic_foundations/` on semantic queries.
4. **Governance & OpenSpec:** [`AGENTS.md`](../AGENTS.md), [`GEMINI.md`](../GEMINI.md), and [`openspec/specs/academic-foundations-and-agentic-recall/spec.md`](../openspec/specs/academic-foundations-and-agentic-recall/spec.md) enforce schematic and module grounding on every architecture/modelling task.
