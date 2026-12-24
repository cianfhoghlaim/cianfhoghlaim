# Site 404 & Soft-404 Troubleshooting Runbook

Operational guide for diagnosing hard `404`/`5xx`/TLS failures and soft-404s (HTTP `200` SPA fallback HTML served on missing routes or `/api/*`) across Cianfhoghlaim public and Pangolin-routed sites.

---

## 1. Run Locally via `mise`

The probe script [`scripts/verify/check_site_404s.py`](../../scripts/verify/check_site_404s.py) is stdlib-first (Python 3.13) and strictly read-only.

```bash
# Default HTTP probe (demo.*, api.*, docs.*, notebooks.*)
mise run verify:sites:404

# Write structured JSON diagnostic report
mise run verify:sites:404 -- --json /tmp/site-404-report.json

# Optional Playwright/Chromium browser check (falls back to HTTP if absent)
mise run verify:sites:404 -- --browser

# Include read-only Pangolin Integration API resource discovery
# (requires PANGOLIN_INTEGRATION_API_URL, PANGOLIN_API_KEY, PANGOLIN_ORG_ID)
mise run verify:sites:404 -- --pangolin-api

# Fail CI / shell with non-zero exit when any hard or soft 404 is found
mise run verify:sites:404 -- --fail-on-404

# Target custom URLs with explicit timeout (seconds)
mise run verify:sites:404 -- --urls https://demo.cianfhoghlaim.ie/ https://notebooks.cianfhoghlaim.ie/ --timeout 10
```

CI runs this daily via [`.github/workflows/verify-site-404s.yml`](../../.github/workflows/verify-site-404s.yml) and uploads `site-404-report.json` as an artifact (`if: always()`).

---

## 2. Chrome DevTools MCP Triage Sequence

When `check_site_404s.py` reports a failing URL or soft-404, inspect it in a real browser using the **Chrome DevTools MCP** server in this order:

1. **`navigate_page`** — Load the failing URL and capture the rendered navigation status / redirects.
2. **`list_network_requests`** — Filter for `status >= 400`, failed subresources (`.js`, `.wasm`, `.json`, `.pdf`), CORS errors, or `/api/*` returning `text/html` instead of `application/json`.
3. **`list_console_messages`** — Check for router fallback warnings, uncaught hydration errors, CSP blocks, or `SyntaxError: Unexpected token '<'` (classic sign of SPA HTML masking a missing API/asset path).
4. **`take_snapshot`** — Capture the accessibility tree to confirm whether the page rendered a real view, a `404` / `"page not found"` component, or an empty shell.

---

## 3. Pangolin Integration API & Edge Alignment Checks

When a hostname is routed through Pangolin (`pangolin.cianfhoghlaim.ie`) or Cloudflare Tunnel, verify the full chain:

1. **Pangolin resource state** (read-only via Integration API when `PANGOLIN_INTEGRATION_API_URL`, `PANGOLIN_API_KEY`, and `PANGOLIN_ORG_ID` are set, or via `mise run verify:sites:404 -- --pangolin-api`):
   - Confirm the resource is **enabled** and bound to the expected `full-domain`.
   - Confirm the **target host/port** matches the running container (`docker ps` on `arm1-oci` or `bunchloch`) and the stack's `compose.yaml` + `pangolin.yaml`.
   - Confirm middleware/auth posture (`tinyauth` / Pocket ID / `private-resources` vs public).
2. **Cloudflare Tunnel & Pulumi `splitHorizonDns` alignment**:
   - Check [`bonneagar/iac/pulumi/cloudflare/index.ts`](../../bonneagar/iac/pulumi/cloudflare/index.ts):
     - DNS record exists in `splitHorizonDns` (proxied orange-cloud for HTTP hosts; **grey-cloud** `proxied: false` for `wg` WireGuard UDP `:51820/:21820`).
     - `ZeroTrustTunnelCloudflaredConfig` `ingressRules` maps the hostname to the right loopback/container origin (before the `http_status:404` catch-all).
   - Run the declarative audit without mutating cloud state:
     ```bash
     cd bonneagar && bun run iac/cli.ts sync:cloudflare --dry-run
     ```
3. **Origin health check**:
   - On `arm1-oci`, verify the container loopback listener directly (e.g. `curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:2718/` for `oci-marimo-public`).

---

## 4. Common Root Causes in This Repo

| Symptom | Likely Root Cause | Where to Check / Fix |
|:--|:--|:--|
| TLS cert error (`curl` exit `60`) or `404` on `notebooks.cianfhoghlaim.ie` | `oci-marimo-public` is healthy on `127.0.0.1:2718`, but `cloudflared` ingress or Pangolin route is not yet applied | [`bonneagar/iac/pulumi/cloudflare/index.ts`](../../bonneagar/iac/pulumi/cloudflare/index.ts), [`bonneagar/stacks/public-oci/pangolin.marimo-public.yaml`](../../bonneagar/stacks/public-oci/pangolin.marimo-public.yaml) |
| Pangolin `502 Bad Gateway` / unhealthy container | Legacy `:3000` or `:3080` port drift instead of `cianfhoghlaim-nua`'s canonical `:3087` | [`bonneagar/stacks/cianfhoghlaim/compose.yaml`](../../bonneagar/stacks/cianfhoghlaim/compose.yaml), `pangolin.yaml`, `blueprint.yaml` |
| Missing assets / 404 under `public/notebooks/` | Large Marimo WASM export bundle (~378 MB) path mismatch or excluded from static asset upload | Compare exported paths against Worker/CDN manifest and `.github/workflows/marimo-wasm-publish.yaml` |
| `/api/*` returns HTTP `200` with `index.html` (soft-404) | Cloudflare Workers `not_found_handling = "single-page-application"` masking `/api/*` when route isn't handled by Worker first | Ensure `run_worker_first = ["/api/*", "/edge-docs/*"]` in [`web/apps/cianfhoghlaim-nua/wrangler.toml`](../../web/apps/cianfhoghlaim-nua/wrangler.toml) and explicit JSON `404` in `worker/edge-worker.ts` |
| `403` on `/api/hitl/*`, `/api/ipad-exams/*`, or vault paths | Intentional Zone-B / `PUBLIC_READONLY_MODE=true` edge shield (not a broken route) | Reach private routes over Pangolin VPN (`https://nua.cianfhoghlaim.ie`) or local `mise run web:dev` (`:3087` / `:4010`) |
