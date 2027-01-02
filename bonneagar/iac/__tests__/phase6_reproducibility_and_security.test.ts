import { describe, expect, test } from "bun:test";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import YAML from "yaml";
import { runFleetHardening } from "../commands/harden-fleet.ts";
import { STACKS_LOCK_PATH, verifyStacksLockfile } from "../commands/lock-digests.ts";

const BONNEAGAR_ROOT = join(import.meta.dir, "../..");

describe("Phase 6 Generalized Security, Supply-Chain Lockfile & 7-Wave Reproducibility", () => {
  test("harden:fleet verifies 0 missing GOLD_STANDARD files and 0 raw docker.sock leaks across 120+ stacks", () => {
    const res = runFleetHardening({ apply: false });
    expect(res.stacksScanned).toBeGreaterThanOrEqual(120);
    expect(res.remainingMissingGold).toEqual([]);
    expect(res.remainingRawSockViolations).toEqual([]);
  });

  test("lock:digests verifies stacks.lock.json tracks 400+ images with resolved sha256 digests", () => {
    const res = verifyStacksLockfile(STACKS_LOCK_PATH);
    expect(res.passed).toBe(true);
    expect(res.totalCount).toBeGreaterThanOrEqual(400);
    expect(res.resolvedCount).toBeGreaterThan(150);
  });

  test("topology.yaml declares all 7 deterministic waves (Waves 0..6) and llm-guard stack is GOLD_STANDARD", () => {
    const topoPath = join(BONNEAGAR_ROOT, "topology.yaml");
    expect(existsSync(topoPath)).toBe(true);
    const doc = YAML.parse(readFileSync(topoPath, "utf8")) as { waves: Array<{ wave: number }> };
    expect(doc.waves.map((w) => w.wave)).toEqual([0, 1, 2, 3, 4, 5, 6]);

    for (const gf of ["compose.yaml", "sidecar.yaml", "secrets.env", "pangolin.yaml", "blueprint.yaml", ".env.example", "README.md"]) {
      expect(existsSync(join(BONNEAGAR_ROOT, "stacks", "llm-guard", gf))).toBe(true);
    }
  });
});
