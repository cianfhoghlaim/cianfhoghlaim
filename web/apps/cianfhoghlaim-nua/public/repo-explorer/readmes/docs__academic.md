# Academic Reference PDFs (`docs/academic/`)

Reorganized **read-only hard copies** (**355 PDFs**, **917.3 MB**) copied from `leabharlann/` into **6 Cianfhoghlaim-aligned thematic pillars**. Originals remain untouched in [`leabharlann`](https://github.com/cianfhoghlaim/leabharlann) (`leabharlann-main`).

Full cross-linked catalog (including non-PDF lab files and DLT schema): [`../research/ACADEMIC-CONTEXT-SOURCE.md`](../research/ACADEMIC-CONTEXT-SOURCE.md).

| Pillar Directory | PDFs | Size (MB) | Primary Cianfhoghlaim Targets |
| --- | ---: | ---: | --- |
| [`statistical_inference_and_modelling/`](statistical_inference_and_modelling/) — Statistical Inference, Regression & Comparative Analytics | 43 | 42.6 | `agents/adk/tools/party_discourse_statistics.py`, `agents/adk/tools/british_isles_party_analytics.py`, `motherduck/`, `notebooks/` |
| [`dynamical_systems_and_simulation/`](dynamical_systems_and_simulation/) — Dynamical Systems, Numerical Methods & Simulation | 109 | 328.5 | `sruth/tuatha/`, `sruth/cianchosaint/`, `notebooks/`, `dlt_sources/geospatial/` |
| [`networks_and_knowledge_graphs/`](networks_and_knowledge_graphs/) — Complex Networks, Graph Theory & Knowledge Graphs | 43 | 174.9 | `cocoindex_flows/`, `orchestration/defs/3_model_lifecycle/`, `agents/adk/`, `sruth/tuatha/` |
| [`ocr_htr_and_document_ai/`](ocr_htr_and_document_ai/) — OCR, Handwriting Recognition & Document AI (Zotero) | 14 | 74.1 | `meaisinfhoghlaim/`, `schemas_src/`, `dlt_sources/british_isles/`, `orchestration/defs/2_materials/` |
| [`irish_and_low_resource_nlp/`](irish_and_low_resource_nlp/) — Irish, Celtic & Low-Resource NLP (Zotero) | 42 | 58.7 | `sruth/ciancheiltis/`, `sruth/tuatha/`, `dlt_sources/british_isles/` |
| [`llm_systems_agents_and_federated/`](llm_systems_agents_and_federated/) — LLM Systems, Agents, RAG & General CS Literature (Zotero) | 104 | 238.5 | `agents/adk/`, `cocoindex_flows/`, `dlt_sources/`, `observability/` |
| [`educational_research_and_pedagogy/`](educational_research_and_pedagogy/) — Educational Research & Pedagogy Subset (`uog_research_project/` + `zotero_oideachas/`) | 107 files | 163.0 | `sruth/tuatha/`, `dlt_sources/british_isles/`, `docs/CURRICULUM-AND-BIEP.md` |

## Regenerate & Reload Context

```bash
uv run python -m dlt_sources.local.academic_context_source --copy-pdfs-to docs/academic --write-docs --load-duckdb stedding/lakehouse/academic_context.duckdb
```
