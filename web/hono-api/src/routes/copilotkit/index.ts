/**
 * Unified CopilotKit Hono router barrel (`/api/copilotkit/*`).
 * Restores the canonical index imported by `web/hono-api/src/index.ts`.
 */
import { Hono } from "hono";

import imageGenerationRouter from "./image-generation";
import registryRouter from "./registry";

const COPILOTKIT_INFO = {
  version: "1.50.0",
  agents: {
    cianfhoghlaim: {
      name: "cianfhoghlaim",
      description: "Cianfhoghlaim Northern Ireland & Republic of Ireland Secondary Tutor Agent",
    },
    default: {
      name: "default",
      description: "Default Cianfhoghlaim Agent",
    },
  },
  actions: {},
};

const app = new Hono();

app.get("/health", (c) =>
  c.json({
    status: "ok",
    router: "copilotkit",
    timestamp: new Date().toISOString(),
  }),
);

app.get("/info", (c) => c.json(COPILOTKIT_INFO));
app.post("/info", (c) => c.json(COPILOTKIT_INFO));
app.post("/", async (c) => {
  const body = await c.req.json().catch(() => ({}));
  return c.json({ ...COPILOTKIT_INFO, status: "ok", received: Boolean(body) });
});

app.route("/", registryRouter);
app.route("/", imageGenerationRouter);

export default app;
