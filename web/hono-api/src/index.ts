import { existsSync } from "node:fs";
import { readdir } from "node:fs/promises";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Hono } from "hono";
import { cors } from "hono/cors";
import { secureHeaders } from "hono/secure-headers";

import controlPanelApp from "../control-panel";
import { auth } from "./auth";
import { createHonoObservabilityMiddleware } from "./observability";
import {
  blockInPublicReadonlyMode,
  createSlidingWindowRateLimiter,
  isPublicReadonlyMode,
  requireAdminInProduction,
  requireAuth,
  requireOrg,
} from "./middleware";
import aguiApp from "./routes/agui";
import biepV2Router from "./routes/biep-v2";
import biepV3Router from "./routes/biep-v3";
import bonneagarRouter from "./routes/bonneagar";
import britishIslesEducationRouter from "./routes/british-isles-education";
import copilotkitRouter from "./routes/copilotkit";
import crypteolasRouter from "./routes/crypteolas";
import { hitlRouter, opsRouter, provenanceRouter } from "./routes/hitl";
import { ipadExamsRouter } from "./routes/ipad-exams";
import lineageBySubject from "./routes/lineage/[subject]";
import mediaRouter from "./routes/media";
import niRoiSecondaryRouter from "./routes/ni-roi-secondary";
import orpcRouter from "./routes/orpc";
import pdfWildcard from "./routes/pdf/[...r2-key]";
import plannerRouter from "./routes/planner";
import portfolioRouter from "./routes/portfolio";
import { renderRouter } from "./routes/render";
import sruthRouter from "./routes/sruth";

export const app = new Hono();

const isProd = process.env.NODE_ENV === "production";
const allowedOrigins = isProd
  ? [
      process.env.PUBLIC_WEB_URL ?? "https://app.cianfhoghlaim.ie",
      process.env.PUBLIC_AUTH_URL ?? "https://api.cianfhoghlaim.ie",
      "https://cianfhoghlaim.ie",
      "https://app.cianfhoghlaim.ie",
      "https://croilar.cianfhoghlaim.ie",
      "https://convex.croilar.cianfhoghlaim.ie",
      "https://auth.cianfhoghlaim.ie",
    ]
  : [
      process.env.PUBLIC_WEB_URL ?? "http://localhost:3000",
      process.env.PUBLIC_AUTH_URL ?? "http://localhost:4010",
      "http://localhost:3087",
      "http://localhost:3082",
      "http://localhost:3080",
      "https://cianfhoghlaim.ie",
      "https://app.cianfhoghlaim.ie",
      "https://croilar.cianfhoghlaim.ie",
      "https://convex.croilar.cianfhoghlaim.ie",
      "https://auth.cianfhoghlaim.ie",
    ];

app.use("*", createHonoObservabilityMiddleware());
app.use("*", secureHeaders());
app.use(
  "*",
  cors({
    origin: allowedOrigins,
    credentials: true,
    allowMethods: ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allowHeaders: ["Content-Type", "Authorization", "Accept", "traceparent", "tracestate"],
    exposeHeaders: ["X-Trace-Id", "traceparent"],
  }),
);

// Rate limiting on auth and LLM execution endpoints
const authLimiter = createSlidingWindowRateLimiter(30, 60_000);
const llmLimiter = createSlidingWindowRateLimiter(40, 60_000);
app.use("/api/auth/*", authLimiter);
app.use("/api/agui/*", llmLimiter);
app.use("/api/copilotkit/*", llmLimiter);
app.use("/api/planner/*", llmLimiter);

// Hard-block operational, HITL-mutation, subprocess, and local-vault routes in PUBLIC_READONLY_MODE
// and require croilar-admin authentication in production
for (const guardedPrefix of [
  "/api/ops/*",
  "/api/hitl/*",
  "/api/ipad-exams/*",
  "/api/bonneagar/*",
  "/api/control-panel/*",
  "/api/media/*",
  "/api/render/*",
]) {
  app.use(guardedPrefix, blockInPublicReadonlyMode, requireAdminInProduction);
}

app.get("/api/health", (c) => {
  return c.json({
    status: "ok",
    service: "croilar-hono-api",
    version: "1.0.0",
    public_readonly_mode: isPublicReadonlyMode(),
    timestamp: new Date().toISOString(),
  });
});

// Mount BetterAuth handler at /api/auth/*
app.on(["GET", "POST"], "/api/auth/*", (c) => auth.handler(c.req.raw));

// Authenticated user session profile
app.get("/api/me", requireAuth, async (c) => {
  const user = c.get("user");
  return c.json({ user });
});

