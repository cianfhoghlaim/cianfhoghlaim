# =============================================================================
# Cianfhoghlaim Locket Shim — Dockerfile (v0.2.2)
# =============================================================================
# CLI-compatible drop-in companion for bpbradley/locket (v0.18.0-rc.1+) with
# camelCase Infisical v0.161+ REST API support, single-login token caching,
# and read-only `/locket healthcheck` subcommand.
# =============================================================================

FROM python:3.12-alpine

LABEL org.opencontainers.image.title="cianfhoghlaim-locket-shim" \
      org.opencontainers.image.description="Cianfhoghlaim Locket shim v0.2.2 with bpbradley/locket CLI parity & Infisical v0.161+ camelCase support" \
      org.opencontainers.image.source="https://github.com/cianfhoghlaim/cianfhoghlaim" \
      org.opencontainers.image.licenses="AGPL-3.0" \
      org.opencontainers.image.version="0.2.2"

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
