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
  if (!m) return null;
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

export default {
  async fetch(request: Request, env: EdgeEnv): Promise<Response> {
    const url = new URL(request.url);
    const pathname = url.pathname;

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
        { headers: { "Cache-Control": "no-store" } },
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
          { headers: { "Cache-Control": "public, max-age=300" } },
        );
      }

      if (env.SNAPSHOT_KV) {
        const cached = await env.SNAPSHOT_KV.get("public_blank_exams_v1", "json");
        if (cached) {
          recordTelemetry(env, "/api/edge/blank-exams", 200, "kv_hit");
          return Response.json(cached, { headers: { "Cache-Control": "public, max-age=300" } });
        }
      }

      recordTelemetry(env, "/api/edge/blank-exams", 200, "unconfigured");
      return Response.json({
        source: "edge_fallback",
        count: 0,
        items: [],
        note: "Provision D1/KV bindings via `mise run data:cloudflare:sync-edge` to serve public blank SEC booklets from the edge.",
      });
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
          const headers = new Headers();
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
      return Response.redirect(`${fallbackOrigin}/${key}`, 302);
    }

    // 4. Default: Workers Static Assets SPA
    return env.ASSETS.fetch(request);
  },
};
