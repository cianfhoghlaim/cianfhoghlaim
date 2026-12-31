# 01 — Official HMGCC Co-Creation Challenge Briefs & UKRI TRL Reference

> **Sources Synthesised (Local Offline Extraction from `stedding/hmgcc/`):**
> 1. `78b7c162_723371b5_1796036144.pdf` — *Challenge: Counterfeit phone finder* (10 pages, `OFFICIAL`, PDF created `2026-11-27`)
> 2. `4b8684bb_03e2305e_1772801328.pdf` — *Smart personal assistant for security researchers* (10 pages, `OFFICIAL`, PDF created `2026-03-04`)
> 3. `2df27754_aa669c80_1777361117.pdf` — *Smart personal assistant for security researchers: Clarification questions and answers* (40 pages, 114 Q&As, `OFFICIAL`, PDF created `2026-04-24`)
> 4. `a176bba9_de078709_1777299087.pdf` — *Automated audio capture and transcription for Defence wargaming* (11 pages, `OFFICIAL`, PDF created `2026-04-27`)
> 5. `Eligibility of technology readiness levels (TRL).md` — UKRI / STFC Official TRL 1–9 Definitions (`2025-05-12`)

---

## 1. Active January 14 Bid Target: *Challenge: Counterfeit phone finder* (`78b7c162_723371b5_1796036144.pdf`)

### 1.1 Executive Summary & Programme Parameters

- **Exact Challenge Title:** `Challenge: Counterfeit phone finder`
- **Core Challenge Question:** *"Can you develop a prototype that uses artificial intelligence (AI) to recognise the make and model of a mobile phone from routine 3D x-ray freight scans?"*
- **Operational Goal:** Freight hubs and mail sorting facilities routinely scan packages for prohibited items (explosives, weapons, drugs) but do not typically use these scans to identify counterfeit or modified electronic goods. The software prototype must automatically identify a mobile phone's make and model and flag potential counterfeit or modified devices at scale before officers select packages for physical opening.
- **Technology Themes:** App development, applied research, artificial intelligence, data science and engineering, machine learning, non-destructive testing, software development.
- **Funding & Commercial Structure:**
  - **Total Budget Ceiling:** **£60,000 (excluding VAT)**.
  - **Eligible Costs:** Not grant funding — HMGCC Co-Creation funds 100% of time, materials, overheads, and other indirect expenses within the £60,000 cap.
  - **Contracting Vehicle:** Commercial contracts and funding are engaged via HMGCC Co-Creation's commercial collaborator, **Cranfield University**, under unqualified acceptance of HMGCC Co-Creation terms and conditions.
  - **Awards per Challenge:** On average **two solution providers** are funded per challenge based on proposal merit. Consortium bids are encouraged within the same £60,000 maximum budget.
  - **Project Duration:** **12 weeks** (collaborative delivery with HMGCC Co-Creation in-house delivery managers working Agile by default).
  - **Minimum Maturity Floor:** **At least Technology Readiness Level (TRL) 5** (*technology basic validation in a relevant environment*) after 12 weeks.

### 1.2 Exact Two-Stage Competition Timetable (2026–2027)

| Milestone | Verbatim Date | Submission / Action Channel |
|:--|:--|:--|
| **Stage 1 competition opens** | **Monday 7 December 2026** | HMGCC Co-Creation website portal |
| **Clarifying questions deadline** | **Tuesday 5 January 2027** | Email `cocreation@hmgcc.gov.uk` (no briefing call held for this challenge) |
| **Clarifying questions published** | **Friday 8 January 2027** | Published openly to ensure fair competition |
| **Stage 1 competition closes** | **Thursday 14 January 2027** | Submit **max 1-page or 1-slide** proposal via HMGCC Co-Creation website |
| **Applicants notified of Stage 1 outcome** | **Friday 22 January 2027** | Feedback provided to both unsuccessful and invited Stage 2 applicants |
| **Stage 2 competition opens** | **Friday 22 January 2027** | Direct invitation following Stage 1 assessment |
| **Stage 2 competition closes** | **Thursday 4 February 2027** | Submit **max 6-page or 6-slide** proposal directly to `cocreation@hmgcc.gov.uk` |
| **Applicant notified of Stage 2 outcome** | **Thursday 11 February 2027** | Invitation to present at Pitch Day |
| **Pitch Day in Milton Keynes** | **Tuesday 2 March 2027** | **20-minute presentation** + Q&A with HMGCC Co-Creation team |
| **Final funding decision notified** | **Wednesday 3 March 2027** | Written notification + timely feedback for unsuccessful applicants |
| **Commercial onboarding begins** | **Friday 5 March 2027** | Mandatory **1-hour Microsoft Teams onboarding call** on this exact date |
| **Target project kick-off** | **Friday 19 March 2027** | Start of 12-week Agile execution window |

