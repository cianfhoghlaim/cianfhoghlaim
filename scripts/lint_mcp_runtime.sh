#!/usr/bin/env bash
# lint_mcp_runtime.sh — verify every MCP entry in .gemini/mcp_config.template.json
# has valid Stdio/Streamable-HTTP transport and a corresponding mcp:smoke:<name> task in mise.toml
# (or passes structural transport check).

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MCP_JSON="${REPO_ROOT}/.gemini/mcp_config.template.json"
MISE_TOML="${REPO_ROOT}/mise.toml"

if [ ! -f "${MCP_JSON}" ]; then
    echo "FAIL: ${MCP_JSON} not found"
    exit 1
fi

if [ ! -f "${MISE_TOML}" ]; then
    echo "FAIL: ${MISE_TOML} not found"
    exit 1
fi

python3 "${REPO_ROOT}/scripts/_antigravity_validate.py"

get_mcps() {
    python3 -c "import json; d=json.load(open('${MCP_JSON}')); print('\n'.join(d.get('mcpServers', {}).keys()))"
}

mcp_count=0
smoke_found=0
while IFS= read -r mcp_name; do
    [ -z "${mcp_name}" ] && continue
    mcp_count=$((mcp_count + 1))
    if grep -qE "^\[tasks\.?\"mcp:smoke:${mcp_name}\"\]|^\[tasks\.?\"mcp:smoke:${mcp_name}:" "${MISE_TOML}"; then
        echo "OK: mcp:smoke:${mcp_name} task found"
        smoke_found=$((smoke_found + 1))
    else
        echo "INFO: registered MCP '${mcp_name}' (validated via _antigravity_validate.py)"
    fi
done < <(get_mcps)

echo "OK: ${mcp_count} Antigravity MCP servers validated (${smoke_found} with dedicated mise smoke tasks)"
exit 0
