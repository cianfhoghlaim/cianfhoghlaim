import { Hono } from "hono";
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROUTE_DIR = fileURLToPath(new URL(".", import.meta.url));
const REPO_ROOT = resolve(ROUTE_DIR, "../../../../..");
const BRIDGE_SCRIPT = resolve(ROUTE_DIR, "_ipad_exams_bridge.py");
const VENV_PYTHON = resolve(REPO_ROOT, ".venv/bin/python");

function runIpadExamsBridge(
  args: string[],
  stdinPayload?: Record<string, unknown>,
): Promise<{ stdout: string; stderr: string; exitCode: number }> {
  return new Promise((resolvePromise, rejectPromise) => {
    const cmd = existsSync(VENV_PYTHON) ? VENV_PYTHON : "uv";
    const cmdArgs = existsSync(VENV_PYTHON)
      ? [BRIDGE_SCRIPT, ...args]
      : ["run", "--quiet", "python", BRIDGE_SCRIPT, ...args];
    const child = spawn(cmd, cmdArgs, {
      cwd: REPO_ROOT,
      env: process.env,
      stdio: ["pipe", "pipe", "pipe"],
    });
    const outChunks: Buffer[] = [];
    const errChunks: Buffer[] = [];

    child.stdout.on("data", (d: Buffer) => outChunks.push(d));
    child.stderr.on("data", (d: Buffer) => errChunks.push(d));
    child.on("error", (err) => rejectPromise(err));
    child.on("close", (code) => {
      resolvePromise({
        stdout: Buffer.concat(outChunks).toString("utf-8"),
        stderr: Buffer.concat(errChunks).toString("utf-8"),
        exitCode: code ?? 1,
      });
    });

    if (stdinPayload !== undefined) {
      child.stdin.write(JSON.stringify(stdinPayload));
    }
    child.stdin.end();
  });
}

export const ipadExamsRouter = new Hono()
  .get("/connection-zone", async (c) => {
    const res = await runIpadExamsBridge(["connection-zone"]);
    if (res.exitCode !== 0) {
      return c.json({ ok: false, error: res.stderr.trim() || "zone_probe_failed" }, 500);
    }
    return c.json(JSON.parse(res.stdout));
  })
  .get("/catalog", async (c) => {
    const subject = c.req.query("subject") ?? "";
    const language = c.req.query("language") ?? "";
    const year = c.req.query("year") ?? "";
    const res = await runIpadExamsBridge([
      "catalog",
      "--subject",
      subject,
      "--language",
      language,
      "--year",
      year,
    ]);
    if (res.exitCode !== 0) {
      return c.json({ ok: false, error: res.stderr.trim() || "catalog_failed" }, 500);
    }
    return c.json(JSON.parse(res.stdout));
  })
  .post("/complete", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
    const res = await runIpadExamsBridge(["complete"], body);
    if (res.exitCode !== 0) {
      return c.json({ ok: false, error: res.stderr.trim() || res.stdout.trim() || "complete_failed" }, 400);
    }
    return c.json(JSON.parse(res.stdout));
  })
  .post("/sync-and-extract", async (c) => {
    const res = await runIpadExamsBridge(["sync-and-extract"]);
    if (res.exitCode !== 0) {
      return c.json({ ok: false, error: res.stderr.trim() || "sync_failed" }, 500);
    }
    return c.json(JSON.parse(res.stdout));
  });
