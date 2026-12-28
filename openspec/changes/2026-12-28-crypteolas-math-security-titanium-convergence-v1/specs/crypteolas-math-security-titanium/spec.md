# Spec Delta: Crypteolas, Mathematical Security Verification & Gemini Titanium Governance

## ADDED Requirements

### Requirement: Tier-1 Mathematical & Statistical Security Verification
`packages/web3-credentials` SHALL provide deterministic `CS402`, `ST311/ST312/ISLP`, `MA378`, `MP491/MP307`, and `CS4423` verification routines with zero cross-`sruth` imports.

#### Scenario: Uniform random nonce stream passes entropy and chi-square test
- **WHEN** `audit_byte_entropy_and_uniformity` evaluates cryptographically random bytes
- **THEN** Shannon entropy exceeds 7.9 bits/byte and the Pearson chi-square uniformity check returns `passed: true`.

#### Scenario: Monotone PCHIP curve avoids spurious cubic overshoot
- **WHEN** `pchip_monotone_interp` interpolates strictly increasing DeFi slippage knots
- **THEN** evaluated interior points remain monotonically non-decreasing.

### Requirement: Three-Primitive Semantic Coordination Protocol
`packages/web3-credentials` SHALL expose `ContentDeclaration`, `BoundaryConstraint`, and `verify_semantic_coordination` emitting hash-chained verification proofs.

#### Scenario: Transformation violating numeric bound is rejected
- **WHEN** a transformed payload violates a `BoundaryConstraint` numeric bound
- **THEN** `verify_semantic_coordination` returns `valid: false` with a descriptive violation entry.

### Requirement: Offline-First Crypteolas Multi-Source Analytics Aggregator
`dlt_sources/crypteolas/analytics_aggregator.py` SHALL emit normalized market, funding/basis, PCHIP liquidity curve, and semantic briefing tables offline when `use_local_scrapes=True`.

#### Scenario: Offline aggregator yields all four tables without network calls
- **WHEN** `crypteolas_unified_analytics_source(use_local_scrapes=True)` is iterated
- **THEN** all four canonical tables return non-empty provenance-tagged records.

### Requirement: Tuatha Non-Inflationary Formative Economy & Rubric Verifier
`sruth/tuatha` SHALL verify formative-assessment token sink/faucet equilibrium via `MP491` stability analysis and rubric compliance via semantic coordination without importing sibling verticals.

#### Scenario: Balanced sink/faucet passes Lyapunov stability check
- **WHEN** `evaluate_formative_economy_stability` runs with positive mastery sink rate
- **THEN** `asymptotically_stable` is `true` and all Jacobian eigenvalues have negative real part.

### Requirement: Gemini Titanium Fairwind Beacon Governance & Fallback
`sruth/cianchosaint` SHALL gate `google_deepmind_fairwind/gemini-titanium` behind `FAIRWIND_BEACON_VETTED`, block it under `INTRANET_AIRGAP_MODE=1` or PII-bearing scopes, and fall back to Zone-A Gemini 4 Carbon or local Sovereign Gemma 4.

#### Scenario: Air-gap mode blocks Gemini Titanium and selects local Gemma 4
- **WHEN** `resolve_cyber_defence_routing` runs with `airgap_mode=True`
- **THEN** `selected_model` is `unsloth_studio/gemma-4-26b-a4b-it-gguf` and `external_egress` is `false`.
