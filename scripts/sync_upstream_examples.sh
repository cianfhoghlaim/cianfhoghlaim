#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIR="${STEDDING_DIR:-${REPO_ROOT}/stedding}/reference_examples"
mkdir -p "${TARGET_DIR}"
for pair in \
  "google_examples/adk-samples|https://github.com/google/adk-samples.git" \
  "structured-output/ai-that-works|https://github.com/hellovai/ai-that-works.git" \
  "cocoindex|https://github.com/cocoindex-io/cocoindex.git" \
  "copilotkit|https://github.com/CopilotKit/CopilotKit.git" \
  "marimo-examples|https://github.com/marimo-team/marimo.git" \
  "tanstack_ai|https://github.com/TanStack/ai.git"; do
  name="${pair%%|*}"
  url="${pair##*|}"
  dest="${TARGET_DIR}/${name}"
  if [ -d "${dest}/.git" ]; then
    git -C "${dest}" pull --ff-only || true
  elif [ ! -d "${dest}" ]; then
    git clone --depth 1 "${url}" "${dest}"
  fi
done
echo "[sync-examples] Ready at ${TARGET_DIR}"
