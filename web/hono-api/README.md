# `@cianfhoghlaim/hono-api` (`web/hono-api/`)

> **Canonical `Hono 4.13` + `oRPC 1.17` + `BetterAuth ^1.7.30` + `AG-UI 1.0` + `CopilotKit` API Gateway (`:4010`) backing [`web/apps/cianfhoghlaim-nua/`](../apps/cianfhoghlaim-nua/README.md) and MCP tool consumers.**

Back to Web Monorepo: [`../README.md`](../README.md).

---

## 1. Security & Package Combination (`src/auth.ts` + `src/index.ts`)

| Capability | Packages Combined | Security & DX Guarantee |
|:--|:--|:--|
| **Layer-1 Auth & Federation** | **`better-auth ^1.7.30`** + **`@better-auth/passkey`** + **`viem`** + **`drizzle-orm`** (`postgres`) | Enforces WebAuthn `passkey()`, TOTP `twoFactor()`, fail-closed ERC-4361 `siwe()` (`viem.verifyMessage`), `haveIBeenPwned()` k-anonymity breached-password blocking, custom per-route `rateLimit` (`/sign-in/*`, `/two-factor/*`, `/passkey/*`, `/siwe/*`), `organization()`, `multiSession()`, `oneTimeToken()`, `lastLoginMethod()`, `jwt()`/`bearer()`, and PKCE `S256` `genericOAuth` to **Pocket ID `v3.0.0`** (`auth.cianfhoghlaim.ie`) & Apple Sign-In. |
| **Contract-First RPC & MCP** | **`hono ^4.13.0`** + **`@orpc/server ^1.17.3`** + **`@orpc/openapi`** + **`@orpc/zod`** + **`zod ^4.0.0`** | Serves typed RPC (`/api/orpc/*`), OpenAPI 3.1 (`/api/openapi.json`), and agent-consumable MCP tool definitions (`/api/mcp/tools`) from one `@cianfhoghlaim/contracts` schema source. |
| **Agent Streaming & Lakehouse** | **`@ag-ui/core ^1.0.5`** + **`@ag-ui/encoder`** + **DuckLake / LanceDB / Convex bridges** | Streams `AG-UI 1.0` SSE runs (`/api/agui/*`) and CopilotKit actions (`/api/copilotkit/*`) while resolving all model choices strictly through `MODEL_REGISTRY` (`/api/control-panel/*`). |

---

## 2. Endpoint Groups & Local Commands

| Route Prefix | Module | Responsibility |
|:--|:--|:--|
| `/api/health` | `src/index.ts` | Liveness probe (exempted in TinyAuth `path.allow`) |
| `/api/auth/*`, `/api/me` | `src/auth.ts` | BetterAuth session, passkey, TOTP, SIWE, JWKS & Pocket ID OAuth handlers |
| `/api/orpc/*`, `/api/openapi.json`, `/api/mcp/tools` | `src/routes/orpc/` | oRPC procedures, OpenAPI 3.1 spec & MCP tool catalog |
| `/api/agui/*`, `/api/copilotkit/*` | `src/routes/{agui,copilotkit}/` | Real-time agent SSE streaming & subject/curriculum CopilotKit actions |
| `/api/curriculum/*`, `/api/planner/*`, `/api/ipad-exams/*`, `/api/crypteolas/*` | `src/routes/*` | 8-nation BIEP queries, 12-week study planner, Zone-B iPad exam stroke separator, Web3/x402 routes |

```bash
bun run dev           # Watch server on :4010
bun run build         # Bundle via `bun build src/index.ts --outdir dist --target bun`
bun run db:generate && bun run db:migrate
```
