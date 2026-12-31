/**
 * Sruth Integration Router (`/api/sruth/*`).
 *
 * Connects `cianfhoghlaim-nua` to:
 *   - `sruth/cianchosaint`: Zero-Egress road safety DuckDB + statutory investigation chain
 *   - `sruth/tuatha`: Rust API (`/api/zones`, `/api/languages`, `/api/clans`), SpacetimeDB & Media Studio
 */

import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { Hono } from "hono";
import {
  blockInPublicReadonlyMode,
  isPublicReadonlyMode,
  requireAdminInProduction,
} from "../../middleware";
import {
  getPublicCianchosaintElectionsAtlas,
  getPublicCianchosaintPolicingPdfs,
  getPublicCianchosaintPolitics,
  getPublicCianchosaintProvenance,
  getPublicDeepResearchContext,
  getPublicTuathaHistoricalAtlas,
  simulatePublicCianchosaintElection,
} from "../../services/public-snapshot";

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
const SRUTH_BRIDGE = resolve(import.meta.dir, "_sruth_bridge.py");

const TUATHA_API_URL = (
  process.env.TUATHA_API_URL ?? "http://127.0.0.1:8088"
).replace(/\/$/, "");
const SPACETIMEDB_HTTP_URL = (
  process.env.SPACETIMEDB_HTTP_URL ?? "http://127.0.0.1:3000"
).replace(/\/$/, "");
const MEDIA_STUDIO_URL = (
  process.env.MEDIA_STUDIO_URL ?? "http://127.0.0.1:8890"
).replace(/\/$/, "");

