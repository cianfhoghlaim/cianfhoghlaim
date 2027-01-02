/**
 * Cianfhoghlaim Cloudflare Free-Tier Edge Worker (`web/apps/cianfhoghlaim-nua/worker/edge-worker.ts`)
 *
 * Serves the Vite SPA via Workers Static Assets (`env.ASSETS`) and powers three
 * $0/month read-only edge surfaces for public visitors:
 *   1. `GET /api/edge/health`      — reports active free-tier bindings & zero-leak posture
 *   2. `GET /api/edge/blank-exams` — <15ms D1/KV read-only lookup of public blank SEC exam booklets
 *   3. `GET /edge-docs/*`          — HTTP 206 byte-range PDF streaming from R2 (`HOT_EXAMS_R2`,
 *                                    <=8.5 GB soft cap) with fallback to OCI `garage-public` (`docs.*`)
 *
 * PRIVACY INVARIANT: Completed handwritten exam PDFs, stroke JSONs, and private vaults NEVER
 * enter R2/D1/KV and are reachable ONLY via Pangolin Private Resources (`100.96.x.x`).
 */

import {
  type LiverpoolWard,
  type NiConstituency,
  type PartyEvidenceItem,
  comparePartyPair,
  simulateLiverpoolWards,
  simulateNiAssemblyPrStv,
} from "./elections-engine";

interface Fetcher {
  fetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response>;
}

interface D1PreparedStatement {
  bind(...values: unknown[]): D1PreparedStatement;
  all<T = Record<string, unknown>>(): Promise<{ results: T[] }>;
}

interface D1Database {
  prepare(query: string): D1PreparedStatement;
}

interface R2Range {
  offset?: number;
  length?: number;
}

interface R2ObjectBody {
  body: ReadableStream;
  size: number;
  etag: string;
  httpMetadata?: { contentType?: string; cacheControl?: string };
}

interface R2Bucket {
  get(key: string, options?: { range?: R2Range }): Promise<R2ObjectBody | null>;
}

interface KVNamespace {
  get(key: string, type?: "text" | "json"): Promise<unknown>;
  put?(key: string, value: string, options?: { expirationTtl?: number }): Promise<void>;
}

interface AnalyticsEngineDataset {
  writeDataPoint(event: {
    blobs?: string[];
    doubles?: number[];
    indexes?: string[];
  }): void;
}

export interface EdgeEnv {
  ASSETS: Fetcher;
  PUBLIC_DOCS_FALLBACK_ORIGIN?: string;
  PUBLIC_API_ORIGIN?: string;
  R2_FREE_TIER_SOFT_CAP_GB?: string;
  D1_FREE_TIER_SOFT_CAP_MB?: string;
  PUBLIC_CATALOG_D1?: D1Database;
  HOT_EXAMS_R2?: R2Bucket;
  SNAPSHOT_KV?: KVNamespace;
  EDGE_TELEMETRY?: AnalyticsEngineDataset;
}

function recordTelemetry(
  env: EdgeEnv,
  route: string,
  status: number,
  cacheState: string,
  bytes = 0,
): void {
  try {
    env.EDGE_TELEMETRY?.writeDataPoint({
      blobs: [route, cacheState],
      doubles: [status, bytes],
      indexes: [route],
    });
  } catch {
    // Non-fatal when analytics binding is unconfigured
  }
}

function parseByteRange(header: string | null): { start: number; end?: number } | null {
  if (!header) return null;
  const m = /^bytes=(\d+)-(\d*)$/i.exec(header.trim());
  if (!m || !m[1]) return null;
  const start = Number.parseInt(m[1], 10);
  const end = m[2] ? Number.parseInt(m[2], 10) : undefined;
  if (Number.isNaN(start) || (end !== undefined && (Number.isNaN(end) || end < start))) {
    return null;
  }
  return { start, end };
}

const FORBIDDEN_EDGE_KEY_MARKERS = [
  "artifacts/",
  "dlithe_vault",
  "chosaint_vault",
  "identity/",
  ".strokes.json",
];

const ALLOWED_EDGE_ORIGINS = new Set([
  "https://demo.cianfhoghlaim.ie",
  "https://cianchosaint.cianfhoghlaim.ie",
  "https://ciandlithe.cianfhoghlaim.ie",
  "https://ciancheiltis.cianfhoghlaim.ie",
  "https://bonneagar.cianfhoghlaim.ie",
  "https://crypteolas.cianfhoghlaim.ie",
]);

const BASE_EDGE_SECURITY_HEADERS: Record<string, string> = {
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Expose-Headers": "Accept-Ranges, Content-Range, Content-Length, ETag",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "X-Frame-Options": "SAMEORIGIN",
  "Permissions-Policy": "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), payment=(), usb=()",
};

let activeRequestOrigin = "https://demo.cianfhoghlaim.ie";

function withEdgeCors(headers: HeadersInit = {}): Headers {
  const out = new Headers(headers);
  out.set("Access-Control-Allow-Origin", activeRequestOrigin);
  if (activeRequestOrigin !== "https://demo.cianfhoghlaim.ie") {
    out.set("Vary", "Origin");
  }
  for (const [k, v] of Object.entries(BASE_EDGE_SECURITY_HEADERS)) {
    if (!out.has(k)) out.set(k, v);
  }
  return out;
}

