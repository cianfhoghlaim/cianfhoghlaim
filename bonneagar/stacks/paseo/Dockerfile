# =============================================================================
# PASEO Extended Toolchain Image (extends ghcr.io/getpaseo/paseo:v0.20.1)
# =============================================================================
# Adds Node.js, Bun, uv (Astral Python toolchain), and git for containerized
# Linux deployments (`arm1-oci`) so Paseo worktree sessions have full repo
# tooling available inside the container.
#
# HOST-NATIVE MODE ON MACOS (`bunchloch`):
#   On Apple Silicon (`bunchloch`), Paseo can also run as a host-native daemon
#   installed via `@getpaseo/cli@0.20.1` (`bun add -g @getpaseo/cli@0.20.1`)
#   bound to `127.0.0.1:6767`. Host-native mode directly invokes
#   `/usr/local/bin/agy acp` (Google Antigravity Agent Client Protocol) with
#   native access to macOS Keychain, `mise` toolchains, OrbStack Docker, and
#   local Unsloth Studio Gemma 4 (`26B-A4B` MoE & `E4B` multimodal).
# =============================================================================

FROM ghcr.io/getpaseo/paseo:v0.20.1

USER root

# Install git, curl, ca-certificates, unzip, and Node.js if not already in base
RUN if command -v apt-get >/dev/null 2>&1; then \
      apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl git nodejs npm python3 unzip wget \
      && rm -rf /var/lib/apt/lists/*; \
    elif command -v apk >/dev/null 2>&1; then \
      apk add --no-cache bash ca-certificates curl git nodejs npm python3 unzip wget; \
    fi

# Install Astral uv (pinned binary copy from official image)
COPY --from=ghcr.io/astral-sh/uv:0.7.12 /uv /uvx /usr/local/bin/

# Install Bun runtime into /usr/local/bin
COPY --from=oven/bun:1.2.15 /usr/local/bin/bun /usr/local/bin/bun
RUN ln -sf /usr/local/bin/bun /usr/local/bin/bunx

# Ensure /home/paseo and /workspace exist with non-root ownership
RUN mkdir -p /home/paseo/worktrees /workspace \
    && chown -R 1000:1000 /home/paseo /workspace

USER 1000:1000
WORKDIR /workspace
EXPOSE 6767
