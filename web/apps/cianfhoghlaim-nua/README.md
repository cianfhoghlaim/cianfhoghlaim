# `@cianfhoghlaim/cianfhoghlaim-nua`

Unified Cianfhoghlaim web workbench (`:3087`) built with React 19, Vite 7, TanStack Router, Tailwind CSS v4, CopilotKit, AG-UI, and `@cianfhoghlaim/a2ui`.

## Architecture & Routes

The application runs as a fast Vite SPA (`index.html` → `src/main.tsx` → explicit router in [`src/router.tsx`](src/router.tsx)) proxying `/api/*` to [`web/hono-api/`](../../hono-api/README.md) (`http://127.0.0.1:4010`).

| Surface | Route(s) | Description |
|:--|:--|:--|
| **Student** | `/`, `/lc/$subject/study-plan` | NI (CCEA) & ROI (NCCA/SEC) secondary curriculum explorer, study plans, and past papers |
| **Educator** | `/educator`, `/educators` | Cross-border NI ↔ ROI qualification equivalency graph |
| **Researcher** | `/researcher`, `/researchers`, `/ciandlithe`, `/cianchosaint` | DuckLake/LanceDB search, BLIG v1 legal OSINT, and Cianchosaint clearance-scoped OSINT |
| **Media & Tagging** | `/media` | Interactive file/photo tagging studio (`routes/media.tsx`) with zero-egress Local Gemma 4 (`:8888`) HITL proposals |
| **Author** | `/author` | Document extraction review & studio launcher |
| **MMO** | `/mmo` | Túatha formative assessment MMO portal (`sruth/tuatha`) |
| **Admin** | `/admin` | Bonneagar stack inventory, Paseo (`:6767`), and `MODEL_REGISTRY` status |

## Development & Verification

```bash
# Local development (Hono API :4010 + cianfhoghlaim-nua :3087)
mise run web:dev

# Typecheck, lint, and production build
bun run typecheck
bun run lint
bun run build

# Property-based UI verification with Antithesis Bombadil (LTL invariants)
mise run web:verify:bombadil          # 30s local headless run (:3087)
mise run web:verify:bombadil:soak     # 5-minute deep fuzzing soak
mise run web:verify:pangolin          # Verify live Pangolin-tunneled URL

# Replay or inspect a saved Bombadil binary trace
bunx bombadil trace ../../../stedding/verify-reports/bombadil/latest.bin
bunx bombadil browser test --reproduce ../../../stedding/verify-reports/bombadil/latest.bin http://127.0.0.1:3087

# Non-destructive Cloudflare Workers Static Assets dry-run
mise run web:verify:cloudflare-dry-run
```

## Related Docs

- [Web Monorepo Overview](../../README.md)
- [Bombadil LTL Suite](tests/bombadil/suite.ts) · [Bombadil Skill](../../../.agents/skills/bombadil-ui-testing/SKILL.md)
- [Verification Scripts](../../../scripts/verify/README.md)
