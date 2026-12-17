#!/usr/bin/env bash
# =============================================================================
# bootstrap-arm1-oci-dev-host.sh
# =============================================================================
# Idempotently converges the Oracle Cloud Free Tier (`arm1-oci`, aarch64) host:
#   1. Installs/updates `uv`, `mise`, `bun`, and `@getpaseo/cli@0.20.1`
#   2. Updates `/home/ubuntu/cianfhoghlaim` to `origin/main` & creates bare Git
#      backup mirrors under `/srv/git/` (respecting GEMINI.md: never copies
#      private `stedding/` vaults or mutates `leabharlann/`)
#   3. Retires legacy `openchamber` containers if still running
#   4. Brings up `bonneagar/stacks/paseo` (:6767) and `bonneagar/stacks/forgejo`
#      (:3030) behind Cloudflare + Pangolin EE + Pocket ID SSO
#
# Usage:
#   bash bonneagar/scripts/bootstrap-arm1-oci-dev-host.sh [--dry-run] [--host arm1-oci]
# =============================================================================
set -euo pipefail

SSH_HOST="arm1-oci"
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    "") shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --host) SSH_HOST="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 2 ;;
  esac
done

REMOTE_SCRIPT=$(cat <<'EOF'
set -euo pipefail
export PATH="$HOME/.local/bin:$HOME/.bun/bin:$HOME/.local/share/mise/shims:$PATH"

echo "[arm1-oci] Host: $(hostname) ($(uname -m)) | Free RAM: $(free -h | awk '/^Mem:/{print $7}')"

# 1. Core toolchains (uv, mise, bun)
if ! command -v uv >/dev/null 2>&1; then
  echo "[arm1-oci] Installing Astral uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
if ! command -v mise >/dev/null 2>&1; then
  echo "[arm1-oci] Installing mise..."
  curl -fsSL https://mise.run | sh
fi
if ! command -v bun >/dev/null 2>&1; then
  if ! command -v unzip >/dev/null 2>&1; then
    echo "[arm1-oci] Installing unzip prerequisite for bun..."
    sudo apt-get update -qq && sudo apt-get install -y -qq unzip
  fi
  echo "[arm1-oci] Installing bun..."
  curl -fsSL https://bun.sh/install | bash
fi
export PATH="$HOME/.local/bin:$HOME/.bun/bin:$HOME/.local/share/mise/shims:$PATH"
if ! grep -q 'mise activate bash' "$HOME/.bashrc" 2>/dev/null; then
  echo 'export PATH="$HOME/.local/bin:$HOME/.bun/bin:$PATH"' >> "$HOME/.bashrc"
  echo 'eval "$($HOME/.local/bin/mise activate bash)"' >> "$HOME/.bashrc"
fi

# 2. Centralized repo sync + bare mirror backup (/srv/git)
if [[ -d "$HOME/cianfhoghlaim/.git" ]]; then
  echo "[arm1-oci] Syncing $HOME/cianfhoghlaim to origin/main..."
  git -C "$HOME/cianfhoghlaim" fetch origin main
  git -C "$HOME/cianfhoghlaim" checkout main
  if ! git -C "$HOME/cianfhoghlaim" pull --ff-only origin main; then
    BACKUP_BR="backup/pre-bootstrap-$(date +%Y%m%d-%H%M%S)"
    echo "[arm1-oci] Diverged history detected; preserving old HEAD as $BACKUP_BR and resetting main -> origin/main..."
    git -C "$HOME/cianfhoghlaim" branch -f "$BACKUP_BR" HEAD
    git -C "$HOME/cianfhoghlaim" reset --hard origin/main
  fi
else
  echo "[arm1-oci] Cloning cianfhoghlaim into $HOME/cianfhoghlaim..."
  git clone https://github.com/cianfhoghlaim/cianfhoghlaim.git "$HOME/cianfhoghlaim"
fi

sudo mkdir -p /srv/git && sudo chown -R "$USER:$USER" /srv/git
if [[ ! -d /srv/git/cianfhoghlaim.git ]]; then
  git clone --mirror "$HOME/cianfhoghlaim" /srv/git/cianfhoghlaim.git
else
  git -C /srv/git/cianfhoghlaim.git fetch --prune origin '+refs/heads/*:refs/heads/*' || true
fi

# 3. Retire legacy openchamber containers (replaced by Paseo v0.20.1)
for legacy in openchamber openchamber-locket-dev; do
  if sudo docker ps -a --format '{{.Names}}' | grep -qx "$legacy"; then
    echo "[arm1-oci] Retiring legacy container: $legacy"
    sudo docker stop "$legacy" >/dev/null 2>&1 || true
    sudo docker rm "$legacy" >/dev/null 2>&1 || true
  fi
done

# 4. Deploy Paseo (:6767) & Forgejo (:3030) behind Pangolin
echo "[arm1-oci] Building & starting Paseo stack..."
(
  cd "$HOME/cianfhoghlaim/bonneagar/stacks/paseo"
  PASEO_WORKSPACE_MOUNT="$HOME/cianfhoghlaim" \
    sudo -E docker compose -f compose.yaml -f pangolin.yaml --env-file .env.example up -d --build
)

echo "[arm1-oci] Starting Forgejo stack..."
(
  cd "$HOME/cianfhoghlaim/bonneagar/stacks/forgejo"
  sudo docker compose -f compose.yaml -f pangolin.yaml --env-file .env.example up -d
)

echo "[arm1-oci] Verification:"
echo "  - Antigravity Remote Server: $(ls -d "$HOME/.antigravity-ide-server" 2>/dev/null || echo 'not-yet-connected')"
echo "  - Repo HEAD: $(git -C "$HOME/cianfhoghlaim" rev-parse --short HEAD)"
sudo docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}' | grep -E 'NAMES|paseo|forgejo|infisical|pangolin|pocket-id'
EOF
)

if [[ "$DRY_RUN" == "1" ]]; then
  echo "=== DRY RUN: would execute on $SSH_HOST ==="
  echo "$REMOTE_SCRIPT"
  exit 0
fi

ssh -o BatchMode=yes -o ConnectTimeout=10 "$SSH_HOST" "bash -s" <<< "$REMOTE_SCRIPT"
