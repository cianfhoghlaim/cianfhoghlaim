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
  aarch64|arm64) GVISOR_ARCH="aarch64" ;;
  x86_64|amd64)  GVISOR_ARCH="x86_64" ;;
  *)
    echo "[gvisor] Unsupported architecture: ${ARCH_NAME}" >&2
    exit 1
    ;;
esac

BASE_URL="https://storage.googleapis.com/gvisor/releases/release/${GVISOR_RELEASE}/${GVISOR_ARCH}"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[gvisor] --dry-run: would download & SHA-512 verify runsc + containerd-shim-runsc-v1 from ${BASE_URL}"
  echo "[gvisor] --dry-run: would register runtimes.runsc -> ${INSTALL_DIR}/runsc in ${DAEMON_JSON}"
  exit 0
fi

if [[ "$(id -u)" -ne 0 ]]; then
  echo "[gvisor] Must run as root (or pass --dry-run)" >&2
  exit 1
fi

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

cd "$WORK_DIR"
for bin in runsc containerd-shim-runsc-v1; do
  curl -fsSLO "${BASE_URL}/${bin}"
  curl -fsSLO "${BASE_URL}/${bin}.sha512"
  sha512sum -c "${bin}.sha512"
  chmod 0755 "${bin}"
  install -m 0755 "${bin}" "${INSTALL_DIR}/${bin}"
done

mkdir -p "$(dirname "$DAEMON_JSON")"
if [[ ! -f "$DAEMON_JSON" ]]; then
  printf '{}\n' > "$DAEMON_JSON"
fi

cp -a "$DAEMON_JSON" "${DAEMON_JSON}.bak.$(date +%Y%m%d%H%M%S)"
TMP_JSON="$(mktemp)"
jq --arg path "${INSTALL_DIR}/runsc" '.runtimes = (.runtimes // {}) | .runtimes.runsc = {"path": $path}' "$DAEMON_JSON" > "$TMP_JSON"
mv "$TMP_JSON" "$DAEMON_JSON"

systemctl reload docker || systemctl restart docker
"${INSTALL_DIR}/runsc" --version
echo "[gvisor] runsc verified and registered in ${DAEMON_JSON}. Set OCI_SANDBOX_RUNTIME=runsc on arm1-oci."
