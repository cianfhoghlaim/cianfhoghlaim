import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { Hono } from "hono";

import { isPublicReadonlyMode } from "../../middleware";
import {
  getPublicProvenanceCatalog,
  getPublicProvenanceSubjects,
  getPublicProvenanceSyllabus,
} from "../../services/public-snapshot";

const __dirname = dirname(fileURLToPath(import.meta.url));
const BRIDGE_SCRIPT = resolve(__dirname, "_hitl_bridge.py");
const REPO_ROOT = resolve(__dirname, "../../../../..");

function runHitlBridge<T = unknown>(
  args: string[],
  stdinPayload?: Record<string, unknown>,
  timeoutMs = 120_000,
): Promise<T> {
  return new Promise((resolvePromise, rejectPromise) => {
    if (!existsSync(BRIDGE_SCRIPT)) {
      rejectPromise(new Error(`HITL bridge script missing: ${BRIDGE_SCRIPT}`));
      return;
    }

    const child = spawn("uv", ["run", "python", BRIDGE_SCRIPT, ...args], {
      cwd: REPO_ROOT,
      env: { ...process.env, PYTHONUNBUFFERED: "1" },
      stdio: ["pipe", "pipe", "pipe"],
    });

    let stdout = "";
    let stderr = "";
    const timer = setTimeout(() => {
      child.kill("SIGTERM");
      rejectPromise(new Error(`HITL bridge timed out after ${timeoutMs}ms`));
    }, timeoutMs);

    child.stdout.on("data", (chunk: Buffer) => {
      stdout += chunk.toString("utf-8");
    });
    child.stderr.on("data", (chunk: Buffer) => {
      stderr += chunk.toString("utf-8");
    });

    child.on("error", (err) => {
      clearTimeout(timer);
      rejectPromise(err);
    });

    child.on("close", (code) => {
      clearTimeout(timer);
      if (code !== 0) {
        const msg = stderr.trim() || stdout.trim() || `exit code ${code}`;
        rejectPromise(new Error(msg));
        return;
      }
      try {
        const trimmed = stdout.trim();
        const jsonLine = trimmed.split("\n").pop() ?? "{}";
        resolvePromise(JSON.parse(jsonLine) as T);
      } catch (err) {
        rejectPromise(
          new Error(
            `Failed to parse bridge JSON: ${err instanceof Error ? err.message : String(err)}`,
          ),
        );
      }
    });

    if (stdinPayload) {
      child.stdin.write(JSON.stringify(stdinPayload));
    }
    child.stdin.end();
  });
}

export const hitlRouter = new Hono();
export const opsRouter = new Hono();
export const provenanceRouter = new Hono();

// ─── /api/hitl/* ──────────────────────────────────────────────────────────

hitlRouter.post("/seed-demo", async (c) => {
  try {
    const data = await runHitlBridge(["seed-demo"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

hitlRouter.get("/queue/:domain", async (c) => {
  const domain = c.req.param("domain");
  const limit = Number.parseInt(c.req.query("limit") ?? "20", 10);
  try {
    const data = await runHitlBridge([
      "queue",
      "--domain",
      domain,
      "--limit",
      String(Number.isFinite(limit) ? limit : 20),
    ]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

hitlRouter.post("/validate", async (c) => {
  try {
    const body = (await c.req.json()) as Record<string, unknown>;
    const data = await runHitlBridge(["validate"], body);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

hitlRouter.post("/approve", async (c) => {
  try {
    const body = (await c.req.json()) as Record<string, unknown>;
    const data = await runHitlBridge(["approve"], body);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

hitlRouter.post("/export-qlora", async (c) => {
  try {
    const data = await runHitlBridge(["export-qlora"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

hitlRouter.post("/region", async (c) => {
  try {
    const body = (await c.req.json()) as Record<string, unknown>;
    const data = await runHitlBridge(["save-region"], body);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

hitlRouter.post("/compare", async (c) => {
  try {
    const body = (await c.req.json()) as Record<string, unknown>;
    const data = await runHitlBridge(["save-comparison"], body);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

hitlRouter.post("/photo-route", async (c) => {
  try {
    const body = (await c.req.json()) as Record<string, unknown>;
    const data = await runHitlBridge(["save-photo-route"], body);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

hitlRouter.post("/deep-research/verify", async (c) => {
  try {
    const body = (await c.req.json()) as Record<string, unknown>;
    const data = await runHitlBridge(["save-deep-research"], body);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

hitlRouter.post("/export-gold/:domain", async (c) => {
  try {
    const domain = c.req.param("domain");
    const data = await runHitlBridge(["export-gold", "--domain", domain]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

// ─── /api/ops/* ───────────────────────────────────────────────────────────

opsRouter.get("/architecture", async (c) => {
  try {
    const data = await runHitlBridge(["architecture"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

opsRouter.get("/stacks", async (c) => {
  const live = c.req.query("live") === "true";
  try {
    const data = await runHitlBridge(live ? ["stacks", "--live-docker"] : ["stacks"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

opsRouter.post("/action", async (c) => {
  try {
    const body = (await c.req.json()) as Record<string, unknown>;
    const data = await runHitlBridge(["ops-action"], body, 180_000);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});

opsRouter.get("/observability", async (c) => {
  try {
    const data = await runHitlBridge(["observability"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

opsRouter.get("/storage-map", async (c) => {
  try {
    const data = await runHitlBridge(["storage-map"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

// ─── /api/provenance/* ────────────────────────────────────────────────────

provenanceRouter.get("/subjects", async (c) => {
  if (isPublicReadonlyMode()) {
    const snap = getPublicProvenanceSubjects();
    if (snap) return c.json(snap);
  }
  try {
    const data = await runHitlBridge(["provenance-subjects"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

provenanceRouter.get("/catalog", async (c) => {
  if (isPublicReadonlyMode()) {
    const snap = getPublicProvenanceCatalog();
    if (snap) return c.json(snap);
  }
  try {
    const data = await runHitlBridge(["provenance-catalog"]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      500,
    );
  }
});

provenanceRouter.get("/syllabus/:subject", async (c) => {
  const subject = c.req.param("subject");
  const subnation = c.req.query("subnation") ?? "ie";
  const qualification = c.req.query("qualification") ?? "leaving_certificate";
  if (isPublicReadonlyMode()) {
    const snap = getPublicProvenanceSyllabus(subject);
    if (snap) return c.json(snap);
  }
  try {
    const data = await runHitlBridge([
      "provenance-syllabus",
      "--subject",
      subject,
      "--subnation",
      subnation,
      "--qualification",
      qualification,
    ]);
    return c.json(data);
  } catch (err) {
    return c.json(
      { ok: false, error: err instanceof Error ? err.message : String(err) },
      400,
    );
  }
});
