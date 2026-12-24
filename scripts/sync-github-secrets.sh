#!/usr/bin/env bash
# =============================================================================
# sync-github-secrets.sh — push an ALLOWLIST of hydrated .env values into
# GitHub Actions repository secrets/variables. Values are never printed.
#
# Usage:
#   bash scripts/sync-github-secrets.sh            # apply
#   bash scripts/sync-github-secrets.sh --dry-run  # report only
# =============================================================================
set -euo pipefail

REPO="${GH_REPO:-${GITHUB_REPOSITORY:-cianfhoghlaim/cianfhoghlaim}}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT/.env}"
DRY_RUN=0
[[ "${1:-}" == "--dry-run" ]] && DRY_RUN=1

# Secrets consumed by .github/workflows/* (keep in sync with gitops:verify).
SECRET_ALLOWLIST=(
  PANGOLIN_API_KEY
  PANGOLIN_ORG_ID
  PANGOLIN_INTEGRATION_API_URL
  PANGOLIN_INTEGRATIONS_API_URL
  KOMODO_API_KEY
  KOMODO_API_SECRET
  KOMODO_SIGNING_PRIVATE_KEY
  KOMODO_WEBHOOK_URL
  KOMODO_WEBHOOK_SECRET
  MOTHERDUCK_TOKEN
  CLOUDFLARE_API_TOKEN
)
# Non-secret configuration exposed as Actions variables.
VARIABLE_ALLOWLIST=(
  KOMODO_URL
  CLOUDFLARE_ACCOUNT_ID
)

if [[ ! -f "$ENV_FILE" ]]; then
  echo "error: $ENV_FILE not found (run 'mise run secrets:init' first)" >&2
  exit 1
fi

read_env() {
  # Last assignment wins; strip surrounding quotes; ignore infisical:// refs.
  local key="$1" line val=""
  while IFS= read -r line; do
    [[ "$line" =~ ^[[:space:]]*# || "$line" != "$key="* ]] && continue
    val="${line#*=}"
  done < "$ENV_FILE"
  val="${val%\"}"; val="${val#\"}"; val="${val%\'}"; val="${val#\'}"
  [[ "$val" == infisical://* ]] && val=""
  printf '%s' "$val"
}

set_count=0; missing=()
for key in "${SECRET_ALLOWLIST[@]}"; do
  val="$(read_env "$key")"
  if [[ -z "$val" ]]; then missing+=("$key"); continue; fi
  if [[ "$DRY_RUN" == "1" ]]; then
    echo "  would set secret $key (${#val} chars)"
  else
    printf '%s' "$val" | gh secret set "$key" -R "$REPO" --body - >/dev/null
    echo "  ✓ secret $key"
  fi
  set_count=$((set_count + 1))
done
for key in "${VARIABLE_ALLOWLIST[@]}"; do
  val="$(read_env "$key")"
  [[ -z "$val" ]] && { missing+=("$key (variable)"); continue; }
  if [[ "$DRY_RUN" == "1" ]]; then
    echo "  would set variable $key"
  else
    gh variable set "$key" -R "$REPO" --body "$val" >/dev/null
    echo "  ✓ variable $key"
  fi
done

echo "Synced $set_count secret(s) to $REPO (dry_run=$DRY_RUN)."
if (( ${#missing[@]} > 0 )); then
  echo "Not present in $ENV_FILE (left unset): ${missing[*]}"
fi
