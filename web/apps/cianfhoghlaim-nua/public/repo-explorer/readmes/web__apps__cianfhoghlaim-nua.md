# `@cianfhoghlaim/cianfhoghlaim-nua` (`web/apps/cianfhoghlaim-nua/`)

> **Unified `React 19` + `Vite 7` + `14-Library TanStack Start 1.0` + `Self-Hosted Convex` + `CopilotKit v2` / `AG-UI 1.0` / `@cianfhoghlaim/a2ui` workbench (`:3087` local · [`demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie) Cloudflare Workers edge snapshot).**

![Cianfhoghlaim BIEP v3 Data-to-Web Pipeline](../../../docs/assets/architecture/cianfhoghlaim-biep-8nation-pipeline.svg)

Back to Web Monorepo: [`../../README.md`](../../README.md) · API Gateway: [`../../hono-api/README.md`](../../hono-api/README.md).

---

## 1. Dual Deployment Modes (`Local/OCI Full-Stack` vs `$0 Cloudflare Workers Edge`)

1. **Full Interactive Mode (`arm1-oci` / `bunchloch` `:3087`):** Connects live to [`web/hono-api/`](../../hono-api/README.md) (`:4010`), **Self-Hosted Convex** (`convex/auth.config.ts` trusting both `Pocket ID v3.0.0` and `BetterAuth ^1.7.30` JWTs; `convex/notebooks.ts` & `convex/http.ts`), **JupyterLab** (`:8889` via `<JupyterWorkbench />`), and the 3-tier **Google ADK `2.16+`** agent fleet.
2. **Sanitized Public Edge Mode ([`https://demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie)):** Runs in `< 75 KiB` Cloudflare Workers V8 Isolates over read-only pre-computed JSON snapshots (`public/repo-explorer/`, `public/edge-snapshots/`, `public/notebooks/jupyter/manifest.json`) with **zero** vault credentials or private endpoints exposed.

---

## 2. Unified Route Map

| Domain Surface | Canonical Routes | Key Components & Third-Party Integrations |
|:--|:--|:--|
| **Repo & Edge Showcase** | `/`, `/repo`, `/demo` | Proportional Atlantic-to-Gold SVG repo treemap, 309+ embedded README browser, 8-vertical interactive tour |
| **8-Nation Education (`BIEP v3`)** | `/education`, `/student`, `/lc/$subject/study-plan`, `/educator`, `/provenance`, `/ipad-exams` | 8-subnation curriculum explorer, 12-week study planner, cross-border equivalency Sankey, `<OralStudyPlayer />`, Apple Pencil exam review, `<JupyterWorkbench />` (`84` `.ipynb` snapshots) |
| **May 2027 Elections & `Cianchosaint`** | `/elections`, `/cianchosaint`, `/cianchosaint-workbench` | `0–8 ms` V8 Isolate Liverpool (`64` wards) FPTP & NI (`18` constituencies) PR-STV Droop simulators, 12-party 4-channel verbatim comparator |
| **Legal OSINT (`Ciandlithe`)** | `/ciandlithe`, `/ciandlithe-workbench` | 7 claimant/counsel persona views (`self-rep`, `wrc`, `health-complain`, `piab`, `coroner`, `inquest`, `legal-aid`) with `auto_submitted=false` guardrails |
| **Celtic NLP (`Ciancheiltis`) & `Túatha` MMO** | `/ciancheiltis`, `/mmo`, `/tuatha-atlas` | 7 Celtic/insular vernacular HTR & dialect audio studio; `PixiJS v8` 2.5D + `Babylon.js` 3D formative realms (`@tuatha/realm-canvas`, `@tuatha/realm-3d`) |
| **Research, notebooks & Ops** | `/researcher`, `/author`, `/media`, `/hitl`, `/ops`, `/control-panel`, `/admin` | DuckLake + LanceDB hybrid search, local Gemma 4 `:8888` media tagging, `MODEL_REGISTRY` control panel, Bonneagar stack status |

---

## 3. Commands & Property-Based UI Verification

```bash
# Local development & static analysis
bun run dev
bun run typecheck && bun run lint && bun run build

# Regenerate Convex bindings & verify Antithesis Bombadil LTL Chromium invariants
bunx convex codegen
mise run web:verify:bombadil
```
