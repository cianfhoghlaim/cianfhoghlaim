#!/usr/bin/env bash
# Wave 4 / Epic-02+14: OrbStack <-> DuckLake + Garage S3 + LanceDB + Unsloth Gemma 4 health doctor.
set -uo pipefail

check_http() {
  local name="$1" url="$2"
  local code
  code=$(curl -sS -m 3 -o /dev/null -w "%{http_code}" "$url" 2>/dev/null || echo "000")
  if [[ "$code" =~ ^[234] ]]; then
    echo "  [OK]   $name ($url -> HTTP $code)"
  else
    echo "  [DOWN] $name ($url -> HTTP $code)"
  fi
}

echo "=== OrbStack & Lakehouse Bridge Health Check ==="
check_http "Crawl4AI OSS Browser (:11235)" "http://127.0.0.1:11235/health"
check_http "Lance Namespace (:8182)"       "http://127.0.0.1:8182/"
check_http "Lakekeeper Iceberg (:8181)"    "http://127.0.0.1:8181/health"
check_http "Unsloth Gemma 4 (:8888)"       "http://127.0.0.1:8888/v1/models"
check_http "Marimo OIDC Server (:2718)"    "http://127.0.0.1:2718/"
check_http "Paseo agy acp (:6767)"         "http://127.0.0.1:6767/"

echo "=== Local Lakehouse Files (stedding/) ==="
for f in stedding/codeolas/tracker.duckdb stedding/lakehouse/leabharlann_index.duckdb stedding/codeolas/lancedb; do
  [[ -e "$f" ]] && echo "  [OK]   $f" || echo "  [MISS] $f"
done
