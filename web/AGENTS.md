# `web/` — Agentic Frontend Apps

> **Consolidated 1-app web surface of the Cianfhoghlaim stack:**
> `web/apps/cianfhoghlaim-nua/` (currently running in **Vite SPA mode**
> with React 19 + TanStack Router/Query; `@tanstack/react-start` 1.0+
> Vite/SSR wiring is **pending**) + `web/hono-api/` (Hono 4.13 + oRPC
> + BetterAuth `^1.7.30` + AG-UI 1.0) + 7 shared workspace packages
> (`a2ui`, `api-client`, `auth`, `contracts`, `db`, `ui-kit`, `x402`).
>
> **Current status vs prior Wave 5/6 docs (verified 2026-12-20):**
> - **App consolidation complete:** Only `web/apps/cianfhoghlaim-nua/`
>   remains under `web/apps/` (the 5 legacy apps and `_archive/` tree
>   referenced by earlier docs have already been removed).
> - **SPA vs TanStack Start:** `web/apps/cianfhoghlaim-nua/vite.config.ts`
>   currently registers only `[react(), tailwindcss()]` and `src/main.tsx`
>   renders `<RouterProvider />` directly. `@tanstack/react-start` and
>   `@tanstack/router-plugin` are installed in `package.json` but not yet
>   wired.
> - **Dual route trees (TODO):** Both top-level `routes/` (16 files) and
>   `src/routes/` (11 files) exist while `src/router.tsx` manually mounts
>   lazy routes from both; the orphaned `src/routeTree.gen.ts` has been removed.
> - **CopilotKit v1/v2 status:** `cianfhoghlaim-nua` and `api-client`
>   pin `@copilotkit/*` at `^1.69.3` (v1 imports in `src/copilot/*`),
>   while excluded files under `web/packages/a2ui/src/rescued/web/chat/`
>   contain `/v2` imports. Alignment to a single major version is pending.
> - **Auth:** BetterAuth `^1.7.30` (`better-auth` + `@better-auth/passkey`)
>   in `web/hono-api/src/auth.ts` and `web/packages/auth/`.
> - **Canonical Convex:** `web/packages/db/convex/schema.ts` is the
>   canonical 14-table schema. `web/apps/cianfhoghlaim-nua/convex/` and
>   `src/convex/auth.ts` extend it locally and should be merged back into
>   `web/packages/db/convex/`.
> - **Generated schema contract:** `web/packages/contracts/src/generated/bi-ep.gen.ts`
>   is the single source of truth; `web/apps/cianfhoghlaim-nua/src/lib/bi-ep.gen.ts`
>   is a 1-line re-export shim.
> - **Undocumented package:** `web/packages/x402/` exists as a workspace
>   package (`@cianfhoghlaim/x402`) with no current runtime imports in `web/`.

## Routing

Load this AGENTS.md when:

- You need to add / modify a frontend app (any of the 5)
- You need to wire an AG-UI stream from an agent runtime to a
  CopilotKit React UI
- You need to add / modify a Hono API route
- You need to add / modify a shared UI component
- You need to deploy to Cloudflare Pages (Workers + R2 + D1 +
  Vectorize)

For platform-wide context, load [`../AGENTS.md`](../AGENTS.md).

## Quick start

```bash
# From /web/
bun install                       # Install all workspace dependencies (bun workspaces)
bun run dev                       # Run all apps + packages in dev mode (turbo)
bun run typecheck                 # Type check across the monorepo
bun run lint                      # Lint across the monorepo
bun run build                     # Build everything
```

## Current topology (1 app + 7 packages + 1 hono-api)

### App (1 active)

| App | Why it matters | Status |
|:--|:--|:--|
| `web/apps/cianfhoghlaim-nua/` | **The consolidated Cianfhoghlaim-Nua** workbench (port `:3087`). Runs in Vite 7 SPA mode with React 19 + TanStack Router/Query (`@tanstack/react-start` wiring pending). Dual route trees (`routes/` + `src/routes/`) are mounted explicitly in `src/router.tsx`. Edge deploy uses Cloudflare Workers Static Assets (`wrangler.toml`, `worker/edge-worker.ts`, `demo.cianfhoghlaim.ie`). | Active; includes 16 WASM-exported Marimo dashboards under `public/notebooks/` (378 MB). |

