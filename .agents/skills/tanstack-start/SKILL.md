---
name: tanstack-start
description: Canonical December 2026 toolkit for TanStack Start 1.0 and the full 14-library TanStack ecosystem (Start, Router, Query, DB, AI, Table, Virtual, Form, Store, Pacer, Hotkeys, Ranger, Devtools, Intent) in web/apps/cianfhoghlaim-nua/.
---

# TanStack Start 1.0 & 14-Library Ecosystem (`cianfhoghlaim`)

> Grounded in Tanner Linsley's Cloudflare Connect 2026 talk (`youtube.video.tanstack-connect-2026`, `8nPhhhzd_pA`), tracked in Códeolas (`packages/codeolas/catalog/software_stack.yaml`).

## Canonical App Surface (December 2026)

- **Single converged app:** `web/apps/cianfhoghlaim-nua/` (`:3087`, deployed to `demo.cianfhoghlaim.ie` via Cloudflare Workers).
- **Removed legacy apps:** `cianfhoghlaim-web`, `tuatha-ui` (inside `web/apps/`), and `croilar-portal` no longer exist under `web/apps/`. Never scaffold them or use legacy `app.config.ts` / Vinxi configs.
- **API gateway:** `web/hono-api/` (`:4010`, Hono + oRPC + BetterAuth `^1.7.30` + AG-UI 1.0).
- **Cloudflare Workers + TanStack Start Vite 7 config:**
  ```ts
  import { defineConfig } from "vite";
  import { cloudflare } from "@cloudflare/vite-plugin";
  import { tanstackStart } from "@tanstack/react-start/plugin/vite";
  import react from "@vitejs/plugin-react";
  import tailwindcss from "@tailwindcss/vite";

  export default defineConfig({
    plugins: [
      cloudflare({ viteEnvironment: { name: "ssr" } }),
      tanstackStart(),
      react(),
      tailwindcss(),
    ],
  });
  ```

## The 14-Library Priority Matrix

| # | Library | Cianfhoghlaim Role | Live Demo Surface |
|---:|:---|:---|:---|
| 1 | `@tanstack/react-start` | Streaming SSR, `createServerFn()` RPCs, Cloudflare Workers entry | `/`, `/repo`, `/demo` |
| 2 | `@tanstack/react-router` | Type-safe routing & Zod `validateSearch` URL state (zero `as never`) | `/repo?path=&view=&q=` |
| 3 | `@tanstack/react-query` | Shared `queryOptions()` server-state caching & prefetch | All API queries |
| 4 | `@tanstack/db` | Normalized reactive client store & sub-ms live filtering | `/demo#tanstack` |
| 5 | `@tanstack/ai` | Typed tool-calling + streaming UI adapter for 3-tier LiteLLM | `/demo#tanstack` |
| 6 | `@tanstack/react-table` | Headless sortable/faceted BIEP, Códeolas & Pedagogy grids | `/demo#tanstack` |
| 7 | `@tanstack/react-virtual` | 60 fps virtualization for 311+ `/repo` dirs & 19k manifest rows | `/repo` & `/demo#tanstack` |
| 8 | `@tanstack/react-form` | Standard Schema (Zod v4) race-safe async validation forms | `/demo#tanstack` & `/hitl` |
| 9 | `@tanstack/store` | Lightweight reactive workbench state (jurisdiction, vernacular, theme) | `/demo#tanstack` |
| 10 | `@tanstack/pacer` | Debounce/throttle/rate-limit/queue flow control for search & AI calls | `/repo` & `/demo#tanstack` |
| 11 | `@tanstack/hotkeys` | Cross-platform `Mod+K` / `Mod+/` / chord shortcuts | Global & `/demo#tanstack` |
| 12 | `@tanstack/ranger` | Multi-handle accessible range sliders (exam years `1990–2026`, Evidence Rung) | `/demo#tanstack` |
| 13 | `@tanstack/devtools` | Unified Router/Query/Pacer/Hotkeys inspector dock | `/demo#tanstack` |
| 14 | `@tanstack/intent` | Package-shipped Agent Skills synced via `scripts/sync/tanstack_intent.sh` | `.agents/skills/` & `/demo#tanstack` |

## Upstream Tracking (Códeolas)

- Video: `uv run codeolas sync --id youtube.video.tanstack-connect-2026`
- Docs: `https://tanstack.com/llms.txt` & `https://developers.cloudflare.com/workers/framework-guides/web-apps/tanstack-start/index.md`
- Blog RSS: `https://tanstack.com/rss.xml`
- All 14 GitHub repos in `packages/codeolas/catalog/software_stack.yaml`
