import { Hono } from "hono";
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROUTE_DIR = fileURLToPath(new URL(".", import.meta.url));
const REPO_ROOT = resolve(ROUTE_DIR, "../../../../..");
const BRIDGE_SCRIPT = resolve(ROUTE_DIR, "_render_bridge.py");
const VENV_PYTHON = resolve(REPO_ROOT, ".venv/bin/python");

function runRenderBridge(
  args: string[],
  stdinPayload?: Record<string, unknown>,
): Promise<{ stdout: Buffer; stderr: string; exitCode: number }> {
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
        stdout: Buffer.concat(outChunks),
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

function errorStatusFromExit(exitCode: number): 400 | 403 | 404 | 500 {
  if (exitCode === 3) return 403;
  if (exitCode === 4) return 404;
  if (exitCode === 1) return 400;
  return 500;
}

export const renderRouter = new Hono()
  .get("/page", async (c) => {
    const path = c.req.query("path") ?? "";
    const page = c.req.query("page") ?? "1";
    const dpi = c.req.query("dpi") ?? "150";
    const maxWidth = c.req.query("max_width") ?? "1400";
    if (!path) {
      return c.json({ ok: false, error: "path query parameter required" }, 400);
    }
    const res = await runRenderBridge([
      "page",
      "--path",
      path,
      "--page",
      page,
      "--dpi",
      dpi,
      "--max-width",
      maxWidth,
    ]);
    if (res.exitCode !== 0) {
      return c.json(
        { ok: false, error: res.stderr.trim() || "render_failed" },
        errorStatusFromExit(res.exitCode),
      );
    }
    return new Response(new Uint8Array(res.stdout), {
      status: 200,
      headers: {
        "Content-Type": "image/png",
        "Cache-Control": "private, max-age=3600",
      },
    });
  })

  .get("/crop", async (c) => {
    const path = c.req.query("path") ?? "";
    const page = c.req.query("page") ?? "1";
    const bbox = c.req.query("bbox") ?? "0,0,1,1";
    const dpi = c.req.query("dpi") ?? "220";
    if (!path) {
      return c.json({ ok: false, error: "path query parameter required" }, 400);
    }
    const res = await runRenderBridge([
      "crop",
      "--path",
      path,
      "--page",
      page,
      "--bbox",
      bbox,
      "--dpi",
      dpi,
    ]);
    if (res.exitCode !== 0) {
      return c.json(
        { ok: false, error: res.stderr.trim() || "crop_failed" },
        errorStatusFromExit(res.exitCode),
      );
    }
    return new Response(new Uint8Array(res.stdout), {
      status: 200,
      headers: {
        "Content-Type": "image/png",
        "Cache-Control": "private, max-age=3600",
      },
    });
  })

  .get("/meta", async (c) => {
    const path = c.req.query("path") ?? "";
    const page = c.req.query("page") ?? "0";
    if (!path) {
      return c.json({ ok: false, error: "path query parameter required" }, 400);
    }
    const res = await runRenderBridge(["meta", "--path", path, "--page", page]);
    if (res.exitCode !== 0) {
      return c.json(
        { ok: false, error: res.stderr.trim() || "meta_failed" },
        errorStatusFromExit(res.exitCode),
      );
    }
    return c.json(JSON.parse(res.stdout.toString("utf-8")));
  })

  .post("/diff", async (c) => {
    try {
      const body = (await c.req.json()) as Record<string, unknown>;
      const res = await runRenderBridge(["diff"], body);
      if (res.exitCode !== 0) {
        return c.json({ ok: false, error: res.stderr.trim() || "diff_failed" }, 400);
      }
      return c.json(JSON.parse(res.stdout.toString("utf-8")));
    } catch (err) {
      return c.json(
        { ok: false, error: err instanceof Error ? err.message : String(err) },
        400,
      );
    }
  });