### Hono API gateway (1)

| Path | Why it matters |
|:--|:--|
| `web/hono-api/` | The single canonical Hono API gateway (port `:4010`): BetterAuth `^1.7.30` (Drizzle/Postgres), oRPC `^1.17.3`, AG-UI `^1.0.5`, CopilotKit routers, `/api/curriculum/ni-roi/*`, `/api/planner/*`, `/api/control-panel/*`, `/api/admin/stacks`, and `/api/{bonneagar,hitl,ipad-exams,media,render,sruth,crypteolas,portfolio}/*`. |

### Shared packages (7)

| Path | Workspace name | Why it matters |
|:--|:--|:--|
| `web/packages/a2ui/` | `@cianfhoghlaim/a2ui` | Canonical A2UI catalog & British Isles components; `src/rescued/` holds read-only historical components including the only CopilotKit `/v2` chat examples in `web/`. |
| `web/packages/api-client/` | `@cianfhoghlaim/api-client` | Typed fetch/Query client + AG-UI client (`@ag-ui/client`). |
| `web/packages/auth/` | `@cianfhoghlaim/auth` | BetterAuth `^1.7.30` client & session/passkey/OIDC helpers. |
| `web/packages/contracts/` | `@cianfhoghlaim/contracts` | Zod v4 schemas & TS types (`src/generated/bi-ep.gen.ts` is the generated schema source of truth). |
| `web/packages/db/` | `@cianfhoghlaim/db` | Canonical Convex schema (`convex/schema.ts`) & database helpers (`convex` `^1.40.0`). |
| `web/packages/ui-kit/` | `@cianfhoghlaim/ui-kit` | Consolidated UI primitives, analytics, i18n, config, hooks. |
| `web/packages/x402/` | `@cianfhoghlaim/x402` | x402 payment-challenge middleware & SIWE helpers (no current runtime imports in `web/`). |

### Companion in-tree frontends & notebooks

| Path | Why it matters |
|:--|:--|
| `sruth/gemini_hackathon/web/` | Standalone Firebase/GCP-native hackathon web SPA (`:3005`, React Router 7 + Firebase 11 + CopilotKit `^1.69.3`). |
| `sruth/tuatha/tuatha/web/` | Standalone Túatha workspace (`apps/tuatha-ui/` + `hono-api/` + `packages/`); iframe target for `/mmo` (`VITE_TUATHA_URL`, default `:3080`). |
| `notebooks/` | 100+ Marimo `.py` dashboards; 16 are WASM-exported into `web/apps/cianfhoghlaim-nua/public/notebooks/`. |

### Historical web apps (removed from `main` — git history pointers)

The earlier 5-app Wave 5/6 topology (`cianfhoghlaim`, `oideachais`, `oideachais-dashboard`, `croilar-web`, `tuatha`), `_archive/*-pre-v6/`, `demos/`, and standalone hackathon/sub-repo forks no longer exist on disk under `web/apps/`. Inspect them via git when historical context is needed:

- **`edf3a8abb`** (2026-09-01) — Phase 3 web consolidation completion: archived the 5 pre-v6 apps under `web/apps/_archive/*-pre-v6/` and removed `cianfhoghlaim-mmo`, `croilar-portal`, `game_showcase`, `tuatha-demo`.
- **`b3c3c9d21`** (2026-12-08) — Removed `web/apps/_archive/{croilar-web,oideachais,tuatha}-pre-v6`, `web/apps/biiep-agent`, `web/apps/cianfhoghlaim-leaving-cert`, and `web/apps/cianfhoghlaim-web`.
- **`24b116b3b`** (`origin/hackathon/biiep-google-cloud-2026-08`) — Original `web/apps/biiep-agent/README.md` (snapshot preserved at [`../docs/archive/biiep-agent-README.md`](../docs/archive/biiep-agent-README.md)).
- **`sruth-history/*` branches** — Preserve pre-consolidation `ciafagent-*` (9 apps) and `ciandlithe-*` (7 apps) web prototypes.

## Adjacent specs

