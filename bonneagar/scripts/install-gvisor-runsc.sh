#!/usr/bin/env bash
# =============================================================================
# install-gvisor-runsc.sh — Idempotent, SHA-512-Verified gVisor (`runsc`) Setup
# =============================================================================
# Installs Google gVisor (`runsc` + `containerd-shim-runsc-v1`) on Linux
# (`aarch64` for `arm1-oci` or `x86_64`) and registers `"runsc"` in
# `/etc/docker/daemon.json` so untrusted-input stacks (`crawl4ai`, `paseo`,
# `forgejo-runner`, `marimo-public`, `beelzebub`) run inside a memory-safe
# user-space kernel when `OCI_SANDBOX_RUNTIME=runsc`.
#
# Usage:
#   bash bonneagar/scripts/install-gvisor-runsc.sh --dry-run
#   sudo bash bonneagar/scripts/install-gvisor-runsc.sh
# =============================================================================

set -euo pipefail

DRY_RUN=false
GVISOR_RELEASE="${GVISOR_RELEASE:-latest}"
INSTALL_DIR="${INSTALL_DIR:-/usr/local/bin}"
DAEMON_JSON="${DAEMON_JSON:-/etc/docker/daemon.json}"

for arg in "$@"; do
  case "$arg" in
    --dry-run)
      DRY_RUN=true
      ;;
    --release=*)
      GVISOR_RELEASE="${arg#*=}"
      ;;
    --help|-h)
      echo "Usage: $0 [--dry-run] [--release=latest|YYYYMMDD.0]"
      exit 0
      ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 2
      ;;
  esac
done

OS_NAME="$(uname -s)"
ARCH_NAME="$(uname -m)"

if [[ "$OS_NAME" != "Linux" ]]; then
  echo "[gvisor] Host OS is ${OS_NAME} (not Linux); Compose services fall back automatically via \${OCI_SANDBOX_RUNTIME:-runc}."
  exit 0
fi

case "$ARCH_NAME" in
  aarch64|arm64) GVISOR_ARCH="aarch64"; DEB_ARCH="arm64" ;;
  x86_64|amd64)  GVISOR_ARCH="x86_64";  DEB_ARCH="amd64" ;;
  *)
    echo "[gvisor] Unsupported architecture: ${ARCH_NAME}" >&2
    exit 1
    ;;
esac

BASE_URL="https://storage.googleapis.com/gvisor/releases/release/${GVISOR_RELEASE}/${GVISOR_ARCH}"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[gvisor] --dry-run: would install GPG-signed runsc (${DEB_ARCH}) via official gVisor APT repo (or ${BASE_URL}/gvisor.tar.zstd fallback)"
  echo "[gvisor] --dry-run: would register runtimes.runsc in ${DAEMON_JSON} and reload docker without restarting containers"
  exit 0
fi

if [[ "$(id -u)" -ne 0 ]]; then
  echo "[gvisor] Must run as root (or pass --dry-run)" >&2
  exit 1
fi

RUNSC_BIN=""
if command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq apt-transport-https ca-certificates curl gnupg jq
  curl -fsSL https://gvisor.dev/archive.key | gpg --batch --yes --dearmor -o /usr/share/keyrings/gvisor-archive-keyring.gpg
  echo "deb [arch=${DEB_ARCH} signed-by=/usr/share/keyrings/gvisor-archive-keyring.gpg] https://storage.googleapis.com/gvisor/releases release main" > /etc/apt/sources.list.d/gvisor.list
  apt-get update -qq
  apt-get install -y -qq runsc
  RUNSC_BIN="$(command -v runsc)"
else
  WORK_DIR="$(mktemp -d)"
  trap 'rm -rf "$WORK_DIR"' EXIT
  cd "$WORK_DIR"
  curl -fsSLO "${BASE_URL}/gvisor.tar.zstd"
  curl -fsSLO "${BASE_URL}/gvisor.tar.zstd.sha512"
  sha512sum -c gvisor.tar.zstd.sha512
  tar --zstd -xf gvisor.tar.zstd -C "${INSTALL_DIR}"
  RUNSC_BIN="${INSTALL_DIR}/runsc"
fi

mkdir -p "$(dirname "$DAEMON_JSON")"
if [[ ! -f "$DAEMON_JSON" ]]; then
  printf '{}\n' > "$DAEMON_JSON"
fi

cp -a "$DAEMON_JSON" "${DAEMON_JSON}.bak.$(date +%Y%m%d%H%M%S)"
TMP_JSON="$(mktemp)"
jq --arg path "$RUNSC_BIN" '.runtimes = (.runtimes // {}) | .runtimes.runsc = {"path": $path}' "$DAEMON_JSON" > "$TMP_JSON"
mv "$TMP_JSON" "$DAEMON_JSON"

if systemctl is-active --quiet docker; then
  # Reload daemon config via SIGHUP so active containers are never restarted
  systemctl reload docker
else
  systemctl start docker
fi

"$RUNSC_BIN" --version
echo "[gvisor] runsc verified at ${RUNSC_BIN} and registered in ${DAEMON_JSON}. Set OCI_SANDBOX_RUNTIME=runsc on arm1-oci."
