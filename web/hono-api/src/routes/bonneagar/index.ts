/**
 * Bonneagar Self-Hosted Infrastructure & Dashboard Hub Router (`/api/bonneagar/*`).
 *
 * Exposes:
 *   - `GET  /api/bonneagar/services`  — Canonical self-hosted portal directory
 *                                       (Komodo, Glance, Dagster, Paseo, ADK Web,
 *                                       Marimo, DocuSeal, WebDAV iPad, Stirling-PDF,
 *                                       Paperless-ngx, Media Studio, Langfuse, Gemma 4)
 *                                       with fast non-blocking live health probes.
 *   - `GET  /api/bonneagar/catalog`   — Queries `stedding/lakehouse/infra_catalog.duckdb`
 *                                       (stacks, Pangolin sites/resources, drift, workflows).
 *   - `GET  /api/bonneagar/glance`    — Parses `bonneagar/stacks/glance/config/glance.yml`.
 *   - `POST /api/bonneagar/reconcile` — Runs `bonneagar/iac/commands/reconcile.ts`
 *                                       (`dry_run: true` by default).
 */

import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { Hono } from "hono";

export interface SelfHostedServiceDescriptor {
  id: string;
  name: string;
  category: "ops" | "data" | "agents" | "documents" | "media" | "sruth";
  description: string;
  localUrl: string;
  publicUrl?: string;
  healthUrl: string;
  accessTier: "local-only" | "vpn-only" | "member" | "admin" | "public";
  stackDir?: string;
}

export interface ServiceWithHealth extends SelfHostedServiceDescriptor {
  status: "up" | "down" | "unknown";
  latencyMs: number | null;
  httpStatus: number | null;
}