### 1.3 Technical Gap & Operational Use Case ("Evelyn Rogers & TJ")

**Identified Technical Bottlenecks ("The gap"):**
1. Existing semi-automated X-ray tools flag the *presence* of a phone, not its specific make or model.
2. Large and constantly evolving range of phone makes and models.
3. Routine scans may be **2-D**, captured at **unfavourable angles**, or **partially obscured** by other parcel contents.
4. Need for extensive, well-labelled training data to recognise subtle structural differences.
5. Legitimate manufacturing or assembly variations between production batches and factories.

**Operational Persona Walkthrough ("Evelyn Rogers & TJ"):**
- **Evelyn Rogers** is a UK customs officer screening high-throughput mail packages on a conveyor belt at a freight terminal based on intelligence that counterfeit electronics are entering the UK.
- **TJ** (technical lead) deploys the AI prototype trained on phone X-ray scans. The tool analyses internal macro-component shapes — specifically **batteries, PCBs, camera modules, and antennas** — compares them against a reference library of genuine phones, highlights divergent components/features visually, and outputs a **confidence score**.
- Evelyn uses the visual explanation and confidence score to justify opening flagged suspicious parcels while allowing genuine shipments to clear without delay.

### 1.4 Verbatim Deliverables, Requirements, Constraints & Exclusions

#### Mandatory 12-Week Deliverables (3 items)
1. **Working Prototype Demonstrator:** Demonstration reaching at least **TRL 5** that identifies different makes and models of mobile phones from X-ray scans and flags potential counterfeit/modified devices.
2. **Software & Royalty-Free Dataset Handover:** *"The software prototype and training dataset, handed over to the sponsors. Supply the dataset in an open format with a royalty-free license for internal use."*
3. **Detailed Technical Report:** Comprehensive engineering, dataset provenance, validation, and operational handover report.

#### Essential Requirements (6 clauses — 100% mandatory)
1. **Model & OEM Diversity:** *"The prototype must identify at least six different phone models. These must originate from at least three manufacturers and include a representative mix of flagship and mid-range devices."*
2. **Training Dataset & Synthetic Allowance:** *"You must build or obtain a suitable training dataset of x-ray scans. You can use synthetic renderings for part of it."*
3. **Multi-Format Scanner Ingestion:** *"The software must work with HIF, JPEG, TIFF and BMP. Ideally, it should also be compatible with proprietary lossless image formats."*
4. **Calibrated Confidence:** *"Provide a confidence score that reflects how likely the prediction is to be correct."*
5. **Visual Explainability:** *"Provide a visual explanation (for example, a heat map or component overlay) showing why the model reached its conclusion."*
6. **Extensible Retraining Without Redevelopment:** *"You must be able to retrain the solution and add more phone models without major redevelopment."*

#### Desirable Requirements (3 clauses — high-scoring differentiators)
1. **Expanded Catalogue:** *"The prototype should identify 12 different phone models from at least four different manufacturers."*
2. **Validation Accuracy Floor:** *"The prototype should classify more than 80% of phones correctly on an independent validation dataset."*
3. **Multimodal Explanation:** *"The system should explain its classification in pictures, text or both."*

#### Hard Constraints & Explicit Exclusions ("Not required")
- **On-Premises Air-Gap Handover Constraint:** *"You can develop the algorithm using cloud resources but the sponsors will want it on their own premises without access to the public cloud."*
- **Explicitly Not Required (avoid over-engineering):**
  - An AI model locked to only one X-ray scanner file type.
  - Training data that is hard or slow to build, maintain, and extend.
  - Spending the bulk of the 12-week project effort on manual dataset curation.
  - Micro-level assessment of individual discrete electronic components such as integrated circuits (ICs), capacitors, and resistors.

