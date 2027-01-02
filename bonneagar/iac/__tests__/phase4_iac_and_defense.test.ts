import { describe, expect, test } from "bun:test";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import YAML from "yaml";
import { parseStackManifest } from "../schemas/stack-manifest.ts";
import {
  buildScopedIdentityPlans,
  canIdentityReadFolder,
  CROWN_JEWEL_FOLDERS,
} from "../commands/scope-identities.ts";
import { evaluateStackSecurityGate } from "../commands/komodo-security-gate.ts";
import { buildSplitDnsPlan } from "../commands/sync-split-dns.ts";

const BONNEAGAR_ROOT = join(import.meta.dir, "../..");

describe("Phase 4 Bonneagar IaC & AI-Defense Convergence", () => {
  test("all 9 wave-0 security stacks parse valid x-bonneagar manifests", () => {
    const wave0 = [
      "socket-proxy",
      "step-ca",
      "agent-egress-guard",
      "trivy-server",
      "crowdsec",
      "iocaine",
      "anubis",
      "tetragon",
      "beelzebub",
    ];
    for (const name of wave0) {
      const composePath = join(BONNEAGAR_ROOT, "stacks", name, "compose.yaml");
      expect(existsSync(composePath)).toBe(true);
      const doc = YAML.parse(readFileSync(composePath, "utf8")) as Record<string, unknown>;
      const manifest = parseStackManifest(name, doc);
      expect(manifest).not.toBeNull();
      expect(manifest?.tier).toBe("security");
      expect(manifest?.hosts).toContain("arm1-oci");
    }
  });

  test("Locket v0.4.0 folder-scoped identities enforce strict Crown-Jewel isolation", () => {
    const plans = buildScopedIdentityPlans("tier", "dev-baile");
    expect(plans.length).toBeGreaterThanOrEqual(12); // 7 Tier-0 + 5 Tiers

    const agentPlan = plans.find((p) => p.scope === "tier-agent")!;
    expect(canIdentityReadFolder(agentPlan, "/crawl4ai")).toBe(true);
    expect(canIdentityReadFolder(agentPlan, "/litellm")).toBe(true);
    for (const crown of CROWN_JEWEL_FOLDERS) {
      expect(canIdentityReadFolder(agentPlan, crown)).toBe(false);
    }

    const anubisPlan = plans.find((p) => p.scope === "stack-anubis")!;
    expect(canIdentityReadFolder(anubisPlan, "/anubis")).toBe(true);
    expect(canIdentityReadFolder(anubisPlan, "/pangolin")).toBe(false);
    expect(canIdentityReadFolder(anubisPlan, "/komodo")).toBe(false);
  });

  test("Anubis botPolicies.yaml preserves Git CLI, OIDC backchannel, WireGuard, and ACME while blocking AI scrapers", () => {
    const policyPath = join(BONNEAGAR_ROOT, "stacks", "anubis", "botPolicies.yaml");
    const doc = YAML.parse(readFileSync(policyPath, "utf8")) as {
      bots: Array<{ name: string; action: string; path_regex?: string; user_agent_regex?: string; remote_addresses?: string[] }>;
    };
    const byName = new Map(doc.bots.map((b) => [b.name, b]));

    expect(byName.get("allow-internal-wireguard-and-loopback")?.action).toBe("ALLOW");
    expect(byName.get("allow-internal-wireguard-and-loopback")?.remote_addresses).toContain("100.64.0.0/10");
    expect(byName.get("allow-acme-http01")?.action).toBe("ALLOW");
    expect(byName.get("allow-pocketid-oidc-backchannel")?.action).toBe("ALLOW");
    expect(byName.get("allow-git-cli-and-komodo-gitops")?.action).toBe("ALLOW");
    expect(byName.get("deny-aggressive-ai-scrapers-and-scanners")?.action).toBe("DENY");
    expect(byName.get("challenge-expensive-forgejo-graph-routes")?.action).toBe("CHALLENGE");
  });

  test("komodo:security-gate approves hardened wave-0 and gVisor-enabled untrusted stacks", async () => {
    for (const s of ["anubis", "iocaine", "tetragon", "beelzebub", "crawl4ai", "forgejo-runner", "paseo"]) {
      const report = await evaluateStackSecurityGate(s, { dryRun: true });
      expect(report.passed).toBe(true);
    }
  });

  test("Technitium split-horizon DNS compiler maps private blueprint domains including anubis and s3.lakehouse", () => {
    const bpText = readFileSync(join(BONNEAGAR_ROOT, "pangolin", "private-resources.blueprint.yaml"), "utf8");
    const plan = buildSplitDnsPlan(bpText, "100.89.128.1", "cianfhoghlaim.ie");
    const fqdns = new Set(plan.map((r) => r.fqdn));
    expect(fqdns.has("anubis.cianfhoghlaim.ie")).toBe(true);
    expect(fqdns.has("ca.cianfhoghlaim.ie")).toBe(true);
    expect(fqdns.has("crowdsec.cianfhoghlaim.ie")).toBe(true);
    expect(fqdns.has("s3.lakehouse.cianfhoghlaim.ie")).toBe(true);
  });
});
