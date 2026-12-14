import { describe, expect, test } from "bun:test";
import { app } from "../../index";

describe("Central Self-Hosted Workbench Hono API", () => {
  test("GET /api/bonneagar/services returns Komodo, Glance, Dagster & Paseo descriptors", async () => {
    const res = await app.request("/api/bonneagar/services?probe=false");
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      services: Array<{ id: string }>;
      total: number;
    };
    expect(body.total).toBeGreaterThanOrEqual(10);
    const ids = body.services.map((s) => s.id);
    expect(ids).toContain("komodo");
    expect(ids).toContain("glance");
    expect(ids).toContain("dagster");
    expect(ids).toContain("paseo");
    expect(ids).toContain("local-gemma4");
  });

  test("GET /api/bonneagar/catalog returns stacks inventory", async () => {
    const res = await app.request("/api/bonneagar/catalog");
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      stacks: Array<Record<string, unknown>>;
      summary: { stacks_count: number };
    };
    expect(Array.isArray(body.stacks)).toBe(true);
    expect(body.summary.stacks_count).toBeGreaterThan(0);
  });

  test("GET /api/bonneagar/glance parses glance.yml config", async () => {
    const res = await app.request("/api/bonneagar/glance");
    expect(res.status).toBe(200);
    const body = (await res.json()) as { exists: boolean };
    expect(typeof body.exists).toBe("boolean");
  });

  test("GET /api/media/thumbnail rejects path traversal outside stedding/", async () => {
    const res = await app.request(
      "/api/media/thumbnail?path=/etc/passwd",
    );
    expect(res.status).toBe(403);
  });

  test("POST /api/media/auto-tag enforces zero-egress for cianchosaint assets", async () => {
    const res = await app.request("/api/media/auto-tag", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        assets: [
          {
            asset_id: "cianchosaint-test-1",
            title: "plate_school_zone.jpg",
            source: "cianchosaint",
            privacy_tier: "vault_zero_egress",
          },
        ],
      }),
    });
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      ok: boolean;
      zero_egress_enforced: boolean;
      provider: string;
      proposals: Array<{ suggested_tags: string[]; requires_hitl_approval: boolean }>;
    };
    expect(body.ok).toBe(true);
    expect(body.zero_egress_enforced).toBe(true);
    expect(body.provider).toContain("zero-egress");
    expect(body.proposals[0]?.requires_hitl_approval).toBe(true);
    expect(body.proposals[0]?.suggested_tags).toContain("road_safety");
  });

  test("POST /api/agui/run emits STATE_SNAPSHOT, TOOL_CALL_* and enforces zero-egress", async () => {
    const res = await app.request("/api/agui/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        threadId: "test-meta-thread",
        agentId: "cianchosaint_analyst",
        privacyTier: "vault_zero_egress",
        prompt: "Check Bonneagar drift and reconcile status",
        context: { route: "/cianchosaint", selectedAssetIds: ["a1"] },
      }),
    });
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      provider: string;
      events: Array<{ type: string }>;
    };
    expect(body.provider).toContain("zero-egress");
    const types = body.events.map((e) => e.type);
    expect(types).toContain("RUN_STARTED");
    expect(types).toContain("STATE_SNAPSHOT");
    expect(types).toContain("TOOL_CALL_START");
    expect(types).toContain("TOOL_CALL_RESULT");
    expect(types).toContain("CUSTOM");
    expect(types).toContain("RUN_FINISHED");
  });

  test("GET /api/copilotkit/info exposes meta_workbench and cianchosaint_analyst", async () => {
    const res = await app.request("/api/copilotkit/info");
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      agents: Record<string, unknown>;
    };
    expect(body.agents.meta_workbench).toBeDefined();
    expect(body.agents.infra_orchestrator).toBeDefined();
    expect(body.agents.media_tagger).toBeDefined();
    expect(body.agents.cianchosaint_analyst).toBeDefined();
  });

  test("GET /api/sruth/cianchosaint/overview & /api/sruth/tuatha/overview respond cleanly", async () => {
    const cRes = await app.request("/api/sruth/cianchosaint/overview");
    expect(cRes.status).toBe(200);
    const cBody = (await cRes.json()) as { privacy_tier: string };
    expect(cBody.privacy_tier).toBe("vault_zero_egress");

    const tRes = await app.request("/api/sruth/tuatha/overview?probe=false");
    expect(tRes.status).toBe(200);
    const tBody = (await tRes.json()) as { tuatha_api_url: string };
    expect(typeof tBody.tuatha_api_url).toBe("string");
  });
});
