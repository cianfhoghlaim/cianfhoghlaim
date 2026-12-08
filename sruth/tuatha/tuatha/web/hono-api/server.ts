// tuatha.web.hono-api.server — Hono backend entry point on :4011.
import { Hono } from "hono";
import { cors } from "hono/cors";
import { logger } from "hono/logger";
import { routes } from "./routes.ts";
import { middleware } from "./middleware.ts";

const app = new Hono();
app.use("*", logger());
app.use("*", cors());
app.use("*", middleware.provenance);
app.get("/api/health", (c) =>
  c.json({ status: "ok", service: "tuatha-hono-api", port: Number(process.env.PORT ?? 4011) }),
);
app.route("/", routes);

const port = Number(process.env.PORT ?? 4011);
console.log(`[tuatha-hono-api] Listening on port ${port}`);

export default {
  port,
  fetch: app.fetch,
};
export type AppType = typeof app;
