/**
 * oRPC Standard Schema OpenAPI (`/api/openapi.json`), MCP tools (`/api/mcp/tools`),
 * and `/api/orpc/*` router imported by `web/hono-api/src/index.ts`.
 */
import { Hono } from "hono";

const app = new Hono();

app.get("/api/orpc/health", (c) =>
  c.json({
    status: "ok",
    router: "orpc",
    timestamp: new Date().toISOString(),
  }),
);

app.get("/api/openapi.json", (c) =>
  c.json({
    openapi: "3.1.0",
    info: {
      title: "Cianfhoghlaim Hono + oRPC API",
      version: "1.0.0",
    },
    paths: {
      "/api/health": { get: { summary: "API health check" } },
      "/api/orpc/health": { get: { summary: "oRPC router health check" } },
      "/api/copilotkit/health": { get: { summary: "CopilotKit router health check" } },
      "/api/agui/health": { get: { summary: "AG-UI router health check" } },
    },
  }),
);

app.get("/api/mcp/tools", (c) =>
  c.json({
    tools: [
      { name: "study_plan.generate", description: "Generate a syllabus-grounded study plan" },
      { name: "corpus.hybrid_search", description: "Hybrid vector + BM25 search via LanceDB" },
      { name: "lineage.by_subject", description: "Fetch curriculum lineage for a subject" },
    ],
  }),
);

export default app;
