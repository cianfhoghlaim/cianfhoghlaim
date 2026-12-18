#!/usr/bin/env bash
# =============================================================================
# Apply a Pangolin blueprint (declarative private/proxy resource definitions).
# =============================================================================
# Pangolin's blueprint endpoint reconciles: for every resource in the file it
# rewrites site bindings and user/client grants to match. Re-applying an
# unchanged file is a no-op, which is what makes this safe to run repeatedly.
#
# USAGE
#   export PANGOLIN_API_KEY='<apiKeyId>.<apiKeySecret>'
#   ./apply-blueprint.sh                                  # default file
#   ./apply-blueprint.sh private-resources.blueprint.yaml
#
# ENVIRONMENT
#   PANGOLIN_API_KEY  required. Format "{apiKeyId}.{apiKeySecret}".
#   PANGOLIN_API      default https://pangolin.cianfhoghlaim.ie/v1
#   PANGOLIN_ORG_ID   default cianfhoghlaim
#
# The endpoint takes base64-encoded *JSON*, despite blueprints being authored
# and displayed as YAML in the Pangolin UI (the UI converts before sending).
# Posting base64 YAML fails with:
#   "Failed to update database from config: SyntaxError: Unexpected token '#'"
# so this script converts YAML -> JSON first.
#
# REQUIRES: python3 with PyYAML (pip install pyyaml).
# =============================================================================
set -euo pipefail

BLUEPRINT="${1:-$(dirname "$0")/private-resources.blueprint.yaml}"
PF_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$PF_DIR/../.." && pwd)"