export const SELF_HOSTED_SERVICES: readonly SelfHostedServiceDescriptor[] = [
  {
    id: "komodo",
    name: "Komodo GitOps",
    category: "ops",
    description: "Docker Compose GitOps orchestrator & resource syncs (bunchloch / arm1-oci)",
    localUrl: process.env.KOMODO_URL ?? "http://127.0.0.1:9120",
    healthUrl: process.env.KOMODO_URL ?? "http://127.0.0.1:9120",
    accessTier: "local-only",
    stackDir: "bonneagar/stacks/komodo",
  },
  {
    id: "glance",
    name: "Glance Dashboard",
    category: "ops",
    description: "Self-hosted homelab & service monitor dashboard",
    localUrl: process.env.GLANCE_URL ?? "http://127.0.0.1:8080",
    healthUrl: process.env.GLANCE_URL ?? "http://127.0.0.1:8080",
    accessTier: "local-only",
    stackDir: "bonneagar/stacks/glance",
  },
  {
    id: "dagster",
    name: "Dagster Orchestration",
    category: "data",
    description: "BIEP, Apple Photos, Cianchosaint & Bonneagar drift asset graph",
    localUrl: process.env.DAGSTER_URL ?? "http://127.0.0.1:3335",
    publicUrl: "https://dagster.cianfhoghlaim.ie",
    healthUrl: `${(process.env.DAGSTER_URL ?? "http://127.0.0.1:3335").replace(/\/$/, "")}/server_info`,
    accessTier: "vpn-only",
    stackDir: "bonneagar/stacks/dagster",
  },
  {
    id: "marimo",
    name: "Marimo Notebooks",
    category: "data",
    description: "Reactive Python analytics & DuckLake/RAGAS exploration dashboards",
    localUrl: process.env.MARIMO_URL ?? "http://127.0.0.1:2718",
    healthUrl: process.env.MARIMO_URL ?? "http://127.0.0.1:2718",
    accessTier: "local-only",
    stackDir: "bonneagar/stacks/marimo",
  },
  {
    id: "paseo",
    name: "Paseo Agent Workspace",
    category: "agents",
    description: "Self-hosted orchestrator driving Google Antigravity CLI (agy acp) with Git worktrees",
    localUrl: process.env.PASEO_URL ?? "http://127.0.0.1:6767",
    publicUrl: "https://paseo.cianfhoghlaim.ie",
    healthUrl: process.env.PASEO_URL ?? "http://127.0.0.1:6767",
    accessTier: "admin",
    stackDir: "bonneagar/stacks/paseo",
  },
  {
    id: "adk-web",
    name: "ADK Web Studio",
    category: "agents",
    description: "Google ADK workflow debugger & infra_orchestrator_agent studio",
    localUrl: process.env.ADK_WEB_URL ?? "http://127.0.0.1:8020",
    publicUrl: "https://adk.cianfhoghlaim.ie",
    healthUrl: process.env.ADK_WEB_URL ?? "http://127.0.0.1:8020",
    accessTier: "vpn-only",
    stackDir: "bonneagar/stacks/adk-web",
  },
  {
    id: "fastapi-agui",
    name: "FastAPI AG-UI Backend",
    category: "agents",
    description: "Python AG-UI streaming, curriculum search, TTS & cross-archive graph API",
    localUrl: process.env.PYTHON_AGENTS_API_URL ?? "http://127.0.0.1:8000",
    publicUrl: "https://api.cianfhoghlaim.cianfhoghlaim.ie",
    healthUrl: `${(process.env.PYTHON_AGENTS_API_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "")}/health`,
    accessTier: "member",
    stackDir: "bonneagar/stacks/cianfhoghlaim",
  },
  {
    id: "local-gemma4",
    name: "Local Unsloth Gemma 4",
    category: "agents",
    description: "Tier-3 Zero-Egress air-gapped LLM & Vision server (26B-A4B / E4B)",
    localUrl: process.env.LOCAL_GEMMA4_URL ?? "http://127.0.0.1:8888",
    healthUrl: `${(process.env.LOCAL_GEMMA4_URL ?? "http://127.0.0.1:8888").replace(/\/v1\/?$/, "").replace(/\/$/, "")}/v1/models`,
    accessTier: "local-only",
  },
  {
    id: "media-studio",
    name: "Meaisínfhoghlaim Media Studio",
    category: "media",
    description: "Local scientific diagram & bilingual syllabus apparatus renderer",
    localUrl: process.env.MEDIA_STUDIO_URL ?? "http://127.0.0.1:8890",
    healthUrl: `${(process.env.MEDIA_STUDIO_URL ?? "http://127.0.0.1:8890").replace(/\/$/, "")}/health`,
    accessTier: "local-only",
  },
  {
    id: "webdav-ipad",
    name: "iPad WebDAV (Copyparty)",
    category: "documents",
    description: "iPad exam PDF staging & annotated artefact sync",
    localUrl: process.env.WEBDAV_IPAD_URL ?? "http://127.0.0.1:3923",
    publicUrl: "https://files.cianfhoghlaim.ie",
    healthUrl: process.env.WEBDAV_IPAD_URL ?? "http://127.0.0.1:3923",
    accessTier: "member",
    stackDir: "bonneagar/stacks/webdav-ipad",
  },
  {
    id: "docuseal",
    name: "DocuSeal Fillable Forms",
    category: "documents",
    description: "Fillable court & education forms with zero-egress vault writeback",
    localUrl: process.env.DOCUSEAL_URL ?? "http://127.0.0.1:3030",
    publicUrl: "https://forms.cianfhoghlaim.ie",
    healthUrl: process.env.DOCUSEAL_URL ?? "http://127.0.0.1:3030",
    accessTier: "admin",
    stackDir: "bonneagar/stacks/docuseal",
  },
  {
    id: "stirling-pdf",
    name: "Stirling-PDF",
    category: "documents",
    description: "Self-hosted PDF splitting, merging, OCR & conversion workbench",
    localUrl: process.env.STIRLING_PDF_URL ?? "http://127.0.0.1:8085",
    publicUrl: "https://stirling-pdf.cianfhoghlaim.ie",
    healthUrl: process.env.STIRLING_PDF_URL ?? "http://127.0.0.1:8085",
    accessTier: "member",
    stackDir: "bonneagar/stacks/stirling-pdf",
  },
  {
    id: "paperless-ngx",
    name: "Paperless-ngx",
    category: "documents",
    description: "OCR document archive & Apple Photos document scan destination",
    localUrl: process.env.PAPERLESS_URL ?? "http://127.0.0.1:8000",
    healthUrl: process.env.PAPERLESS_URL ?? "http://127.0.0.1:8000",
    accessTier: "local-only",
    stackDir: "bonneagar/stacks/paperless-ngx",
  },
  {
    id: "langfuse",
    name: "Langfuse Observability",
    category: "ops",
    description: "LLM trace, prompt management & cost telemetry",
    localUrl: process.env.LANGFUSE_URL ?? "http://127.0.0.1:3000",
    healthUrl: process.env.LANGFUSE_URL ?? "http://127.0.0.1:3000",
    accessTier: "local-only",
    stackDir: "bonneagar/stacks/langfuse",
  },
  {
    id: "tuatha-api",
    name: "Túatha Rust API & SpacetimeDB",
    category: "sruth",
    description: "British Isles Formative Assessment MMO backend & realm state",
    localUrl: process.env.TUATHA_API_URL ?? "http://127.0.0.1:8088",
    publicUrl: "https://tuath-api.cianfhoghlaim.ie",
    healthUrl: `${(process.env.TUATHA_API_URL ?? "http://127.0.0.1:8088").replace(/\/$/, "")}/health`,
    accessTier: "public",
    stackDir: "bonneagar/stacks/tuatha",
  },
];

function resolveRepoRoot(): string {
  const candidates = [
    process.env.REPO_ROOT,
    resolve(import.meta.dir, "../../../../.."),
    resolve(process.cwd(), "../.."),
    process.cwd(),
  ].filter((p): p is string => Boolean(p));

  for (const candidate of candidates) {
    if (existsSync(resolve(candidate, "deployment-choice.yaml"))) {
      return candidate;
    }
  }
  return candidates[0] ?? process.cwd();
}