### 1.5 Stage 1 & Stage 2 Page Limits and Scoring Rubrics

| Gate | Strict Format Cap | Exclusions from Page Cap | Assessment Criteria |
|:--|:--|:--|:--|
| **Stage 1** (closes **14 Jan 2027**) | **Max 1 page OR 1 slide** (HMGCC reserves the right to stop reading if breached) | Title pages, references, personnel CVs, organisational profiles | **Desirability ONLY:**<br>1. *Challenge alignment:* Achieves all 6 essential requirements? How many desirables achieved? Something users want?<br>2. *Government & Dual-Use benefit:* User benefit well described? Dual-use commercial markets identified?<br>3. *Ambition:* Incremental step vs **significant leap** in capability? Introduces a **new idea**? |
| **Stage 2** (closes **4 Feb 2027**) | **Max 6 pages OR 6 slides** (HMGCC stops reading after page/slide 6; tables/diagrams/risk logs count inside limit) | Title pages, references, personnel CVs, organisational profiles | **1. Feasibility:** Technical credibility & overlooked risks of MVP; likelihood of reaching **or exceeding** TRL 5; team technical & PM track record.<br>**2. Desirability:** Essential/desirable coverage; gov & dual-use benefit; ambition & uniqueness to applicant.<br>**3. Viability:** Post-Stage-1 & commercial exploitation route + rough future costings; Value for Money (VfM) & justified cost breakdown; Agile delivery plan with **Gantt chart** & sprint outcomes.<br>**4. Budget:** Within £60,000 (ex VAT) scope & good VfM. |

### 1.6 IP, Security, Sanctions & Statutory Compliance Clauses