# Auto-load PANGOLIN_* / ADMIN_EMAIL from repo .env if not already exported
if [[ -z "${PANGOLIN_API_KEY:-}" ]] && [[ -f "$REPO_ROOT/.env" ]]; then
  while IFS= read -r line; do
    [[ -z "$line" || "$line" == \#* || "$line" != *=* ]] && continue
    key="${line%%=*}"
    val="${line#*=}"
    val="${val#\"}" ; val="${val%\"}"
    val="${val#\'}" ; val="${val%\'}"
    case "$key" in
      PANGOLIN_API_KEY|PANGOLIN_API|PANGOLIN_ORG_ID|PANGOLIN_SITE_NICE_ID|PANGOLIN_OCI_SITE_NICE_ID|ADMIN_EMAIL)
        [[ -z "${!key:-}" ]] && export "$key=$val"
        ;;
    esac
  done < "$REPO_ROOT/.env"
fi

API="${PANGOLIN_API:-https://pangolin.cianfhoghlaim.ie/v1}"
ORG="${PANGOLIN_ORG_ID:-cianfhoghlaim}"

if [[ -z "${PANGOLIN_API_KEY:-}" ]]; then
  echo "error: PANGOLIN_API_KEY is not set (and not found in $REPO_ROOT/.env)." >&2
  echo "       Expected format: {apiKeyId}.{apiKeySecret}" >&2
  exit 1
fi

if [[ ! -f "$BLUEPRINT" ]]; then
  echo "error: blueprint not found: $BLUEPRINT" >&2
  exit 1
fi

# Fetch live org state once (used for auto-resolving placeholders + pre-flight)
SITES_JSON="$(curl -sS -H "Authorization: Bearer $PANGOLIN_API_KEY" "$API/org/$ORG/sites" || echo '{}')"
CLIENTS_JSON="$(curl -sS -H "Authorization: Bearer $PANGOLIN_API_KEY" "$API/org/$ORG/clients" || echo '{}')"
USERS_JSON="$(curl -sS -H "Authorization: Bearer $PANGOLIN_API_KEY" "$API/org/$ORG/users" || echo '{}')"

# Auto-resolve PANGOLIN_SITE_NICE_ID (macbook) and PANGOLIN_OCI_SITE_NICE_ID (arm1-oci)
if [[ -z "${PANGOLIN_SITE_NICE_ID:-}" ]]; then
  PANGOLIN_SITE_NICE_ID="$(python3 -c '
import json, sys
data = (json.loads(sys.argv[1]).get("data") or {})
sites = data.get("sites", data) if isinstance(data, dict) else data
for target in ("macbook", "bunchloch"):
    for s in sites:
        if isinstance(s, dict) and s.get("name") == target and s.get("niceId"):
            print(s["niceId"]); sys.exit(0)
' "$SITES_JSON" 2>/dev/null || true)"
  export PANGOLIN_SITE_NICE_ID
fi
if [[ -z "${PANGOLIN_OCI_SITE_NICE_ID:-}" ]]; then
  PANGOLIN_OCI_SITE_NICE_ID="$(python3 -c '
import json, sys
data = (json.loads(sys.argv[1]).get("data") or {})
sites = data.get("sites", data) if isinstance(data, dict) else data
preferred = ("oci.arm1", "arm1-oci", "oci-arm1", "arm1", "oci", "oci-free", "prod", "oracle")
for target in preferred:
    for s in sites:
        if isinstance(s, dict) and str(s.get("name", "")).lower() == target and s.get("online") and s.get("niceId"):
            print(s["niceId"]); sys.exit(0)
for target in preferred:
    for s in sites:
        if isinstance(s, dict) and str(s.get("name", "")).lower() == target and s.get("niceId"):
            print(s["niceId"]); sys.exit(0)
for s in sites:
    name = str(s.get("name", "")).lower() if isinstance(s, dict) else ""
    if s.get("online") and s.get("niceId") and name not in ("macbook", "bunchloch"):
        print(s["niceId"]); sys.exit(0)
' "$SITES_JSON" 2>/dev/null || true)"
  export PANGOLIN_OCI_SITE_NICE_ID
fi
if [[ -z "${ADMIN_EMAIL:-}" ]]; then
  ADMIN_EMAIL="$(python3 -c '
import json, sys
data = (json.loads(sys.argv[1]).get("data") or {})
users = data.get("users", data) if isinstance(data, dict) else data
for u in users:
    if isinstance(u, dict) and u.get("email"):
        print(u["email"]); sys.exit(0)
' "$USERS_JSON" 2>/dev/null || true)"
  export ADMIN_EMAIL
fi

# Render ${VAR} and ${VAR:-default} placeholders into a temp YAML file
# Reject nested ${A:-${B}} syntax explicitly so malformed YAML can never be sent.
RENDERED_BLUEPRINT="$(mktemp "${TMPDIR:-/tmp}/pangolin-blueprint.XXXXXX.yaml")"
trap 'rm -f "$RENDERED_BLUEPRINT"' EXIT
python3 -c '
import os, re, sys
text = open(sys.argv[1]).read()
if re.search(r"\$\{[^}]*\$\{", text):
    sys.stderr.write("error: nested ${VAR:-${OTHER}} placeholders are forbidden in Pangolin blueprints; use flat ${VAR:-default}\n")
    sys.exit(2)
pattern = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
def repl(m):
    val = os.environ.get(m.group(1), "")
    if val:
        return val
    return m.group(2) if m.group(2) is not None else m.group(0)
rendered = pattern.sub(repl, text)
open(sys.argv[2], "w").write(rendered)
' "$BLUEPRINT" "$RENDERED_BLUEPRINT"

# Choose a Python interpreter that has PyYAML installed (preferring uv venv if system python3 lacks it)
PY_CMD=(python3)
if ! python3 -c 'import yaml' >/dev/null 2>&1; then
  if command -v uv >/dev/null 2>&1; then
    PY_CMD=(uv run --project "$REPO_ROOT" python)
  fi
fi

# -----------------------------------------------------------------------------
# PRE-FLIGHT
# -----------------------------------------------------------------------------
# Validate against live org state before sending anything. Set SKIP_PREFLIGHT=1
# to bypass (not recommended).
if [[ "${SKIP_PREFLIGHT:-}" != "1" ]]; then
  echo "Pre-flight ..."
  if ! "${PY_CMD[@]}" "$PF_DIR/preflight-blueprint.py" \
        "$RENDERED_BLUEPRINT" "$SITES_JSON" "$CLIENTS_JSON" "$USERS_JSON"; then
    echo "Pre-flight failed; nothing was applied." >&2
    exit 1
  fi
  echo "  pre-flight OK"
fi

# YAML -> JSON -> base64. `base64 -w0` is GNU-only, so encode in Python to
# keep this portable across macOS/BSD and Linux.
ENCODED="$("${PY_CMD[@]}" -c '
import base64, json, sys, yaml
with open(sys.argv[1]) as fh:
    doc = yaml.safe_load(fh)
print(base64.b64encode(json.dumps(doc).encode()).decode())
' "$RENDERED_BLUEPRINT")"

echo "Applying $(basename "$BLUEPRINT") to org '$ORG' at $API ..."

RESPONSE="$(curl -sS -X PUT "$API/org/$ORG/blueprint" \
  -H "Authorization: Bearer $PANGOLIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"blueprint\": \"$ENCODED\"}")"

echo "$RESPONSE"

# Pangolin returns HTTP 200 even when individual resources fail to apply; the
# real outcome is in the JSON body. Fail loudly rather than reporting success
# on a blueprint that silently did nothing.
if printf '%s' "$RESPONSE" | grep -q '"success":true'; then
  if printf '%s' "$RESPONSE" | grep -qi 'with errors'; then
    echo "FAILED: applied with errors (see message above)." >&2
    exit 1
  fi
  echo "OK: blueprint applied."
else
  echo "FAILED: blueprint was not applied." >&2
  exit 1
fi
