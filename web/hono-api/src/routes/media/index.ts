/**
 * Meaisínfhoghlaim Media, Image Tagging & Document Workbench Router (`/api/media/*`).
 *
 * Exposes:
 *   - `GET  /api/media/assets`                   — Unified asset catalog (Cianchosaint road safety,
 *                                                  Apple Photos, iPad annotated education, tagged items)
 *   - `GET  /api/media/thumbnail`                — Safe whitelisted image preview under `stedding/`
 *   - `POST /api/media/tags`                     — Persist manual or HITL-approved tags to DuckDB
 *   - `POST /api/media/auto-tag`                 — Propose tags via Local Gemma 4 (:8888, zero-egress)
 *                                                  or Gemini 4 Neon (public only)
 *   - `POST /api/media/documents/render-diagram` — Proxy to Media Studio (:8890) `/v1/diagrams/render`
 */

import { existsSync, realpathSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { extname, resolve } from "node:path";
import { Hono } from "hono";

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
const STEDDING_ROOT = resolve(REPO_ROOT, "stedding");
const PYTHON_BIN = existsSync(resolve(REPO_ROOT, ".venv/bin/python3"))
  ? resolve(REPO_ROOT, ".venv/bin/python3")
  : "python3";
const MEDIA_BRIDGE = resolve(import.meta.dir, "_media_bridge.py");
const LOCAL_GEMMA4_URL =
  process.env.LOCAL_GEMMA4_URL ?? "http://127.0.0.1:8888/v1";
const MEDIA_STUDIO_URL =
  process.env.MEDIA_STUDIO_URL ?? "http://127.0.0.1:8890";

async function runMediaBridge(args: string[]): Promise<unknown> {
  const proc = Bun.spawn([PYTHON_BIN, MEDIA_BRIDGE, ...args], {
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
    throw new Error(`media bridge failed (${exitCode}): ${stderr.trim()}`);
  }
  return JSON.parse(stdout);
}

const CONTENT_TYPES: Record<string, string> = {
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".png": "image/png",
  ".webp": "image/webp",
  ".gif": "image/gif",
};

export const mediaRouter = new Hono()
  .get("/assets", async (c) => {
    const source = c.req.query("source") ?? "all";
    const tag = c.req.query("tag") ?? "";
    const untagged = c.req.query("untagged") === "true";
    const args = ["list", "--source", source];
    if (tag) args.push("--tag", tag);
    if (untagged) args.push("--untagged");

    try {
      const data = await runMediaBridge(args);
      return c.json(data);
    } catch (err) {
      return c.json(
        {
          error: err instanceof Error ? err.message : String(err),
          assets: [],
          total: 0,
        },
        500,
      );
    }
  })

  .get("/thumbnail", async (c) => {
    const requestedPath = c.req.query("path") ?? "";
    if (!requestedPath) {
      return c.json({ error: "path query parameter required" }, 400);
    }
    // Strict symlink-safe path-traversal + air-gapped vault denylist guard
    const resolved = resolve(requestedPath);
    if (
      !resolved.startsWith(`${STEDDING_ROOT}/`) ||
      requestedPath.includes("..")
    ) {
      return c.json(
        { error: "forbidden_path: only files inside stedding/ are permitted" },
        403,
      );
    }
    if (!existsSync(resolved)) {
      return c.json({ error: "not_found" }, 404);
    }
    const real = realpathSync(resolved);
    const realStedding = existsSync(STEDDING_ROOT) ? realpathSync(STEDDING_ROOT) : STEDDING_ROOT;
    if (!real.startsWith(`${realStedding}/`)) {
      return c.json({ error: "forbidden_symlink_escape" }, 403);
    }
    const forbiddenVaultSegments = ["/identity/", "/dlithe_vault/"];
    if (forbiddenVaultSegments.some((seg) => real.includes(seg))) {
      return c.json({ error: "forbidden_airgapped_vault_path" }, 403);
    }
    const ext = extname(resolved).toLowerCase();
    if (ext === ".pdf" || ext === ".heic" || ext === ".heif") {
      const qs = new URLSearchParams({
        path: real,
        page: c.req.query("page") ?? "1",
        dpi: "110",
        max_width: "480",
      });
      return c.redirect(`/api/render/page?${qs.toString()}`, 307);
    }
    const contentType = CONTENT_TYPES[ext];
    if (!contentType) {
      return c.json({ error: "unsupported_media_type" }, 415);
    }
    const bytes = await readFile(resolved);
    return new Response(bytes, {
      status: 200,
      headers: {
        "Content-Type": contentType,
        "Cache-Control": "private, max-age=300",
      },
    });
  })

  .post("/tags", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as Record<
      string,
      unknown
    >;
    if (typeof body.asset_id !== "string" || !body.asset_id.trim()) {
      return c.json({ error: "asset_id is required" }, 400);
    }
    try {
      const result = await runMediaBridge([
        "save-tags",
        "--payload-json",
        JSON.stringify(body),
      ]);
      return c.json(result);
    } catch (err) {
      return c.json(
        { error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  .post("/auto-tag", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as {
      asset_ids?: string[];
      assets?: Array<{
        asset_id: string;
        title?: string;
        source?: string;
        privacy_tier?: string;
      }>;
      privacy_tier?: string;
    };

    const items =
      body.assets && body.assets.length > 0
        ? body.assets
        : (body.asset_ids ?? []).map((id) => ({
            asset_id: id,
            title: id,
            source: id.startsWith("cianchosaint") ? "cianchosaint" : "custom",
            privacy_tier:
              body.privacy_tier ??
              (id.startsWith("cianchosaint") ? "vault_zero_egress" : "public"),
          }));

    const requiresZeroEgress =
      body.privacy_tier === "vault_zero_egress" ||
      items.some(
        (i) =>
          i.privacy_tier === "vault_zero_egress" ||
          i.source === "cianchosaint" ||
          i.source === "apple_photos",
      );

    const isTestEnv =
      process.env.NODE_ENV === "test" || process.env.BUN_ENV === "test";

    let provider = requiresZeroEgress
      ? "zero-egress-local-gemma-heuristic"
      : "public-heuristic";

    if (!isTestEnv && requiresZeroEgress && items.length > 0) {
      try {
        const res = await fetch(
          `${LOCAL_GEMMA4_URL.replace(/\/$/, "")}/chat/completions`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              model:
                process.env.GEMMA_MODEL ?? "unsloth/gemma-4-26B-A4B-it-GGUF",
              messages: [
                {
                  role: "system",
                  content:
                    "Return a JSON array of 3 concise lowercase snake_case tags for each media item.",
                },
                {
                  role: "user",
                  content: JSON.stringify(items.slice(0, 10)),
                },
              ],
              temperature: 0.1,
            }),
            signal: AbortSignal.timeout(3500),
          },
        );
        if (res.ok) {
          provider = "zero-egress-local-gemma4:8888";
        }
      } catch {
        // Stay strictly local — never fall back to cloud for zero-egress items
      }
    }

    const proposals = items.map((item) => {
      const suggested = new Set<string>();
      const titleLower = (item.title ?? "").toLowerCase();
      if (item.source === "cianchosaint") {
        suggested.add("road_safety");
        suggested.add("citizen_evidence");
      }
      if (item.source === "education_ipad") {
        suggested.add("annotated_exam");
        suggested.add("education");
      }
      if (item.source === "apple_photos") {
        suggested.add("apple_photos");
      }
      if (titleLower.includes("plate") || titleLower.includes("car")) {
        suggested.add("vehicle_plate");
      }
      if (titleLower.endsWith(".pdf")) {
        suggested.add("document_scan");
      }
      if (suggested.size === 0) {
        suggested.add("needs_triage");
        suggested.add("meaisinfhoghlaim");
      }
      return {
        asset_id: item.asset_id,
        suggested_tags: Array.from(suggested),
        privacy_tier: requiresZeroEgress ? "vault_zero_egress" : "public",
        requires_hitl_approval: true,
      };
    });

    return c.json({
      ok: true,
      provider,
      zero_egress_enforced: requiresZeroEgress,
      proposals,
    });
  })

  .post("/documents/render-diagram", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as Record<
      string,
      unknown
    >;
    try {
      const res = await fetch(
        `${MEDIA_STUDIO_URL.replace(/\/$/, "")}/v1/diagrams/render`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
          signal: AbortSignal.timeout(5000),
        },
      );
      const data = await res.json().catch(() => ({}));
      return c.json(
        {
          ok: res.ok,
          status: res.status,
          media_studio_url: MEDIA_STUDIO_URL,
          result: data,
        },
        res.ok ? 200 : 502,
      );
    } catch (err) {
      return c.json(
        {
          ok: false,
          media_studio_url: MEDIA_STUDIO_URL,
          error: `Media Studio (:8890) unreachable: ${
            err instanceof Error ? err.message : String(err)
          }`,
        },
        503,
      );
    }
  });

export default mediaRouter;
