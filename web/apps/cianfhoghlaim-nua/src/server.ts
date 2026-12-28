/**
 * Hybrid Cloudflare Workers + TanStack Start server entrypoint.
 *
 * Fast-path edge routes (`/api/edge/*`, `/edge-docs/*`, `/edge-parquet/*`,
 * `/edge-geo/*`, `/notebooks/*`) remain handled directly by `worker/edge-worker.ts`
 * so existing Cloudflare Workers Static Assets health checks, HTTP 206 byte-range
 * PDF streaming, and election simulations keep zero overhead.
 */
import edgeWorker, { type EdgeEnv } from "../worker/edge-worker";

export type { EdgeEnv };

export default {
  async fetch(request: Request, env: EdgeEnv): Promise<Response> {
    return edgeWorker.fetch(request, env);
  },
};
