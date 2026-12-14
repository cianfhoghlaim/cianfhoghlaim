# `sruth/crypteolas` — Gemini & Antigravity Guide

Follow all rules in [`AGENTS.md`](AGENTS.md) and the root `cianfhoghlaim/GEMINI.md`.

## Surface Map

- `cocoindex_flows/protocol_intel.py` — CocoIndex 1.4 live incremental indexer for
  protocol specs, EIPs, Solidity ABIs, and x402 documentation into LanceDB (vector + FTS).
- `agents/mcp_server.py` — `mcp` 2.x `MCPServer` exposing deterministic evidence hashing,
  off-chain soulbound credential verification, SIWE parsing, and x402 challenge inspection.
- `agents/adk_tools.py` — Google ADK-compatible Python tools wrapping Tier-1
  `cianfhoghlaim.web3_credentials`.
- `notebooks/01_crypteolas_defi_and_credentials.py` — Marimo PEP 723 interactive notebook.
- `tests/test_crypteolas.py` — Unit test suite including a static AST guard enforcing
  zero cross-sruth imports.

## Model Routing

- **Gemini 4 Carbon (`pro`)**: Smart contract security audits, threat modelling, SIWE/x402
  spec compliance.
- **Gemini 4 Neon (`flash`)**: Default feature work, UI integration, and protocol intel Q&A.
- **Local Gemma 4 (`:8888`)**: Offline/air-gapped verification when no cloud egress is allowed.
