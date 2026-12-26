#!/usr/bin/env bash
# mcp_smoke.sh — generic MCP smoke test dispatcher.
#
# Usage: bash scripts/mcp_smoke.sh [--strict] <mcp-name>
#
# Checks whether an MCP endpoint/CLI is reachable and returns:
#   - 0 on OK (or WARN when --strict is not set)
#   - 1 on FAIL (or WARN when --strict is set)
#   - 2 on usage / unknown MCP error

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STRICT=0
if [ "${1:-}" = "--strict" ]; then
    STRICT=1
    shift
fi
MCP_NAME="${1:-}"

if [ -z "${MCP_NAME}" ]; then
    echo "Usage: bash scripts/mcp_smoke.sh [--strict] <mcp-name>" >&2
    echo "Known MCPs: dlt-workspace-mcp crawl4ai patchright chrome chrome-cdp codeolas cocoindex-code gemini-docs huggingface motherduck cognee graphiti design-system langfuse infisical firecrawl firecrawl-remote" >&2
    exit 2
fi

warn_or_fail() {
    local msg="$1"
    if [ "${STRICT}" = "1" ]; then
        echo "FAIL: ${msg}"
        exit 1
    fi
    echo "WARN: ${msg}"
    exit 0
}

case "${MCP_NAME}" in
    dlt-workspace-mcp)
        if command -v dlthub >/dev/null 2>&1; then
            echo "OK: dlthub CLI on PATH"
            exit 0
        fi
        if command -v uv >/dev/null 2>&1; then
            echo "OK: uv on PATH (dlthub will be uv-run on demand)"
            exit 0
        fi
        echo "FAIL: dlthub/uv not on PATH — dlt-workspace-mcp cannot spawn"
        exit 1
        ;;
    codeolas)
        if command -v uv >/dev/null 2>&1 && [ -d "${REPO_ROOT}/packages/codeolas" ]; then
            echo "OK: codeolas MCP ready (uv run codeolas mcp)"
            exit 0
        fi
        echo "FAIL: uv or packages/codeolas missing — codeolas MCP cannot spawn"
        exit 1
        ;;
    cocoindex-code)
        if command -v ccc >/dev/null 2>&1; then
            echo "OK: ccc on PATH"
            exit 0
        fi
        warn_or_fail "ccc not on PATH — cocoindex-code MCP cannot spawn"
        ;;
    firecrawl)
        if command -v bun >/dev/null 2>&1 && command -v bunx >/dev/null 2>&1; then
            echo "OK [optional/legacy fallback]: bun + bunx on PATH"
            exit 0
        fi
        warn_or_fail "[optional/legacy fallback] bun/bunx not on PATH"
        ;;
    firecrawl-remote)
        if curl -sS -o /dev/null -w "%{http_code}" --max-time 5 "https://mcp.firecrawl.dev/v2/mcp" | grep -qE "^(200|401|405)$"; then
            echo "OK [optional/legacy fallback]: firecrawl-remote reachable"
            exit 0
        fi
        warn_or_fail "[optional/legacy fallback] firecrawl-remote unreachable"
        ;;
    patchright|cdp)
        if curl -fsS --max-time 5 -o /dev/null "http://127.0.0.1:9222/json/version" 2>/dev/null; then
            echo "OK: patchright/browser-grid CDP reachable at http://127.0.0.1:9222/json/version"
            exit 0
        fi
        warn_or_fail "patchright/browser-grid CDP not reachable at http://127.0.0.1:9222/json/version (stack may not be running)"
        ;;
    motherduck)
        if command -v uvx >/dev/null 2>&1; then
            echo "OK: uvx on PATH (mcp-server-motherduck will spawn on demand)"
            exit 0
        fi
        echo "FAIL: uvx not on PATH — motherduck MCP cannot spawn"
        exit 1
        ;;
    chrome|chrome-cdp)
        if command -v bun >/dev/null 2>&1; then
            if [ "${MCP_NAME}" = "chrome-cdp" ]; then
                if curl -fsS --max-time 5 -o /dev/null "http://127.0.0.1:9222/json/version" 2>/dev/null; then
                    echo "OK: chrome-cdp reachable at http://127.0.0.1:9222"
                    exit 0
                fi
                warn_or_fail "chrome-cdp not reachable at http://127.0.0.1:9222 (launch Chrome with --remote-debugging-port=9222)"
            fi
            if command -v google-chrome >/dev/null 2>&1 || command -v chromium >/dev/null 2>&1 || [ -d "/Applications/Google Chrome.app" ]; then
                echo "OK: bun + Chrome available"
                exit 0
            fi
            warn_or_fail "bun on PATH but Chrome not detected"
        fi
        echo "FAIL: bun not on PATH — chrome-devtools-mcp cannot spawn"
        exit 1
        ;;
    gemini-docs)
        code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 5 "https://gemini-docs.dev/mcp" || true)
        if echo "${code}" | grep -qE "^(200|400|401|405|406)$"; then
            echo "OK: gemini-docs MCP reachable at https://gemini-docs.dev/mcp (HTTP ${code})"
            exit 0
        fi
        warn_or_fail "gemini-docs MCP unreachable (HTTP ${code:-err})"
        ;;
    huggingface)
        if curl -fsS --max-time 5 -o /dev/null "https://huggingface.co/mcp?login"; then
            echo "OK: huggingface.co reachable (MCP auth endpoint)"
            exit 0
        fi
        warn_or_fail "huggingface.co unreachable (network/auth may be required)"
        ;;
    crawl4ai)
        URL="http://127.0.0.1:11235"
        ;;
    cognee)
        URL="${COGNEE_API_URL:-http://localhost:8000}"
        ;;
    graphiti)
        URL="${GRAPHITI_API_URL:-http://localhost:8000}"
        ;;
    design-system)
        SERVER_FILE="${REPO_ROOT}/scripts/mcp/design-system-server.py"
        if [ -f "${SERVER_FILE}" ]; then
            echo "OK: design-system-server.py exists at ${SERVER_FILE}"
            exit 0
        fi
        echo "FAIL: design-system-server.py not found at ${SERVER_FILE}"
        exit 1
        ;;
    langfuse)
        URL="${LANGFUSE_HOST:-http://localhost:3000}"
        ;;
    infisical)
        URL="${INFISICAL_HOST_URL:-http://localhost:8081}"
        ;;
    *)
        echo "FAIL: unknown MCP '${MCP_NAME}'" >&2
        exit 2
        ;;
esac

# HTTP-based check
if [ -n "${URL:-}" ]; then
    if [ "${MCP_NAME}" = "crawl4ai" ]; then
        code=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 5 "${URL}/mcp" || true)
        if echo "${code}" | grep -qE "^(200|400|401|405|406)$"; then
            echo "OK: crawl4ai Streamable HTTP MCP reachable at ${URL}/mcp (HTTP ${code})"
            exit 0
        fi
    fi
    if curl -fsS --max-time 5 -o /dev/null "${URL}/health" 2>/dev/null || \
       curl -fsS --max-time 5 -o /dev/null "${URL}/" 2>/dev/null || \
       curl -fsS --max-time 5 -o /dev/null "${URL}/api/v1/health" 2>/dev/null; then
        echo "OK: ${MCP_NAME} reachable at ${URL}"
        exit 0
    fi
    warn_or_fail "${MCP_NAME} not reachable at ${URL} (stack may not be running)"
fi
