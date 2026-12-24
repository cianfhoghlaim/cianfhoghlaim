#!/usr/bin/env bash
# =============================================================================
# pulumi-backend.sh — Self-Hosted Multi-Tier Pulumi State Backend Helper
# =============================================================================
# No Pulumi Cloud assumption: defaults to local `file://` or shared Garage S3
# (`s3://pulumi-state`), with optional encrypted DR mirror to Google Drive
# (Plane 3 via `rclone`, matching `dlt_sources/common/destinations/gdrive_rclone.py`).
#
# Subcommands:
#   login local                  Log into gitignored local file:// backend
#   login garage                 Log into shared Garage S3 backend (s3://pulumi-state)
#   backup-gdrive [--dry-run]    Mirror encrypted local/state snapshots via rclone
#   status                       Show active backend URI (redacted) & tool readiness
#   preview <stack>              Run `pulumi preview` in bonneagar/iac/pulumi/<stack>
#                                (stack: cloudflare | oci | hetzner | gcp)
#
# Global flags:
#   --dry-run                    Print planned action without mutating state or remotes
#
# Never prints PULUMI_CONFIG_PASSPHRASE, AWS_SECRET_ACCESS_KEY, or tokens.
# Full guide: docs/infrastructure/pulumi-state-backends.md
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PULUMI_ROOT="$REPO_ROOT/bonneagar/iac/pulumi"

LOCAL_STATE_DIR="${PULUMI_LOCAL_STATE_DIR:-$(dirname "$REPO_ROOT")/stedding/pulumi-state}"
GARAGE_S3_ENDPOINT="${GARAGE_S3_ENDPOINT:-http://127.0.0.1:3900}"
GARAGE_DISABLE_SSL="${GARAGE_DISABLE_SSL:-true}"
GARAGE_BUCKET="${PULUMI_GARAGE_BUCKET:-pulumi-state}"
GARAGE_REGION="${GARAGE_REGION:-garage}"
GARAGE_BACKEND_URL="s3://${GARAGE_BUCKET}?endpoint=${GARAGE_S3_ENDPOINT}&s3ForcePathStyle=true&disableSSL=${GARAGE_DISABLE_SSL}&region=${GARAGE_REGION}"
GDRIVE_REMOTE="${PULUMI_GDRIVE_REMOTE:-archive-crypt:pulumi-state}"

DRY_RUN=false
POSITIONAL=()
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    -h|--help)
      sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) POSITIONAL+=("$arg") ;;
  esac
done

redact_uri() {
  # Redact any embedded credentials in URLs (scheme://user:pass@host -> scheme://***@host)
  printf '%s' "$1" | sed -E 's#(://)[^/@]+@#\1***@#'
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "error: required command '$1' not found on PATH" >&2
    exit 1
  fi
}

cmd_login_local() {
  local target_url="file://${LOCAL_STATE_DIR}"
  echo "[pulumi-backend] target=${target_url} dry_run=${DRY_RUN}"
  if [[ -z "${PULUMI_CONFIG_PASSPHRASE:-}" && -z "${PULUMI_CONFIG_PASSPHRASE_FILE:-}" ]]; then
    echo "  WARN  PULUMI_CONFIG_PASSPHRASE (or _FILE) is unset; Pulumi will prompt interactively on secrets ops."
  fi
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "  DRY_RUN would mkdir -p '${LOCAL_STATE_DIR}' and run: pulumi login '${target_url}'"
    return 0
  fi
  require_cmd pulumi
  mkdir -p "$LOCAL_STATE_DIR"
  pulumi login "$target_url"
  echo "  OK  Logged into local self-hosted backend: ${target_url}"
}

cmd_login_garage() {
  echo "[pulumi-backend] target=$(redact_uri "$GARAGE_BACKEND_URL") dry_run=${DRY_RUN}"
  if [[ -z "${AWS_ACCESS_KEY_ID:-}" || -z "${AWS_SECRET_ACCESS_KEY:-}" ]]; then
    echo "  WARN  AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY not set in env (required for Garage S3 writes)."
  fi
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "  DRY_RUN would run: pulumi login '$(redact_uri "$GARAGE_BACKEND_URL")'"
    return 0
  fi
  require_cmd pulumi
  pulumi login "$GARAGE_BACKEND_URL"
  echo "  OK  Logged into Garage S3 self-hosted backend."
}

