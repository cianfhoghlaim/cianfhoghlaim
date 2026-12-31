# Crypteolas (`sruth/crypteolas`)

Bounded Tier-3 vertical for Web3 protocol intelligence, Soulbound educational
credential verification, ERC-4361 Sign-In With Ethereum (SIWE), and Coinbase `x402`
HTTP 402 payment-challenge middleware.

## Architecture

- **Tier-1 Substrate**: `packages/web3-credentials` (`cianfhoghlaim-web3-credentials`)
  provides deterministic `keccak256`/`sha256` evidence hashing, OpenZeppelin-compatible
  Merkle roots & proofs, canonical Solidity ABIs (`AchievementToken`, `CredAnchor`,
  `RevocationList`), and the Foundry test runner.
- **CocoIndex 1.4 Indexing**: `cocoindex_flows/protocol_intel.py` walks protocol
  documentation with `localfs.walk_dir(..., live=True, recursive=True, rescan_interval=..., debounce=...)`
  and writes vector + FTS indexes to LanceDB.
- **Agents**: `agents/mcp_server.py` (`mcp` 2.x `MCPServer`) and `agents/adk_tools.py`
  (Google ADK tools).
- **Web & API**: `web/packages/x402` (`@cianfhoghlaim/x402`),
  `web/hono-api/src/routes/crypteolas/index.ts`, and
  `web/apps/cianfhoghlaim-nua/routes/(researcher)/crypteolas.tsx`.
- **Notebook**: `notebooks/01_crypteolas_defi_and_credentials.py` (Marimo PEP 723 with PCHIP slippage & 2D ODE stability).
- **Analytics & Risk**: `analytics/financial_decision_and_risk.py` + `dlt_sources/crypteolas/analytics_aggregator.py` (offline-first multi-source aggregation, yield attribution, bootstrap CIs, and 3-primitive semantic proofs).
- **Reference Handbook**: [`../../docs/MATHEMATICAL-SECURITY-CRYPTEOLAS-AND-TITANIUM.md`](../../docs/MATHEMATICAL-SECURITY-CRYPTEOLAS-AND-TITANIUM.md) (`CS402`, `ST311/ST312`/`ISLP`, `MA378`, `MP491`/`MP307`, `CS4423` + `Gemini Titanium` Fairwind Beacon governance).

## Verification

```bash
.venv/bin/python -W ignore scripts/lint/cocoindex_api_scan.py sruth/crypteolas
.venv/bin/ruff check packages/web3-credentials sruth/crypteolas
.venv/bin/pytest packages/web3-credentials/tests sruth/crypteolas/tests
```
