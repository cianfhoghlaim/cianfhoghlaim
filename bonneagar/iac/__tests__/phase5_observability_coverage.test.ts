import { describe, expect, test } from "bun:test";
import { runStaticObservabilityChecks } from "../commands/observability-doctor.ts";
import { resolveTraceContext } from "../../../web/hono-api/src/observability.ts";

describe("Phase 5 Full-Project Observability Coverage", () => {
  test("observability:doctor passes all 5 static GOLD_STANDARD, Zone-B airgap, socket-proxy, and Pangolin parity checks", () => {
    const report = runStaticObservabilityChecks();
    for (const c of report.checks) {
      expect(c.status).not.toBe("fail");
    }
    expect(report.passed).toBe(true);
  });

  test("Hono W3C traceparent resolver generates valid trace IDs and propagates incoming parent traceId", () => {
    const fresh = resolveTraceContext(undefined);
    expect(fresh.traceId).toMatch(/^[0-9a-f]{32}$/);
    expect(fresh.spanId).toMatch(/^[0-9a-f]{16}$/);
    expect(fresh.parentSpanId).toBeNull();
    expect(fresh.traceparent).toBe(`00-${fresh.traceId}-${fresh.spanId}-01`);

    const child = resolveTraceContext(fresh.traceparent);
    expect(child.traceId).toBe(fresh.traceId);
    expect(child.parentSpanId).toBe(fresh.spanId);
    expect(child.spanId).not.toBe(fresh.spanId);
  });
});
