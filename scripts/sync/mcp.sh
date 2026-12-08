#!/usr/bin/env bash
# Layer 5: inspect all registered Antigravity MCP servers from .gemini/mcp_config.template.json
set -uo pipefail
mkdir -p stedding/sync-reports
REPORT="stedding/sync-reports/mcp-$(date +%Y-%m-%d).md"
{
  echo "# Antigravity MCP Health Check Report — $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo ""
  echo "## Per-server registration (from .gemini/mcp_config.template.json)"
  echo '```'
  python3 -c "
import json
with open('.gemini/mcp_config.template.json') as f:
    cfg = json.load(f)
mcp_servers = cfg.get('mcpServers', {})
for name, srv in mcp_servers.items():
    if isinstance(srv, dict):
        stype = 'streamable-http' if srv.get('url') else 'stdio'
        print(f'  - {name} ({stype}): registered')
print(f'  Total: {len(mcp_servers)} Antigravity MCP servers')
"
  echo '```'
} > "$REPORT"
cat "$REPORT"
