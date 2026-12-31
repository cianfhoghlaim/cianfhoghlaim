# OpenBao (`bonneagar/stacks/openbao/`)

Self-hosted **OpenBao `2.4.1`** (MPL-2.0 open-source Vault fork) serving as Bonneagar's sovereign secondary KMS, Shamir-sealed Transit cryptographic signing engine, and ordered failover provider for **Locket `v0.4.0`** (`openbao://` & `vault://` schemes + `LOCKET_FAILOVER_PROVIDERS=infisical,openbao`).

## Security Controls

- **Memory & Network Hardening**: Runs with `IPC_LOCK` (`disable_mlock: false`) so secret pages are never swapped to disk, `cap_drop: ALL`, `no-new-privileges:true`, and loopback-only host port binding (`127.0.0.1:8200:8200`).
- **4-Layer Identity Integration**:
  - **Pangolin Private WireGuard Resource**: Accessible privately at `https://openbao.cianfhoghlaim.ie` (`Admin` role only).
  - **Pocket ID `v3.0.0` OIDC & Workload JWT Auth**: Human operators sign in via WebAuthn passkeys (`https://auth.cianfhoghlaim.ie`, group `admin` / `ops-quorum`); Locket sidecars authenticate via AppRole (`OPENBAO_ROLE_ID` + `/run/secrets/openbao_secret_id`) or Pocket ID JWT (`/v1/auth/jwt/login`).
  - **TinyAuth `v5.2.0` Per-App Group Guard**: Enforces `tinyauth.apps.openbao.oauth.groups=admin,ops-quorum`.
- **Shamir Threshold Seal**: Initialized with `t-of-n` Shamir unseal shares aligned with `packages/web3-credentials` and `QuorumCircuitBreaker`.

## Locket `v0.4.0` URI Examples

```env
# Explicit OpenBao KV v2 reference
STEP_CA_TRANSIT_KEY=openbao://secret/step-ca#transit_key

# Vault-compatible alias
KOMODO_SIGNING_SEED=vault://secret/komodo#pq_signing_seed
```
