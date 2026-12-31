/**
 * Self-hosted Convex HTTP Actions:
 *  - POST /api/notebooks/ingest  (Jupyter / ADK notebook run telemetry)
 *  - POST /api/agui/ingest       (Hono AG-UI SSE event mirror)
 */

import { httpRouter } from "convex/server";
import { api } from "./_generated/api";
import { httpAction } from "./_generated/server";

const http = httpRouter();

http.route({
  path: "/api/notebooks/ingest",
  method: "POST",
  handler: httpAction(async (ctx, request) => {
    const payload = (await request.json()) as {
      notebook_slug: string;
      status: "queued" | "running" | "completed" | "failed";
      params?: Record<string, unknown>;
      adk_run_id?: string;
      cell_outputs?: unknown[];
    };
    if (!payload.notebook_slug || !payload.status) {
      return new Response(JSON.stringify({ error: "missing notebook_slug or status" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });
    }
    const id = await ctx.runMutation(api.notebooks.recordRun, {
      notebook_slug: payload.notebook_slug,
      status: payload.status,
      params: payload.params,
      adk_run_id: payload.adk_run_id,
      cell_outputs: payload.cell_outputs,
    });
    return new Response(JSON.stringify({ ok: true, id }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }),
});

http.route({
  path: "/api/agui/ingest",
  method: "POST",
  handler: httpAction(async (_ctx, request) => {
    const event = await request.json();
    return new Response(JSON.stringify({ ok: true, received: Boolean(event) }), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  }),
});

export default http;
