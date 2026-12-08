# Paseo — Self-Hosted Agent Workspace & Antigravity ACP Orchestrator

**Upstream:** <https://paseo.sh/> | **CLI:** `@getpaseo/cli@0.20.1` | **Container:** `ghcr.io/getpaseo/paseo:v0.20.1` | **Port:** `127.0.0.1:6767` (`https://paseo.cianfhoghlaim.ie`)

Paseo replaces the retired `openchamber`, `openclaw`, and `hermes` stacks as Cianfhoghlaim's unified self-hosted multi-agent workspace and control plane. It drives **Google Antigravity** (`agy`) over the **Agent Client Protocol (`agy acp`)** and isolates parallel coding/research agents in dedicated **Git worktrees**.

## Deployment Topologies

### 1. Containerized 6-File Gold-Standard Stack (`arm1-oci` & Docker)

```bash
# Validate Compose + Locket sidecar
docker compose -f compose.yaml -f sidecar.yaml --env-file .env.example config -q

# Production bring-up with Locket Infisical secret injection + Pangolin labels
docker compose -f compose.yaml -f sidecar.yaml -f pangolin.yaml up -d

# Local dev build with extended toolchain (Node/Bun, Astral uv, git)
docker compose -f compose.yaml -f compose.dev.yaml --env-file .env.example up -d --build
```

### 2. Host-Native macOS Daemon Mode (`bunchloch` Driving `/usr/local/bin/agy`)

On `bunchloch` (Apple Silicon MacBook M4 Max), Paseo can run natively on the macOS host so spawned agent workers directly execute `/usr/local/bin/agy acp` with full access to `mise` toolchains, OrbStack Docker, and local Unsloth Studio Gemma 4 (`26B-A4B` MoE & `E4B` multimodal):

```bash
# Install pinned Paseo CLI
bun add -g @getpaseo/cli@0.20.1

# Hydrate PASEO_PASSWORD & GEMINI_API_KEY from Infisical and start daemon on loopback :6767
infisical run --env=dev-baile --path=/paseo -- \
  paseo daemon start --host 127.0.0.1 --port 6767

# Verify daemon health and registered ACP providers
paseo daemon status

# Dispatch an Antigravity ACP task in an isolated Git worktree
paseo run --agent agy --worktree feat/lakehouse-audit "Run pytest on orchestration/"

# List and attach to active sessions
paseo ls
paseo attach <session-id>
```

Because Pangolin Newt on `bunchloch` proxies `paseo.cianfhoghlaim.ie` -> `host.docker.internal:6767` (declared in `bonneagar/pangolin/private-resources.blueprint.yaml`), the exact same private URL works seamlessly whether Paseo is running in Docker (`127.0.0.1:6767:6767`) or natively on the macOS host (`127.0.0.1:6767`).

## Secrets Contract (`secrets.env`)

Resolved by Locket (`sidecar.yaml` on `paseo-net`) from Infisical (`dev-baile`):
- `PASEO_PASSWORD` -> `infisical://dev-baile/paseo/password`
- `GEMINI_API_KEY` -> `infisical://dev-baile/gemini/api_key`
- `LITELLM_API_KEY` -> `infisical://dev-baile/litellm/master_key`
- `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` -> `infisical://dev-baile/langfuse/{public_key,secret_key}`

## Files

| File | Purpose |
|---|---|
| `compose.yaml` | Base stack (`ghcr.io/getpaseo/paseo:v0.20.1`, `127.0.0.1:6767:6767`, `paseo-home:/home/paseo`) |
| `compose.dev.yaml` | Dev override building extended `Dockerfile` and mounting local repo workspace |
| `Dockerfile` | Extends `ghcr.io/getpaseo/paseo:v0.20.1` with Node/Bun, Astral `uv`, and `git` |
| `sidecar.yaml` | Locket Infisical sidecar attached to `paseo-net` |
| `secrets.env` | Infisical `dev-baile` secret URI template |
| `pangolin.yaml` | Pangolin private-resource labels (`paseo.cianfhoghlaim.ie` -> `:6767`) |
| `blueprint.yaml` | Declarative Pangolin private-resource blueprint |
| `.env.example` | Non-secret defaults for local development & Compose config validation |