cmd_backup_gdrive() {
  echo "[pulumi-backend] backup src='${LOCAL_STATE_DIR}' dst='${GDRIVE_REMOTE}' dry_run=${DRY_RUN}"
  if ! command -v rclone >/dev/null 2>&1; then
    echo "  WARN  rclone not installed — skipping Google Drive backup."
    return 0
  fi
  local remote_name="${GDRIVE_REMOTE%%:*}:"
  if ! rclone listremotes 2>/dev/null | grep -Fxq "$remote_name"; then
    echo "  WARN  rclone remote '${remote_name}' is not configured yet (see dlt_sources/common/destinations/gdrive_rclone.py)."
    echo "        Configure it or override PULUMI_GDRIVE_REMOTE=<remote>:<path>."
    return 0
  fi
  if [[ ! -d "$LOCAL_STATE_DIR" ]]; then
    echo "  WARN  local state dir '${LOCAL_STATE_DIR}' does not exist yet (nothing to back up)."
    return 0
  fi
  local rclone_flags=(--checksum --transfers 4)
  if [[ "$DRY_RUN" == "true" ]]; then
    rclone_flags+=(--dry-run)
  fi
  rclone copy "$LOCAL_STATE_DIR" "$GDRIVE_REMOTE" "${rclone_flags[@]}"
  echo "  OK  backup-gdrive finished (dry_run=${DRY_RUN})."
}

cmd_status() {
  echo "=== Pulumi Self-Hosted Backend Status ==="
  if [[ -n "${PULUMI_BACKEND_URL:-}" ]]; then
    echo "  PULUMI_BACKEND_URL : $(redact_uri "$PULUMI_BACKEND_URL")"
  else
    echo "  PULUMI_BACKEND_URL : (unset — defaults to active pulumi login)"
  fi
  if command -v pulumi >/dev/null 2>&1; then
    echo "  pulumi CLI         : $(pulumi version 2>/dev/null || echo available)"
    local whoami_out
    if whoami_out="$(pulumi whoami -v 2>/dev/null)"; then
      printf '%s\n' "$whoami_out" | sed -E 's#(://)[^/@]+@#\1***@#; s/^/  /'
    else
      echo "  pulumi login       : (not logged in — run 'mise run pulumi:login:local' or 'pulumi:login:garage')"
    fi
  else
    echo "  pulumi CLI         : MISSING"
  fi
  if [[ -d "$LOCAL_STATE_DIR" ]]; then
    echo "  local state dir    : EXISTS (${LOCAL_STATE_DIR})"
  else
    echo "  local state dir    : NOT CREATED YET (${LOCAL_STATE_DIR})"
  fi
  echo "  passphrase env     : $([[ -n "${PULUMI_CONFIG_PASSPHRASE:-}" || -n "${PULUMI_CONFIG_PASSPHRASE_FILE:-}" ]] && echo SET || echo UNSET)"
  if curl -sS --max-time 2 -o /dev/null "${GARAGE_S3_ENDPOINT}" 2>/dev/null; then
    echo "  Garage endpoint    : REACHABLE (${GARAGE_S3_ENDPOINT})"
  else
    echo "  Garage endpoint    : UNREACHABLE (${GARAGE_S3_ENDPOINT})"
  fi
  if command -v rclone >/dev/null 2>&1; then
    local remote_name="${GDRIVE_REMOTE%%:*}:"
    if rclone listremotes 2>/dev/null | grep -Fxq "$remote_name"; then
      echo "  rclone remote      : CONFIGURED (${GDRIVE_REMOTE})"
    else
      echo "  rclone remote      : NOT CONFIGURED (${remote_name}; rclone binary present)"
    fi
  else
    echo "  rclone             : MISSING"
  fi
}

cmd_preview() {
  local stack="${1:-}"
  case "$stack" in
    cloudflare|oci|hetzner|gcp) ;;
    *)
      echo "error: usage: $0 preview <cloudflare|oci|hetzner|gcp>" >&2
      exit 2
      ;;
  esac
  local work_dir="$PULUMI_ROOT/$stack"
  local backend="${PULUMI_BACKEND_URL:-file://${LOCAL_STATE_DIR}}"
  echo "[pulumi-backend] preview stack='${stack}' dir='${work_dir}' backend='$(redact_uri "$backend")' dry_run=${DRY_RUN}"
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "  DRY_RUN would run: PULUMI_BACKEND_URL='$(redact_uri "$backend")' pulumi preview --non-interactive (in ${work_dir})"
    return 0
  fi
  require_cmd pulumi
  if [[ "$backend" == file://* ]]; then
    mkdir -p "${backend#file://}"
  fi
  (cd "$work_dir" && PULUMI_BACKEND_URL="$backend" pulumi preview --non-interactive)
}

SUB="${POSITIONAL[0]:-status}"
ARG2="${POSITIONAL[1]:-}"
case "$SUB" in
  login)
    case "$ARG2" in
      local) cmd_login_local ;;
      garage) cmd_login_garage ;;
      *) echo "error: usage: $0 login <local|garage> [--dry-run]" >&2; exit 2 ;;
    esac
    ;;
  backup-gdrive) cmd_backup_gdrive ;;
  status) cmd_status ;;
  preview) cmd_preview "$ARG2" ;;
  *)
    echo "error: unknown subcommand '$SUB' (expected: login|backup-gdrive|status|preview)" >&2
    exit 2
    ;;
esac