- [`agentic-frontend-frameworks`](../openspec/specs/agentic-frontend-frameworks/spec.md) — TanStack Start + CopilotKit + AG-UI + Hono + Convex
- [`web-monorepo-consolidation`](../openspec/specs/web-monorepo-consolidation/spec.md) — consolidation target architecture
- [`central-cianfhoghlaim-homepage`](../openspec/specs/central-cianfhoghlaim-homepage/spec.md) — the central homepage
- [`per-subject-coverage`](../openspec/specs/per-subject-coverage/spec.md) — the 60-subject coverage matrix
- [`per-subject-agents`](../openspec/specs/per-subject-agents/spec.md) — the 60 per-subject agents
- [`tanstack-ai-agui-integration`](../openspec/specs/tanstack-ai-agui-integration/spec.md) — TanStack AI + AG-UI compliance
- [`schema-driven-codegen`](../openspec/specs/schema-driven-codegen/spec.md) — BAML → Zod → Convex → CopilotKit pipeline
- [`deployment-control-panel`](../openspec/specs/deployment-control-panel/spec.md) — the web UI for `deployment-choice.yaml`
- [`british-isles-education-pipeline-v3`](../openspec/specs/british-isles-education-pipeline-v3/spec.md) — the BIEP v3 web UI consumer

## Validation

```bash
# Typecheck, lint, and build the active app + gateway
bun --filter @cianfhoghlaim/cianfhoghlaim-nua run typecheck
bun --filter @cianfhoghlaim/cianfhoghlaim-nua run lint
bun --filter @cianfhoghlaim/cianfhoghlaim-nua run build
bun --filter @cianfhoghlaim/hono-api run typecheck

# Cloudflare Workers Static Assets dry-run
( cd web/apps/cianfhoghlaim-nua && bunx wrangler deploy --dry-run )
# or: mise run web:verify:cloudflare-dry-run

# Web stack lint gate
mise run lint:web-stack
```

## DO NOT

- **Never** import a hardcoded model string in a frontend — route through `MODEL_REGISTRY`
- **Never** bypass the Hono API gateway — every backend call goes through `web/hono-api/`
- **Never** create a per-app `apps/<app>/apps/api/src/` directory for CopilotKit actions — they live at `web/hono-api/src/routes/copilotkit/`
- **Never** create a separate per-app `convex/` deployment — canonical schema lives at `web/packages/db/convex/schema.ts` (merge remaining local extensions in `web/apps/cianfhoghlaim-nua/convex/` back there)
- **Never** create a per-app `tailwind.config.ts` — extend from `web/packages/ui-kit/theme/tailwind.config.ts`
- **Never** resurrect removed Wave 5/6 apps directly into `web/apps/` — consolidate new features into `web/apps/cianfhoghlaim-nua/`
- **Pulumi state**: Never assume Pulumi Cloud (`PULUMI_ACCESS_TOKEN`); use local `file://` or self-hosted Garage S3 `s3://pulumi-state` per [`docs/infrastructure/pulumi-state-backends.md`](../docs/infrastructure/pulumi-state-backends.md) (`mise run pulumi:{login:local,login:garage,state:backup:gdrive,state:status,preview}`).

## Skill pointers

| Skill | When to load |
|:--|:--|
| [`tanstack-start`](../.agents/skills/tanstack-start/SKILL.md) | React framework (file-based routing, server functions, RSC v1.94+) |
| [`copilotkit-develop`](../.agents/skills/copilotkit-develop/SKILL.md) | CopilotKit v2 (chat interfaces, frontend tools, runtime wiring) |
| [`ag-ui`](../.agents/skills/ag-ui/SKILL.md) | The AG-UI SSE protocol (agent↔UI streaming) |
| [`hono`](../.agents/skills/hono/SKILL.md) | The Hono API gateway pattern |
| [`cloudflare`](../.agents/skills/cloudflare/SKILL.md) | Workers + Pages + R2 + D1 + Vectorize |
| [`centralized-registry`](../.agents/skills/centralized-registry/SKILL.md) | The model + schema registry |
| [`schema-codegen`](../.agents/skills/schema-codegen/SKILL.md) | The BAML → Zod → Convex → CopilotKit codegen pipeline (NEW) |

<!-- generated: 2026-07-29; updated per 2026-08-26-wave-5-web-consolidation-v2 PR (filesystem layer) -->
