# TanStack 14-Library & Web Architecture (`cianfhoghlaim-nua`)

> Canonical reference for [`web/apps/cianfhoghlaim-nua/`](../web/apps/cianfhoghlaim-nua/), deployed to **`https://demo.cianfhoghlaim.ie`** on **Cloudflare Workers** with **Frozen DuckLake WASM** and automated **Google Stitch `DESIGN.md` + Chrome CDP + Antithesis Bombadil** QA.

## 1. Why Cianfhoghlaim Centralizes All 14 TanStack Libraries

| Category | TanStack Package | Alternative Replaced | Bundle Tier | Licence | Production Hook |
|:---|:---|:---|:---|:---|:---|
| Full-Stack SSR | `@tanstack/react-start` | Next.js App Router (Vercel) | `shell-core` (~4.8 kB) | MIT (`$0`) | Cloudflare Workers Vite 7 entry |
| Routing & URL State | `@tanstack/react-router` | React Router v7 | `shell-core` (~14.2 kB) | MIT (`$0`) | Lazy modular routes + `defaultPreload: "intent"` |
| Server State Cache | `@tanstack/react-query` | Apollo / RTK Query | `shell-core` (~11.4 kB) | MIT (`$0`) | Shared `src/lib/tanstack-ecosystem/query-options.ts` |
| Reactive Client DB | `@tanstack/db` | Redux Toolkit Entities | `lazy-studio` (~9.6 kB) | MIT (`$0`) | Normalized IVM collections |
| Data Grid & Facets | `@tanstack/react-table` v9 | AG Grid Enterprise (`$999+/seat`) | `lazy-studio` (~10.8 kB) | MIT (`$0`) | BIEP, Códeolas, Elections & TanStack ledgers |
| 60fps Virtualization | `@tanstack/react-virtual` | `react-window` / raw `map()` | `lazy-studio` (~3.9 kB) | MIT (`$0`) | 10,000-row benchmark & `/repo` tree |
| Forms & Validation | `@tanstack/react-form` | React Hook Form / Formik | `lazy-studio` (~8.7 kB) | MIT (`$0`) | Formative rubrics & `/hitl` queues |
| Global State | `@tanstack/store` + `react-store` | Redux / Zustand / Context sprawl | `shell-core` (~1.9 kB) | MIT (`$0`) | `src/lib/tanstack-ecosystem/workbench-store.ts` |
| Rate Control | `@tanstack/pacer` | `lodash.debounce` / raw timers | `shell-core` (~2.6 kB) | MIT (`$0`) | Live `maybeExecuteCount` vs `executionCount` telemetry |
| Keyboard Navigation | `@tanstack/react-hotkeys` | `tinykeys` / raw listeners | `shell-core` (~3.1 kB) | MIT (`$0`) | `Mod+K` palette, `Shift+D` devtools, `/` focus |
| Range Sliders | `@tanstack/react-ranger` | `<input type="range">` / `rc-slider` | `lazy-studio` (~2.4 kB) | MIT (`$0`) | Dual-handle `1998–2027` window slider |
| Unified Inspector | `@tanstack/react-devtools` | Fragmented browser extensions | `lazy-studio` (~4.5 kB) | MIT (`$0`) | `Shift+D` in-app live state drawer |
| AI Tool Streaming | `@tanstack/ai` | Vercel AI SDK | `lazy-studio` (~6.1 kB) | MIT (`$0`) | 3-tier LiteLLM (`Gemini 4 → local Gemma 4 :8888`) |
| Agentic DX Skills | `@tanstack/intent` | Stale LLM training weights | `build-time` (`0 kB`) | MIT (`$0`) | `.agents/skills/tanstack-start/SKILL.md` |

## 2. Modular Route & `< 75 KiB` Bundle Standard

1. **`src/router.tsx` stays `< 220` lines:** Inline page JSX lives in dedicated lazy route modules (e.g., `src/routes/education/{student,study-plan,educator,mmo}.tsx`).
2. **All safe Zone-A workbenches are unlocked directly on `demo.cianfhoghlaim.ie`:** `/`, `/repo`, `/demo`, `/tanstack`, `/elections`, `/education`, `/student`, `/educator`, `/provenance`, `/ciandlithe` (+ 7 persona guides), `/cianchosaint`, `/ciancheiltis`, `/tuatha-atlas`, `/mmo`, `/ipad-exams`, and `/ops`.
3. **True Zone-B private vaults stay strictly behind Pangolin VPN:** `/hitl`, `/ciandlithe/workbench`, and `/cianchosaint-workbench` render an explicit zero-egress boundary card with links to safe schemas in `/repo`.
4. **Initial Vite entry chunk budget:** `dist/assets/index-*.js` MUST remain `< 76,800` bytes (`75 KiB`), enforced in CI by `scripts/verify/stitch_design_and_route_audit.mjs --static --check-dist`.

## 3. Automated Stitch + Chrome CDP + Bombadil + GitOps QA Loop

- **Static & Bundle Gate:** `node scripts/verify/stitch_design_and_route_audit.mjs --static --check-dist`
- **4-Cell Live Matrix (`1280×800` & `375×812` × `light`/`dark`):** `node scripts/verify/stitch_design_and_route_audit.mjs --cdp http://127.0.0.1:9222 --url https://demo.cianfhoghlaim.ie`
- **Antithesis Bombadil LTL Fuzzer:** `bun run test:bombadil` (`tests/bombadil/invariants/stitch-and-tanstack.ts`)
- **Self-Hosted Browser Grid:** `bonneagar/stacks/browser/compose.yaml` (`browser-grid` on `:9222`; legacy `solver-service` isolated behind `profiles: ["legacy-disabled"]`)
- **GitOps Automation:** `.github/workflows/cloudflare-edge-demo.yaml` & `bonneagar/komodo/procedures/ui-stitch-bombadil-qa.toml`
