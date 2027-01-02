/**
 * Runtime-agnostic W3C `traceparent` + structured JSON log + OTLP/HTTP trace
 * middleware for `@cianfhoghlaim/hono-api` (Bun, public-oci, and Cloudflare Workers).
 *
 * - Correlates incoming/outgoing `traceparent` headers across TanStack Start ->
 *   Hono API -> Python FastAPI / Google ADK (`adk-web`)
 * - Emits Dozzle-indexed JSON log lines stamped with `trace_id` & `span_id`
 * - Asynchronously exports OTLP/HTTP JSON spans to `logfire-otel` (:4318) ->
 *   MLflow 3.18 (`/v1/traces`) + Logfire Cloud when `OTEL_EXPORTER_OTLP_ENDPOINT` is set.
 */
import type { Context, MiddlewareHandler } from "hono";

const TRACEPARENT_RE = /^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$/i;

function randomHex(bytes: number): string {
  const arr = new Uint8Array(bytes);
  crypto.getRandomValues(arr);
  let out = "";
  for (const b of arr) {
    out += b.toString(16).padStart(2, "0");
  }
  return out;
}

export interface ParsedTraceContext {
  traceId: string;
  parentSpanId: string | null;
  spanId: string;
  traceFlags: string;
  traceparent: string;
}

export function resolveTraceContext(incomingHeader?: string | null): ParsedTraceContext {
  const spanId = randomHex(8);
  const match = incomingHeader ? TRACEPARENT_RE.exec(incomingHeader.trim()) : null;
  if (match && match[1] !== "00000000000000000000000000000000") {
    const traceId = match[1].toLowerCase();
    const parentSpanId = match[2].toLowerCase();
    const traceFlags = match[3].toLowerCase();
    return {
      traceId,
      parentSpanId,
      spanId,
      traceFlags,
      traceparent: `00-${traceId}-${spanId}-${traceFlags}`,
    };
  }
  const traceId = randomHex(16);
  return {
    traceId,
    parentSpanId: null,
    spanId,
    traceFlags: "01",
    traceparent: `00-${traceId}-${spanId}-01`,
  };
}

function exportOtlpHttpSpan(opts: {
  endpoint: string;
  serviceName: string;
  ctx: ParsedTraceContext;
  method: string;
  path: string;
  status: number;
  startTimeUnixNano: string;
  endTimeUnixNano: string;
}): void {
  const url = opts.endpoint.endsWith("/v1/traces")
    ? opts.endpoint
    : `${opts.endpoint.replace(/\/$/, "")}/v1/traces`;

  const payload = {
    resourceSpans: [
      {
        resource: {
          attributes: [
            { key: "service.name", value: { stringValue: opts.serviceName } },
            {
              key: "deployment.environment",
              value: { stringValue: process.env.NODE_ENV ?? "development" },
            },
          ],
        },
        scopeSpans: [
          {
            scope: { name: "@cianfhoghlaim/hono-api-otel", version: "1.0.0" },
            spans: [
              {
                traceId: opts.ctx.traceId,
                spanId: opts.ctx.spanId,
                ...(opts.ctx.parentSpanId ? { parentSpanId: opts.ctx.parentSpanId } : {}),
                name: `${opts.method} ${opts.path}`,
                kind: 2, // SPAN_KIND_SERVER
                startTimeUnixNano: opts.startTimeUnixNano,
                endTimeUnixNano: opts.endTimeUnixNano,
                attributes: [
                  { key: "http.request.method", value: { stringValue: opts.method } },
                  { key: "url.path", value: { stringValue: opts.path } },
                  { key: "http.response.status_code", value: { intValue: String(opts.status) } },
                ],
                status: { code: opts.status >= 500 ? 2 : 1 },
              },
            ],
          },
        ],
      },
    ],
  };

  void fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal: AbortSignal.timeout(2500),
  }).catch(() => undefined);
}

export function createHonoObservabilityMiddleware(
  serviceName = process.env.OTEL_SERVICE_NAME ?? "cianfhoghlaim-hono-api",
): MiddlewareHandler {
  return async (c: Context, next) => {
    const traceCtx = resolveTraceContext(c.req.header("traceparent"));
    c.set("traceId", traceCtx.traceId);
    c.set("spanId", traceCtx.spanId);
    c.set("traceparent", traceCtx.traceparent);

    const startMs = Date.now();
    const startNano = (BigInt(startMs) * 1_000_000n).toString();
    try {
      await next();
    } finally {
      const endMs = Date.now();
      const endNano = (BigInt(endMs) * 1_000_000n).toString();
      const durationMs = endMs - startMs;
      const status = c.res?.status ?? 500;
      const path = new URL(c.req.url).pathname;

      c.header("X-Trace-Id", traceCtx.traceId);
      c.header("traceparent", traceCtx.traceparent);

      if (process.env.CIANFHOGHLAIM_LOG_JSON === "true" || process.env.NODE_ENV === "production") {
        console.log(
          JSON.stringify({
            timestamp: new Date(endMs).toISOString(),
            level: status >= 500 ? "error" : "info",
            event: "http.request",
            service: serviceName,
            method: c.req.method,
            path,
            status,
            duration_ms: durationMs,
            trace_id: traceCtx.traceId,
            span_id: traceCtx.spanId,
          }),
        );
      }

      const otlpEndpoint = (
        process.env.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT ??
        process.env.OTEL_EXPORTER_OTLP_ENDPOINT ??
        ""
      ).trim();
      if (otlpEndpoint && path !== "/api/health") {
        exportOtlpHttpSpan({
          endpoint: otlpEndpoint,
          serviceName,
          ctx: traceCtx,
          method: c.req.method,
          path,
          status,
          startTimeUnixNano: startNano,
          endTimeUnixNano: endNano,
        });
      }
    }
  };
}
