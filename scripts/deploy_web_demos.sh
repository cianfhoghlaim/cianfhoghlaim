#!/usr/bin/env bash
# =============================================================================
# deploy_web_demos.sh — Unified Visual Testing & Demo Fleet Supervisor
# =============================================================================
# Manages all active Cianfhoghlaim Education, Tuatha MMO, Gemini Hackathon,
# BIEP 6-Jurisdiction Demo, Gradio Studios, and Dagster UI processes on
# collision-free local ports, plus reports health of Docker Lakehouse UIs.
#
# Usage:
#   bash scripts/deploy_web_demos.sh up
#   bash scripts/deploy_web_demos.sh status
#   bash scripts/deploy_web_demos.sh down
#   bash scripts/deploy_web_demos.sh logs [service]
# =============================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BIIEP_PUBLIC_DIR="/Users/cianmacandeisigh/dev/biiep-hackathon-public"
RUN_DIR="${REPO_ROOT}/stedding/run/web_demos"
mkdir -p "${RUN_DIR}"

if [[ -f "${REPO_ROOT}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source <(grep -E '^[A-Z0-9_]+=' "${REPO_ROOT}/.env" || true)
  set +a
fi

kill_port_or_pid() {
  local name="$1"
  local port="$2"
  local pid_file="${RUN_DIR}/${name}.pid"
  if [[ -f "${pid_file}" ]]; then
    local pid
    pid="$(cat "${pid_file}" 2>/dev/null || true)"
    if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
      kill "${pid}" 2>/dev/null || true
      sleep 0.3
      kill -9 "${pid}" 2>/dev/null || true
    fi
    rm -f "${pid_file}"
  fi
  local port_pids
  port_pids="$(lsof -ti "tcp:${port}" -sTCP:LISTEN 2>/dev/null || true)"
  if [[ -n "${port_pids}" ]]; then
    echo "${port_pids}" | xargs kill 2>/dev/null || true
    sleep 0.3
    port_pids="$(lsof -ti "tcp:${port}" -sTCP:LISTEN 2>/dev/null || true)"
    if [[ -n "${port_pids}" ]]; then
      echo "${port_pids}" | xargs kill -9 2>/dev/null || true
    fi
  fi
}

start_service() {
  local name="$1"
  local port="$2"
  local workdir="$3"
  shift 3
  local log_file="${RUN_DIR}/${name}.log"
  local pid_file="${RUN_DIR}/${name}.pid"

  if lsof -iTCP:"${port}" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "  [SKIP] ${name} already listening on :${port}"
    return 0
  fi

  echo "  [START] ${name} -> http://localhost:${port}"
  (
    cd "${workdir}"
    nohup "$@" >"${log_file}" 2>&1 </dev/null &
    echo $! >"${pid_file}"
  )
}

probe_url() {
  local label="$1"
  local url="$2"
  local code
  code="$(curl -s -o /dev/null -w "%{http_code}" --max-time 4 "${url}" 2>/dev/null || true)"
  [[ -z "${code}" ]] && code="000"
  if [[ "${code}" =~ ^(200|204|301|302|307|308)$ ]]; then
    printf "  [OK %s] %-34s %s\n" "${code}" "${label}" "${url}"
    return 0
  else
    printf "  [!! %s] %-34s %s\n" "${code}" "${label}" "${url}"
    return 1
  fi
}

cmd="${1:-status}"

case "${cmd}" in
  up)
    echo "=== Launching Cianfhoghlaim NI & ROI Visual Testing & Demo Fleet ==="

    start_service "hono-api" 4010 "${REPO_ROOT}/web/hono-api" \
      env PORT=4010 bun run src/index.ts

    start_service "cianfhoghlaim-nua" 3087 "${REPO_ROOT}" \
      bun run scripts/spa_proxy_server.ts --dir "${REPO_ROOT}/web/apps/cianfhoghlaim-nua/dist" --port 3087 --proxy http://127.0.0.1:4010

    start_service "tuatha-api" 4011 "${REPO_ROOT}/sruth/tuatha/tuatha/web/hono-api" \
      env PORT=4011 bun run server.ts

    start_service "tuatha-ui" 3080 "${REPO_ROOT}" \
      bun run scripts/spa_proxy_server.ts --dir "${REPO_ROOT}/sruth/tuatha/tuatha/web/apps/tuatha-ui/dist" --port 3080 --proxy http://127.0.0.1:4011

    start_service "gemini-hackathon-backend" 8005 "${REPO_ROOT}/sruth/gemini_hackathon" \
      env PYTHONPATH="${REPO_ROOT}/sruth/gemini_hackathon:${REPO_ROOT}" \
      "${REPO_ROOT}/.venv/bin/uvicorn" gemini_hackathon_backend.main:app --host 0.0.0.0 --port 8005

    start_service "gemini-hackathon-web" 3005 "${REPO_ROOT}" \
      bun run scripts/spa_proxy_server.ts --dir "${REPO_ROOT}/sruth/gemini_hackathon/web/dist" --port 3005

    start_service "gradio-mission-control" 7860 "${REPO_ROOT}/sruth/gemini_hackathon" \
      env PYTHONPATH="${REPO_ROOT}/sruth/gemini_hackathon:${REPO_ROOT}" GRADIO_SERVER_NAME=0.0.0.0 GRADIO_SERVER_PORT=7860 \
      "${REPO_ROOT}/.venv/bin/python" -m gemini_hackathon_gradio.oideachais_mission_control.app

    start_service "gradio-learning-graph" 7861 "${REPO_ROOT}/sruth/gemini_hackathon" \
      env PYTHONPATH="${REPO_ROOT}/sruth/gemini_hackathon:${REPO_ROOT}" GRADIO_SERVER_NAME=0.0.0.0 GRADIO_SERVER_PORT=7861 \
      "${REPO_ROOT}/.venv/bin/python" -m gemini_hackathon_gradio.an_learning_graph

    start_service "gradio-pdf-review" 7862 "${REPO_ROOT}/sruth/gemini_hackathon" \
      env PYTHONPATH="${REPO_ROOT}/sruth/gemini_hackathon:${REPO_ROOT}" GRADIO_SERVER_NAME=0.0.0.0 GRADIO_SERVER_PORT=7862 \
      "${REPO_ROOT}/.venv/bin/python" -m gemini_hackathon_gradio.oideachais_pdf_review.app

    start_service "gradio-an-scrudu" 7863 "${REPO_ROOT}/sruth/gemini_hackathon" \
      env PYTHONPATH="${REPO_ROOT}/sruth/gemini_hackathon:${REPO_ROOT}" GRADIO_SERVER_NAME=0.0.0.0 GRADIO_SERVER_PORT=7863 \
      "${REPO_ROOT}/.venv/bin/python" -m gemini_hackathon_gradio.an_scrudu.app

    if [[ -d "${BIIEP_PUBLIC_DIR}" ]]; then
      start_service "biiep-hackathon-public" 5055 "${BIIEP_PUBLIC_DIR}" \
        env PORT=5055 DEBUG=false OPENAI_BASE_URL=http://127.0.0.1:4000/v1 \
        "${REPO_ROOT}/.venv/bin/python" app.py
    fi

    mkdir -p "${REPO_ROOT}/stedding/dagster_home"
    start_service "dagster-ui" 3335 "${REPO_ROOT}" \
      env DAGSTER_HOME="${REPO_ROOT}/stedding/dagster_home" \
      "${REPO_ROOT}/.venv/bin/dagster" dev -m orchestration.definitions -h 0.0.0.0 -p 3335

    echo "Waiting 8s for services to warm up..."
    sleep 8
    "$0" status
    ;;

  down)
    echo "=== Stopping Web Demo Fleet ==="
    for pair in \
      "cianfhoghlaim-nua:3087" \
      "hono-api:4010" \
      "tuatha-ui:3080" \
      "tuatha-api:4011" \
      "gemini-hackathon-web:3005" \
      "gemini-hackathon-backend:8005" \
      "gradio-mission-control:7860" \
      "gradio-learning-graph:7861" \
      "gradio-pdf-review:7862" \
      "gradio-an-scrudu:7863" \
      "biiep-hackathon-public:5055" \
      "dagster-ui:3335"; do
      name="${pair%%:*}"
      port="${pair##*:}"
      echo "  [STOP] ${name} (:${port})"
      kill_port_or_pid "${name}" "${port}"
    done
    ;;

  status)
    echo "=== Web & Data Demo Fleet Health ==="
    failures=0
    probe_url "Cianfhoghlaim Nua Web"      "http://127.0.0.1:3087/" || ((failures++)) || true
    probe_url "Cianfhoghlaim Hono API"     "http://127.0.0.1:4010/api/health" || ((failures++)) || true
    probe_url "NI/ROI Lakehouse Summary"   "http://127.0.0.1:4010/api/curriculum/ni-roi/summary" || ((failures++)) || true
    probe_url "Tuatha MMO UI"              "http://127.0.0.1:3080/" || ((failures++)) || true
    probe_url "Tuatha MMO Hono API"        "http://127.0.0.1:4011/api/health" || ((failures++)) || true
    probe_url "Gemini Hackathon Web"       "http://127.0.0.1:3005/" || ((failures++)) || true
    probe_url "Gemini Hackathon ADK API"   "http://127.0.0.1:8005/healthz" || ((failures++)) || true
    probe_url "Gradio Mission Control"     "http://127.0.0.1:7860/" || ((failures++)) || true
    probe_url "Gradio Learning Graph"      "http://127.0.0.1:7861/" || ((failures++)) || true
    probe_url "Gradio PDF Review"          "http://127.0.0.1:7862/" || ((failures++)) || true
    probe_url "Gradio An Scrudu Grader"    "http://127.0.0.1:7863/" || ((failures++)) || true
    probe_url "BIEP 6-Jurisdiction Flask"  "http://127.0.0.1:5055/" || ((failures++)) || true
    probe_url "Dagster Orchestration UI"   "http://127.0.0.1:3335/" || ((failures++)) || true
    echo "--- Docker Lakehouse & File-Processing UIs ---"
    probe_url "Marimo Notebooks Server"    "http://127.0.0.1:2718/health" || true
    probe_url "Docling-Serve PDF OCR"      "http://127.0.0.1:5001/health" || probe_url "Docling-Serve PDF OCR" "http://127.0.0.1:5001/docs" || true
    probe_url "Crawl4AI Scraper Engine"    "http://127.0.0.1:11235/health" || true
    probe_url "LiteLLM 3-Tier Gateway"     "http://127.0.0.1:4000/health/liveliness" || true
    probe_url "Lakekeeper Iceberg REST"    "http://127.0.0.1:8181/health" || true
    probe_url "Lance Namespace Sidecar"    "http://127.0.0.1:8182/health" || true
    probe_url "LanceDB Table Viewer"       "http://127.0.0.1:8088/" || true
    probe_url "FalkorDB Graph Browser"     "http://127.0.0.1:3002/" || true
    probe_url "Memgraph Lab Graph UI"      "http://127.0.0.1:3003/" || true
    probe_url "Cognee Knowledge Graph"     "http://127.0.0.1:8100/health" || true
    probe_url "Graphiti Bi-Temporal KG"    "http://127.0.0.1:8101/health" || true
    exit 0
    ;;

  logs)
    svc="${2:-}"
    if [[ -n "${svc}" && -f "${RUN_DIR}/${svc}.log" ]]; then
      tail -n 80 "${RUN_DIR}/${svc}.log"
    else
      for f in "${RUN_DIR}"/*.log; do
        [[ -e "$f" ]] || continue
        echo "=== $(basename "$f") ==="
        tail -n 15 "$f"
      done
    fi
    ;;

  *)
    echo "Usage: $0 {up|down|status|logs [service]}" >&2
    exit 1
    ;;
esac
