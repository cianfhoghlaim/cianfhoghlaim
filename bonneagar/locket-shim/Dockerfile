# =============================================================================
# Cianfhoghlaim Multi-Provider Locket Shim — Dockerfile (v0.4.0)
# =============================================================================
# CLI-compatible drop-in companion for bpbradley/locket (v0.18.0+) supporting
# all 5 Locket secret providers via URI scheme routing & ordered failover:
#   1. Infisical (`infisical://`) — v0.167+ /api/v4/secrets camelCase primary
#   2. OpenBao / HashiCorp Vault (`openbao://`, `vault://`) — KV v2/v1, Token,
#      AppRole & Pocket ID OIDC/JWT workload auth
#   3. Bitwarden Secrets Manager (`bws://`, `bw://`) — `bws` CLI & HTTP bridge
#   4. 1Password Connect (`op://` via `OP_CONNECT_HOST`) — pure REST client
#   5. 1Password Service Accounts (`op://` via `OP_SERVICE_ACCOUNT_TOKEN_FILE`)
#
# Runtime security:
#   - Periodic vault drift polling (only writes tmpfs when SHA-256 changes)
#   - Automatic secret file reload on 401/403 rotation across all providers
#   - `exec` in-memory process launcher + `providers` & `verify` diagnostics
#   - Read-only `0400` / configurable `LOCKET_FILE_MODE` atomic rendering
# =============================================================================

FROM python:3.12-alpine

LABEL org.opencontainers.image.title="cianfhoghlaim-locket-shim" \
      org.opencontainers.image.description="Cianfhoghlaim Multi-Provider Locket shim v0.4.0 (Infisical, OpenBao/Vault, Bitwarden SM, 1Password Connect & Service Accounts)" \
      org.opencontainers.image.source="https://github.com/cianfhoghlaim/cianfhoghlaim" \
      org.opencontainers.image.licenses="AGPL-3.0" \
      org.opencontainers.image.version="0.4.0"

RUN addgroup -g 65532 -S shim && adduser -u 65532 -S shim -G shim \
    && mkdir -p /app /run/secrets/locket /templates \
    && chown -R shim:shim /app /run/secrets/locket

WORKDIR /app

COPY --chown=shim:shim cianfhoghlaim-locket-shim.py /app/locket-shim.py

RUN printf '#!/bin/sh\nexec python3 /app/locket-shim.py "$@"\n' > /locket \
    && chmod 0755 /locket /app/locket-shim.py

USER shim

ENTRYPOINT ["/locket"]
CMD ["--mode=watch"]
