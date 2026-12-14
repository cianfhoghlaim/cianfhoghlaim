# `sruth/crypteolas` — Agent Instructions

`crypteolas` is a bounded Tier-3 vertical under `sruth/` implementing Web3 protocol
intelligence, Soulbound educational credential verification (`AchievementToken`,
`CredAnchor`, `RevocationList`), ERC-4361 SIWE parsing, and HTTP 402 (`x402`)
micropayment workflows.

## Hard Boundaries

1. **Zero cross-sruth imports**: Never import from `sruth.tuatha`, `sruth.cianchosaint`,
   `sruth.ciandlithe`, or `sruth.ciancheiltis`. Shared cryptographic and ABI primitives
   MUST come from the Tier-1 package `cianfhoghlaim.web3_credentials`.
2. **Educational, non-speculative scope**: Soulbound credentials are non-transferable
   educational records — never add speculative trading, DEX, or custody logic.
3. **CocoIndex 1.4 compliance**: All indexing flows in `cocoindex_flows/` must pass
   `scripts/lint/cocoindex_api_scan.py sruth/crypteolas` with 0 findings.
4. **MCP 2.x**: `agents/mcp_server.py` uses `mcp.server.mcpserver.MCPServer`.
5. **Licensing**: `BUSL-1.1`.
