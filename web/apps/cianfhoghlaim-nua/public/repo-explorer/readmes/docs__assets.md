# Documentation & Visual Assets (`docs/assets/`)

Canonical home for architecture SVGs, live UI/electoral screenshots, binary research PDFs, and upstream monitor configs referenced across the repository's `README.md` and `docs/` handbooks.

Back to master documentation index: [`../README.md`](../README.md).

## 1. Reproducible Architecture & Stack-Synergy Diagrams (`architecture/`)

Generated deterministically via `uv run python scripts/docs/generate_architecture_svgs.py`:

| SVG Diagram | Primary Consumer READMEs |
|:--|:--|
| [`architecture/monorepo-5-domain-4-axis-matrix.svg`](architecture/monorepo-5-domain-4-axis-matrix.svg) | Root [`../../README.md`](../../README.md), [`../README.md`](../README.md) |
| [`architecture/cianfhoghlaim-biep-8nation-pipeline.svg`](architecture/cianfhoghlaim-biep-8nation-pipeline.svg) | Root [`../../README.md`](../../README.md), [`../../dlt_sources/README.md`](../../dlt_sources/README.md), [`../../web/README.md`](../../web/README.md) |
| [`architecture/bonneagar-4layer-auth-and-locket-v04.svg`](architecture/bonneagar-4layer-auth-and-locket-v04.svg) | [`../../bonneagar/README.md`](../../bonneagar/README.md), [`../../bonneagar/stacks/README.md`](../../bonneagar/stacks/README.md) |
| [`architecture/meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg`](architecture/meaisinfhoghlaim-4path-vlm-ocr-ensemble.svg) | [`../../meaisinfhoghlaim/README.md`](../../meaisinfhoghlaim/README.md), [`../../schemas_src/README.md`](../../schemas_src/README.md) |
| [`architecture/cianchosaint-ciandlithe-airgap-split.svg`](architecture/cianchosaint-ciandlithe-airgap-split.svg) | [`../../sruth/cianchosaint/README.md`](../../sruth/cianchosaint/README.md), [`../../sruth/ciandlithe/README.md`](../../sruth/ciandlithe/README.md) |
| [`architecture/ncce-y8-python-pedagogy-grid.svg`](architecture/ncce-y8-python-pedagogy-grid.svg) | [`../../sruth/gemini_hackathon/README.md`](../../sruth/gemini_hackathon/README.md) |

## 2. Live Showcase & Electoral Studio Screenshots (`elections-2027/`)

- [`elections-2027/liverpool-2027-map.png`](elections-2027/liverpool-2027-map.png) — Liverpool May 2027 official 64-ward / 85-seat OGL v3.0 boundary choropleth & cartogram
- [`elections-2027/ni-2027-assembly.png`](elections-2027/ni-2027-assembly.png) — Northern Ireland May 2027 18-constituency / 90-MLA PR-STV Droop simulator & sitting MLA roster
- [`elections-2027/12-party-evidence.png`](elections-2027/12-party-evidence.png) — 12-party 4-channel verbatim evidence matrix & Shannon entropy diversity comparator

## 3. Product & Formative MMO UI Reference Captures (`ui-inspiration/`)

- **Analytical & Educational Web UI:** [`ui-inspiration/motherduck-homepage.png`](ui-inspiration/motherduck-homepage.png), [`ui-inspiration/posthog-homepage.png`](ui-inspiration/posthog-homepage.png), [`ui-inspiration/khanacademy-homepage.png`](ui-inspiration/khanacademy-homepage.png), [`ui-inspiration/duolingo-homepage.png`](ui-inspiration/duolingo-homepage.png)
- **Formative MMO (`sruth/tuatha`) HUD & Skill Trees:** [`ui-inspiration/hades-boons-ui.png`](ui-inspiration/hades-boons-ui.png), [`ui-inspiration/hades-fight-ui.png`](ui-inspiration/hades-fight-ui.png), [`ui-inspiration/clair-obscur-hud.png`](ui-inspiration/clair-obscur-hud.png), [`ui-inspiration/clair-obscur-skill-tree.png`](ui-inspiration/clair-obscur-skill-tree.png), [`ui-inspiration/wow-ui-gallery.png`](ui-inspiration/wow-ui-gallery.png)

## 4. PDF Papers & Upstream Monitors

- [`AI-Assisted-UI-UX-and-IaC-Integration.pdf`](AI-Assisted-UI-UX-and-IaC-Integration.pdf) — referenced by [`../DESIGN-AND-THESES.md`](../DESIGN-AND-THESES.md)
- [`monitors/cocoindex_docs.yml`](monitors/cocoindex_docs.yml), [`monitors/dlthub_blog.yml`](monitors/dlthub_blog.yml), [`monitors/lancedb_blog.yml`](monitors/lancedb_blog.yml), [`monitors/motherduck_blog.yml`](monitors/motherduck_blog.yml)
