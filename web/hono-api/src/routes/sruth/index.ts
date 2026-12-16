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
  });

export default sruthRouter;
