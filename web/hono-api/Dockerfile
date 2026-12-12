# Multi-stage Bun build for @cianfhoghlaim/hono-api
# Build context = monorepo root
FROM oven/bun:1.4-slim AS builder
WORKDIR /repo

# Copy web workspace manifests first (for caching the install layer)
COPY web/package.json web/bun.lock web/tsconfig.base.json ./web/
COPY web/packages/ ./web/packages/
COPY web/hono-api/ ./web/hono-api/

# Install workspace dependencies
RUN cd /repo/web && bun install

# Build with Bun
RUN cd /repo/web/hono-api && bun build src/index.ts --outdir dist --target bun

# ---------------------------------------------------------------------------
FROM oven/bun:1.4-slim AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=4010

COPY --from=builder /repo/web/hono-api/dist /app/dist
COPY --from=builder /repo/web/hono-api/package.json ./
COPY --from=builder /repo/web/node_modules /app/node_modules

EXPOSE 4010
HEALTHCHECK --interval=30s --timeout=5s CMD curl -f http://localhost:4010/api/health || exit 1
CMD ["bun", "run", "dist/index.js"]
