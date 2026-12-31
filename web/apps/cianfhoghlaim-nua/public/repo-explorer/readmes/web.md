# `web/` — Unified 14-Library TanStack Start 1.0, Self-Hosted Convex & Hono/oRPC Workspace

> **Single TypeScript/Bun web monorepo (`bun` + `turbo`) combining one unified `React 19` + `TanStack Start 1.0` frontend ([`apps/cianfhoghlaim-nua/`](apps/cianfhoghlaim-nua/README.md)), one `Hono 4.13` + `oRPC` + `BetterAuth ^1.7.30` gateway ([`hono-api/`](hono-api/README.md)), Self-Hosted `Convex` real-time state, and seven shared `@cianfhoghlaim/*` packages.**

| Structured Mastery UX Inspiration (`Khan Academy`) | Gamified Vernacular Streak UX (`Duolingo`) | Engineering & Cohort Analytics UX (`PostHog`) |
| :---: | :---: | :---: |
| ![Khan Academy Curriculum UX Reference](../docs/assets/ui-inspiration/khanacademy-homepage.png) | ![Duolingo Vernacular Practice UX Reference](../docs/assets/ui-inspiration/duolingo-homepage.png) | ![PostHog Product Analytics UX Reference](../docs/assets/ui-inspiration/posthog-homepage.png) |

---

## 1. Why the Web Software Stack & Pipeline Combination Works

| Stack Layer | Key Third-Party Packages Combined | Compounding Architectural Benefit |
|:--|:--|:--|
| **Frontend Framework & State** | **`React 19`** + **`Vite 7`** + **`Tailwind CSS v4`** + **14-Library `TanStack` Ecosystem** (`Start 1.0`, `Router`, `Query`, `DB`, `AI`, `Table`, `Virtual`, `Form`, `Store`, `Pacer`, `Hotkeys`, `Ranger`, `Devtools`, `Intent`) | Replaces 15 fragmented vertical micro-frontends with **one** code-split router (`:3087`) that shares design tokens, virtualized syllabus tables (`Table` + `Virtual`), local-first reactive caches (`Query` + `DB`), and `< 75 KiB` **`Cloudflare Workers`** edge builds (`demo.cianfhoghlaim.ie`). |
| **Realtime Backend & Typed RPC** | **Self-Hosted `Convex`** (`convex-backend :3210` on `arm1-oci`) + **`Hono 4.13`** (`:4010`) + **`oRPC 1.17`** (`@orpc/server`, `@orpc/openapi`, `@orpc/zod`) + **`Zod v4`** | `oRPC` turns every `Zod v4` contract generated from Python `schemas_src/` into simultaneous type-safe React RPC hooks, OpenAPI 3.1 docs (`/api/openapi.json`), and MCP agent tools (`/api/mcp/tools`), while self-hosted `Convex` streams reactive study plans, certificates, and Jupyter notebook outputs over WebSockets. |
| **Layer-1 Auth & Identity Bridge** | **`BetterAuth ^1.7.30`** + **`@better-auth/passkey`** + **`viem`** + **`Drizzle ORM`** (`postgres`) + **`Pocket ID v3.0.0`** | Enforces WebAuthn `passkey()`, TOTP `twoFactor()`, fail-closed ERC-4361 `siwe()` (`viem.verifyMessage`), `haveIBeenPwned()` breached-password blocking, custom per-route `rateLimit`, `oneTimeToken()`, and PKCE `S256` federation to `Pocket ID` & Apple Sign-In — sharing JWKS directly with `Convex` (`convex/auth.config.ts`). |
| **Generative Agent UI & QA** | **`CopilotKit v2`** + **`AG-UI 1.0`** (`@ag-ui/core`, `@ag-ui/encoder`) + **`@cianfhoghlaim/a2ui`** + **`@huggingface/transformers 4.4` (WebGPU)** + **`Antithesis Bombadil`** | Agents stream typed `AG-UI` SSE events into bounded `A2UI` components (`<JupyterWorkbench />`, `<OralStudyPlayer />`,curriculum graphs) rather than raw HTML, while **Bombadil** autonomously explores the Chromium DOM against Linear Temporal Logic (LTL) invariants (`0` uncaught errors / `0` dead routes). |

---

## 2. End-to-End Request, Auth & Realtime Streaming Flow

```mermaid
flowchart LR
    UI["TanStack Start 1.0 (:3087)\ncianfhoghlaim-nua + @cianfhoghlaim/a2ui"] -->|"/api/auth/* (Passkey / 2FA / SIWE / OIDC)"| BA["BetterAuth ^1.7.30\n(web/hono-api/src/auth.ts)"]
    BA <-->|"PKCE S256 Federation"| PID["Pocket ID v3.0.0\nauth.cianfhoghlaim.ie"]
    UI -->|"/api/orpc/* · /api/agui/* · /api/copilotkit/*"| HONO["Hono 4.13 + oRPC 1.17 (:4010)\nDuckLake / LanceDB / ADK Bridge"]
    UI <-->|"WebSocket Reactive Queries\n(Dual-OIDC JWT Verified)"| CVX["Self-Hosted Convex (:3210)\nnotebooks.ts · studyPlans · certs"]
```

---

## 3. Workspace Packages (`web/packages/*`)

| Package | Path | Responsibility |
|:--|:--|:--|
| `@cianfhoghlaim/a2ui` | `packages/a2ui/` | Bounded A2UI generative component catalog (`<JupyterWorkbench />`, `<OralStudyPlayer />`, 8-nation curriculum cards) |
| `@cianfhoghlaim/api-client` | `packages/api-client/` | Typed `oRPC` / `TanStack Query` clients + `AG-UI 1.0` SSE stream decoders |
| `@cianfhoghlaim/auth` | `packages/auth/` | Full-feature `BetterAuth ^1.7.30` React client (`passkeyClient`, `twoFactorClient`, `siweClient`, `organizationClient`, `multiSessionClient`, `jwtClient`, `oneTimeTokenClient`, `lastLoginMethodClient`) |
| `@cianfhoghlaim/contracts` | `packages/contracts/` | `Zod v4` & TypeScript domain contracts emitted from Python [`schemas_src/`](../schemas_src/README.md) |
| `@cianfhoghlaim/db` | `packages/db/` | Shared `Convex` (`^1.40.0`) schema & query/mutation helpers |
| `@cianfhoghlaim/ui-kit` | `packages/ui-kit/` | Atlantic-to-Gold design tokens, accessible primitives, and `@cianfhoghlaim/i18n` (`en`/`ga`/Celtic locales) |
| `@cianfhoghlaim/x402` | `packages/x402/` | HTTP `402` `x402Paywall` challenge middleware & ERC-4361 SIWE message helpers for `crypteolas` |

---

## 4. Development & Verification

```bash
# Install workspace dependencies & run full-stack dev (:3087 UI + :4010 Hono API)
mise run web:dev

# Typecheck, lint, and build across workspace packages
cd web && bunx turbo run build --filter='@cianfhoghlaim/*'
cd web/packages/auth && bun run typecheck

# Property-based LTL Chromium fuzzing (Antithesis Bombadil) & Cloudflare Workers dry-run
mise run web:verify:bombadil
mise run web:verify:cloudflare-dry-run
```

**Sub-READMEs:** [`apps/cianfhoghlaim-nua/README.md`](apps/cianfhoghlaim-nua/README.md) · [`hono-api/README.md`](hono-api/README.md) · [`../docs/TANSTACK-AND-WEB-ARCHITECTURE.md`](../docs/TANSTACK-AND-WEB-ARCHITECTURE.md)
