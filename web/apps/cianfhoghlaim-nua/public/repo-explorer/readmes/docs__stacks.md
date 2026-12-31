# Infrastructure Stack Documentation (`docs/stacks/`)

> **Consolidated digest:** [`STACKS-CATALOG.md`](../STACKS-CATALOG.md)

Per-stack documentation for the Cianfhoghlaim self-hosted infrastructure catalog at [`../../bonneagar/stacks/`](../../bonneagar/stacks/). Back to master docs index: [`../README.md`](../README.md).

## Live Catalog Snapshot

- **Live stack directories** (`bonneagar/stacks/*`, excluding `_archived/`): **114** (**112** with `compose.yaml`; `newt` and `unsloth` are sidecar/blueprint-only)
- **Archived stack directories** (`bonneagar/stacks/_archived/`): **5** (`cognee`, `falkordb`, `graphiti`, `lancedb`, `memgraph` — consolidated into `lakehouse`)
- **Full 6-file GOLD_STANDARD compliance**: **99 / 114** live stacks (**15** partial — listed below)
- **Per-stack docs here (`docs/stacks/*.md`)**: **95** docs (excluding `README.md` and `INDEX.md`)
  - **77** match live directories
  - **18** are archived/retired/consolidated (5 in `_archived/` + 13 historical)
  - **37** live directories do not yet have a matching `docs/stacks/<name>.md`

> **Note:** [`./INDEX.md`](./INDEX.md) is an older generated snapshot from `2026-08-19` (`bun run stack-doctor --emit-md`) showing the then-current 88/93-stack state. Use the tables below and the live `stack-doctor` scripts for current status.

---

## The 6-File GOLD_STANDARD Contract

Every stack under `bonneagar/stacks/<stack_name>/` follows the contract defined in [`../../bonneagar/stacks/GOLD_STANDARD.md`](../../bonneagar/stacks/GOLD_STANDARD.md) (plus a stack-local `README.md`):

| # | File | Purpose | Key Rules |
|:-:|:--|:--|:--|
| 1 | `compose.yaml` | Base application services | No embedded Locket/Infisical, no host-parsed `env_file: /run/secrets/locket/secrets.env`, pin semantic tags (avoid `:latest` in prod). |
| 2 | `sidecar.yaml` | Locket Infisical-injection sidecar + overrides | Uses `ghcr.io/cianfhoghlaim/locket-shim:infisical-0.2.2`, single-dollar `${INFISICAL_*}` only, `mode=755` tmpfs at `/run/secrets/locket`, read-only `test -s` healthcheck. |
| 3 | `secrets.env` | Infisical URI template | Canonical bare form `KEY=infisical://dev-baile/<stack>/<key>`. Do **not** mix bare and Jinja `{{ infisical:///... }}` syntax. Never commit real secrets. |
| 4 | `pangolin.yaml` | Pangolin routing & access labels | **Private by default** (`pangolin.private-resources.<stack>.*`). Public only when internet exposure is strictly required. |
| 5 | `blueprint.yaml` | Declarative Pangolin resource blueprint | Parameterize personal site `niceId` (`${PANGOLIN_SITE_NICE_ID:-...}`) and email (`${ADMIN_EMAIL:-...}`). |
| 6 | `.env.example` | Non-secret local dev defaults | No `.env` / `.env.local` committed; use `${STEDDING_DIR:-../../../stedding}` rather than hardcoded home paths. |

### Verification Gates

```bash
# Grammar + GOLD_STANDARD audit
bash scripts/stack-doctor.sh --check-grammar
mise run devops:validate-stacks

# Locket shim version & sidecar compliance
uv run python scripts/lint_locket_version.py
python3 bonneagar/scripts/remediate-sidecars.py --check

# Reconcile private Pangolin resources & upstreams
mise run devops:pangolin:reconcile-private
mise run devops:pangolin:verify-upstreams
```

---

## Live Stack Catalog (`bonneagar/stacks/`)

Legend: `✅` present · `—` missing

