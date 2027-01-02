#!/usr/bin/env bash
# =============================================================================
# start-local-metal-vlm.sh — Native Apple Silicon Metal VLM Server (:8888)
# =============================================================================
# Downloads Unsloth Dynamic 2.0 `gemma-4-E4B-it-UD-Q4_K_XL.gguf` + `mmproj-F16.gguf`
# once into /Users/cianmacandeisigh/dev/stedding/models/gguf/ via huggingface_hub,
# then starts native macOS Apple Metal `llama-server` (`-ngl 99`) strictly offline
# on 127.0.0.1:8888 for zero-egress Zone-B vaults, Apple Photos, and Irish HTR.
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ACTION="${1:-up}"
PORT="${LOCAL_VLM_PORT:-8888}"
HOST="127.0.0.1"
PID_FILE="/tmp/cianfhoghlaim-local-metal-vlm.pid"
LOG_FILE="/tmp/cianfhoghlaim-local-metal-vlm.log"

MODEL_DIR="${LOCAL_VLM_DIR:-/Users/cianmacandeisigh/dev/stedding/models/gguf}"
export HF_HOME="${HF_HOME:-/Users/cianmacandeisigh/dev/stedding/huggingface}"
export HF_HUB_CACHE="${HF_HUB_CACHE:-${HF_HOME}/hub}"
HF_REPO_ID="${LOCAL_VLM_HF_REPO_ID:-unsloth/gemma-4-E4B-it-GGUF}"
GGUF_FILE="${LOCAL_VLM_GGUF_FILE:-gemma-4-E4B-it-UD-Q4_K_XL.gguf}"
MMPROJ_FILE="${LOCAL_VLM_MMPROJ_FILE:-mmproj-F16.gguf}"
CTX_SIZE="${LOCAL_VLM_CTX_SIZE:-16384}"

ensure_tools() {
  if ! command -v llama-server >/dev/null 2>&1; then
    echo "[local-vlm] Installing native Apple Silicon llama.cpp via Homebrew..."
    yes | HOMEBREW_NO_AUTO_UPDATE=1 brew install llama.cpp
  fi
  if ! command -v osxphotos >/dev/null 2>&1 && [[ ! -x "$HOME/.local/bin/osxphotos" ]]; then
    echo "[local-vlm] Installing osxphotos CLI via uv tool..."
    uv tool install osxphotos
  fi
}

ensure_weights() {
  mkdir -p "$MODEL_DIR" "$HF_HUB_CACHE"
  # Remove stale interrupted blobs from legacy ~/.cache/huggingface if present
  rm -f "$HOME/.cache/huggingface/hub/models--unsloth--gemma-4-E4B-it-GGUF/blobs/"*.downloadInProgress 2>/dev/null || true
  if [[ ! -s "${MODEL_DIR}/${GGUF_FILE}" || ! -s "${MODEL_DIR}/${MMPROJ_FILE}" ]]; then
    echo "[local-vlm] Fetching ${HF_REPO_ID} (${GGUF_FILE} + ${MMPROJ_FILE}) to ${MODEL_DIR}..."
    (cd "$REPO_ROOT" && uv run python -c "
import os
from huggingface_hub import hf_hub_download
token = os.environ.get('HF_TOKEN') or None
for fn in ('${GGUF_FILE}', '${MMPROJ_FILE}'):
    p = hf_hub_download(
        repo_id='${HF_REPO_ID}',
        filename=fn,
        local_dir='${MODEL_DIR}',
        cache_dir='${HF_HUB_CACHE}',
        token=token,
    )
    print('  ✓ cached:', p)
")
  else
    echo "✓ Weights already cached in ${MODEL_DIR} (${GGUF_FILE}, ${MMPROJ_FILE})"
  fi
}

case "$ACTION" in
  ensure-deps)
    ensure_tools
    echo "✓ llama-server: $(command -v llama-server)"
    echo "✓ osxphotos:    $(command -v osxphotos || echo "$HOME/.local/bin/osxphotos")"
    ;;
  ensure-weights)
    ensure_weights
    ;;
  up)
    ensure_tools
    if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      echo "✓ Local Metal VLM already listening on http://${HOST}:${PORT}/v1"
      exit 0
    fi
    ensure_weights
    echo "[local-vlm] Starting native Metal llama-server on http://${HOST}:${PORT}/v1..."
    nohup llama-server \
      -m "${MODEL_DIR}/${GGUF_FILE}" \
      --mmproj "${MODEL_DIR}/${MMPROJ_FILE}" \
      --host "$HOST" \
      --port "$PORT" \
      -ngl 99 \
      -c "$CTX_SIZE" \
      --jinja \
      --alias "unsloth/gemma-4-E4B-it-GGUF" \
      >"$LOG_FILE" 2>&1 &
    echo $! > "$PID_FILE"
    for _ in $(seq 1 45); do
      if curl -sf "http://${HOST}:${PORT}/health" >/dev/null 2>&1; then
        echo "✓ Local Metal VLM healthy at http://${HOST}:${PORT}/v1 (pid=$(cat "$PID_FILE"))"
        exit 0
      fi
      sleep 1
    done
    echo "⚠ Local Metal VLM warming Metal shaders (pid=$(cat "$PID_FILE")); tail $LOG_FILE"
    tail -n 15 "$LOG_FILE" || true
    ;;
  verify)
    echo "[local-vlm] Verifying Gemma 4 Metal endpoint on http://${HOST}:${PORT}/v1..."
    curl -sf "http://${HOST}:${PORT}/health" || curl -sf "http://${HOST}:${PORT}/api/auth/status"
    echo ""
    curl -sf "http://${HOST}:${PORT}/v1/models" | head -c 400
    echo ""
    RESP="$(curl -sf -X POST "http://${HOST}:${PORT}/v1/chat/completions" \
      -H "Content-Type: application/json" \
      -d '{
        "model": "unsloth/gemma-4-E4B-it-GGUF",
        "messages": [
          {"role": "system", "content": "Return valid JSON matching schema."},
          {"role": "user", "content": "Identify jurisdiction code NIR and awarding body CCEA."}
        ],
        "temperature": 0.0,
        "max_tokens": 128,
        "chat_template_kwargs": {"enable_thinking": false},
        "response_format": {
          "type": "json_schema",
          "json_schema": {
            "name": "VerifyProbe",
            "strict": true,
            "schema": {
              "type": "object",
              "properties": {
                "jurisdiction": {"type": "string"},
                "board": {"type": "string"}
              },
              "required": ["jurisdiction", "board"],
              "additionalProperties": false
            }
          }
        }
      }')"
    echo "✓ Structured JSON completion response: $RESP"
    ;;
  down)
    if [[ -f "$PID_FILE" ]]; then
      kill "$(cat "$PID_FILE")" 2>/dev/null || true
      rm -f "$PID_FILE"
    fi
    pkill -f "llama-server.*--port ${PORT}" 2>/dev/null || true
    echo "✓ Local Metal VLM stopped"
    ;;
  status)
    if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      echo "✓ Local Metal VLM listening on http://${HOST}:${PORT}/v1"
      curl -s "http://${HOST}:${PORT}/v1/models" | head -c 400 || true
      echo ""
    else
      echo "Local Metal VLM not running on :${PORT}"
      exit 1
    fi
    ;;
  *)
    echo "Usage: $0 [up|down|status|ensure-deps|ensure-weights|verify]" >&2
    exit 2
    ;;
esac