- **Intellectual Property (FAQ #1):** Project IP belongs **exclusively to the solution provider**, granting the Authority a **non-exclusive, royalty-free licence** (plus the open-format royalty-free internal-use training dataset handover). Follow-on Phase 2 funding may be made available if the delivered MVP is judged feasible, viable, and desirable (FAQ #6).
- **Clearances & Protective Marking (Eligibility & FAQ #9):** No security clearance required to apply; work is conducted at **`OFFICIAL`**, though HMGCC may request project personnel undertake **BPSS** (Baseline Personnel Security Standard) checks or equivalent.
- **Sanctions & Component Sourcing (Eligibility & FAQ #12):** Providers or direct collaborators from countries under UK government trade sanctions and/or arms embargoes are **ineligible**. Sourcing electronic components from restricted countries is acceptable during feasibility **provided** it does not breach UK trade restrictions or arms embargoes.
- **National Security & Supply-Chain Governance ("Further considerations"):** Solutions and supply chains must align with the **National Security and Investment (NS&I) Act**, **NPSA + NCSC Trusted Research and Secure Innovation** guidance, the **Secure Innovation Action Plan**, and **Core Security Measures for Early-Stage Technology Businesses**.

---

## 2. Sibling Challenge Brief: *Smart personal assistant for security researchers* (`4b8684bb_03e2305e_1772801328.pdf`)

### 2.1 Parameters & Operational Context ("Alicia")
- **Parameters:** Budget up to **£60,000 (ex VAT)** · Duration **12 weeks** · Target **TRL 6** · Opened **16 March 2026**, Briefing & Qs deadline **17 April 2026**, Q&A published **28 April 2026**, Closed **7 May 2026**, Notified **22 May 2026**, Pitch Day **2 June 2026**, Onboarding **12 June 2026**, Kick-off **July 2026**.
- **Format:** Single 6-page / 6-slide proposal covering 7 required headings (*Applicant details, Scope, Innovation, Deliverables, Timescale, Budget, Team*).
- **Use Case ("Alicia"):** Experienced ICS security researcher assessing an offline industrial additive manufacturing machine used to fabricate classified defence components. She drags and drops PDF/paper vendor manuals, wiring diagrams, schematics, component datasheets, teardown photos, vendor code, and forum captures into a local "tear down assistant" that indexes structured + unstructured hierarchies, answers conversational follow-ups with grounded citations, surfaces alternative theories under uncertainty, and remembers context across weeks.
- **Explicit Anti-Boilerplate Directive:** *"We would like to see proposals which don't just focus on off the shelf Retrieval-Augmented Generation systems."*

### 2.2 Verbatim Requirements
- **8 Essential Requirements:** (1) Understand machine system architecture (physical interfaces, data interfaces, protocols); (2) Check/validate responses before publishing to prevent hallucinations; (3) Characterise multimedia inputs (manuals, schematics, datasheets, corporate DBs, images, code, handwritten annotations); (4) Verify by listing sources & cross-checking high-confidence docs within the loaded corpus; (5) Flag confidence score & when more source data is required; (6) Operate on a laptop **without an internet connection**; (7) Intelligent chat-like query interface; (8) Multi-week persistent query memory without prompt repetition.
- **4 Desirable Requirements:** (1) User profiling & adaptive presentation; (2) Offline translation & indexing of non-English sources; (3) Recognise and mitigate **cultural biases**; (4) Cryptographically verifiable offline software & knowledge-base update mechanism.

---

## 3. Architectural Goldmine: 114 Official HMGCC Clarification Answers (`2df27754_aa669c80_1777361117.pdf`)

The 40-page Q&A log (`2df27754`) provides rare, explicit engineering answers from HMGCC's technical assessors that govern how HMGCC evaluates on-premises AI prototypes:

| Theme | Question Refs | Official HMGCC Engineering Position | Direct Impact on Our Jan 14 Bid & PoC |
|:--|:--|:--|:--|
| **Target Laptop, On-Prem Server & vSphere Delivery** | Q2, Q8, Q9, Q23, Q24, Q36, Q37, Q45, Q48, Q49, Q57–Q59, Q67, Q72, Q74, Q100 | Reference offline laptop is **4–8 GB VRAM** running **Windows 11 or Ubuntu (latest)** (**macOS explicitly rejected in Q100**). However, HMGCC also operates air-gapped on-premises compute with an **OpenAI-API-compatible endpoint hosting `>=70B` models** and Hugging Face weights (Q8, Q49). Delivery & updates can be via physical laptop **or VMware vSphere** (Q57/Q59), and **must be 100% self-contained from first boot** with zero internet download step (Q72). Mobile devices must have **no Bluetooth, camera, or microphone** (Q67). | Package PoC for **Ubuntu / Windows / Docker air-gap (`compose.airgap.yaml`)**, default to **4-bit Gemma 4 E4B** (fits 4–8 GB VRAM) while exposing a drop-in OpenAI-compatible `:8888/v1` client that scales seamlessly to HMGCC's on-prem `26B-A4B` / `70B+` endpoint. |
| **Cloud Frontier Ban vs Open-Weights Freedom** | Q32, Q41–Q43, Q60, Q62, Q66, Q81, Q82 | **Online commercial frontier models are strictly NOT permitted** at runtime (Q43). Offline pre-enrichment of public data prior to air-gap transfer is potentially acceptable (Q41, Q61). **Zero restrictions on open-source software licences** (GPL/AGPL accepted, Q32) and **zero restrictions on open-weight model origin** (Chinese open weights such as Qwen/DeepSeek permitted if documented, Q42/Q81), though **model-agnostic weight-swapping** (Q66) and **cheap re-indexing over air-gapped model retraining** (Q62) are strongly preferred, alongside an **auditable dependency tree** (Q60). | Validates our **Zone A (cloud/public synthesis) -> Zone B (100% local Gemma 4 Apache-2.0)** split, model-agnostic LiteLLM/OpenAI adapter, auditable `uv.lock` tree, and zero-retraining CAD/ECAD re-indexing workflow. |
| **Beyond Vanilla RAG & Spatial Grounding** | Q14, Q19–Q22, Q34, Q35, Q65, Q76, Q85, Q102, Q107 | HMGCC criticises off-the-shelf RAG for: (1) poor handling of structured hierarchies (SBOMs, memory maps, component graphs), (2) weak multimodal ingestion (`>=50` large PDFs/Office docs + hundreds of photos/schematics/draw.io/scans), (3) English-only bias, and (4) brittle updates (Q34, Q76, Q85). Spatial understanding of connected components in schematics and teardown photos is a **"strong differentiator"** (Q65, Q107). | Directly motivates our **Macro-Topological Component Graph** (exported as **Gaffer** `Entity`/`Edge` elements) + `DuckLake` relational shredding + `LanceDB Blob V2` multimodal store rather than naive chunk RAG. |
| **Hallucination Control, Uncertainty & HITL** | Q12, Q27, Q28, Q53, Q54, Q56, Q63, Q83, Q84, Q89 | *"A tool that says 'Not enough information' is more valuable than a tool that gives a confident wrong answer"* (Q83). HMGCC prefers surfacing **multiple plausible hypotheses with cited evidence** (Q53), explicit deferral/gap-highlighting (Q54), user-interruptible reasoning (Q56), schema/rule-based + AI grounding showing *known vs inferred vs uncertain* (Q12, Q84), provider-defined confidence thresholds (Q27, Q107), optional automated self-check + human review (Q28), and **ACID crash-resilient local DBs** surviving field power cycles (Q63). | Aligns verbatim with Pydantic v2 + HF Transformers `XRayInspectionVerdict` confidence calibration, topological structural residuals (*known geometry* vs *inferred anomaly*), ADK/AG-UI HITL review gates, and ACID `DuckLake` local state. |
| **Cultural & Linguistic Bias Mitigation** | Q15, Q114 | References UK **Responsible Technology Adoption Unit (RTAU)** bias guidance (`rtau.blog.gov.uk/category/bias/`). Concrete HMGCC pattern: tag manufacturer country vs uploaded doc language (e.g., Dutch `ThermoCo_T200` with 100% English docs -> `Coverage: English 90% / Dutch 0%` alert + selectable `Pro-active` / `Suggestive` / `OFF` policy). Priority offline translation languages: **German, Japanese, French, Chinese** (Q114). | Directly informs our cross-OEM supply-chain metadata tagging (e.g., Chinese ODM board vs Western retail manifest; regional US eSIM vs UK physical SIM SKU whitelisting to prevent regional bias false positives). |
| **Commercial, Page-Cap & Agile Sprint Rules** | Q1, Q4–Q7, Q17, Q29, Q30, Q38, Q46, Q78, Q94, Q96, Q109, Q110 | **All costs (time, materials, overheads, licences) must sit inside £60,000 fixed, firm price**, invoiced in fixed milestones per sprint (Q4, Q94). **Diagrams, tables, images, and risk logs count inside the 6-page limit** (Q6, Q96). Majority of 12-week projects run as **3 × 4-week sprints** with HMGCC SMEs at Sprint Planning & Review + 1–2 Milton Keynes demos (Q5, Q29, Q30, Q46). Representative sponsor test data arrives within **Weeks 1–4** (Q38), and HMGCC prefers a **small, performant MVP under-the-hood** over bloated UI polish (Q78). | Structure Stage 2 around **3 × 4-week Agile sprints (W1–W4, W5–W8, W9–W12)** with fixed £20k-style milestone gates, self-contained synthetic data from Day 1 (de-risking W1–W4 sponsor data arrival), and strict 6-page visual density discipline. |

---

## 4. Sibling Challenge Brief: *Automated audio capture and transcription for Defence wargaming* (`a176bba9_de078709_1777299087.pdf`)

### 4.1 Parameters & Operational Context ("Colonel Spencer & Major Patel")
- **Sponsors:** HMGCC Co-Creation in collaboration with **jHub** (UK Defence's Cyber & Specialist Operations Command) and the **Ministry of Defence (MoD)**; contracted via **Cranfield University**.
- **Parameters:** Budget up to **£60,000 (ex VAT)** · Duration **12 weeks** · Target **minimum TRL 6** (full hardware + software prototype) · Opened **11 May 2026**, Briefing & Qs **1 June 2026**, Q&A published **3 June 2026**, Closed **11 June 2026**, Notified **23 June 2026**, Pitch Day **1 July 2026**, Onboarding **10 July 2026**, Kick-off **August 2026**.
- **Use Case:** British Army *Camberley Kriegsspiel* tabletop wargame across multiple classified rooms with **60+ personnel** (20 Blue team, 20 Red team, 20 observers + umpire), splinter huddles, overlapping animated speech, and dense military acronyms (e.g., ISTAR).

### 4.2 Key Requirements & Hard Security Takeaways for Platform Reuse
- **Real-Time Streaming Mandate:** Continuous **12-hour recording** supporting **`>=18` simultaneous speakers and `60` total players**; transcription must appear **immediately as conversations occur** (post-turn or post-event batch transcription explicitly rejected) with live admin review/correction, role attribution (*Blue Team Leader*), military terminology learning, confidence scores, **OpenDocument Text (`.odt`)** + raw audio retention, and natural-language transcript querying.
- **Physical & Cyber Hardening Standards (Reusable Across HMGCC):**
  1. **100% Wired Interconnects:** *"All components, including microphones and computing hardware, must be wired. Use of wireless protocols such as Bluetooth will not be accepted."*
  2. **Zero Cloud + COTS GPUs:** Must run inside a classified room with zero internet/cloud connectivity on commercially available GPUs.
  3. **Cyber Essentials & CE+ Gate:** *"The solution provider must gain Cyber Essentials prior to contract award and Cyber Essentials Plus prior to project kick-off."*
  4. **GDPR, MoD Policy, PII Anonymisation & Supply-Chain Assurance:** Explicit secure-by-design supply chain and PII redaction controls (mirrored in our NCSC Device Security Guidance adapter and Stroom `OFFICIAL` audit trail).

---

## 5. UKRI / STFC Technology Readiness Levels (`Eligibility of technology readiness levels (TRL).md`)

All HMGCC Co-Creation briefs cite the **UKRI definition** for TRL eligibility (FAQ #11 in `78b7c162`; FAQ #10 in `4b8684bb` and `a176bba9`). Per the verbatim UKRI / Science and Technology Facilities Council (STFC) guidance clipped in `stedding/hmgcc/Eligibility of technology readiness levels (TRL).md` (`https://www.ukri.org/councils/stfc/guidance-for-applicants/check-if-youre-eligible-for-funding/eligibility-of-technology-readiness-levels-trl/`) and codified in [TRL-COMPLIANCE.md](../../TRL-COMPLIANCE.md):

| TRL | Verbatim UKRI / STFC Definition | HMGCC Co-Creation & Cianchosaint Evidence Mapping |
|--:|:--|:--|
| **TRL 1** | basic principles observed and reported | Beer-Lambert multi-energy X-ray attenuation physics & macro-topological graph matching principles documented |
| **TRL 2** | technology concept or application formulated | OpenSpec `proposal.md` + 2-stage CAD-to-X-ray synthesis & topological verification concept formulated |
| **TRL 3** | analytical and experimental critical function or characteristic proof-of-concept | Typed Pydantic v2 schemas (`schemas_src/`) (`hmgcc_hardware_forensics.py`) & analytical feasibility of freight-resolution (`0.5–2.0 mm`) anomaly detection |
| **TRL 4** | **technology basic validation in a laboratory environment** | **Entry Baseline Today (Condensed PoC):** Deterministic Beer-Lambert PCB X-ray synthesiser, 4-class procedural threat mutator, Macro-Topological Verifier, Bailo/Gaffer/Stroom/CyberChef/DSG handover bundle, Marimo ICDS workbench & automated `pytest` suite passing offline |
| **TRL 5** | **technology basic validation in a relevant environment** | **Mandatory 12-Week Floor (`78b7c162`):** Validated across `>=12` flagship/mid-range phone models (`>=4` OEMs), multi-format `.HIF`/`.DCS`/`TIFF`/`BMP`/`JPEG` ingestion, `COMPASS-XP` + `FICS PCB` + `gVirtualXRay` royalty-free dataset, `>80%` independent validation accuracy |
| **TRL 6** | **technology model or prototype demonstration in a relevant environment** | **12-Week Stretch Target (`78b7c162` Feasibility bonus; floor for `4b8684bb` & `a176bba9`):** End-to-end air-gapped on-premises customs workstation (`compose.airgap.yaml` / Ubuntu / Windows / vSphere) tested with sponsor freight scans & HMGCC SMEs |
| **TRL 7** | technology prototype demonstration in an operational environment | Phase 2 follow-on pilot deployed inline with Smiths `HI-SCAN` / freight hub workstation at UK Border Force / mail sorting centre |
| **TRL 8** | actual technology completed and qualified through test and demonstration | Production qualification, CE+ / accreditation sign-off, and full fleet model-onboarding pipeline |
| **TRL 9** | actual technology qualified through successful mission operations. | Routine live customs & national-security interdiction operations |