| Stack | compose | sidecar | secrets | pangolin | blueprint | .env.example | Doc |
|------|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| `Kapowarr` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`Kapowarr.md`](./Kapowarr.md) |
| `LetterFeed` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`LetterFeed.md`](./LetterFeed.md) |
| `actual` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`actual.md`](./actual.md) |
| `adk-web` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `agent-os` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`agent-os.md`](./agent-os.md) |
| `audiobookshelf` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`audiobookshelf.md`](./audiobookshelf.md) |
| `backrest` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`backrest.md`](./backrest.md) |
| `bailo` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `beszel` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`beszel.md`](./beszel.md) |
| `browser` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`browser.md`](./browser.md) |
| `bytebase` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`bytebase.md`](./bytebase.md) |
| `cal-diy` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`cal-diy.md`](./cal-diy.md) |
| `changedetection` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`changedetection.md`](./changedetection.md) |
| `chartdb` | ✅ | — | — | ✅ | — | — | — |
| `cianchosaint-georisk` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `cianfhoghlaim` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `clu` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `coder` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`coder.md`](./coder.md) |
| `codex` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `comfyui` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `control-plane` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `convex` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`convex.md`](./convex.md) |
| `crawl4ai` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`crawl4ai.md`](./crawl4ai.md) |
| `croilar` | ✅ | ✅ | ✅ | ✅ | — | ✅ | [`croilar.md`](./croilar.md) |
| `dagster` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`dagster.md`](./dagster.md) |
| `docling-serve` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`docling-serve.md`](./docling-serve.md) |
| `docuseal` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `dots-ocr` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`dots-ocr.md`](./dots-ocr.md) |
| `dozzle` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`dozzle.md`](./dozzle.md) |
| `dragonfly` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`dragonfly.md`](./dragonfly.md) |
| `drop` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`drop.md`](./drop.md) |
| `enclosed` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`enclosed.md`](./enclosed.md) |
| `forgejo` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`forgejo.md`](./forgejo.md) |
| `forgejo-runner` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`forgejo-runner.md`](./forgejo-runner.md) |
| `frontend` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`frontend.md`](./frontend.md) |
| `gaffer` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `gcp-bigquery-mirror` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `gcp-cloud-run` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `gcp-gcs-bucket` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `gcp-gemini-vertex` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `gcp-gemma-unsloth` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `gcp-secret-manager` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `glance` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`glance.md`](./glance.md) |
| `gluetun` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`gluetun.md`](./gluetun.md) |
| `headplane` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`headplane.md`](./headplane.md) |
| `headscale` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`headscale.md`](./headscale.md) |
| `hono-api-staging` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `infisical` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`infisical.md`](./infisical.md) |
| `invokeai` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`invokeai.md`](./invokeai.md) |
| `ios-backup` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`ios-backup.md`](./ios-backup.md) |
| `it-tools` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`it-tools.md`](./it-tools.md) |
| `karakeep` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`karakeep.md`](./karakeep.md) |
| `komga` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `komodo` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`komodo.md`](./komodo.md) |
| `lakehouse` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`lakehouse.md`](./lakehouse.md) |
| `langfuse` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`langfuse.md`](./langfuse.md) |
| `libretro-retroarch` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `linkwarden` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`linkwarden.md`](./linkwarden.md) |
| `litellm` | ✅ | ✅ | ✅ | — | ✅ | ✅ | [`litellm.md`](./litellm.md) |
| `llama-swap` | ✅ | ✅ | ✅ | — | ✅ | ✅ | [`llama-swap.md`](./llama-swap.md) |
| `lmnr` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`lmnr.md`](./lmnr.md) |
| `locket` | ✅ | — | ✅ | ✅ | ✅ | — | — |
| `logfire` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`logfire.md`](./logfire.md) |
| `ludusavi` | ✅ | — | — | ✅ | — | — | [`ludusavi.md`](./ludusavi.md) |
| `mailcow-dockerized` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`mailcow-dockerized.md`](./mailcow-dockerized.md) |
| `marimo` | ✅ | ✅ | ✅ | — | ✅ | ✅ | [`marimo.md`](./marimo.md) |
| `mlflow` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`mlflow.md`](./mlflow.md) |
| `mlx-omni` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`mlx-omni.md`](./mlx-omni.md) |
| `moonlight` | ✅ | — | — | ✅ | — | — | [`moonlight.md`](./moonlight.md) |
| `motherduck` | ✅ | — | ✅ | ✅ | — | ✅ | [`motherduck.md`](./motherduck.md) |
| `mylar3` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `n8n` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`n8n.md`](./n8n.md) |
| `navidrome` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`navidrome.md`](./navidrome.md) |
| `newt` | — | ✅ | ✅ | ✅ | ✅ | ✅ | [`newt.md`](./newt.md) |
| `newt-arm1-oci` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `ocr-router` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `olm-arm1-oci` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`olm-arm1-oci.md`](./olm-arm1-oci.md) |
| `olmocr` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`olmocr.md`](./olmocr.md) |
| `paddleocr` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`paddleocr.md`](./paddleocr.md) |
| `pangolin` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`pangolin.md`](./pangolin.md) |
| `pangolin-site` | ✅ | ✅ | ✅ | ✅ | ✅ | — | — |
| `paperless-ngx` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`paperless-ngx.md`](./paperless-ngx.md) |
| `paseo` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `pastemax` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`pastemax.md`](./pastemax.md) |
| `pinchflat` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`pinchflat.md`](./pinchflat.md) |
| `pipecat` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`pipecat.md`](./pipecat.md) |
| `pocket-id` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`pocket-id.md`](./pocket-id.md) |
| `public-oci` | ✅ | — | — | — | — | ✅ | — |
| `pulumi` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`pulumi.md`](./pulumi.md) |
| `qbittorrent-gluetun` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `qdrant` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`qdrant.md`](./qdrant.md) |
| `risingwave` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`risingwave.md`](./risingwave.md) |
| `romm` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`romm.md`](./romm.md) |
| `rybbit` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`rybbit.md`](./rybbit.md) |
| `sam3-server` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `sam3d-objects-server` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `searxng` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`searxng.md`](./searxng.md) |
| `skyvern` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`skyvern.md`](./skyvern.md) |
| `stagehand` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `state-exams-ie` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `stirling-pdf` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`stirling-pdf.md`](./stirling-pdf.md) |
| `storybook` | ✅ | — | — | ✅ | — | — | [`storybook.md`](./storybook.md) |
| `sunshine` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`sunshine.md`](./sunshine.md) |
| `technitium` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`technitium.md`](./technitium.md) |
| `tinyauth` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `tuatha` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`tuatha.md`](./tuatha.md) |
| `tuatha-media-intel` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `unsloth` | — | — | — | — | ✅ | — | — |
| `unsloth-serve` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `unstract` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`unstract.md`](./unstract.md) |
| `vaultwarden` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`vaultwarden.md`](./vaultwarden.md) |
| `vikunja` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`vikunja.md`](./vikunja.md) |
| `wave2` | ✅ | — | — | ✅ | — | — | [`wave2.md`](./wave2.md) |
| `webdav-ipad` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| `windmill` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | [`windmill.md`](./windmill.md) |