const REPO_ROOT = resolveRepoRoot();
const PYTHON_BIN = existsSync(resolve(REPO_ROOT, ".venv/bin/python3"))
  ? resolve(REPO_ROOT, ".venv/bin/python3")
  : "python3";
const INFRA_BRIDGE = resolve(import.meta.dir, "_infra_bridge.py");

async function runInfraBridge(command: "catalog" | "glance"): Promise<unknown> {
  const proc = Bun.spawn([PYTHON_BIN, INFRA_BRIDGE, command], {
    cwd: REPO_ROOT,
    stdout: "pipe",
    stderr: "pipe",
  });
  const [stdout, stderr, exitCode] = await Promise.all([
    new Response(proc.stdout).text(),
    new Response(proc.stderr).text(),
    proc.exited,
  ]);
  if (exitCode !== 0) {
    throw new Error(`infra bridge failed (${exitCode}): ${stderr.trim()}`);
  }
  return JSON.parse(stdout);
}

async function probeService(
  svc: SelfHostedServiceDescriptor,
  skipProbe: boolean,
): Promise<ServiceWithHealth> {
  if (skipProbe) {
    return { ...svc, status: "unknown", latencyMs: null, httpStatus: null };
  }
  const start = Date.now();
  try {
    const res = await fetch(svc.healthUrl, {
      method: "GET",
      signal: AbortSignal.timeout(450),
    });
    const latencyMs = Date.now() - start;
    // Consider 2xx/3xx/401/403 as "up" (service is listening & protected)
    const isUp = res.status < 500;
    return {
      ...svc,
      status: isUp ? "up" : "down",
      latencyMs,
      httpStatus: res.status,
    };
  } catch {
    return {
      ...svc,
      status: "down",
      latencyMs: null,
      httpStatus: null,
    };
  }
}

export const bonneagarRouter = new Hono()
  .get("/services", async (c) => {
    const isTestEnv =
      process.env.NODE_ENV === "test" ||
      process.env.BUN_ENV === "test" ||
      c.req.query("probe") === "false";
    const services = await Promise.all(
      SELF_HOSTED_SERVICES.map((svc) => probeService(svc, isTestEnv)),
    );
    const upCount = services.filter((s) => s.status === "up").length;
    return c.json({
      services,
      total: services.length,
      up_count: upCount,
      probed: !isTestEnv,
      timestamp: new Date().toISOString(),
    });
  })

  .get("/catalog", async (c) => {
    try {
      const data = await runInfraBridge("catalog");
      return c.json(data);
    } catch (err) {
      return c.json(
        {
          error: err instanceof Error ? err.message : String(err),
          stacks: [],
          reconciliation_drift: [],
        },
        500,
      );
    }
  })

  .get("/glance", async (c) => {
    try {
      const data = await runInfraBridge("glance");
      return c.json(data);
    } catch (err) {
      return c.json(
        { error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  .post("/reconcile", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as {
      dry_run?: boolean;
      only_stacks?: string;
      skip_docker?: boolean;
    };
    const dryRun = body.dry_run !== false; // default safe dry-run
    const skipDocker = body.skip_docker === true;
    const onlyStacks =
      typeof body.only_stacks === "string" ? body.only_stacks.trim() : "";

    const cliPath = resolve(REPO_ROOT, "bonneagar/iac/cli.ts");
    if (!existsSync(cliPath)) {
      return c.json(
        {
          ok: false,
          dry_run: dryRun,
          error: "bonneagar/iac/cli.ts not found",
        },
        404,
      );
    }

    const args = ["bun", "run", cliPath, "reconcile"];
    if (dryRun) args.push("--dry-run");
    if (skipDocker) args.push("--skip-docker");
    if (onlyStacks && /^[a-zA-Z0-9,_-]+$/.test(onlyStacks)) {
      args.push(`--only=${onlyStacks}`);
    }

    try {
      const proc = Bun.spawn(args, {
        cwd: REPO_ROOT,
        stdout: "pipe",
        stderr: "pipe",
      });
      const [stdout, stderr, exitCode] = await Promise.all([
        new Response(proc.stdout).text(),
        new Response(proc.stderr).text(),
        proc.exited,
      ]);
      return c.json({
        ok: exitCode === 0,
        exit_code: exitCode,
        dry_run: dryRun,
        only_stacks: onlyStacks || null,
        stdout: stdout.slice(0, 12_000),
        stderr: stderr.slice(0, 4_000),
      });
    } catch (err) {
      return c.json(
        {
          ok: false,
          dry_run: dryRun,
          error: err instanceof Error ? err.message : String(err),
        },
        500,
      );
    }
  });

export default bonneagarRouter;
