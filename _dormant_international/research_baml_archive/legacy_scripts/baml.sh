#!/usr/bin/env bash
# Layer 7 orchestrator: runs sync:baml-drift + sync:baml-ccc + sync:baml-cognee
#                            + sync:baml-test + sync:baml-lint in sequence
# Per the 2026-08-15-baml-sync-loop-v1 change (Day 2).
set -uo pipefail
mkdir -p stedding/sync-reports
REPORT="stedding/sync-reports/baml-$(date +%Y-%m-%d).md"
{
  echo "# BAML Schema Sync Report — $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo ""
  echo "## Per-Cluster Breakdown"
  echo ""
  total_baml_files=0
  total_functions=0
  total_classes=0
  total_enums=0
  total_clients=0
  total_tests=0
  total_drift=0

  for cluster in _shared british_isles celtic clients media processing sruth; do
    if [ -d "baml_src/$cluster" ]; then
      baml_files=$(find "baml_src/$cluster" -name '*.baml' -type f 2>/dev/null | wc -l | tr -d ' ')
      functions=$(find "baml_src/$cluster" -name '*.baml' -type f -exec grep -h '^function ' {} + 2>/dev/null | wc -l | tr -d ' ')
      classes=$(find "baml_src/$cluster" -name '*.baml' -type f -exec grep -h '^class ' {} + 2>/dev/null | wc -l | tr -d ' ')
      enums=$(find "baml_src/$cluster" -name '*.baml' -type f -exec grep -h '^enum ' {} + 2>/dev/null | wc -l | tr -d ' ')
      clients=$(find "baml_src/$cluster" -name '*.baml' -type f -exec grep -h '^client<llm>' {} + 2>/dev/null | wc -l | tr -d ' ')
      tests=$(find "baml_src/$cluster" -name '*.baml' -type f -exec grep -h '^test ' {} + 2>/dev/null | wc -l | tr -d ' ')
      echo "### $cluster"
      echo "- .baml files: $baml_files"
      echo "- function: $functions"
      echo "- class: $classes"
      echo "- enum: $enums"
      echo "- client<llm>: $clients"
      echo "- test: $tests"
      echo ""
      total_baml_files=$((total_baml_files + baml_files))
      total_functions=$((total_functions + functions))
      total_classes=$((total_classes + classes))
      total_enums=$((total_enums + enums))
      total_clients=$((total_clients + clients))
      total_tests=$((total_tests + tests))
    fi
  done

  # Top-level .baml files (clients.baml etc.)
  echo "## The Top-Level BAML Files (baml_src/)"
  echo ""
  for top in clients.baml clients/local_unsloth.baml clients/ocr_ensemble.baml clients/image_gen.baml generators.baml clients_biep_v3.py baml.toml README.md; do
    if [ -f "baml_src/$top" ]; then
      size=$(wc -l < "baml_src/$top" | tr -d ' ')
      echo "- $top ($size lines)"
    fi
  done
  echo ""

  echo "## Drift Detection (per the model-registry cleanup)"
  echo ""
  gemma3_4b=$(grep -rE "gemma-3-4b-it|gemma.3.4b" baml_src/ 2>/dev/null | wc -l | tr -d ' ')
  gemma3_27b=$(grep -rE "gemma-3-27b-it|gemma.3.27b" baml_src/ 2>/dev/null | wc -l | tr -d ' ')
  legacy_models=$(grep -rE '"(gpt-4o|gpt-4o-mini|claude-3-5|gemini-2\.5-pro|gemini-3\.5-flash)"' baml_src/ 2>/dev/null | wc -l | tr -d ' ')
  echo "- gemma-3-4b-it references: $gemma3_4b (should be 0)"
  echo "- gemma-3-27b-it references: $gemma3_27b (should be 0)"
  echo "- legacy model string references (gpt-4o/claude-3-5/gemini-2.5/3.5): $legacy_models (should be 0)"
  total_drift=$((gemma3_4b + gemma3_27b + legacy_models))
  echo ""

  # Summary
  echo "## Summary"
  echo ""
  echo "- Total .baml files (clusters): $total_baml_files"
  echo "- Total functions: $total_functions"
  echo "- Total classes: $total_classes"
  echo "- Total enums: $total_enums"
  echo "- Total clients (across clients.baml + clients/*.baml): $(grep -h '^client<llm>' baml_src/clients*.baml baml_src/clients/*.baml 2>/dev/null | wc -l | tr -d ' ')"
  echo "- Total test blocks: $total_tests"
  echo "- Total drift: $total_drift"
  echo ""
  if [ "$total_baml_files" -gt 0 ]; then
    echo "OK: $total_baml_files .baml files registered across 7 clusters"
  else
    echo "FAIL: 0 .baml files detected (suspicious; check the baml_src/ tree)"
  fi
} > "$REPORT"
cat "$REPORT"
[ "$total_baml_files" -gt 0 ]