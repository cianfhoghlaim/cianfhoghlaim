#!/usr/bin/env bash
# =============================================================================
# refresh-pangolin-env.sh — Interactive, masked-input updater for
# PANGOLIN_API_KEY, NEWT_BUNCHLOCH_ID, NEWT_BUNCHLOCH_SECRET, and
# POCKETID_API_KEY in cianfhoghlaim/.env, followed by automated OIDC wiring,
# MacBook Newt startup, and Codex/Komga/Mylar3 blueprint publishing.
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BONNEAGAR_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
REPO_ROOT="$(cd "$BONNEAGAR_DIR/.." && pwd)"
ENV_FILE="$REPO_ROOT/.env"

touch "$ENV_FILE"

upsert_env() {
  local key="$1"
  local val="$2"
  [[ -z "$val" ]] && return 0
  python3 -c '
import re, sys
path, key, val = sys.argv[1], sys.argv[2], sys.argv[3]
escaped = val.replace("\\", "\\\\").replace("\"", "\\\"")
line = f"{key}=\"{escaped}\""
text = open(path).read() if open(path) else ""
pat = re.compile(rf"^{re.escape(key)}=.*$", re.M)
if pat.search(text):
    text = pat.sub(lambda _: line, text, count=1)
else:
    text = text.rstrip("\n") + ("\n" if text else "") + line + "\n"
open(path, "w").write(text)
' "$ENV_FILE" "$key" "$val"
  echo "  ✓ updated $key in .env"
}

echo "=== Refresh Pangolin & MacBook Newt credentials in $ENV_FILE ==="
echo "(Leave any prompt blank and press Enter to keep the existing value.)"
echo ""

read -r -s -p "1. PANGOLIN_API_KEY ({apiKeyId}.{apiKeySecret} from Settings -> API Keys): " P_API_KEY; echo ""
read -r -p    "2. NEWT_BUNCHLOCH_ID (from Sites -> macbook): " N_ID
read -r -s -p "3. NEWT_BUNCHLOCH_SECRET (from Sites -> macbook): " N_SECRET; echo ""
read -r -s -p "4. POCKETID_API_KEY (optional, from auth.cianfhoghlaim.ie -> Settings -> API Keys): " PID_KEY; echo ""

upsert_env "PANGOLIN_API_KEY" "$P_API_KEY"
upsert_env "NEWT_BUNCHLOCH_ID" "$N_ID"
upsert_env "NEWT_BUNCHLOCH_SECRET" "$N_SECRET"
upsert_env "POCKETID_API_KEY" "$PID_KEY"

echo ""
echo "=== Step A: Wire Pocket ID OIDC into Pangolin 1.28.3 ==="
(cd "$BONNEAGAR_DIR" && bun run iac:wire-pocketid-as-oidc --domain=cianfhoghlaim.ie) || echo "  ⚠ OIDC wiring returned non-zero (check output above)"

echo ""
echo "=== Step B: Start MacBook Newt & Publish Mylar3 / Codex / Komga ==="
(cd "$REPO_ROOT" && mise run devops:comics:publish)

echo ""
echo "=== Step C: Run pangolin-doctor ==="
"$BONNEAGAR_DIR/pangolin/pangolin-doctor.sh" || true