function resolveBonneagarStacksDir(): string {
  const moduleDir = fileURLToPath(new URL(".", import.meta.url));
  const candidates = [
    resolve(moduleDir, "../../../bonneagar/stacks"),
    resolve(moduleDir, "../../bonneagar/stacks"),
    resolve(process.cwd(), "../../bonneagar/stacks"),
    resolve(process.cwd(), "bonneagar/stacks"),
  ];
  for (const candidate of candidates) {
    if (existsSync(candidate)) {
      return candidate;
    }
  }
  return candidates[0] ?? resolve(process.cwd(), "../../bonneagar/stacks");
}

export interface BonneagarStackSummary {
  name: string;
  hasCompose: boolean;
  category: string;
}

async function listBonneagarStacks(): Promise<{
  stacks: BonneagarStackSummary[];
  names: string[];
  directory: string;
}> {
  const stacksDir = resolveBonneagarStacksDir();
  try {
    const entries = await readdir(stacksDir, { withFileTypes: true });
    const stacks: BonneagarStackSummary[] = entries
      .filter((entry) => entry.isDirectory() && !entry.name.startsWith("."))
      .map((entry) => {
        const composePath = resolve(stacksDir, entry.name, "compose.yaml");
        const dockerComposePath = resolve(
          stacksDir,
          entry.name,
          "docker-compose.yml",
        );
        return {
          name: entry.name,
          hasCompose: existsSync(composePath) || existsSync(dockerComposePath),
          category: "bonneagar",
        };
      })
      .sort((a, b) => a.name.localeCompare(b.name));

    return {
      stacks,
      names: stacks.map((s) => s.name),
      directory: stacksDir,
    };
  } catch {
    return { stacks: [], names: [], directory: stacksDir };
  }
}

// Bonneagar stacks inventory (`../../bonneagar/stacks/`).
// Enforces strict org auth when `ENFORCE_ADMIN_AUTH=true` or `NODE_ENV=production`.
if (
  process.env.ENFORCE_ADMIN_AUTH === "true" ||
  process.env.NODE_ENV === "production"
) {
  app.get(
    "/api/admin/stacks",
    requireAuth,
    requireOrg("admin"),
    async (c) => {
      const result = await listBonneagarStacks();
      return c.json({
        stacks: result.stacks,
        stack_names: result.names,
        count: result.stacks.length,
      });
    },
  );
} else {
  app.get("/api/admin/stacks", async (c) => {
    const result = await listBonneagarStacks();
    return c.json({
      stacks: result.stacks,
      stack_names: result.names,
      count: result.stacks.length,
    });
  });
}

// oRPC Standard Schema OpenAPI (`/api/openapi.json`), MCP tools (`/api/mcp/tools`), and `/api/orpc/*`
app.route("/", orpcRouter);

// Deployment control panel (`/api/control-panel/*`)
app.route("/", controlPanelApp);

// Bonneagar Ops Hub, Self-Hosted Dashboards & 4-Plane Reconciler (`/api/bonneagar/*`)
app.route("/api/bonneagar", bonneagarRouter);

// Human-in-the-Loop (HITL) Review Studio, Platform Dev-Ops & 5-Tile Syllabus Provenance
app.route("/api/hitl", hitlRouter);
app.route("/api/ops", opsRouter);
app.route("/api/provenance", provenanceRouter);

// Meaisínfhoghlaim Media, Image Tagging & Document Workbench (`/api/media/*`, `/api/render/*`)
app.route("/api/media", mediaRouter);
app.route("/api/render", renderRouter);
app.route("/api/ipad-exams", ipadExamsRouter);

// Sruth Workbenches: Cianchosaint (Zero-Egress) & Túatha (`/api/sruth/*`)
app.route("/api/sruth", sruthRouter);
app.route("/api/crypteolas", crypteolasRouter);
app.route("/api/portfolio", portfolioRouter);

// BIEP v1 lineage + PDF signed URLs + BIEP v2 + BIEP v3 + NI/ROI secondary curriculum routers
app.route("/", lineageBySubject);
app.route("/", pdfWildcard);
app.route("/", biepV2Router);
app.route("/", biepV3Router);
app.route("/api/curriculum/ni-roi", niRoiSecondaryRouter);
app.route("/api/curriculum/british-isles", britishIslesEducationRouter);

// Canonical Syllabus Study Planner (`/api/planner/study-plan`, `/api/planner/health`)
app.route("/api/planner", plannerRouter);

// Unified CopilotKit runtime & all 54 subject + vernacular action routers (`/api/copilotkit/*`)
app.route("/api/copilotkit", copilotkitRouter);

// AG-UI 1.0 SSE & run router (`/api/agui/sse`, `/api/agui/run`, `/api/agui/threads`, `/api/agui/health`)
app.route("/api/agui", aguiApp);

const port = Number.parseInt(process.env.PORT ?? "4010", 10);

export default {
  port,
  fetch: app.fetch,
};
