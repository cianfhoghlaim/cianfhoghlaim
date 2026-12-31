# Documentation & Visual Assets (`docs/assets/`)

Canonical home for architecture SVGs, live UI/electoral screenshots, binary research PDFs, and upstream monitor configs referenced across the repository's `README.md` and `docs/` handbooks.

Back to master documentation index: [`../README.md`](../README.md).

## 1. Reproducible Architecture & Stack-Synergy Diagrams (`architecture/`)

Generated deterministically via `uv run python scripts/docs/generate_architecture_svgs.py`:

| SVG Diagram | Primary Consumer READMEs |
|:--|:--|
| [`architecture/full-monorepo-end-to-end-interlinking.svg`](architecture/full-monorepo-end-to-end-interlinking.svg) | Root [`../../README.md`](../../README.md) (5-plane full system interlinking blueprint) |
| [`architecture/monorepo-5-domain-4-axis-matrix.svg`](architecture/monorepo-5-domain-4-axis-matrix.svg) | Root [`../../README.md`](../../README.md), [`../README.md`](../README.md) |
| [`architecture/ducklake-lancedb-bitemporal-rag-federation.svg`](architecture/ducklake-lancedb-bitemporal-rag-federation.svg) | Root [`../../README.md`](../../README.md), [`../DATA-LAKEHOUSE-AND-PIPELINES.md`](../DATA-LAKEHOUSE-AND-PIPELINES.md) |
| [`architecture/tuatha-mmo-spacetimedb-and-evidence-ladder.svg`](architecture/tuatha-mmo-spacetimedb-and-evidence-ladder.svg) | Root [`../../README.md`](../../README.md), [`../../sruth/tuatha/README.md`](../../sruth/tuatha/README.md) |
| [`architecture/tanstack-agui-convex-cloudflare-edge.svg`](architecture/tanstack-agui-convex-cloudflare-edge.svg) | Root [`../../README.md`](../../README.md), [`../../web/README.md`](../../web/README.md), [`../TANSTACK-AND-WEB-ARCHITECTURE.md`](../TANSTACK-AND-WEB-ARCHITECTURE.md) |
| [`architecture/cianfhoghlaim-biep-8nation-pipeline.svg`](architecture/cianfhoghlaim-biep-8nation-pipeline.svg) | Root [`../../README.md`](../../README.md), [`../../dlt_sources/README.md`](../../dlt_sources/README.md), [`../../web/README.md`](../../web/README.md) |
| [`architecture/bonneagar-4layer-auth-and-locket-v04.svg`](architecture/bonneagar-4layer-auth-and-locket-v04.svg) | Root [`../../README.md`](../../README.md), [`../../bonneagar/README.md`](../../bonneagar/README.md), [`../../bonneagar/stacks/README.md`](../../bonneagar/stacks/README.md) |
| [`architecture/meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg`](architecture/meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg) | Root [`../../README.md`](../../README.md), [`../../meaisinfhoghlaim/README.md`](../../meaisinfhoghlaim/README.md), [`../../schemas_src/README.md`](../../schemas_src/README.md) |
| [`architecture/cianchosaint-ciandlithe-airgap-split.svg`](architecture/cianchosaint-ciandlithe-airgap-split.svg) | Root [`../../README.md`](../../README.md), [`../../sruth/cianchosaint/README.md`](../../sruth/cianchosaint/README.md), [`../../sruth/ciandlithe/README.md`](../../sruth/ciandlithe/README.md) |
| [`architecture/ncce-y8-python-pedagogy-grid.svg`](architecture/ncce-y8-python-pedagogy-grid.svg) | [`../../sruth/gemini_hackathon/README.md`](../../sruth/gemini_hackathon/README.md) |

## 2. Live Showcase & Electoral Studio Screenshots (`elections-2027/`)

- [`elections-2027/liverpool-2027-map.png`](elections-2027/liverpool-2027-map.png) — Liverpool May 2027 official 64-ward / 85-seat OGL v3.0 boundary choropleth & cartogram
- [`elections-2027/ni-2027-assembly.png`](elections-2027/ni-2027-assembly.png) — Northern Ireland May 2027 18-constituency / 90-MLA PR-STV Droop simulator & sitting MLA roster
- [`elections-2027/12-party-evidence.png`](elections-2027/12-party-evidence.png) — 12-party 4-channel verbatim evidence matrix & Shannon entropy diversity comparator

## 3. Product & Formative MMO UI Reference Captures (`ui-inspiration/`)

- **Analytical & Educational Web UI:** [`ui-inspiration/motherduck-homepage.png`](ui-inspiration/motherduck-homepage.png), [`ui-inspiration/posthog-homepage.png`](ui-inspiration/posthog-homepage.png), [`ui-inspiration/khanacademy-homepage.png`](ui-inspiration/khanacademy-homepage.png), [`ui-inspiration/duolingo-homepage.png`](ui-inspiration/duolingo-homepage.png)
- **Formative MMO (`sruth/tuatha`) HUD & Skill Trees:** [`ui-inspiration/hades-boons-ui.png`](ui-inspiration/hades-boons-ui.png), [`ui-inspiration/hades-fight-ui.png`](ui-inspiration/hades-fight-ui.png), [`ui-inspiration/clair-obscur-hud.png`](ui-inspiration/clair-obscur-hud.png), [`ui-inspiration/clair-obscur-skill-tree.png`](ui-inspiration/clair-obscur-skill-tree.png), [`ui-inspiration/wow-ui-gallery.png`](ui-inspiration/wow-ui-gallery.png)

