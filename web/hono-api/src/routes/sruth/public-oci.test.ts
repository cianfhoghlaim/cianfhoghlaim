import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import { existsSync } from "node:fs";
import { resolve } from "node:path";
import sruthRouter from "./index";

const SNAPSHOT_PATH = resolve(
  import.meta.dir,
  "../../../../../../stedding/public_oci_export/public_provenance_bundle.json",
);

describe("PUBLIC_READONLY_MODE native TS snapshot & simulator parity", () => {
  const prevReadonly = process.env.PUBLIC_READONLY_MODE;
  const prevSnap = process.env.PUBLIC_OCI_SNAPSHOT_JSON;

  beforeAll(() => {
    process.env.PUBLIC_READONLY_MODE = "true";
    process.env.PUBLIC_OCI_SNAPSHOT_JSON = SNAPSHOT_PATH;
  });

  afterAll(() => {
    if (prevReadonly === undefined) delete process.env.PUBLIC_READONLY_MODE;
    else process.env.PUBLIC_READONLY_MODE = prevReadonly;
    if (prevSnap === undefined) delete process.env.PUBLIC_OCI_SNAPSHOT_JSON;
    else process.env.PUBLIC_OCI_SNAPSHOT_JSON = prevSnap;
  });

  test("serves Túatha Dual-World Historical Atlas without Python", async () => {
    if (!existsSync(SNAPSHOT_PATH)) return;
    const res = await sruthRouter.request(
      "/tuatha/historical-atlas?era=era_2_early_medieval_tuatha&world_mode=dual",
    );
    expect(res.status).toBe(200);
    const data = (await res.json()) as Record<string, unknown>;
    expect(data.ok).toBe(true);
    expect(data.source_mode).toBe("public_oci_snapshot");
    expect(data.gate_g7_provenance_enforced).toBe(true);
    expect(data.polity_count).toBe(10);
  });

  test("serves Cianchosaint 2027 Liverpool & NI Electoral Atlases without Python", async () => {
    if (!existsSync(SNAPSHOT_PATH)) return;
    const res = await sruthRouter.request(
      "/cianchosaint/elections-atlas?contest=liverpool_2027",
    );
    expect(res.status).toBe(200);
    const data = (await res.json()) as {
      ok: boolean;
      source_mode: string;
      baseline_seat_totals: Record<string, number>;
    };
    expect(data.ok).toBe(true);
    expect(data.source_mode).toBe("public_oci_snapshot");
    expect(data.baseline_seat_totals.Lab).toBe(61);
    expect(data.baseline_seat_totals.LD).toBe(15);
  });

  test("runs native TS PR-STV & FPTP simulator with exact seat totals", async () => {
    if (!existsSync(SNAPSHOT_PATH)) return;
    const niRes = await sruthRouter.request("/cianchosaint/elections-simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contest_id: "ni_2027",
        party_swings: { Alliance: 3.5, DUP: -2.0 },
        transfer_strength: 1.0,
      }),
    });
    expect(niRes.status).toBe(200);
    const niData = (await niRes.json()) as {
      ok: boolean;
      source_mode: string;
      projected_seat_totals: Record<string, number>;
    };
    expect(niData.ok).toBe(true);
    expect(niData.source_mode).toBe("public_oci_snapshot");
    const totalMlas = Object.values(niData.projected_seat_totals).reduce(
      (a, b) => a + b,
      0,
    );
    expect(totalMlas).toBe(90);

    const livRes = await sruthRouter.request("/cianchosaint/elections-simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contest_id: "liverpool_2027",
        party_swings: { Lab: -5, LD: 3, Grn: 2 },
        weight_by_deprivation: true,
      }),
    });
    expect(livRes.status).toBe(200);
    const livData = (await livRes.json()) as {
      projected_seat_totals: Record<string, number>;
    };
    const totalCouncillors = Object.values(livData.projected_seat_totals).reduce(
      (a, b) => a + b,
      0,
    );
    expect(totalCouncillors).toBe(85);
  });

  test("serves Zone-A public Deep Research context shelf without Python", async () => {
    if (!existsSync(SNAPSHOT_PATH)) return;
    const res = await sruthRouter.request("/deep-research/public?domain=all");
    expect(res.status).toBe(200);
    const data = (await res.json()) as { ok: boolean; clearance_scope: string; public_count: number };
    expect(data.ok).toBe(true);
    expect(data.clearance_scope).toBe("PUBLIC");
    expect(data.public_count).toBeGreaterThanOrEqual(10);
  });

  test("hard-blocks Zone-B private photo workbench, Ulster vault & Ciandlithe cases with 403", async () => {
    for (const path of [
      "/cianchosaint/photos",
      "/cianchosaint/ulster-geospatial",
      "/ciandlithe/cases",
      "/ciandlithe/case-detail",
    ]) {
      const res = await sruthRouter.request(path);
      expect(res.status).toBe(403);
    }
  });
});
