# Syllabus-First Provenance Pipeline (`cianfhoghlaim`)

> **Canonical specification for English-first syllabus ingestion, relevant diagram filtering, typed BAML schema extraction, and citation-verified educational generation across all subjects.**
> Live UI: `http://localhost:3087/provenance` · API: `GET /api/provenance/syllabus/:subject` · Engine: [`observability/syllabus_provenance_service.py`](../../observability/syllabus_provenance_service.py)

---

## 1. Strategic Sequencing (English-First Educational Accuracy)

| Stage | Status | Scope | Accuracy Gate |
| :--- | :--- | :--- | :--- |
| **Stage 1 — Primary** | **Active (Hero)** | English-first official syllabus PDFs (NCCA / SEC / CCEA) → text + relevant diagram extraction → DuckLake + LanceDB indexing → typed BAML schemas → citation-verified experiments, worked examples, and marking rubrics across **all subjects** | RAGAS Faithfulness ≥ 0.85 + Deterministic validator (Stoichiometry / SymPy / Python AST / Rubric Sum) + Zero ungrounded claims |
| **Stage 2 — Secondary** | **Downstream** | Interactive subject labs (e.g., Babylon.js 3D Chemistry Titration Bench, PixiJS 2.5D Chromebook client) and optional `shippable=false` game visual inspiration (Media-Intel / ANAM) | Strictly consumes Gate-G7 verified `*_desc` tables from Stage 1; cosmetics never alter pedagogy |
| **Stage 3 — Research Roadmap** | **Deferred (Opt-In)** | Handwritten Text Recognition (iPad annotated LC scripts, Dúchas/HiddenHeritages Seanchló across EN/GA/GD) and Zotero tertiary research | Unlocked once Stage 1 English-first syllabus accuracy & schema coverage ≥ 95%; all backends preserved under the opt-in Roadmap drawer in `/hitl` |

---

## 2. The Generalised 5-Tile Provenance Contract

```mermaid
flowchart LR
    T1["Tile 1: Official Syllabus PDF<br/>Page Regions: Relevant Text +<br/>Relevant Diagrams vs Filtered Chrome"]
    T2["Tile 2: Multi-Engine Indexing<br/>Docling / PyMuPDF4LLM<br/>CocoIndex bge-m3 + DuckLake"]
    T3["Tile 3: Typed BAML Schema<br/>ExtractCurriculumSyllabus +<br/>ExtractFIBOSyllabusDiagram"]
    T4["Tile 4: Provenance-Linked GenAI<br/>Click-to-Cite Experiment / Rubric<br/>+ RAGAS & Deterministic Gate"]
    T5["Tile 5 (Secondary): Subject Lab<br/>& Optional Game Graphics<br/>(Gate-G7 *_desc, shippable=false)"]

    T1 -->|"Kept Regions Only"| T2 --> T3 --> T4
    T4 -.->|"Exact Page + Quote + Diagram BBox"| T1
    T4 -->|"RAGAS >= 0.85"| T5
```

### Tile-by-Tile Invariants
1. **Tile 1 (Official Syllabus Page & Relevance Filtering)**: Every extracted element carries `(source_pdf, page_number, sha256_8, region_id, bbox, kind)`. Decorative page headers, ISBN barcodes, and stock watermarks are explicitly classified as `irrelevant_filtered` with a `filter_reason` so they never pollute LLM context.
2. **Tile 2 (Multi-Engine Indexing)**: Only `relevant_text` and `relevant_diagram` regions flow into Docling/PyMuPDF4LLM Markdown, CocoIndex 1.4 (`BAAI/bge-m3`) vector chunks (`cianfhoghlaim.lc.<subject>.hl_en`), and DuckLake (`cianfhoghlaim.leaving_cert.<subject>_syllabus`).
3. **Tile 3 (Typed BAML Schema)**: `ExtractCurriculumSyllabus` and `ExtractFIBOSyllabusDiagram` (`baml_src/media/extract_syllabus_diagram.baml`) enforce strict schema contracts with deterministic `diagram_id = sha256(subject + page_number + caption)[:16]` and `NEVER fabricate diagrams` guards.
4. **Tile 4 (Provenance-Linked Generation & Goodhart's Law Protection)**: Every generated experiment step, apparatus item, formula, or rubric criterion MUST include `citation_region_ids[]` and `baml_field_path` pointing back to Tile 1 and Tile 3, verified by both RAGAS faithfulness and a deterministic subject validator (`stoichiometry_balance_check`, `sympy_derivative_equivalence`, `python_ast_parse_and_trace`, `pclm_rubric_weight_sum`).
5. **Tile 5 (Secondary Downstream Render)**: Visual layers (`tuath-realm::*_desc` tables) only accept Gate-G7 verified payloads from Tile 4.

---

## 3. Google Antigravity & DeepMind Best-Practices Alignment

- **3-Tier Model Routing (`GEMINI.md`)**:
  - **Gemini 4 Carbon (`pro`)**: Architecture, OpenSpec proposals, rubric & verifier design.
  - **Gemini 4 Neon (`flash`)**: Default multimodal syllabus/diagram BAML extraction and UI coding.
  - **Gemini 4 Hydrogen (`flash_lite`)**: High-fan-out `/run-workflow` sweeps across all subjects (`docs/examples/antigravity/workflows/audit_syllabus_provenance.py`).
  - **Local Unsloth Gemma 4 (`:8888`)**: Mandatory zero-egress inference for any `stedding/` personal captures or student scripts.
- **Automated Audit Command**:
  ```bash
  uv run pytest tests/test_syllabus_provenance_service.py tests/test_antigravity_guard.py -v
  python3 scripts/_antigravity_validate.py
  ```