export default {
  async fetch(request: Request, env: EdgeEnv): Promise<Response> {
    const reqOrigin = request.headers.get("Origin") ?? "";
    activeRequestOrigin = ALLOWED_EDGE_ORIGINS.has(reqOrigin)
      ? reqOrigin
      : "https://demo.cianfhoghlaim.ie";
    const url = new URL(request.url);
    const pathname = url.pathname;

    // -1. Hostname-aware routing for bounded cian<slug>.cianfhoghlaim.ie subdomains
    const host = url.hostname.toLowerCase();
    const subdomainRoutes: Record<string, string> = {
      "cianchosaint.cianfhoghlaim.ie": "/cianchosaint",
      "ciandlithe.cianfhoghlaim.ie": "/ciandlithe",
      "ciancheiltis.cianfhoghlaim.ie": "/cianfhoghlaim?tab=languages",
      "bonneagar.cianfhoghlaim.ie": "/bonneagar",
      "crypteolas.cianfhoghlaim.ie": "/crypteolas",
    };
    if (pathname === "/" && host in subdomainRoutes) {
      return Response.redirect(new URL(subdomainRoutes[host] ?? "/", url.origin).toString(), 302);
    }

    // -0.5. Hard Zone-B block on /policing-pdfs (with or without trailing slash)
    if (pathname === "/policing-pdfs" || pathname.startsWith("/policing-pdfs/")) {
      recordTelemetry(env, "/policing-pdfs", 403, "zone_b_blocked");
      return Response.json(
        {
          error: "zone_b_airgapped",
          message: "Zone-B policing corpus is never deployed to the public Cloudflare edge.",
        },
        { status: 403, headers: withEdgeCors({ "Cache-Control": "no-store" }) },
      );
    }

    // 0. CORS preflight for public edge endpoints, Frozen DuckLake Parquet & byte-range PDF streaming
    if (
      request.method === "OPTIONS" &&
      (pathname.startsWith("/api/edge/") || pathname.startsWith("/edge-docs/") || pathname.startsWith("/edge-parquet/"))
    ) {
      return new Response(null, { status: 204, headers: withEdgeCors() });
    }

    // 1. Edge Health & Free-Tier Posture
    if (pathname === "/api/edge/health") {
      recordTelemetry(env, "/api/edge/health", 200, "dynamic");
      return Response.json(
        {
          status: "ok",
          zone: "cloudflare_public_edge",
          public_readonly_mode: true,
          bindings: {
            d1_catalog: Boolean(env.PUBLIC_CATALOG_D1),
            r2_hot_exams: Boolean(env.HOT_EXAMS_R2),
            kv_snapshots: Boolean(env.SNAPSHOT_KV),
            analytics_engine: Boolean(env.EDGE_TELEMETRY),
          },
          quotas: {
            r2_soft_cap_gb: Number(env.R2_FREE_TIER_SOFT_CAP_GB ?? "8.5"),
            d1_soft_cap_mb: Number(env.D1_FREE_TIER_SOFT_CAP_MB ?? "4000"),
          },
          private_writeback_note:
            "Connect the Pangolin/Olm client on iPad or macOS to reach private bunchloch Apple Pencil writeback (100.96.x.x).",
        },
        { headers: withEdgeCors({ "Cache-Control": "no-store" }) },
      );
    }

    // 2. Sub-15ms Public Blank SEC Exam Booklet Catalog (D1 -> KV fallback)
    if (pathname === "/api/edge/blank-exams") {
      const subject = (url.searchParams.get("subject") ?? "").trim().toLowerCase();
      const lang = (url.searchParams.get("language") ?? "").trim().toLowerCase();

      if (env.PUBLIC_CATALOG_D1) {
        const clauses: string[] = ["is_public_blank = 1"];
        const params: unknown[] = [];
        if (subject) {
          clauses.push("subject_slug = ?");
          params.push(subject);
        }
        if (lang) {
          clauses.push("language_code = ?");
          params.push(lang);
        }
        const sql = `SELECT booklet_id, subject_slug, exam_year, level, language_code, paper_part, sec_code, bilingual_pair_id, clean_filename, page_count, r2_key, oci_docs_url FROM public_blank_exams WHERE ${clauses.join(" AND ")} ORDER BY exam_year DESC, subject_slug ASC LIMIT 200`;
        const { results } = await env.PUBLIC_CATALOG_D1.prepare(sql).bind(...params).all();
        recordTelemetry(env, "/api/edge/blank-exams", 200, "d1_hit", results.length);
        return Response.json(
          { source: "cloudflare_d1", count: results.length, items: results },
          { headers: withEdgeCors({ "Cache-Control": "public, max-age=300" }) },
        );
      }

      if (env.SNAPSHOT_KV) {
        const cached = await env.SNAPSHOT_KV.get("public_blank_exams_v1", "json");
        if (cached) {
          recordTelemetry(env, "/api/edge/blank-exams", 200, "kv_hit");
          return Response.json(cached, { headers: withEdgeCors({ "Cache-Control": "public, max-age=300" }) });
        }
      }

      recordTelemetry(env, "/api/edge/blank-exams", 200, "unconfigured");
      return Response.json(
        {
          source: "edge_fallback",
          count: 0,
          items: [],
          note: "Provision D1/KV bindings via `mise run data:cloudflare:sync-edge` to serve public blank SEC booklets from the edge.",
        },
        { headers: withEdgeCors({ "Cache-Control": "no-store" }) },
      );
    }

    // 2.5. Sanitized Edge Showcase Snapshot & Read-Only Public API Router (Zero HTML Fallthrough)
    if (pathname.startsWith("/api/")) {
      const loadShowcase = async (): Promise<Record<string, unknown> | null> => {
        if (env.SNAPSHOT_KV) {
          const kvSnap = await env.SNAPSHOT_KV.get("showcase_v1", "json");
          if (kvSnap && typeof kvSnap === "object") return kvSnap as Record<string, unknown>;
        }
        const assetRes = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/showcase.v1.json", url.origin)));
        if (assetRes.ok) {
          return (await assetRes.json()) as Record<string, unknown>;
        }
        return null;
      };

      const jsonHeaders = {
        "Cache-Control": "public, max-age=120",
        "X-Cianfhoghlaim-Mode": "edge-snapshot",
      };

      // 2.4. Stateless V8 Isolate Electoral & Multi-Source Discourse Edge APIs (PUBLIC OGL v3.0)
      const loadElectionsBundle = async (): Promise<Record<string, unknown> | null> => {
        if (env.SNAPSHOT_KV) {
          const kvSnap = await env.SNAPSHOT_KV.get("elections_2027_v1", "json");
          if (kvSnap && typeof kvSnap === "object") return kvSnap as Record<string, unknown>;
        }
        const assetRes = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/elections-2027.v1.json", url.origin)));
        return assetRes.ok ? ((await assetRes.json()) as Record<string, unknown>) : null;
      };

      const loadPartyBundle = async (): Promise<Record<string, unknown> | null> => {
        if (env.SNAPSHOT_KV) {
          const kvSnap = await env.SNAPSHOT_KV.get("party_evidence_v1", "json");
          if (kvSnap && typeof kvSnap === "object") return kvSnap as Record<string, unknown>;
        }
        const assetRes = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/party-evidence.v1.json", url.origin)));
        return assetRes.ok ? ((await assetRes.json()) as Record<string, unknown>) : null;
      };

      if (pathname === "/api/edge/elections/atlas" || pathname === "/api/sruth/cianchosaint/elections-atlas") {
        const t0 = Date.now();
        const reqContest = (url.searchParams.get("contest") ?? "liverpool_2027").trim();
        const contestKey = reqContest === "ni_2027" ? "ni_2027_assembly" : reqContest;
        const bundle = await loadElectionsBundle();
        if (bundle) {
          const contests = (bundle.contests ?? {}) as Record<string, Record<string, unknown>>;
          const selected = contests[contestKey] ?? contests.liverpool_2027;
          recordTelemetry(env, "/api/edge/elections/atlas", 200, env.PUBLIC_CATALOG_D1 ? "d1_or_snap" : "static_snap");
          return Response.json(
            {
              ok: true,
              edge_source: env.SNAPSHOT_KV ? "cloudflare-kv" : env.PUBLIC_CATALOG_D1 ? "cloudflare-d1" : "static-asset",
              compute_ms: Date.now() - t0,
              licence_notice: bundle.licence_notice,
              party_colors: bundle.party_colors,
              ni_transfer_matrix: bundle.ni_transfer_matrix,
              contest: selected,
              available_contests: Object.keys(contests),
            },
            { headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": env.SNAPSHOT_KV ? "cloudflare-kv" : "static-asset" }) },
          );
        }
      }

      if (pathname === "/api/edge/elections/simulate" || pathname === "/api/sruth/cianchosaint/elections-simulate") {
        const t0 = Date.now();
        let body: { contest_id?: string; party_swings?: Record<string, number>; transfer_strength?: number; weight_by_deprivation?: boolean; save_permalink?: boolean } = {};
        if (request.method === "POST") {
          try {
            body = (await request.json()) as typeof body;
          } catch {
            return Response.json({ ok: false, error: "invalid_json" }, { status: 400, headers: withEdgeCors() });
          }
        } else {
          body.contest_id = url.searchParams.get("contest") ?? "liverpool_2027";
        }
        const contestId = body.contest_id === "ni_2027" ? "ni_2027_assembly" : (body.contest_id ?? "liverpool_2027");
        const bundle = await loadElectionsBundle();
        if (bundle) {
          const contests = (bundle.contests ?? {}) as Record<string, Record<string, unknown>>;
          const sim =
            contestId === "ni_2027_assembly"
              ? simulateNiAssemblyPrStv(
                  (contests.ni_2027_assembly?.constituencies as NiConstituency[]) ?? [],
                  body.party_swings ?? {},
                  (bundle.ni_transfer_matrix as Record<string, Record<string, number>>) ?? {},
                  { transferStrength: body.transfer_strength, weightByDeprivation: body.weight_by_deprivation },
                )
              : simulateLiverpoolWards(
                  (contests.liverpool_2027?.wards as LiverpoolWard[]) ?? [],
                  body.party_swings ?? {},
                  { weightByImd: body.weight_by_deprivation },
                );

          let scenarioId: string | null = null;
          if (body.save_permalink && env.SNAPSHOT_KV?.put) {
            const payload = JSON.stringify({ contestId, swings: body.party_swings ?? {}, transfer: body.transfer_strength ?? 1.0, dep: Boolean(body.weight_by_deprivation) });
            const hashBuf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(payload));
            scenarioId = Array.from(new Uint8Array(hashBuf)).map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 12);
            await env.SNAPSHOT_KV.put(`scenario:${scenarioId}`, payload, { expirationTtl: 60 * 60 * 24 * 30 });
          }
          recordTelemetry(env, "/api/edge/elections/simulate", 200, "v8_isolate_compute");
          return Response.json(
            { ok: true, edge_source: "v8-isolate-compute", compute_ms: Date.now() - t0, scenario_id: scenarioId, ...sim },
            { headers: withEdgeCors({ "Cache-Control": "no-store", "X-Edge-Source": "v8-isolate-compute" }) },
          );
        }
      }

      if (pathname === "/api/edge/politics/parties") {
        const t0 = Date.now();
        if (env.PUBLIC_CATALOG_D1) {
          const focus = (url.searchParams.get("focus") ?? "").trim();
          const sql = focus
            ? "SELECT * FROM party_profiles_2027 WHERE election_focus = ? ORDER BY party_id ASC"
            : "SELECT * FROM party_profiles_2027 ORDER BY party_id ASC";
          const stmt = env.PUBLIC_CATALOG_D1.prepare(sql);
          const { results } = await (focus ? stmt.bind(focus) : stmt).all();
          recordTelemetry(env, "/api/edge/politics/parties", 200, "d1_hit", results.length);
          return Response.json(
            { ok: true, edge_source: "cloudflare-d1", compute_ms: Date.now() - t0, count: results.length, parties: results },
            { headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": "cloudflare-d1" }) },
          );
        }
        const pb = await loadPartyBundle();
        if (pb) {
          return Response.json(
            { ok: true, edge_source: "static-asset", compute_ms: Date.now() - t0, ...pb },
            { headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": "static-asset" }) },
          );
        }
      }

      if (pathname === "/api/edge/politics/compare") {
        const t0 = Date.now();
        const a = (url.searchParams.get("a") ?? "liverpool-labour").trim();
        const b = (url.searchParams.get("b") ?? "liverpool-lib-dems").trim();
        const pb = await loadPartyBundle();
        if (pb) {
          const cmp = comparePartyPair(a, b, (pb.evidence_items as PartyEvidenceItem[]) ?? []);
          recordTelemetry(env, "/api/edge/politics/compare", 200, "v8_isolate_compute");
          return Response.json(
            { ok: true, edge_source: "v8-isolate-compute", compute_ms: Date.now() - t0, ...cmp },
            { headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": "v8-isolate-compute" }) },
          );
        }
      }

      if (pathname === "/api/edge/lakehouse/flight-explainer") {
        const res = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/flight-explainer.v1.json", url.origin)));
        if (res.ok) {
          recordTelemetry(env, "/api/edge/lakehouse/flight-explainer", 200, "static_snap");
          return new Response(res.body, { status: 200, headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": "frozen-ducklake" }) });
        }
      }

      if (pathname === "/api/edge/lakehouse/catalog") {
        const res = await env.ASSETS.fetch(new Request(new URL("/edge-parquet/frozen_ducklake_catalog.v1.json", url.origin)));
        if (res.ok) {
          recordTelemetry(env, "/api/edge/lakehouse/catalog", 200, "static_snap");
          return new Response(res.body, { status: 200, headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": "frozen-ducklake" }) });
        }
      }

      if (pathname === "/api/edge/politics/ni-provenance") {
        const t0 = Date.now();
        const docId = (url.searchParams.get("doc_id") ?? "").trim();
        const cluster = (url.searchParams.get("cluster") ?? "").trim();
        const provRes = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/ni-provenance/ni-provenance-5tile.v1.json", url.origin)));
        if (provRes.ok) {
          const data = (await provRes.json()) as { documents?: Array<Record<string, unknown>> };
          let docs = data.documents ?? [];
          if (docId) docs = docs.filter((d) => String(d.doc_id) === docId);
          if (cluster) docs = docs.filter((d) => String(d.dossier_cluster) === cluster);
          recordTelemetry(env, "/api/edge/politics/ni-provenance", 200, "static_snap", docs.length);
          return Response.json(
            { ok: true, edge_source: "workers-static-assets", compute_ms: Date.now() - t0, count: docs.length, documents: docs },
            { headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": "workers-static-assets" }) },
          );
        }
      }

      if (pathname === "/api/edge/politics/ni-search") {
        const t0 = Date.now();
        const q = (url.searchParams.get("q") ?? "").trim().toLowerCase();
        const embRes = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/ni-provenance/ni-embeddings-map.v1.json", url.origin)));
        if (embRes.ok) {
          const data = (await embRes.json()) as { points?: Array<Record<string, unknown>> };
          const pts = data.points ?? [];
          const terms = q.split(/\s+/).filter(Boolean);
          const hits = terms.length === 0
            ? pts.slice(0, 12)
            : pts
                .map((pt) => {
                  const hay = `${String(pt.title ?? "")} ${String(pt.snippet ?? "")} ${String(pt.cluster ?? "")}`.toLowerCase();
                  const score = terms.reduce((acc, term) => acc + (hay.includes(term) ? 1 : 0), 0);
                  return { pt, score };
                })
                .filter((x) => x.score > 0)
                .sort((a, b) => b.score - a.score)
                .slice(0, 20)
                .map((x) => ({ ...x.pt, match_score: x.score }));
          recordTelemetry(env, "/api/edge/politics/ni-search", 200, "v8_isolate_search", hits.length);
          return Response.json(
            { ok: true, query: q, compute_ms: Date.now() - t0, count: hits.length, hits },
            { headers: withEdgeCors({ ...jsonHeaders, "X-Edge-Source": "v8-isolate-search" }) },
          );
        }
      }

      // 2.45. Public Stateless Edge AG-UI 1.0 SSE Demo Runner (Zero-Cost V8 Isolate)
      if (pathname === "/api/edge/agui/demo-run" && request.method === "POST") {
        let reqBody: { prompt?: string; threadId?: string; agentId?: string } = {};
        try {
          reqBody = (await request.json()) as typeof reqBody;
        } catch {
          reqBody = {};
        }
        const prompt = (reqBody.prompt ?? "").trim();
        const threadId = reqBody.threadId ?? `edge-${Date.now()}`;
        const runId = `run-${Date.now()}`;
        const lower = prompt.toLowerCase();
        const events: Array<Record<string, unknown>> = [
          { type: "RUN_STARTED", threadId, runId, provider: "cloudflare-edge-v8-isolate" },
          { type: "THINKING_START", threadId, runId },
          {
            type: "THINKING_TEXT_MESSAGE_CONTENT",
            threadId,
            runId,
            delta:
              lower.includes("schema") || lower.includes("pydantic") || lower.includes("extractor")
                ? "Detected structured-schema query. Resolving schemas_src index (901 Pydantic v2 models, 452 StrEnums, 556 @structured_extractor callables)."
                : lower.includes("election") || lower.includes("2027")
                  ? "Detected May 2027 electoral query. Routing to Liverpool 64-ward and NI 18-constituency OGL v3.0 edge snapshots."
                  : "Routing prompt through stateless Cloudflare Edge V8 isolate (zero vault egress, $0 LLM cost).",
          },
          { type: "THINKING_END", threadId, runId },
          { type: "TEXT_MESSAGE_START", threadId, runId, messageId: `msg-${runId}` },
          {
            type: "TEXT_MESSAGE_CONTENT",
            threadId,
            runId,
            messageId: `msg-${runId}`,
            delta:
              lower.includes("schema") || lower.includes("pydantic") || lower.includes("extractor")
                ? "All structured contracts run natively on **Pydantic v2 (`schemas_src/`)**, **`google-genai` `response_schema`**, and **Transformers.js 4.4 (`@cianfhoghlaim/structured-output`)**. Open `/structured-lab` to run thinking-aware JSON Schema extraction in your browser, or browse `/repo?path=schemas_src`."
                : lower.includes("election") || lower.includes("2027")
                  ? "Explore the **May 2027 Liverpool & Northern Ireland Electoral Atlas** at `/elections` (or `/cianchosaint?tab=elections`) with live V8 PR-STV and FPTP seat simulation."
                  : "Connected to **demo.cianfhoghlaim.ie Edge AG-UI 1.0** (`$0/mo` public mode). Ask about **schemas**, **May 2027 elections**, **syllabus provenance**, or switch to **Browser WebGPU (Transformers.js 4.4)** mode inside this dock.",
          },
          { type: "TEXT_MESSAGE_END", threadId, runId, messageId: `msg-${runId}` },
          { type: "RUN_FINISHED", threadId, runId, provider: "cloudflare-edge-v8-isolate" },
        ];
        const sse = events.map((ev) => `data: ${JSON.stringify(ev)}\n\n`).join("");
        recordTelemetry(env, "/api/edge/agui/demo-run", 200, "v8_agui_sse");
        return new Response(sse, {
          status: 200,
          headers: withEdgeCors({
            "Content-Type": "text/event-stream; charset=utf-8",
            "Cache-Control": "no-store",
            "X-Edge-Source": "v8-agui-demo",
          }),
        });
      }

      // 2.46. Public Structured Schemas Registry (`schemas_src/` introspection)
      if (pathname === "/api/edge/schemas" || pathname.startsWith("/api/edge/schemas/")) {
        const idxRes = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/structured-schemas-index.v1.json", url.origin)));
        if (idxRes.ok) {
          const payload = (await idxRes.json()) as {
            counts: Record<string, number>;
            models: Array<Record<string, unknown>>;
            enums: Array<Record<string, unknown>>;
            extractors: Array<Record<string, unknown>>;
          };
          if (pathname.startsWith("/api/edge/schemas/")) {
            const sym = decodeURIComponent(pathname.slice("/api/edge/schemas/".length));
            const match =
              payload.models.find((m) => String(m.name) === sym) ??
              payload.enums.find((e) => String(e.name) === sym) ??
              payload.extractors.find((x) => String(x.name) === sym);
            if (!match) {
              return Response.json({ ok: false, error: "schema_not_found", symbol: sym }, { status: 404, headers: withEdgeCors() });
            }
            return Response.json({ ok: true, item: match }, { headers: withEdgeCors(jsonHeaders) });
          }
          const q = (url.searchParams.get("q") ?? "").trim().toLowerCase();
          const kind = (url.searchParams.get("kind") ?? "all").trim().toLowerCase();
          const filter = (arr: Array<Record<string, unknown>>) =>
            q ? arr.filter((r) => String(r.name ?? "").toLowerCase().includes(q)) : arr;
          const models = kind === "all" || kind === "model" ? filter(payload.models).slice(0, 60) : [];
          const enums = kind === "all" || kind === "enum" ? filter(payload.enums).slice(0, 40) : [];
          const extractors = kind === "all" || kind === "extractor" ? filter(payload.extractors).slice(0, 60) : [];
          return Response.json(
            { ok: true, counts: payload.counts, models, enums, extractors },
            { headers: withEdgeCors(jsonHeaders) },
          );
        }
      }

      // 2.48. Same-origin zero-PII browser telemetry sink (Logfire proxy pattern — no client tokens!)
      if (pathname === "/api/edge/telemetry" && request.method === "POST") {
        let body: Record<string, unknown> = {};
        try {
          body = (await request.json()) as Record<string, unknown>;
        } catch {
          return Response.json({ ok: false, error: "invalid_json" }, { status: 400, headers: withEdgeCors() });
        }
        const event = {
          ts: new Date().toISOString(),
          source: "browser-webgpu",
          schema: String(body.schema ?? "").slice(0, 120),
          model_id: String(body.model_id ?? "").slice(0, 120),
          backend: String(body.backend ?? "unknown").slice(0, 24),
          ttft_ms: Math.max(0, Math.min(Number(body.ttft_ms ?? 0) || 0, 120000)),
          total_ms: Math.max(0, Math.min(Number(body.total_ms ?? 0) || 0, 300000)),
          validation_ok: Boolean(body.validation_ok),
        };
        console.info(JSON.stringify({ logfire_event: "structured.browser_extract", ...event }));
        return Response.json({ ok: true, accepted: true }, { status: 202, headers: withEdgeCors() });
      }

      // 2.47. Public 8-Jurisdiction 5-Tile Syllabus Provenance (/provenance zero-404 fix!)
      if (pathname === "/api/provenance/catalog" || pathname.startsWith("/api/provenance/syllabus/")) {
        const provRes = await env.ASSETS.fetch(new Request(new URL("/edge-snapshots/syllabus-provenance.v1.json", url.origin)));
        if (provRes.ok) {
          const prov = (await provRes.json()) as {
            catalog: Record<string, unknown>;
            bundles: Record<string, unknown>;
          };
          if (pathname === "/api/provenance/catalog") {
            return Response.json(prov.catalog, { headers: withEdgeCors(jsonHeaders) });
          }
          const subj = decodeURIComponent(pathname.slice("/api/provenance/syllabus/".length));
          const sub = (url.searchParams.get("subnation") ?? "ie").toLowerCase();
          const qual = (url.searchParams.get("qualification") ?? "leaving_certificate").toLowerCase();
          const exact = prov.bundles[`${sub}:${qual}:${subj}`];
          const fallback =
            exact ??
            Object.entries(prov.bundles).find(([k]) => k.endsWith(`:${subj}`))?.[1] ??
            Object.values(prov.bundles)[0];
          if (fallback) {
            return Response.json(fallback, { headers: withEdgeCors(jsonHeaders) });
          }
        }
      }

      // Hard-block Zone-B private vault & mutating endpoints at the edge
      if (
        request.method !== "GET" ||
        pathname.includes("/overview") && pathname.includes("/cianchosaint/") ||
        pathname.includes("/photos") ||
        pathname.includes("/ulster-geospatial") ||
        pathname.includes("/ciandlithe/cases") ||
        pathname.includes("/policing-pdfs") ||
        pathname.includes("/ciandlithe/case-detail") ||
        pathname.startsWith("/api/hitl/") ||
        pathname.startsWith("/api/ipad-exams/")
      ) {
        recordTelemetry(env, pathname, 403, "blocked_public_edge");
        return Response.json(
          {
            ok: false,
            error: "forbidden_on_public_edge",
            message: "Zone-B private vaults and writeback mutations are isolated to bunchloch localhost (:3087) / Pangolin VPN.",
          },
          { status: 403, headers: { "X-Cianfhoghlaim-Mode": "edge-snapshot" } },
        );
      }

      const snap = await loadShowcase();
      if (snap) {
        if (pathname === "/api/edge/showcase") return Response.json(snap, { headers: withEdgeCors(jsonHeaders) });
        if (pathname === "/api/bonneagar/two-node" || pathname === "/api/ops/transfers") {
          return Response.json(snap.two_node ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/bonneagar/services") {
          return Response.json(snap.bonneagar_services ?? { total: 0, up_count: 0, services: [] }, { headers: jsonHeaders });
        }
        if (pathname === "/api/curriculum/british-isles/overview" || pathname === "/api/curriculum/british-isles/crosswalk") {
          return Response.json(snap.british_isles_education ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/curriculum/ni-roi/summary") {
          return Response.json(snap.ni_roi_summary ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/sruth/ciancheiltis/overview") {
          return Response.json(snap.ciancheiltis ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/sruth/cianchosaint/hmgcc-case-study") {
          return Response.json(snap.cianchosaint_hmgcc ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/sruth/cianchosaint/public-politics") {
          return Response.json(snap.public_politics ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/sruth/ciandlithe/public-statutes") {
          return Response.json(snap.ciandlithe_statutes ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/curriculum/track1/summary") {
          const t1 = (snap.track1_education ?? {}) as Record<string, unknown>;
          return Response.json({ model: t1.model, counts: t1.counts, mix: t1.mix, coverage: t1.coverage, pilot: t1.pilot, generated_at: t1.generated_at }, { headers: jsonHeaders });
        }
        if (pathname === "/api/curriculum/track1/samples") {
          const t1 = (snap.track1_education ?? {}) as Record<string, unknown>;
          return Response.json({ samples: t1.samples ?? [] }, { headers: jsonHeaders });
        }
        if (pathname === "/api/curriculum/track1/search-demo") {
          const t1 = (snap.track1_education ?? {}) as { searches?: Array<{ id: string }> };
          const id = url.searchParams.get("q");
          const all = t1.searches ?? [];
          return Response.json(id ? all.filter((s) => s.id === id) : all, { headers: jsonHeaders });
        }
        if (pathname === "/api/curriculum/track2/preview") {
          return Response.json(snap.track2_preview ?? {}, { headers: jsonHeaders });
        }
        if (pathname === "/api/sruth/deep-research/public") {
          return Response.json(snap.public_deep_research ?? { ok: true, public_count: 0, items: [] }, { headers: jsonHeaders });
        }
        if (pathname === "/api/ops/stacks" || pathname === "/api/control-panel/stacks") {
          const bs = (snap.bonneagar_services ?? {}) as { total?: number; services?: Array<Record<string, unknown>> };
          const services = (bs.services ?? []).map((s) => ({
            stack_name: String(s.name ?? s.id ?? "service"),
            enabled: true,
            gold_standard: true,
            port: s.port ?? null,
            category: String(s.category ?? "platform"),
            docker_status: s.up ? "up (edge snapshot)" : "private / Pangolin-only",
          }));
          return Response.json(
            {
              lakehouse_services: (bs.services ?? []).map((s) => ({
                name: String(s.name ?? s.id ?? "service"),
                port: Number(s.port ?? 0),
                up: Boolean(s.up),
              })),
              stack_count: Number(bs.total ?? services.length),
              stacks: services,
              mode: "edge-snapshot",
            },
            { headers: jsonHeaders },
          );
        }
        if (pathname === "/api/ops/architecture") {
          const rm = (snap.repo_metrics ?? {}) as Record<string, number>;
          const bs = (snap.bonneagar_services ?? {}) as { services?: Array<Record<string, unknown>> };
          const probes = (bs.services ?? []).slice(0, 8).map((s) => ({
            name: String(s.name ?? s.id ?? "service"),
            port: Number(s.port ?? 0),
            up: Boolean(s.up),
          }));
          return Response.json(
            {
              checked_at: snap.generated_at ?? new Date().toISOString(),
              mode: "edge-snapshot",
              planes: [
                {
                  id: "iac",
                  title: "Bonneagar GitOps & Zero-Trust Edge",
                  summary: `${rm.bonneagar_stacks ?? 0} Docker Compose stacks deployed via Komodo & Pangolin.`,
                  paths: ["bonneagar/stacks/", "bonneagar/iac/pulumi/cloudflare/"],
                  cli: "bun run iac/cli.ts sync:cloudflare --dry-run",
                  probes,
                },
                {
                  id: "lakehouse",
                  title: "DuckLake / LanceDB / Graph Lakehouse",
                  summary: `${rm.dlt_source_groups ?? 0} DLT groups, ${rm.cocoindex_flow_dirs ?? 0} CocoIndex flow dirs, ${rm.british_isles_pdfs ?? 0} hydrated PDFs.`,
                  paths: ["dlt_sources/", "cocoindex_flows/", "orchestration/"],
                  cli: "dagster dev -f orchestration/definitions.py",
                  probes: [],
                },
                {
                  id: "sruth",
                  title: "Domain Verticals (sruth/*)",
                  summary: `${rm.sruth_verticals ?? 0} bounded verticals across education, OSINT, Celtic languages, and law.`,
                  paths: ["sruth/", "web/apps/cianfhoghlaim-nua/"],
                  cli: "bash scripts/deploy-web-edge.sh --live",
                  probes: [],
                },
              ],
              edges: [
                { from: "iac", to: "lakehouse", label: "Komodo + Infisical" },
                { from: "lakehouse", to: "sruth", label: "Sanitized Edge Snapshot" },
              ],
            },
            { headers: jsonHeaders },
          );
        }
        if (pathname === "/api/ops/storage-map") {
          const rm = (snap.repo_metrics ?? {}) as Record<string, number>;
          const bie = (snap.british_isles_education ?? {}) as { subnations?: Array<Record<string, unknown>> };
          const subnations = (bie.subnations ?? []).map((s) => ({
            code: String(s.code ?? ""),
            name: String(s.name ?? s.code ?? ""),
            tier: String(s.tier ?? "public"),
            authorities: String(s.authority ?? s.authorities ?? ""),
            pdf_count: Number(s.pdf_count ?? 0),
            total_files: Number(s.total_files ?? s.pdf_count ?? 0),
            size_mb: Number(s.size_mb ?? 0),
            path: "(redacted on public edge)",
            qualification_dirs: {},
          }));
          return Response.json(
            {
              checked_at: snap.generated_at ?? new Date().toISOString(),
              downloads_root: "arm1-oci:/srv/stedding (read-only snapshot)",
              totals: {
                pdf_count: Number(rm.british_isles_pdfs ?? 0),
                total_files: Number(rm.stedding_corpus_files ?? 0),
                size_mb: Math.round(Number(rm.stedding_corpus_gb ?? 0) * 1024),
                size_gb: Number(rm.stedding_corpus_gb ?? 0),
                garage_objects: Number(rm.lakehouse_containers_arm1 ?? 0),
                ducklake_table_count: Number(rm.postgres_databases_arm1 ?? 0),
              },
              subnations,
              garage_buckets: [],
              ducklake_tables: [],
              sync_gap_note: "Public edge snapshot mode — live Garage/DuckLake probes run only inside Pangolin VPN.",
              sync_command: "uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run",
            },
            { headers: jsonHeaders },
          );
        }
        if (pathname === "/api/ops/observability") {
          return Response.json(
            {
              hitl_counts: {},
              observability_runs: {
                file_processing_runs: [],
                media_capture_runs: [],
                asset_generation_runs: [],
                evaluation_runs: [],
              },
              duckdb_files: [],
              mode: "edge-snapshot",
            },
            { headers: jsonHeaders },
          );
        }
        if (pathname === "/api/control-panel/datasets") {
          const bie = (snap.british_isles_education ?? {}) as { total_hydrated_pdfs?: number; subnation_count?: number };
          const dr = (snap.deep_research_e2e_ducklake ?? {}) as { counts?: Record<string, number> };
          const ig = (snap.instagram_case_study ?? {}) as {
            observed_posts?: number;
            verified_accounts?: number;
            handles?: string[];
            note?: string;
            pipeline_status?: string;
          };
          const igNote =
            ig.note ??
            `${ig.verified_accounts ?? 0} verified accounts${ig.handles?.length ? ` (${ig.handles.join(", ")})` : ""}`;
          return Response.json(
            {
              datasets: [
                { name: "british_isles_education", rows: bie.total_hydrated_pdfs ?? 0, note: `${bie.subnation_count ?? 8} subnations (edge snapshot)` },
                { name: "deep_research_e2e_ducklake", rows: dr.counts?.documents ?? 0, note: "DuckLake medallion summary" },
                { name: "instagram_profile_case_study", rows: ig.observed_posts ?? 0, note: igNote },
              ],
              pipelines: [
                { name: "instagram_case_study", status: ig.pipeline_status ?? "STOPPED (manual/sensor opt-in)", source: "dlt_sources/instagram_profile_case_study.py" },
                { name: "british_isles_education", status: "hydrated", source: "dlt_sources/british_isles/" },
                { name: "deep_research_e2e", status: "active", source: "orchestration/defs/1_ingestion/deep_research/" },
              ],
              mode: "edge-snapshot",
            },
            { headers: jsonHeaders },
          );
        }
      }

      // Static edge snapshot for Túatha Dual-World Geospatial Atlas (all 4 historical eras)
      if (pathname === "/api/sruth/tuatha/historical-atlas") {
        const assetUrl = new URL("/edge-snapshots/tuatha-atlas.v1.json", request.url);
        const assetRes = await env.ASSETS.fetch(new Request(assetUrl.toString()));
        if (assetRes.ok) {
          const atlas = (await assetRes.json()) as {
            default_era: string;
            eras: Record<string, Record<string, unknown>>;
          };
          const reqEra = url.searchParams.get("era") || atlas.default_era;
          const worldMode = url.searchParams.get("world_mode") || "dual";
          const bundle = atlas.eras[reqEra] ?? atlas.eras[atlas.default_era];
          if (bundle) {
            return Response.json(
              { ...bundle, world_mode: worldMode, mode: "edge-snapshot" },
              { headers: withEdgeCors(jsonHeaders) },
            );
          }
        }
      }

      // Never fall through to SPA index.html for unknown /api/* paths
      recordTelemetry(env, pathname, 404, "api_not_found_edge");
      return Response.json(
        {
          ok: false,
          error: "edge_api_route_unavailable",
          mode: "edge-snapshot",
          path: pathname,
          hint: "Connect via Pangolin VPN (https://nua.cianfhoghlaim.ie) or run `mise run web:dev:full` locally for live Hono :4010 endpoints.",
        },
        { status: 404, headers: { "X-Cianfhoghlaim-Mode": "edge-snapshot" } },
      );
    }

    // 3. Hot Public Blank PDF Byte-Range Streaming from R2 (with OCI Garage fallback)
    if (pathname.startsWith("/edge-docs/")) {
      const key = decodeURIComponent(pathname.slice("/edge-docs/".length)).replace(/^\/+/, "");
      const lowerKey = key.toLowerCase();
      if (!key || key.includes("..") || FORBIDDEN_EDGE_KEY_MARKERS.some((m) => lowerKey.includes(m))) {
        recordTelemetry(env, "/edge-docs", 403, "blocked_private_marker");
        return new Response("Forbidden", { status: 403 });
      }

      if (env.HOT_EXAMS_R2) {
        const range = parseByteRange(request.headers.get("range"));
        const r2Range: R2Range | undefined = range
          ? {
              offset: range.start,
              length: range.end !== undefined ? range.end - range.start + 1 : undefined,
            }
          : undefined;
        const obj = await env.HOT_EXAMS_R2.get(key, r2Range ? { range: r2Range } : undefined);
        if (obj) {
          const headers = withEdgeCors();
          headers.set("Content-Type", obj.httpMetadata?.contentType ?? "application/pdf");
          headers.set("Cache-Control", obj.httpMetadata?.cacheControl ?? "public, max-age=31536000, immutable");
          headers.set("Accept-Ranges", "bytes");
          headers.set("ETag", obj.etag);
          headers.set("X-Served-By", "cloudflare-r2-free");

          if (range) {
            const endByte = range.end !== undefined ? Math.min(range.end, obj.size - 1) : obj.size - 1;
            headers.set("Content-Range", `bytes ${range.start}-${endByte}/${obj.size}`);
            headers.set("Content-Length", String(Math.max(0, endByte - range.start + 1)));
            recordTelemetry(env, "/edge-docs", 206, "r2_range_hit", endByte - range.start + 1);
            return new Response(obj.body, { status: 206, headers });
          }

          headers.set("Content-Length", String(obj.size));
          recordTelemetry(env, "/edge-docs", 200, "r2_hit", obj.size);
          return new Response(obj.body, { status: 200, headers });
        }
      }

      // Overflow public PDFs (>8.5 GB) fall back seamlessly to OCI Garage S3 via Cloudflare CDN
      const fallbackOrigin = (env.PUBLIC_DOCS_FALLBACK_ORIGIN ?? "https://docs.cianfhoghlaim.ie").replace(/\/+$/, "");
      recordTelemetry(env, "/edge-docs", 302, "oci_garage_fallback");
      const redirectHeaders = withEdgeCors({ Location: `${fallbackOrigin}/${key}` });
      return new Response(null, { status: 302, headers: redirectHeaders });
    }

    // 3.2. Public Frozen DuckLake Parquet with HTTP-206 Byte-Range Support for Browser DuckDB-WASM
    if (pathname.startsWith("/edge-parquet/")) {
      const pqKey = decodeURIComponent(pathname.slice("/edge-parquet/".length)).replace(/^\/+/, "");
      if (!pqKey || pqKey.includes("..") || FORBIDDEN_EDGE_KEY_MARKERS.some((m) => pqKey.toLowerCase().includes(m))) {
        return new Response("Forbidden", { status: 403 });
      }
      const assetRes = await env.ASSETS.fetch(new Request(url.toString()));
      if (!assetRes.ok) {
        return new Response("Parquet table not found", { status: 404, headers: withEdgeCors() });
      }
      const buf = new Uint8Array(await assetRes.arrayBuffer());
      const headers = withEdgeCors({
        "Content-Type": pqKey.endsWith(".json") ? "application/json; charset=utf-8" : "application/vnd.apache.parquet",
        "Accept-Ranges": "bytes",
        "Cache-Control": "public, max-age=3600, stale-while-revalidate=86400",
        "X-Edge-Source": "frozen-ducklake-parquet",
      });
      const range = parseByteRange(request.headers.get("range"));
      if (range && pqKey.endsWith(".parquet")) {
        const end = range.end !== undefined ? Math.min(range.end, buf.byteLength - 1) : buf.byteLength - 1;
        const slice = buf.subarray(range.start, end + 1);
        headers.set("Content-Range", `bytes ${range.start}-${end}/${buf.byteLength}`);
        headers.set("Content-Length", String(slice.byteLength));
        recordTelemetry(env, "/edge-parquet", 206, "parquet_range_hit", slice.byteLength);
        return new Response(slice, { status: 206, headers });
      }
      headers.set("Content-Length", String(buf.byteLength));
      recordTelemetry(env, "/edge-parquet", 200, "parquet_hit", buf.byteLength);
      return new Response(buf, { status: 200, headers });
    }

    // 3.1. Public OGL v3.0 Electoral GeoJSON / TopoJSON Boundary Streaming (/edge-geo/*)
    if (pathname.startsWith("/edge-geo/")) {
      const geoRes = await env.ASSETS.fetch(request);
      if (!geoRes.ok) {
        return new Response("Geo boundary not found", { status: 404, headers: withEdgeCors() });
      }
      const headers = withEdgeCors(geoRes.headers);
      headers.set("Content-Type", pathname.endsWith(".geojson") ? "application/geo+json; charset=utf-8" : "application/octet-stream");
      headers.set("Cache-Control", "public, max-age=86400, stale-while-revalidate=604800");
      headers.set("X-Edge-Source", "workers-static-assets-ogl-v3");
      recordTelemetry(env, "/edge-geo", 200, "geo_asset_hit");
      return new Response(geoRes.body, { status: 200, headers });
    }

    // 3.5. Redirect legacy /notebooks/<slug>/index.html (or bare dir) to /notebooks/<slug>/wasm/
    const nbIndexMatch = /^\/notebooks\/([^/]+)\/(?:index\.html)?$/.exec(pathname);
    if (nbIndexMatch && nbIndexMatch[1] && !nbIndexMatch[1].endsWith(".json") && !nbIndexMatch[1].endsWith(".html")) {
      const target = new URL(`/notebooks/${nbIndexMatch[1]}/wasm/`, url.origin);
      recordTelemetry(env, pathname, 301, "notebook_wasm_redirect");
      return Response.redirect(target.toString(), 301);
    }

    // 4. Default: Workers Static Assets SPA
    return env.ASSETS.fetch(request);
  },
};
