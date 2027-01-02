#!/usr/bin/env bash
# =============================================================================
# Resume and bootstrap HuggingFace model downloads (Gemma 4 + EmbeddingGemma-2)
# =============================================================================
# Cache layout:  stedding/huggingface/hub/ & stedding/models/gguf/
# Uses huggingface_hub Python API directly (compatible with huggingface-hub>=1.33).
# =============================================================================
set -euo pipefail

REPO_ROOT="${REPO_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
STEDDING_DIR="${STEDDING_DIR:-$(cd "$REPO_ROOT/../stedding" 2>/dev/null && pwd || echo "$REPO_ROOT/stedding")}"
CACHE_DIR="$STEDDING_DIR/huggingface/hub"
export HF_HOME="$STEDDING_DIR/huggingface"
export HF_HUB_CACHE="$CACHE_DIR"
export HF_HUB_DOWNLOAD_TIMEOUT="${HF_HUB_DOWNLOAD_TIMEOUT:-600}"

if [[ -z "${HF_TOKEN:-}" && -f "$REPO_ROOT/.env" ]]; then
  # shellcheck disable=SC1091
  set -a; source "$REPO_ROOT/.env"; set +a
fi

mkdir -p "$CACHE_DIR"

CORE_MODELS=(
  "google/embeddinggemma-2"
  "BAAI/bge-m3"
  "Snowflake/snowflake-arctic-embed-xs"
  "Helsinki-NLP/opus-mt-en-ga"
  "Helsinki-NLP/opus-mt-ga-en"
  "Helsinki-NLP/opus-mt-en-cy"
  "Helsinki-NLP/opus-mt-cy-en"
  "cpierse/wav2vec2-large-xlsr-53-irish"
  "DCU-NLP/bert-base-irish-cased-v1"
)

GGUF_MODELS=(
  "unsloth/gemma-4-E4B-it-GGUF"
  "unsloth/gemma-4-26B-A4B-it-GGUF"
)

echo "==> Syncing core HF models into $CACHE_DIR"
for repo_id in "${CORE_MODELS[@]}"; do
  echo "  Fetching: $repo_id"
  (cd "$REPO_ROOT" && uv run python -c "
import os
from huggingface_hub import snapshot_download
snapshot_download(
    repo_id='$repo_id',
    cache_dir='$CACHE_DIR',
    token=os.environ.get('HF_TOKEN') or None,
)
print('  ✓ synced $repo_id')
") || echo "  WARNING: partial sync for $repo_id"
done

echo "==> Bootstrapping local Gemma 4 Metal VLM GGUF weights (${GGUF_MODELS[0]})..."
bash "$REPO_ROOT/bonneagar/scripts/start-local-metal-vlm.sh" ensure-weights

if [[ "${1:-}" == "--with-26b" ]]; then
  LOCAL_VLM_HF_REPO_ID="unsloth/gemma-4-26B-A4B-it-GGUF" \
  LOCAL_VLM_GGUF_FILE="gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf" \
    bash "$REPO_ROOT/bonneagar/scripts/start-local-metal-vlm.sh" ensure-weights
fi

echo "==> Cache summary:"
du -sh "$CACHE_DIR" "$STEDDING_DIR/models/gguf" 2>/dev/null || true
