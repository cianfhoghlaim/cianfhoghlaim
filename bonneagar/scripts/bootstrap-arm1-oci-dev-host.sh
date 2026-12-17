#!/usr/bin/env bash
# =============================================================================
# bootstrap-arm1-oci-dev-host.sh — 4-Gate Oracle Cloud (arm1-oci) Deploy Script
# =============================================================================
# Enforces the mandatory 4-Gate `arm1-oci` Pangolin Deploy Contract:
#   Gate 1 — Pre-flight: runs `bun run preflight:arm-oci` (unless --skip-preflight)
#   Gate 2 — Deploy, Network & Health:
#            • installs uv, mise, bun on arm1-oci
#            • syncs ~/cianfhoghlaim -> origin/main & updates /srv/git/ mirror
#            • retires legacy openchamber containers
#            • launches Paseo (:6767) & Forgejo (:3030) with compose.oci.yaml
#              attached to `newt_default`, and connects `infisical-backend` to
#              `newt_default` so Newt reaches all 3 over private Docker DNS
#            • waits for `running`/`healthy` with 0 restarts (fails fast + dumps
#              logs on crash-loop)
#   Gate 3 — Pangolin Blueprint Reconciliation (from local host with .env):
#            runs `bonneagar/pangolin/apply-blueprint.sh` (which runs
#            `preflight-blueprint.py` against live Pangolin sites & users)
#   Gate 4 — End-to-End Reachability Probe:
#            probes https://{paseo,git,infisical}.cianfhoghlaim.ie (fails on 404/502)
#
# Usage:
#   bash bonneagar/scripts/bootstrap-arm1-oci-dev-host.sh [--dry-run] [--host arm1-oci] [--skip-preflight] [--skip-blueprint]
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

SSH_HOST="arm1-oci"
DRY_RUN=0
SKIP_PREFLIGHT=0
SKIP_BLUEPRINT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    "") shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --host) SSH_HOST="$2"; shift 2 ;;
    --skip-preflight) SKIP_PREFLIGHT=1; shift ;;
    --skip-blueprint) SKIP_BLUEPRINT=1; shift ;;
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

# 3. Retire legacy openchamber containers (replaced by Paseo)
for legacy in openchamber openchamber-locket-dev; do
  if sudo docker ps -a --format '{{.Names}}' | grep -qx "$legacy"; then
    echo "[arm1-oci] Retiring legacy container: $legacy"
    sudo docker stop "$legacy" >/dev/null 2>&1 || true
    sudo docker rm "$legacy" >/dev/null 2>&1 || true
  fi
done

# 4. Ensure newt_default exists & deploy Paseo (:6767) + Forgejo (:3030) attached to it
sudo docker network inspect newt_default >/dev/null 2>&1 || sudo docker network create newt_default

echo "[arm1-oci] Starting Komodo Core v2.4+ stack (attached to newt_default)..."
(
  cd "$HOME/cianfhoghlaim/bonneagar/stacks/komodo"
  sudo docker compose -f compose.yaml -f compose.oci.yaml -f pangolin.yaml --env-file .env.example up -d
)

echo "[arm1-oci] Building & starting Paseo stack (attached to newt_default)..."
(
  cd "$HOME/cianfhoghlaim/bonneagar/stacks/paseo"
  PASEO_WORKSPACE_MOUNT="$HOME/cianfhoghlaim" \
    sudo -E docker compose -f compose.yaml -f compose.oci.yaml -f pangolin.yaml --env-file .env.example up -d --build
)

echo "[arm1-oci] Starting Forgejo stack (attached to newt_default)..."
(
  cd "$HOME/cianfhoghlaim/bonneagar/stacks/forgejo"
  sudo docker compose -f compose.yaml -f compose.oci.yaml -f pangolin.yaml --env-file .env.example up -d
)

# Attach existing infisical-backend to newt_default so Pangolin Newt reaches infisical-backend:8080
if sudo docker ps --format '{{.Names}}' | grep -qx 'infisical-backend'; then
  sudo docker network connect newt_default infisical-backend 2>/dev/null || true
fi