## 4. Repository History & UI Evolution Snapshots (`history/`)

Referenced by [`../REPOSITORY-HISTORY-RETROSPECTIVE.md`](../REPOSITORY-HISTORY-RETROSPECTIVE.md) and root [`../../README.md`](../../README.md):

- [`history/01-repo-saga-timeline-2026.svg`](history/01-repo-saga-timeline-2026.svg) — 2,000-commit monthly velocity bar chart & 7-saga monorepo evolution atlas
- [`history/02-ui-era1-ocr-compare-mar2026.svg`](history/02-ui-era1-ocr-compare-mar2026.svg) — Era 1 `web/dashboard/` OCR Compare (`12dbcb0ea`, `2026-03-30`)
- [`history/03-ui-era2-pan-celtic-apr2026.svg`](history/03-ui-era2-pan-celtic-apr2026.svg) — Era 2 `@oideachais/web` Pan-Celtic Educational Platform (`d92bd9aef~1`, `2026-04-19`)
- [`history/04-ui-era4-control-panel-jul2026.svg`](history/04-ui-era4-control-panel-jul2026.svg) — Era 4 `/control-panel` 5-tab deployment twin (`48bfc9328`, `2026-07-30`)
- [`history/05-ui-era5-stage-f-sprawl-sep2026.svg`](history/05-ui-era5-stage-f-sprawl-sep2026.svg) — Era 5 Peak 14-app sprawl & Stage-F `AgenticCanvas` / `/actions` (`57d5e1bf4`, `2026-09-24`)
- [`history/06-ui-era7-cianfhoghlaim-nua-dec2026.svg`](history/06-ui-era7-cianfhoghlaim-nua-dec2026.svg) — Era 7 Converged `web/apps/cianfhoghlaim-nua` (`HEAD`, Atlantic-to-Gold Parchment & Sea-Ink Obsidian)

## 5. Formal SE, Database & CAOS Schematics (`schematics/`)

Generated deterministically via `uv run python scripts/docs/generate_se_schematics_svgs.py` and referenced by [`../ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md`](../ACADEMIC-FOUNDATIONS-AND-SCHEMATICS.md):

- [`schematics/01-se-sdlc-and-project-organisation-models.svg`](schematics/01-se-sdlc-and-project-organisation-models.svg) — `CT537` 4-Phase SDLC, 7 Process Methodologies, PMBOK 5×10, PRINCE2, CMMI 1–5 & McCall Quality Factors
- [`schematics/02-uml-class-diagram-core-domain.svg`](schematics/02-uml-class-diagram-core-domain.svg) — `CT537` Formal UML 2.5 Class Diagram (`StructuredModel` & domain hierarchy)
- [`schematics/03-chen-crowsfoot-eerd-lakehouse.svg`](schematics/03-chen-crowsfoot-eerd-lakehouse.svg) — `CT511` Chen / Crow's-Foot EERD (`MOM&POP` disjoint `d` / overlapping `o` lattice pattern)
- [`schematics/04-uml-use-case-diagram-actors-boundaries.svg`](schematics/04-uml-use-case-diagram-actors-boundaries.svg) — `CT537` UML Use Case Diagram + Page-7 Textual Specification Template
- [`schematics/05-uml-activity-swimlane-pipeline.svg`](schematics/05-uml-activity-swimlane-pipeline.svg) — `CT537` 5-Swimlane UML Activity Diagram with Guards & Fork/Join Bars
- [`schematics/06-uml-sequence-interaction-agui-auth.svg`](schematics/06-uml-sequence-interaction-agui-auth.svg) — `CT537` UML Sequence / Interaction Diagram (`4-Layer Auth → ADK 2.16 → AG-UI SSE`)
- [`schematics/07-uml-state-machine-airgap-and-tuatha.svg`](schematics/07-uml-state-machine-airgap-and-tuatha.svg) — `CT537` Orthogonal UML Behavioral State Machine (Dual-Zone Security × 5-Rung Evidence)
- [`schematics/08-dfd-component-deployment-caos-hierarchy.svg`](schematics/08-dfd-component-deployment-caos-hierarchy.svg) — `CT537` + `CT861` DFD L0/L1, Component Isolation, 3-Node RISC Deployment & 6-Tier CAOS Memory Hierarchy

## 6. PDF Papers & Upstream Monitors

- [`AI-Assisted-UI-UX-and-IaC-Integration.pdf`](AI-Assisted-UI-UX-and-IaC-Integration.pdf) — referenced by [`../DESIGN-AND-THESES.md`](../DESIGN-AND-THESES.md)
- [`monitors/cocoindex_docs.yml`](monitors/cocoindex_docs.yml), [`monitors/dlthub_blog.yml`](monitors/dlthub_blog.yml), [`monitors/lancedb_blog.yml`](monitors/lancedb_blog.yml), [`monitors/motherduck_blog.yml`](monitors/motherduck_blog.yml)