async function runSruthBridge(args: string[]): Promise<unknown> {
  const proc = Bun.spawn([PYTHON_BIN, SRUTH_BRIDGE, ...args], {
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
    throw new Error(`sruth bridge failed (${exitCode}): ${stderr.trim()}`);
  }
  return JSON.parse(stdout);
}

async function fetchOptionalJson(
  url: string,
  skipProbe: boolean,
): Promise<{ ok: boolean; data: unknown }> {
  if (skipProbe) return { ok: false, data: null };
  try {
    const res = await fetch(url, { signal: AbortSignal.timeout(450) });
    if (!res.ok) return { ok: false, data: null };
    const data = await res.json().catch(() => null);
    return { ok: true, data };
  } catch {
    return { ok: false, data: null };
  }
}

export const sruthRouter = new Hono()
  // Zone A (ClearanceScope.PUBLIC): Open-source political & statutory policing OSINT
  .get("/cianchosaint/public-politics", async (c) => {
    if (isPublicReadonlyMode()) {
      const snap = getPublicCianchosaintPolitics();
      if (snap) return c.json(snap);
    }
    try {
      const data = await runSruthBridge(["cianchosaint-public-politics"]);
      return c.json(data);
    } catch (err) {
      return c.json(
        { ok: false, error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  .get("/cianchosaint/provenance/:subnation", async (c) => {
    const subnation = c.req.param("subnation");
    if (isPublicReadonlyMode()) {
      const snap = getPublicCianchosaintProvenance(subnation);
      if (snap) return c.json(snap);
    }
    try {
      const data = await runSruthBridge([
        "cianchosaint-provenance",
        "--subnation",
        subnation,
      ]);
      return c.json(data);
    } catch (err) {
      return c.json(
        { ok: false, error: err instanceof Error ? err.message : String(err) },
        400,
      );
    }
  })

  // Zone B (vault_zero_egress): Hard-blocked in PUBLIC_READONLY_MODE & admin-gated in prod
  .get(
    "/cianchosaint/overview",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      try {
        const data = await runSruthBridge(["cianchosaint-overview"]);
        return c.json(data);
      } catch (err) {
        return c.json(
          {
            privacy_tier: "vault_zero_egress",
            error: err instanceof Error ? err.message : String(err),
            table_counts: {},
            recent_incidents: [],
          },
          500,
        );
      }
    },
  )

  .post(
    "/cianchosaint/classify-offence",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as {
      description?: string;
      jurisdiction?: string;
    };
    if (!body.description || !body.description.trim()) {
      return c.json({ error: "description is required" }, 400);
    }
    try {
      const data = await runSruthBridge([
        "classify-offence",
        "--payload-json",
        JSON.stringify(body),
      ]);
      return c.json(data);
    } catch (err) {
      return c.json(
        { error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  // Zone B: Standalone Photo/Plate/Civic-Defect HITL Workbench & All-Ulster Geospatial APIs
  .get(
    "/cianchosaint/photos",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const q = c.req.query();
      const params = {
        city: q.city || undefined,
        corridor: q.corridor || undefined,
        optical_only: q.optical_only === "true",
        has_plate_only: q.has_plate_only === "true",
        review_status: q.review_status || undefined,
        tag: q.tag || undefined,
        search: q.search || undefined,
        limit: Number(q.limit || 60),
        offset: Number(q.offset || 0),
      };
      try {
        const data = await runSruthBridge([
          "cianchosaint-photos",
          "--params-json",
          JSON.stringify(params),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/cianchosaint/photos/analyze",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      if (!body.media_id) {
        return c.json({ error: "media_id is required" }, 400);
      }
      try {
        const data = await runSruthBridge([
          "cianchosaint-photo-analyze",
          "--payload-json",
          JSON.stringify(body),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/cianchosaint/photos/annotate",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      if (!body.media_id) {
        return c.json({ error: "media_id is required" }, 400);
      }
      try {
        const data = await runSruthBridge([
          "cianchosaint-photo-annotate",
          "--payload-json",
          JSON.stringify(body),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/cianchosaint/civic-report/draft",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      if (!body.media_id) {
        return c.json({ error: "media_id is required" }, 400);
      }
      try {
        const data = await runSruthBridge([
          "cianchosaint-civic-draft",
          "--payload-json",
          JSON.stringify(body),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/cianchosaint/ulster-geospatial",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const q = c.req.query();
      const params = {
        corridor_id: q.corridor_id || "a21_bangor_road_conlig",
        buffer_m: Number(q.buffer_m || 2000),
        dusk_window_only: q.dusk_window_only === "true",
      };
      try {
        const data = await runSruthBridge([
          "cianchosaint-ulster-geo",
          "--params-json",
          JSON.stringify(params),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/cianchosaint/policing-pdfs",
    async (c) => {
      if (isPublicReadonlyMode()) {
        const snap = getPublicCianchosaintPolicingPdfs();
        if (snap) return c.json(snap);
        return c.json({ ok: false, error: "public_snapshot_unavailable" }, 503);
      }
      try {
        const data = await runSruthBridge(["cianchosaint-policing-pdfs"]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  // Zone A (PUBLIC): 2027-2029 Electoral & Census Statistical-Geography Atlas + STV/FPTP Simulator
  .get("/cianchosaint/elections-atlas", async (c) => {
    const contest_id = c.req.query("contest") || "ni_2027";
    if (isPublicReadonlyMode()) {
      const snap = getPublicCianchosaintElectionsAtlas(contest_id);
      if (snap) return c.json(snap);
      return c.json({ ok: false, error: "public_snapshot_unavailable" }, 503);
    }
    try {
      const data = await runSruthBridge([
        "cianchosaint-elections-atlas",
        "--params-json",
        JSON.stringify({ contest_id }),
      ]);
      return c.json(data);
    } catch (err) {
      return c.json(
        { error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  .post("/cianchosaint/elections-simulate", async (c) => {
    const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
    if (isPublicReadonlyMode()) {
      const sim = simulatePublicCianchosaintElection(body);
      if (sim) return c.json(sim);
      return c.json({ ok: false, error: "public_snapshot_unavailable" }, 503);
    }
    try {
      const data = await runSruthBridge([
        "cianchosaint-elections-simulate",
        "--payload-json",
        JSON.stringify(body),
      ]);
      return c.json(data);
    } catch (err) {
      return c.json(
        { error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  // Zone A (PUBLIC): Unified Public Gemini Deep Research Context Shelf
  .get("/deep-research/public", async (c) => {
    const domain = c.req.query("domain") || "all";
    if (isPublicReadonlyMode()) {
      const snap = getPublicDeepResearchContext(domain);
      if (snap) return c.json(snap);
      return c.json({ ok: false, error: "public_snapshot_unavailable" }, 503);
    }
    try {
      const data = await runSruthBridge([
        "deep-research-public",
        "--params-json",
        JSON.stringify({ domain }),
      ]);
      return c.json(data);
    } catch (err) {
      return c.json(
        { error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  // Zone B (PRIVATE_VAULT): Ciandlithe Legal, Email-Chronology & Disability Case-Study Workbench
  .get(
    "/ciandlithe/cases",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      try {
        const data = await runSruthBridge(["ciandlithe-cases"]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/ciandlithe/case-detail",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const q = c.req.query();
      try {
        const data = await runSruthBridge([
          "ciandlithe-case-detail",
          "--params-json",
          JSON.stringify({
            case_id: q.case_id || "uog_dean_of_students_and_mgo",
            modality: q.modality || undefined,
            sub_folder: q.sub_folder || undefined,
            search: q.search || undefined,
          }),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/annotate",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      if (!body.case_id || !body.artifact_id) {
        return c.json({ error: "case_id and artifact_id are required" }, 400);
      }
      try {
        const data = await runSruthBridge([
          "ciandlithe-annotate",
          "--payload-json",
          JSON.stringify(body),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/analyze-local",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      if (!body.case_id || !body.artifact_id) {
        return c.json({ error: "case_id and artifact_id are required" }, 400);
      }
      try {
        const data = await runSruthBridge([
          "ciandlithe-analyze-local",
          "--payload-json",
          JSON.stringify(body),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/export-schedule",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      if (!body.case_id) {
        return c.json({ error: "case_id is required" }, 400);
      }
      try {
        const data = await runSruthBridge([
          "ciandlithe-export-schedule",
          "--payload-json",
          JSON.stringify(body),
        ]);
        return c.json(data);
      } catch (err) {
        return c.json(
          { error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/ciandlithe/artifacts",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const q = c.req.query();
      const case_id = (q.case_id || "").trim();
      if (!case_id) {
        return c.json({ ok: false, error: "case_id is required" }, 400);
      }
      const cursor = (q.cursor || "").trim();
      const rawLimit = Number.parseInt(q.limit || "50", 10);
      const limit = Number.isFinite(rawLimit)
        ? Math.min(Math.max(rawLimit, 1), 200)
        : 50;
      try {
        const data = (await runSruthBridge([
          "ciandlithe-artifacts",
          "--params-json",
          JSON.stringify({
            case_id,
            cursor: cursor || undefined,
            limit,
            modality: q.modality || undefined,
            sub_folder: q.sub_folder || undefined,
            search: q.search || undefined,
          }),
        ])) as { ok?: boolean; error?: string } & Record<string, unknown>;

        if (data.ok === false) {
          const status = data.error === "vault_db_unavailable" ? 503 : 400;
          return c.json(data, status);
        }
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/export-order24",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      const case_id = typeof body.case_id === "string" ? body.case_id.trim() : "";
      if (!case_id) {
        return c.json({ ok: false, error: "case_id is required" }, 400);
      }
      try {
        const data = (await runSruthBridge([
          "ciandlithe-export-order24",
          "--payload-json",
          JSON.stringify({
            case_id,
            bates_prefix: body.bates_prefix,
            include_part2_descriptions:
              body.include_part2_descriptions ?? body.include_part_ii_privileged,
            out_dir: body.out_dir,
          }),
        ])) as { ok?: boolean; error?: string } & Record<string, unknown>;

        if (data.ok === false) {
          const status = data.error === "vault_db_unavailable" ? 503 : 400;
          return c.json(data, status);
        }
        return c.json(data, 200);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/export-criminal-pack",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      const case_id = typeof body.case_id === "string" ? body.case_id.trim() : "";
      if (!case_id) {
        return c.json({ ok: false, error: "case_id is required" }, 400);
      }
      try {
        const data = (await runSruthBridge([
          "ciandlithe-export-criminal-pack",
          "--payload-json",
          JSON.stringify({
            case_id,
            target_agency: body.target_agency,
            out_dir: body.out_dir,
          }),
        ])) as { ok?: boolean; error?: string } & Record<string, unknown>;

        if (data.ok === false) {
          const status = data.error === "vault_db_unavailable" ? 503 : 400;
          return c.json(data, status);
        }
        return c.json(data, 200);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/ciandlithe/portfolio",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      try {
        const data = (await runSruthBridge([
          "ciandlithe-portfolio",
          "--params-json",
          JSON.stringify({}),
        ])) as { ok?: boolean; error?: string } & Record<string, unknown>;
        if (data.ok === false) {
          const status = data.error === "vault_db_unavailable" ? 503 : 400;
          return c.json(data, status);
        }
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/ciandlithe/schema-overview",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const skipProbe =
        c.req.query("probe") === "false" ||
        process.env.NODE_ENV === "test" ||
        process.env.BUN_ENV === "test";
      try {
        const data = (await runSruthBridge([
          "ciandlithe-schema-overview",
          "--params-json",
          JSON.stringify({ skip_probe: skipProbe }),
        ])) as { ok?: boolean } & Record<string, unknown>;
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/case-projections",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      try {
        const data = (await runSruthBridge([
          "ciandlithe-case-projections",
          "--payload-json",
          JSON.stringify(body),
        ])) as { ok?: boolean } & Record<string, unknown>;
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/ciandlithe/email-discovery-stats",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const case_id = c.req.query("case_id") || "";
      try {
        const data = (await runSruthBridge([
          "ciandlithe-email-discovery-stats",
          "--params-json",
          JSON.stringify({ case_id }),
        ])) as { ok?: boolean } & Record<string, unknown>;
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/ciandlithe/control-pane",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const skip_probe = c.req.query("skip_probe") === "true";
      try {
        const data = (await runSruthBridge([
          "ciandlithe-control-pane",
          "--params-json",
          JSON.stringify({ skip_probe }),
        ])) as { ok?: boolean } & Record<string, unknown>;
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/run-stage",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      try {
        const data = (await runSruthBridge([
          "ciandlithe-run-stage",
          "--payload-json",
          JSON.stringify(body),
        ])) as { ok?: boolean } & Record<string, unknown>;
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .get(
    "/ciandlithe/visualiser",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const case_id = c.req.query("case_id") || "";
      const umbrella_group = c.req.query("umbrella_group") || "";
      try {
        const data = (await runSruthBridge([
          "ciandlithe-visualiser",
          "--params-json",
          JSON.stringify({ case_id, umbrella_group }),
        ])) as { ok?: boolean } & Record<string, unknown>;
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  .post(
    "/ciandlithe/duck-triad-query",
    blockInPublicReadonlyMode,
    requireAdminInProduction,
    async (c) => {
      const body = (await c.req.json().catch(() => ({}))) as Record<string, unknown>;
      try {
        const data = (await runSruthBridge([
          "ciandlithe-duck-triad-query",
          "--payload-json",
          JSON.stringify(body),
        ])) as { ok?: boolean } & Record<string, unknown>;
        return c.json(data);
      } catch (err) {
        return c.json(
          { ok: false, error: err instanceof Error ? err.message : String(err) },
          500,
        );
      }
    },
  )

  // Túatha (PUBLIC CC-BY-SA-4.0): Dual-World Modern Syllabus <-> Historical Éire Atlas
  .get("/tuatha/historical-atlas", async (c) => {
    const era_id = c.req.query("era") || "era_2_early_medieval_tuatha";
    const world_mode = c.req.query("world_mode") || "dual";
    if (isPublicReadonlyMode()) {
      const snap = getPublicTuathaHistoricalAtlas(era_id, world_mode);
      if (snap) return c.json(snap);
      return c.json({ ok: false, error: "public_snapshot_unavailable" }, 503);
    }
    try {
      const data = await runSruthBridge([
        "tuatha-historical-atlas",
        "--params-json",
        JSON.stringify({ era_id, world_mode }),
      ]);
      return c.json(data);
    } catch (err) {
      return c.json(
        { error: err instanceof Error ? err.message : String(err) },
        500,
      );
    }
  })

  .get("/tuatha/overview", async (c) => {
    const skipProbe =
      process.env.NODE_ENV === "test" ||
      process.env.BUN_ENV === "test" ||
      c.req.query("probe") === "false";

    const [health, zones, languages, clans, spacetime, mediaStudio] =
      await Promise.all([
        fetchOptionalJson(`${TUATHA_API_URL}/health`, skipProbe),
        fetchOptionalJson(`${TUATHA_API_URL}/api/zones`, skipProbe),
        fetchOptionalJson(`${TUATHA_API_URL}/api/languages`, skipProbe),
        fetchOptionalJson(`${TUATHA_API_URL}/api/clans`, skipProbe),
        fetchOptionalJson(`${SPACETIMEDB_HTTP_URL}/v1/ping`, skipProbe),
        fetchOptionalJson(`${MEDIA_STUDIO_URL}/health`, skipProbe),
      ]);

    return c.json({
      tuatha_api_url: TUATHA_API_URL,
      tuatha_api_up: health.ok,
      spacetimedb_url: SPACETIMEDB_HTTP_URL,
      spacetimedb_up: spacetime.ok,
      media_studio_url: MEDIA_STUDIO_URL,
      media_studio_up: mediaStudio.ok,
      zones: zones.data,
      languages: languages.data,
      clans: clans.data,
      timestamp: new Date().toISOString(),
    });
  })

  // Ciancheiltis (PUBLIC Zone A): Entire British Isles 8-Vernacular Corpus, Seanchló HTR & Dialect TTS
  .get("/ciancheiltis/overview", async (c) => {
    if (!isPublicReadonlyMode()) {
      try {
        const proc = Bun.spawn(
          [
            PYTHON_BIN,
            "-c",
            "import json; from observability.ciancheiltis_service import get_ciancheiltis_overview; print(json.dumps(get_ciancheiltis_overview()))",
          ],
          { cwd: REPO_ROOT, stdout: "pipe", stderr: "pipe" },
        );
        const [stdout, exitCode] = await Promise.all([
          new Response(proc.stdout).text(),
          proc.exited,
        ]);
        if (exitCode === 0 && stdout.trim()) {
          return c.json(JSON.parse(stdout));
        }
      } catch {
        // Fall through to native TS response
      }
    }
    return c.json({
      ok: true,
      scope: "entire_british_isles_and_celtic_continuum",
      vernacular_count: 8,
      live_counts: {
        duchas_htr_images: 12,
        hitl_heritage_approvals: 3,
        tuatha_historical_polities: 17,
        tuatha_primary_sources: 22,
      },
      vernaculars: [
        { code: "ga", name: "Gaeilge (Irish)", branch: "Goidelic", regions: "ROI & NI (Munster · Connacht · Ulster)", dlt_sources: ["gaois.py", "duchas.py", "duchas_images.py", "logainm.py", "tearma.py", "ainm.py", "canuint.py", "ud_parse.py"], tts_asr: ["mms-tts-gle", "aba-tts", "Chatterbox", "wav2vec2-irish"], toponym_cognates: { settlement: "Baile", fort: "Dún", church: "Cill", hill: "Cnoc / Sliabh" } },
        { code: "gd", name: "Gàidhlig (Scottish Gaelic)", branch: "Goidelic", regions: "Scotland (Highlands, Islands & GME)", dlt_sources: ["clarin.py", "gaelic_corpus_search.py", "universal_dependencies.py"], tts_asr: ["Gaelic TTS", "Gemini Live"], toponym_cognates: { settlement: "Baile", fort: "Dùn", church: "Cille", hill: "Cnoc / Beinn" } },
        { code: "cy", name: "Cymraeg (Welsh)", branch: "Brittonic", regions: "Wales (Y Fro Gymraeg & AoLEs)", dlt_sources: ["clarin.py", "universal_dependencies.py", "wikipedia_teanga.py"], tts_asr: ["Welsh Neural TTS", "Gemini Live"], toponym_cognates: { settlement: "Tre(f)", fort: "Din(as) / Caer", church: "Llan", hill: "Bryn / Mynydd" } },
        { code: "gv", name: "Gaelg (Manx)", branch: "Goidelic", regions: "Isle of Man (Bunscoill Ghaelgagh)", dlt_sources: ["wikipedia_teanga.py", "universal_dependencies.py"], tts_asr: ["Manx Acoustic Bridge"], toponym_cognates: { settlement: "Balley", fort: "Doon", church: "Keeill", hill: "Cronk / Slieau" } },
        { code: "kw", name: "Kernewek (Cornish)", branch: "Brittonic", regions: "Cornwall / SW England (SWF)", dlt_sources: ["wikipedia_teanga.py", "celtic_mythology.py"], tts_asr: ["Brittonic Phoneme Bridge"], toponym_cognates: { settlement: "Tre", fort: "Dinas / Ker", church: "Lann / Eglos", hill: "Bre / Menydh" } },
        { code: "sco", name: "Ulster-Scots & Scots", branch: "Insular Germanic", regions: "NI, East Donegal & Lowland Scotland", dlt_sources: ["clarin.py", "heritage.py", "hidden_heritages.py"], tts_asr: ["Insular Scots Prosody"], toponym_cognates: { settlement: "Toon / Bally-", fort: "Peel / Dun", church: "Kirk", hill: "Brae / Ben" } },
        { code: "nrf", name: "Jèrriais & Guernésiais", branch: "Insular Norman", regions: "Jersey & Guernsey (Channel Islands)", dlt_sources: ["heritage.py", "wikipedia_teanga.py"], tts_asr: ["Norman-French Phonetics"], toponym_cognates: { settlement: "Ville", fort: "Chastel", church: "Églyise", hill: "Mont / Hougue" } },
        { code: "br", name: "Brezhoneg (Breton)", branch: "Brittonic Continuum", regions: "Brittany (Cross-Channel Anchor)", dlt_sources: ["clarin.py", "universal_dependencies.py"], tts_asr: ["Brittonic Cross-Walk"], toponym_cognates: { settlement: "Kêr / Tre", fort: "Din / Ker", church: "Lan", hill: "Menez / Bre" } },
      ],
      htr_samples: [
        { id: "duchas-cbes-001", collection: "Dúchas Schools' Collection (1937–39)", county: "Corcaigh / Uí Liatháin", dialect: "Munster", diplomatic_seanchlo: "Ḃí fear fadó ina ċónaí láimh le Baile Áṫa Cliaṫ ⁊ ġluais sé soir cois farraige.", caighdean: "Bhí fear fadó ina chónaí láimh le Baile Átha Cliath agus ghluais sé soir cois farraige.", english_gloss: "Long ago a man lived near Dublin and travelled east along the sea.", atu_motif: "ATU 300 / Seanchas", cer_status: "pending_track2" },
        { id: "duchas-cbes-002", collection: "Dúchas Schools' Collection (1937–39)", county: "Dún na nGall", dialect: "Ulster", diplomatic_seanchlo: "D'ḟág siad an t-oileán roimh ḃreacaḋ an lae ⁊ ṫáinig siad i dtír ag an ċalaḋ.", caighdean: "D'fhág siad an t-oileán roimh bhreacadh an lae agus tháinig siad i dtír ag an chaladh.", english_gloss: "They left the island before daybreak and came ashore at the landing-place.", atu_motif: "ATU 675 / Maritime Lore", cer_status: "pending_track2" },
      ],
    });
  })

  // Cianchosaint (PUBLIC Zone A): HMGCC Co-Creation Counterfeit Phone Hardware Anomaly Case Study
  .get("/cianchosaint/hmgcc-case-study", (c) => {
    return c.json({
      ok: true,
      clearance_scope: "PUBLIC",
      title: "HMGCC Co-Creation Challenge — Counterfeit Phone Hardware Anomaly Detection",
      source_pipeline: "Google Docs Deep Research (Infisical OAuth) → Pydantic v2 Typed Extraction → DLT → arm1-oci DuckLake + LanceDB → Google ADK Specialist",
      jurisdiction_focus: "England / UK (HMGCC) with ROI & NI cross-border supply-chain applicability",
      modalities: [
        { id: "usb-pd", name: "USB-PD & Current-Draw Fingerprinting", signal: "Boot-sequence transient current profile, PMIC negotiation timing & charge-IC ripple signatures", model: "1D-CNN / Time-Series Anomaly + Pydantic v2 Report" },
        { id: "rf-baseband", name: "RF Baseband, IMEI & Cellular Telemetry", signal: "PA harmonic spurs, oscillator drift, TAC/IMEI mismatch vs certified RF envelope", model: "Gemini 4 Neon + RF Feature Classifier" },
        { id: "vision-bom", name: "Optical, Thermal & X-Ray BOM Diffing", signal: "Die-package geometry, solder-mask micro-texture, thermal hotspot delta vs golden reference PCB", model: "Gemini 4 Vision / Local Gemma 4 E4B (:8888)" },
        { id: "graph-provenance", name: "Supply-Chain & Component Provenance Graph", signal: "Distributor lot lineage, grey-market batch correlation & counterfeit cluster detection in FalkorDB/Memgraph", model: "Cognee 1.2.2 + Graphiti Bi-Temporal Graph" },
      ],
      lakehouse_links: {
        duckdb: "arm1-oci:/srv/stedding/lakehouse/cianfhoghlaim_research.duckdb",
        sruth_module: "sruth/cianchosaint/hmgcc/",
        research_docs: 13,
        citations: 634,
        graph_edges: 525,
      },
    });
  })

  // Ciandlithe (PUBLIC Zone A): Tri-Jurisdiction (ROI + NI + England) Statutory Cross-Walk & Remedies
  .get("/ciandlithe/public-statutes", (c) => {
    return c.json({
      ok: true,
      clearance_scope: "PUBLIC",
      jurisdictions: ["ROI", "NI", "ENG"],
      research_graph_counts: { documents: 13, sections: 112, citations: 634, graph_edges: 525, two_zone_catalog: 253 },
      domains: [
        {
          id: "tdm_ai",
          name: "AI, Copyright & Text-and-Data Mining (TDM)",
          roi: "CRRA 2000 & S.I. No. 567/2021 (EU DSM Directive Art. 3 & 4 lawful-access TDM; opt-out compliance).",
          ni: "UK CDPA 1988 s.29A (Non-commercial computational analysis) + Windsor Framework dual-market IP interface.",
          eng: "UK Copyright, Designs and Patents Act 1988 s.29A (Non-commercial research TDM; enforces shippable=false zero-pixel media rule).",
          escalation: ["1. Automated Licence & Opt-Out Check", "2. Description-Only Pydantic v2 Schema Gate (shippable=false)", "3. DuckLake Provenance & Audit Ledger"],
          docuseal_template: "TDM Lawful-Access & Research Compliance Record",
        },
        {
          id: "higher_ed",
          name: "Higher Education, Procedural Fairness & Disability Rights",
          roi: "Universities Act 1997 · Equal Status Acts 2000–2018 · Institutional QA Policies (QA611) · Office of the Ombudsman.",
          ni: "Disability Discrimination Act 1995 / SENDO · Northern Ireland Public Services Ombudsman (NIPSO).",
          eng: "Higher Education and Research Act 2017 · Equality Act 2010 (s.20 Reasonable Adjustments) · Office of the Independent Adjudicator (OIA).",
          escalation: ["1. Formal Written Request / Art. 15 SAR", "2. Internal Institutional Appeal (Audi Alteram Partem check)", "3. Ombudsman / NIPSO / OIA Referral (Non-Auto-Submitting)"],
          docuseal_template: "Reasonable Accommodation & Procedural Fairness Review",
        },
        {
          id: "constitutional_cta",
          name: "Constitutional, Good Friday Agreement, Windsor Framework & CTA",
          roi: "Bunreacht na hÉireann · ECHR Act 2003 · Common Travel Area (CTA) reciprocal education, healthcare & residency rights.",
          ni: "Northern Ireland Act 1998 (Good Friday Agreement) · Windsor Framework Art. 2 Dedicated Mechanism (NIHRC / ECNI).",
          eng: "Human Rights Act 1998 · Ireland Act 1949 & UK Common Travel Area statutory instruments.",
          escalation: ["1. Cross-Border Rights Impact Assessment", "2. IHREC / NIHRC / ECNI Statutory Guidance Check", "3. Judicial Review Pre-Action Protocol"],
          docuseal_template: "Cross-Border CTA / Art. 2 Rights Inquiry Checklist",
        },
        {
          id: "disability_clinical",
          name: "Disability Welfare, Neurological Injury & Clinical Redress",
          roi: "Disability Act 2005 · DSP Disability Allowance · HSE Statutory Inquiries (Sodium Valproate) · UNCRPD.",
          ni: "HSC Trust Duties · DfC Personal Independence Payment (PIP) · NI Appeals Service.",
          eng: "Care Act 2014 · DWP PIP · NICE Clinical Guidance · Cumberlege / Independent Redress Frameworks.",
          escalation: ["1. Clinical & Functional Evidence Collation (Zone B Local :8888)", "2. Mandatory Reconsideration / Review", "3. Independent Appeals Tribunal / Ombudsman"],
          docuseal_template: "Medical Chronology & Functional Impact Schedule",
        },
        {
          id: "dp_foi",
          name: "Data Protection, Subject Access (SAR) & Freedom of Information",
          roi: "Data Protection Act 2018 (EU GDPR Art. 15 1-month clock; DPC) · Freedom of Information Act 2014 (OIC).",
          ni: "UK GDPR & Data Protection Act 2018 (ICO) · Freedom of Information Act 2000 (NI public bodies).",
          eng: "UK GDPR & Data Protection Act 2018 (ICO) · FOIA 2000 · First-Tier Tribunal (Information Rights).",
          escalation: ["1. Targeted SAR / FOI Request (DocuSeal Template)", "2. 30-Day Statutory Deadline Tracker", "3. Internal Review → DPC / ICO / OIC Escalation"],
          docuseal_template: "GDPR Art. 15 Subject Access & FOI Request",
        },
        {
          id: "housing",
          name: "Housing, Tenancy & Municipal Accountability",
          roi: "Residential Tenancies Acts 2004–2024 · Residential Tenancies Board (RTB) Determination Orders.",
          ni: "Private Tenancies Act (NI) 2022 · Local Council Environmental Health · NIPSO.",
          eng: "Housing Act / Renters' Rights Framework · Housing Ombudsman Service · First-tier Tribunal (Property Chamber).",
          escalation: ["1. Written Notice & Photographic Evidence Log", "2. Mediation / Formal Dispute Application", "3. RTB / Housing Ombudsman / Tribunal Determination"],
          docuseal_template: "Tenancy Dispute & Maintenance Chronology",
        },
      ],
    });
  });

export default sruthRouter;
