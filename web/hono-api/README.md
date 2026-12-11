# `@cianfhoghlaim/hono-api` — Canonical Hono API Gateway (Dec 2026)

Unified Hono + oRPC + BetterAuth + AG-UI + CopilotKit API gateway serving `web/apps/cianfhoghlaim-nua/` (`:3087`) and platform surfaces.

## Architecture

```
Browser (cianfhoghlaim-nua :3087)
   │
   ├── /api/auth/* & /api/me ──────▶ BetterAuth ^1.7 (Drizzle → Postgres)
   ├── /api/agui/*           ──────▶ AG-UI 1.0 SSE & run bridge
   ├── /api/copilotkit/*     ──────▶ Unified CopilotKit runtime routers
   ├── /api/planner/*        ──────▶ Syllabus study-plan generator
   ├── /api/curriculum/ni-roi/* ───▶ NI (CCEA) & ROI (NCCA/SEC) DuckLake gateway
   ├── /api/control-panel/*  ──────▶ MODEL_REGISTRY & deployment control panel
   ├── /api/admin/stacks     ──────▶ Bonneagar v5 stack inventory (org-guarded in prod)
   └── /api/openapi.json, /api/mcp/tools, /api/orpc/* ──▶ oRPC Standard Schema
```

## Mounted Endpoint Groups (`src/index.ts`)

| Path Prefix | Module | Purpose |
|:--|:--|:--|
| `/api/health` | `src/index.ts` | Health probe (`croilar-hono-api`) |
| `/api/auth/*`, `/api/me` | `src/auth.ts`, `src/middleware.ts` | BetterAuth OIDC/session handler & profile |
| `/api/admin/stacks` | `src/index.ts` | Bonneagar stack discovery (`ENFORCE_ADMIN_AUTH` / prod org guard) |
| `/api/openapi.json`, `/api/mcp/tools`, `/api/orpc/*` | `src/routes/orpc/` | oRPC OpenAPI spec & MCP tool schemas |
| `/api/control-panel/*` | `control-panel/` | `MODEL_REGISTRY` & control-panel endpoints |
| `/api/curriculum/ni-roi/*` | `src/routes/ni-roi-secondary.ts` | NI & ROI secondary curriculum summary, subjects, equivalency, search |
| `/api/planner/*` | `src/routes/planner/` | 12-week syllabus study planner |
| `/api/copilotkit/*` | `src/routes/copilotkit/` | Unified CopilotKit action & subject routers |
| `/api/agui/*` | `src/routes/agui/` | AG-UI 1.0 SSE streaming (`/sse`, `/run`, `/threads`, `/health`) |
| BIEP v1/v2/v3, lineage, PDF | `src/routes/{lineage,pdf,biep-v2,biep-v3}/` | Lineage deep-links, R2 PDF signed URLs, BIEP v2/v3 routes |

## Database & Migrations

Uses Drizzle ORM (`drizzle-orm`) + `postgres` (`drizzle.config.ts`, `src/db/schema.ts`, `src/db/client.ts`) for BetterAuth tables (`user`, `session`, `account`, `verification`, `organization`, `member`, `invitation`, `jwks`) alongside `@cianfhoghlaim/db` Convex contracts.

```bash
bun run db:generate   # Generate Drizzle migrations
bun run db:migrate    # Run migrations (src/migrate.ts)
bun run db:push       # Push schema directly (dev)
```

## Local Development

Default listen port is `4010` (overridable via `PORT`; Vite in `web/apps/cianfhoghlaim-nua` proxies `/api` to `http://127.0.0.1:4010` by default).

```bash
# From repo root
bun run dev:api

# Or from web/hono-api/
bun run dev           # bun run --watch src/index.ts
bun run typecheck     # tsc --noEmit
bun run lint          # biome check --formatter-enabled=false --diagnostic-level=error .
bun run build         # bun build src/index.ts --outdir dist --target bun
```
