---
name: paseo
description: Self-hosted Paseo agent workspace and orchestrator (https://paseo.sh/) running on port 6767 (paseo.cianfhoghlaim.ie), driving Google Antigravity CLI via agy acp (Agent Client Protocol) with isolated Git worktrees for parallel agent fleets.
---

# Paseo — Self-Hosted Agent Orchestrator & ACP Daemon

**Upstream:** <https://paseo.sh/> | **CLI:** `@getpaseo/cli@0.20.1` | **Image:** `ghcr.io/getpaseo/paseo:v0.20.1` | **Port:** `:6767` (`https://paseo.cianfhoghlaim.ie`)

Paseo is Cianfhoghlaim's self-hosted multi-agent workspace daemon and web/mobile control plane (replacing legacy OpenChamber, OpenClaw, and Hermes stacks). It drives the **Google Antigravity CLI** (`agy`) over the **Agent Client Protocol (`agy acp`)** and isolates concurrent coding/research agents in dedicated **Git worktrees**.

## Architecture & Deployment Modes

1. **Containerized Gold-Standard Stack (`bonneagar/stacks/paseo/`)**:
   - Base image: `ghcr.io/getpaseo/paseo:v0.20.1` (extended via `bonneagar/stacks/paseo/Dockerfile` with Node/Bun, `uv`, and `git`).
   - Loopback binding: `127.0.0.1:6767:6767` exposed privately via Pangolin at `https://paseo.cianfhoghlaim.ie` (`bonneagar/pangolin/private-resources.blueprint.yaml`).
   - Persistent state: `paseo-home:/home/paseo` plus workspace bind/volume mounts.
   - Secrets hydrated via Locket (`bonneagar/stacks/paseo/sidecar.yaml` + `bonneagar/stacks/paseo/secrets.env`) from Infisical (`dev-baile` vault):
     - `PASEO_PASSWORD` -> `infisical://dev-baile/paseo/password`
     - `GEMINI_API_KEY` -> `infisical://dev-baile/gemini/api_key`

2. **Host-Native macOS Daemon Mode (`bunchloch`)**:
   - On macOS (`bunchloch`), Paseo can run natively via `@getpaseo/cli@0.20.1` so it can directly spawn `/usr/local/bin/agy` via `agy acp` with full access to local toolchains (`mise`, `uv`, `bun`, Apple Silicon MLX / Unsloth Studio Gemma 4).
   - Listens on `127.0.0.1:6767` and routes through Pangolin Newt (`host.docker.internal:6767` -> `paseo.cianfhoghlaim.ie`).

## Core CLI Operations (`@getpaseo/cli@0.20.1`)

```bash
# Install pinned Paseo CLI globally viamise or bun/npm
bun add -g @getpaseo/cli@0.20.1

# Check Paseo daemon health, active ACP providers, and bound port (:6767)
paseo daemon status

# Start Paseo daemon locally on loopback :6767 (requires PASEO_PASSWORD)
PASEO_PASSWORD="$(infisical secrets get PASEO_PASSWORD --path=/paseo --plain)" \
  paseo daemon start --host 127.0.0.1 --port 6767

# Launch an Antigravity ACP agent task inside an isolated Git worktree
paseo run \
  --agent agy \
  --worktree feat/curriculum-alignment \
  --cwd /Users/cianmacandeisigh/dev/cianfhoghlaim \
  "Implement curriculum hydration checks and run pytest"

# List all running, idle, and completed Paseo agent sessions & worktrees
paseo ls

# Attach terminal I/O to an active Paseo ACP agent session
paseo attach <session-id>
```

## Driving Google Antigravity via `agy acp`

Paseo communicates with Google Antigravity over JSON-RPC stdio/websocket using the standardized **Agent Client Protocol (ACP)**:

```json
{
  "agents": {
    "antigravity": {
      "command": "/usr/local/bin/agy",
      "args": ["acp"],
      "env": {
        "MODEL_PROFILE": "hackathon"
      }
    }
  },
  "server": {
    "host": "127.0.0.1",
    "port": 6767
  },
  "worktrees": {
    "enabled": true,
    "baseDir": ".paseo/worktrees"
  }
}
```

- **Context & Rules**: Each `agy acp` worker automatically loads `GEMINI.md`, `.gemini/mcp_config.template.json` (hydrated MCP servers), and `.agents/skills/*/SKILL.md`.
- **Git Worktree Isolation**: Parallel `paseo run --worktree <branch>` invocations check out clean worktrees so sibling agents never stomp each other's index or working tree.

## Programmatic Python Dispatch (`agents/antigravity_sdk/`)

Use `PaseoClient` from `agents/antigravity_sdk/paseo_client.py` to dispatch background `agy acp` runs, inspect worktree status, or poll Paseo's `:6767` HTTP/CLI surface from Dagster assets, ADK workflows, or Python scripts:

```python
from agents.antigravity_sdk import PaseoClient

client = PaseoClient()  # defaults to http://127.0.0.1:6767
status = client.daemon_status()
session = client.run_task(
    prompt="Audit dbt/SQLMesh schema drift",
    worktree="chore/schema-audit",
    agent="agy",
)
```

## Operational Verification

```bash
# Validate Gold-Standard Compose + Locket sidecar
docker compose \
  -f bonneagar/stacks/paseo/compose.yaml \
  -f bonneagar/stacks/paseo/sidecar.yaml \
  --env-file bonneagar/stacks/paseo/.env.example \
  config -q

# Deploy via Komodo
km run procedure deploy-paseo-bunchloch
```

## Related Skills & Files

- `bonneagar/stacks/paseo/README.md` — Stack deployment & host-native `bunchloch` guide
- `agents/antigravity_sdk/paseo_client.py` — Typed Python Paseo CLI/HTTP client
- `.agents/skills/antigravity-sdk/SKILL.md` — Google Antigravity SDK, Gemini 4, ADK 2.16+, and Gemma 4
- `.agents/skills/agent-fleet-orchestration/SKILL.md` — Multi-agent worktree fleet patterns