---

## Archived, Consolidated, & Historical Docs (`docs/stacks/*.md`)

These 18 markdown files remain in `docs/stacks/` for history, but do **not** have a live top-level directory under `bonneagar/stacks/`:

### Archived in `bonneagar/stacks/_archived/` (5)
- [`cognee.md`](./cognee.md), [`falkordb.md`](./falkordb.md), [`graphiti.md`](./graphiti.md), [`lancedb.md`](./lancedb.md), [`memgraph.md`](./memgraph.md) — consolidated into the `lakehouse` stack.

### Historical / Retired / Renamed (13)
- [`ci_hf-watchdog.md`](./ci_hf-watchdog.md), [`hermes.md`](./hermes.md), [`lakehouse-oci.md`](./lakehouse-oci.md), [`meaisinfhoghlaim.md`](./meaisinfhoghlaim.md), [`nimtable.md`](./nimtable.md), [`oideachais.md`](./oideachais.md) *(renamed to `cianfhoghlaim`)*, [`olake.md`](./olake.md), [`openchamber.md`](./openchamber.md), [`openclaw.md`](./openclaw.md), [`planetscale.md`](./planetscale.md), [`pydantic-gateway.md`](./pydantic-gateway.md), [`r2.md`](./r2.md), [`tools.md`](./tools.md).

---

## Adding or Updating a Stack

1. Create `bonneagar/stacks/<name>/` following [`../../bonneagar/stacks/GOLD_STANDARD.md`](../../bonneagar/stacks/GOLD_STANDARD.md) (all 6 files + local `README.md`).
2. Add `docs/stacks/<name>.md` covering: (1) Purpose, (2) GitOps/Infisical/Pangolin contract, (3) Cross-references, (4) Tags.
3. Run `bash scripts/stack-doctor.sh --check-grammar` and `uv run python scripts/lint_locket_version.py`.

## Canonical Sources & Related Docs

- [`../../bonneagar/stacks/GOLD_STANDARD.md`](../../bonneagar/stacks/GOLD_STANDARD.md) — authoritative 6-file contract
- [`../../bonneagar/stacks/INDEX.md`](../../bonneagar/stacks/INDEX.md) — generated stack health table
- [`../../bonneagar/SECRETS-MANAGEMENT.md`](../../bonneagar/SECRETS-MANAGEMENT.md) — Infisical + Locket + `mise` contract
- [`../../bonneagar/PANGOLIN-SETUP.md`](../../bonneagar/PANGOLIN-SETUP.md) — Pangolin routing & tunnel setup
- [`../../.agents/skills/stacks-sync/SKILL.md`](../../.agents/skills/stacks-sync/SKILL.md) — Layer 8 sync loop
- [`../../.agents/skills/secrets-management/SKILL.md`](../../.agents/skills/secrets-management/SKILL.md) — Infisical/Locket rules
- [`../OBSERVABILITY.md`](../OBSERVABILITY.md) — canonical runtime env-var contract & OTLP fan-out
- [`../INFRASTRUCTURE-AND-DEPLOYMENT.md`](../INFRASTRUCTURE-AND-DEPLOYMENT.md) — two-tier topology, Komodo GitOps & Pulumi state backends
- [`../SECURITY-SECRETS-AND-EDGE.md`](../SECURITY-SECRETS-AND-EDGE.md) — Pangolin OIDC, Infisical/Locket & site-404 runbook
