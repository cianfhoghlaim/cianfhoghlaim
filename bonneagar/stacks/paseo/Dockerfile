# =============================================================================
# PASEO Self-Contained Multi-Arch Image (@getpaseo/cli@0.21.6)
# =============================================================================
# Builds natively on arm64 (arm1-oci) and amd64 from node:22-bookworm-slim
# with @getpaseo/cli, Astral uv, Bun, Python 3, and git for isolated worktrees.
# =============================================================================

FROM node:22-bookworm-slim

USER root

RUN apt-get update && apt-get install -y --no-install-recommends \
      bash ca-certificates curl git python3 unzip wget \
    && rm -rf /var/lib/apt/lists/*

# Install Astral uv & Bun
COPY --from=ghcr.io/astral-sh/uv:0.7.12 /uv /uvx /usr/local/bin/
COPY --from=oven/bun:1.2.15 /usr/local/bin/bun /usr/local/bin/bun
RUN ln -sf /usr/local/bin/bun /usr/local/bin/bunx

# Install pinned Paseo CLI (@getpaseo/cli@0.21.6)
RUN npm install -g @getpaseo/cli@0.21.6

# Ensure non-root home & workspace directories exist
RUN mkdir -p /home/paseo/worktrees /workspace \
    && chown -R 1000:1000 /home/paseo /workspace

# Entrypoint configures daemon.listen for @getpaseo/cli >= 0.21 (where --port
# was removed from `daemon start`) and runs the daemon in foreground mode.
RUN printf '%s\n' \
  '#!/usr/bin/env bash' \
  'set -euo pipefail' \
  'LISTEN_ADDR="${PASEO_HOST:-0.0.0.0}:${PASEO_PORT:-6767}"' \
  'paseo daemon config set daemon.listen "$LISTEN_ADDR" --home "${HOME:-/home/paseo}" >/dev/null 2>&1 || true' \
  'exec paseo daemon run --home "${HOME:-/home/paseo}"' \
  > /usr/local/bin/paseo-entrypoint.sh \
  && chmod +x /usr/local/bin/paseo-entrypoint.sh

USER 1000:1000
ENV HOME=/home/paseo
WORKDIR /workspace
EXPOSE 6767

ENTRYPOINT ["/usr/local/bin/paseo-entrypoint.sh"]
