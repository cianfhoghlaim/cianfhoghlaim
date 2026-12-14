## ADDED Requirements

### Requirement: Domain-Aligned Reproducible Verification

The repository SHALL expose deterministic, single-command `mise` verification gates for each product domain — Data Engineering (`data:verify`), Web (`web:verify:bombadil`, `web:verify:pangolin`), and Infrastructure (`devops:verify:local`) — plus an omnibus gate (`core:verify`) and codebase index health check (`core:index:health`).

#### Scenario: Offline-first Data Engineering verification

- **GIVEN** the developer workstation (`bunchloch`) has no external API access
- **WHEN** `mise run data:verify` runs with `USE_LOCAL_SCRAPES=true`
- **THEN** BAML schema lints, DLT path/hint lints, and Dagster AST/sensor checks SHALL execute deterministically without mutating `leabharlann/` or `.env`

#### Scenario: Local Pangolin-first Infrastructure verification

- **GIVEN** the developer workstation (`bunchloch`) runs the local Newt tunnel to Pangolin
- **WHEN** `mise run devops:verify:local` runs
- **THEN** it SHALL validate Antigravity configuration, stack GOLD_STANDARD grammar, Pangolin blueprint preflight, and `pangolin-doctor.sh` invariants

### Requirement: Property-Based UI Verification with Bombadil

`web/apps/cianfhoghlaim-nua/` SHALL maintain a declarative Linear Temporal Logic (LTL) property test suite powered by `@antithesishq/bombadil` runnable reproducibly via `mise run web:verify:bombadil` (seeded fast check) and `mise run web:verify:bombadil:soak` (extended soak), writing counterexample traces to `stedding/verify-reports/bombadil/`.

#### Scenario: Deterministic seeded local UI verification

- **GIVEN** `web/apps/cianfhoghlaim-nua` builds cleanly
- **WHEN** `mise run web:verify:bombadil` runs with a fixed seed
- **THEN** it SHALL ensure the local server on `127.0.0.1:3087` is reachable, execute the Bombadil LTL invariants (`no_uncaught_errors`, `no_server_5xx`, `root_mounted_and_titled`, `routes_settle_cleanly`, `no_raw_i18n_keys`), and exit non-zero on any invariant violation

#### Scenario: Pangolin edge verification

- **GIVEN** `TARGET_MODE=pangolin` and `PANGOLIN_APP_URL` is configured
- **WHEN** `mise run web:verify:pangolin` runs
- **THEN** Bombadil SHALL verify the live Pangolin-tunneled endpoint without starting a redundant local Vite server

### Requirement: Antigravity Guardrails & Scoped Troubleshooting Subagents

The workspace SHALL provide domain-scoped custom subagents under `.agents/agents/` (`data-pipeline-troubleshooter`, `web-ui-verifier`, `infra-pangolin-verifier`) and enforce zero-egress `stedding/` and destructive-command boundaries in `scripts/hooks/antigravity_guard.py`.

#### Scenario: Zero-egress vault command is blocked

- **GIVEN** an agent attempts to run a shell command that uploads or curls a file inside `stedding/` to an external URL
- **WHEN** the `PreToolUse` hook `scripts/hooks/antigravity_guard.py` evaluates the `run_command` payload
- **THEN** it SHALL return `{"decision": "deny", "reason": "..."}`

### Requirement: Deferred Cloudflare Compatibility Guard

Until Phase 4 full Cloudflare IaC deployment is scheduled, the repository SHALL maintain a non-destructive compatibility gate (`mise run web:verify:cloudflare-dry-run`) that verifies `wrangler.toml` buildability without mutating live Cloudflare resources.

#### Scenario: Non-destructive Wrangler dry-run

- **GIVEN** Node 22 and `web/apps/cianfhoghlaim-nua/wrangler.toml` are present
- **WHEN** `mise run web:verify:cloudflare-dry-run` runs
- **THEN** it SHALL build the app and execute `wrangler deploy --dry-run` without modifying remote Cloudflare state
