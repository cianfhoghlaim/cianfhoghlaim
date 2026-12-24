# `web/` — Unified Agentic Frontend & Hono API Gateway (Dec 2026)

The Cianfhoghlaim web monorepo — one unified TanStack Start 1.0+ application (`web/apps/cianfhoghlaim-nua/`), seven shared workspace packages (`web/packages/*`), and one canonical Hono API gateway (`web/hono-api/`).

## Architecture

### App ([`web/apps/cianfhoghlaim-nua/`](apps/cianfhoghlaim-nua/README.md), port `3087`)

| Audience / Surface | Routes | Highlights |
|:--|:--|:--|
| **Student** (`(student)`) | `/`, `/lc/$subject/study-plan` | NI (CCEA) & ROI (NCCA/SEC) curriculum explorer, 12-week study plans, past papers |
| **Educator** (`(educator)`) | `/educator`, `/educators` | Cross-border NI (CCEA) ↔ ROI (NCCA/SEC) equivalency graph |
| **Researcher** (`(researcher)`) | `/researcher`, `/researchers`, `/ciandlithe`, `/cianchosaint` | DuckLake & LanceDB hybrid search, BLIG v1 Legal OSINT (`/ciandlithe`), Cianchosaint clearance-scoped OSINT (`/cianchosaint`) |
| **Media & Tagging** | `/media` | Interactive photo/document tagging studio with zero-egress Local Gemma 4 (`:8888`) HITL proposals |
| **Author** (`(author)`) | `/author` | Docling-Serve / PyMuPDF4LLM extraction review & Gradio studio fleet |
| **MMO** (`(mmo)`) | `/mmo` | Túatha 2.5D Formative Assessment MMO portal (`sruth/tuatha`) |
| **Admin** (`(admin)`) | `/admin` | Bonneagar v5 stack inventory, Paseo `:6767`, `MODEL_REGISTRY` status |

### Canonical Hono API Gateway (`web/hono-api/`, port `4010`)

Single backend gateway for BetterAuth (`^1.7`), oRPC OpenAPI + MCP tool schemas, Deployment Control Panel, BIEP v1/v2/v3 + NI/ROI secondary endpoints, `/api/planner/*`, `/api/copilotkit/*`, and `/api/agui/*`.

### Shared Packages (`web/packages/*`)

| Package | Workspace Name | Purpose |
|:--|:--|:--|
| `packages/a2ui/` | `@cianfhoghlaim/a2ui` | Canonical A2UI v1.0 catalog & British Isles stage/curriculum components |
| `packages/api-client/` | `@cianfhoghlaim/api-client` | Typed fetch/TanStack Query clients + AG-UI (`@ag-ui/client`) streaming helpers |
| `packages/auth/` | `@cianfhoghlaim/auth` | BetterAuth `^1.7` client & OIDC / passkey / org session helpers |
| `packages/contracts/` | `@cianfhoghlaim/contracts` | Contract-first Zod v4 schemas & TypeScript domain types |
| `packages/db/` | `@cianfhoghlaim/db` | Canonical Convex schema & database helpers (`convex` `^1.40.0`) |
| `packages/ui-kit/` | `@cianfhoghlaim/ui-kit` | Consolidated UI primitives, analytics, i18n (`@cianfhoghlaim/i18n`), config, hooks |
| `packages/x402/` | `@cianfhoghlaim/x402` | x402 payment-challenge middleware (`x402Paywall`) & SIWE message helpers (no current runtime imports in `web/`) |

## Quick start

```bash
# From repo root (or /web/)
bun install                                      # Install workspace dependencies
bun run dev:web                                  # Start @cianfhoghlaim/cianfhoghlaim-nua (:3087)
bun run dev:api                                  # Start @cianfhoghlaim/hono-api (:4010)
bun --filter @cianfhoghlaim/cianfhoghlaim-nua run typecheck
bun --filter @cianfhoghlaim/cianfhoghlaim-nua run lint
bunx turbo run build --filter='@cianfhoghlaim/*'

# Property-based UI verification (Antithesis Bombadil) & Cloudflare dry-run
mise run web:verify:bombadil
mise run web:verify:pangolin
mise run web:verify:cloudflare-dry-run
```

## Guardrails

- **Never** hardcode model strings in frontend code — resolve via `/api/control-panel/models` and `MODEL_REGISTRY`.
- **Never** bypass `web/hono-api/` for CopilotKit, AG-UI, auth, or curriculum lakehouse requests.
- **Never** create legacy per-app `apps/api/` or nested `packages/` trees inside `web/apps/`; use `web/hono-api/` and `web/packages/*`.

## Adjacent specs & skills

- [`web/AGENTS.md`](AGENTS.md)
- [`openspec/specs/agentic-frontend-frameworks/spec.md`](../openspec/specs/agentic-frontend-frameworks/spec.md)
- [`openspec/changes/epic-04-web-tanstack-start-1-agui-1-unification/proposal.md`](../openspec/changes/epic-04-web-tanstack-start-1-agui-1-unification/proposal.md)
- [`openspec/specs/deployment-control-panel/spec.md`](../openspec/specs/deployment-control-panel/spec.md)
- [`.agents/skills/cianfhoghlaim-nua-v6-era/SKILL.md`](../.agents/skills/cianfhoghlaim-nua-v6-era/SKILL.md)