# 5. Gate 2 Health Check: fail fast if komodo-core, paseo, or forgejo crash-loops
echo "[arm1-oci] Waiting for komodo-core, paseo & forgejo stability..."
sleep 6
for svc in komodo-core paseo forgejo; do
  state="$(sudo docker inspect "$svc" --format '{{.State.Status}}' 2>/dev/null || echo missing)"
  restarts="$(sudo docker inspect "$svc" --format '{{.RestartCount}}' 2>/dev/null || echo 99)"
  if [[ "$state" != "running" ]] || [[ "$restarts" -gt 0 ]]; then
    echo "[arm1-oci] ERROR: $svc is NOT stable (state=$state, restarts=$restarts). Last logs:" >&2
    sudo docker logs --tail 30 "$svc" >&2 || true
    exit 1
  fi
  nets="$(sudo docker inspect "$svc" --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}')"
  if [[ "$nets" != *newt_default* ]]; then
    echo "[arm1-oci] ERROR: $svc is missing newt_default attachment (networks: $nets)" >&2
    exit 1
  fi
done

echo "[arm1-oci] Gate 2 PASSED:"
echo "  - Antigravity Remote Server: $(ls -d "$HOME/.antigravity-ide-server" 2>/dev/null || echo 'not-yet-connected')"
echo "  - Repo HEAD: $(git -C "$HOME/cianfhoghlaim" rev-parse --short HEAD)"
sudo docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Networks}}' | grep -E 'NAMES|komodo|paseo|forgejo|infisical|pangolin|newt|pocket-id'
EOF
)

if [[ "$DRY_RUN" == "1" ]]; then
  echo "=== DRY RUN (4-Gate arm1-oci Bootstrap) ==="
  echo "Gate 1: bun run preflight:arm-oci (skip=$SKIP_PREFLIGHT)"
  echo "Gate 2: SSH deploy + newt_default attach + health check on $SSH_HOST"
  echo "Gate 3: bash bonneagar/pangolin/apply-blueprint.sh (skip=$SKIP_BLUEPRINT)"
  echo "Gate 4: HTTP probe https://{paseo,git,infisical}.cianfhoghlaim.ie"
  echo "--- Remote script ---"
  echo "$REMOTE_SCRIPT"
  exit 0
fi

# Gate 1: Mandatory arm1-oci pre-flight
if [[ "$SKIP_PREFLIGHT" != "1" ]]; then
  echo "=== Gate 1: arm1-oci Pre-flight ==="
  (cd "$REPO_ROOT" && bun run preflight:arm-oci) || {
    echo "ERROR: Gate 1 preflight failed. Fix Pangolin/Komodo/Infisical health or pass --skip-preflight for emergency recovery." >&2
    exit 1
  }
fi

# Gate 2: Remote deploy + newt_default network attachment + container stability check
echo "=== Gate 2: Deploying & Verifying Containers on $SSH_HOST ==="
ssh -o BatchMode=yes -o ConnectTimeout=10 "$SSH_HOST" "bash -s" <<< "$REMOTE_SCRIPT"

# Gate 3: Reconcile Pangolin declarative blueprint from local host (keeps PANGOLIN_API_KEY off arm1-oci)
if [[ "$SKIP_BLUEPRINT" != "1" ]]; then
  echo "=== Gate 3: Reconciling Pangolin Blueprint ==="
  bash "$REPO_ROOT/bonneagar/pangolin/apply-blueprint.sh" \
    "$REPO_ROOT/bonneagar/pangolin/private-resources.blueprint.yaml"
fi

# Gate 4: End-to-end HTTP reachability probe
echo "=== Gate 4: Post-Deploy Pangolin Reachability Probe ==="
FAILED=0
for sub in komodo paseo git infisical; do
  code="$(curl -sk -o /dev/null -w '%{http_code}' --max-time 6 "https://${sub}.cianfhoghlaim.ie" || echo 000)"
  echo "  https://${sub}.cianfhoghlaim.ie -> HTTP ${code}"
  if [[ "$code" == "000" || "$code" == "404" || "$code" == "502" || "$code" == "503" ]]; then
    FAILED=1
  fi
done
if [[ "$FAILED" != "0" ]]; then
  echo "ERROR: Gate 4 probe detected unreachable/502/404 Pangolin route(s). Check Pangolin site niceId and newt_default attachment." >&2
  exit 1
fi
echo "=== ALL 4 GATES PASSED ==="
