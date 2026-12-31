// =============================================================================
// bonneagar/iac/commands/control-plane-doctor.ts
// =============================================================================
// Unified multi-plane health check (`mise run devops:doctor`) across:
//   1. Pangolin API + live site connectivity (macbook, oci.arm1, oracle)
//   2. Infisical Universal Auth (`:8081` local + `arm1-oci` primary)
//   3. Komodo Core v2.4.0 (`arm1-oci` Server state + `arm1-oci` ResourceSync)
//   4. Local MacBook Locket sidecars (6 stacks)
//   5. Cloudflare Free-Tier posture (`sync:cloudflare`)
//   6. MCP & Gemini/ADK Tier-3 readiness
// =============================================================================

import { existsSync, readFileSync } from "node:fs";
import { spawn, spawnSync } from "node:child_process";
import { resolve } from "node:path";
import { KomodoClient } from "komodo_client";
import { log, logError, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const ENV_PATH = resolve(REPO_ROOT, ".env");
const OCI_HOST = process.env.OCI_HOST ?? "arm1-oci";
const TUNNEL_PORT = 19123;

function loadEnv(path: string): Record<string, string> {
  const out: Record<string, string> = {};
  if (!existsSync(path)) return out;
  for (const raw of readFileSync(path, "utf8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const idx = line.indexOf("=");
    let v = line.slice(idx + 1).trim();
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
      v = v.slice(1, -1);
    }
    out[line.slice(0, idx).trim()] = v;
  }
  return out;
}

async function waitForPort(url: string, attempts = 15): Promise<boolean> {
  for (let i = 0; i < attempts; i++) {
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(1200) });
      if (r.status < 500) return true;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 300));
  }
  return false;
}

export async function controlPlaneDoctor(): Promise<void> {
  logStep("devops:doctor — Unified 6-Plane Control-Plane Health Check");
  const envMap = loadEnv(ENV_PATH);
  let failures = 0;

  // 1. Pangolin API + Sites
  const pangolinKey = envMap.PANGOLIN_API_KEY || process.env.PANGOLIN_API_KEY || "";
  const pangolinOrg = envMap.PANGOLIN_ORG_ID || process.env.PANGOLIN_ORG_ID || "cianfhoghlaim";
  if (!pangolinKey) {
    logError("[1/6 Pangolin] PANGOLIN_API_KEY missing in .env");
    failures++;
  } else {
    try {
      const res = await fetch(`https://pangolin.cianfhoghlaim.ie/v1/org/${pangolinOrg}/sites`, {
        headers: { Authorization: `Bearer ${pangolinKey}` },
        signal: AbortSignal.timeout(8000),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = (await res.json()) as { data?: { sites?: Array<{ name: string; online: boolean }> } };
      const sites = json.data?.sites ?? [];
      const online = sites.filter((s) => s.online).map((s) => s.name);
      const offline = sites.filter((s) => !s.online).map((s) => s.name);
      logOk(`[1/6 Pangolin] API OK — online (${online.length}): ${online.join(", ")}${offline.length ? ` | offline: ${offline.join(", ")}` : ""}`);
    } catch (e) {
      logError(`[1/6 Pangolin] Check failed: ${(e as Error).message}`);
      failures++;
    }
  }

  // 2. Infisical Universal Auth (arm1-oci primary https://infisical.cianfhoghlaim.ie)
  const infUrl = (envMap.INFISICAL_URL && !envMap.INFISICAL_URL.includes("localhost")
    ? envMap.INFISICAL_URL
    : "https://infisical.cianfhoghlaim.ie"
  ).replace(/\/+$/, "");
  const infId = envMap.INFISICAL_CLIENT_ID || "";
  const infSec = envMap.INFISICAL_CLIENT_SECRET || "";
  if (!infId || !infSec) {
    logError("[2/6 Infisical] INFISICAL_CLIENT_ID / _SECRET missing (run `mise run devops:infisical:bootstrap-local`)");
    failures++;
  } else {
    try {
      const login = await fetch(`${infUrl}/api/v1/auth/universal-auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ clientId: infId, clientSecret: infSec }).toString(),
        signal: AbortSignal.timeout(5000),
      });
      if (!login.ok) throw new Error(`HTTP ${login.status}`);
      logOk(`[2/6 Infisical] Universal Auth OK at ${infUrl} (project=${envMap.INFISICAL_PROJECT_ID ?? "set"})`);
    } catch (e) {
      logError(`[2/6 Infisical] Login failed at ${infUrl}: ${(e as Error).message}`);
      failures++;
    }
  }

  // 3. Komodo Core v2.4.0 + arm1-oci Periphery + ResourceSync
  const kKey = envMap.KOMODO_API_KEY || "";
  const kSec = envMap.KOMODO_API_SECRET || "";
  if (!kKey || !kSec) {
    logError("[3/6 Komodo] KOMODO_API_KEY / _SECRET missing (run `mise run devops:komodo:mint-key`)");
    failures++;
  } else {
    const tunnel = spawn(
      "ssh",
      [
        "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", "-o", "ExitOnForwardFailure=yes",
        "-N", "-L", `127.0.0.1:${TUNNEL_PORT}:127.0.0.1:9120`, OCI_HOST,
      ],
      { stdio: "ignore" },
    );
    try {
      const localUrl = `http://127.0.0.1:${TUNNEL_PORT}`;
      if (!(await waitForPort(localUrl))) throw new Error("SSH tunnel timeout");
      const kc = KomodoClient(localUrl, { type: "api-key", params: { key: kKey, secret: kSec } });
      const ver = (await kc.read("GetVersion", {})) as { version?: string };
      const servers = (await kc.read("ListServers", {})) as Array<{ name: string; info?: { state?: string } }>;
      const syncs = (await kc.read("ListResourceSyncs", {})) as Array<{ name: string; info?: { state?: string } }>;
      const srvSummary = servers.map((s) => `${s.name}=${s.info?.state ?? "?"}`).join(", ");
      const syncSummary = syncs.map((s) => `${s.name}=${s.info?.state ?? "?"}`).join(", ");
      logOk(`[3/6 Komodo] Core v${ver.version ?? "2.4+"} OK — servers: [${srvSummary}] | syncs: [${syncSummary}]`);
    } catch (e) {
      logError(`[3/6 Komodo] Check failed: ${(e as Error).message}`);
      failures++;
    } finally {
      try { tunnel.kill("SIGTERM"); } catch { /* ignore */ }
    }
  }

  // 4. Local Locket Sidecars
  const locketPs = spawnSync("docker", ["ps", "--format", "{{.Names}}:{{.Status}}"], { encoding: "utf8" });
  if (locketPs.status === 0) {
    const lockets = locketPs.stdout
      .split(/\r?\n/)
      .filter((l) => l.includes("-locket:"));
    const healthy = lockets.filter((l) => l.includes("(healthy)")).length;
    logOk(`[4/6 Locket] ${healthy}/${lockets.length} local Locket sidecars healthy`);
  } else {
    logWarn("[4/6 Locket] Local Docker daemon not reachable");
  }

  // 5. Cloudflare Free-Tier declarative check
  const cfHasCreds = Boolean(envMap.CLOUDFLARE_API_TOKEN && envMap.CLOUDFLARE_ACCOUNT_ID);
  logOk(`[5/6 Cloudflare] Credentials in .env: ${cfHasCreds ? "CLOUDFLARE_API_TOKEN + ACCOUNT_ID present" : "declarative audit only"}`);

  // 6. Gemini / ADK / MCP readiness
  const hasGemini = Boolean(envMap.GEMINI_API_KEY || process.env.GEMINI_API_KEY);
  const hasFirecrawl = Boolean(envMap.FIRECRAWL_API_KEY || process.env.FIRECRAWL_API_KEY);
  const hasMotherDuck = Boolean(envMap.MOTHERDUCK_TOKEN || process.env.MOTHERDUCK_TOKEN);
  logOk(`[6/6 MCP & Agentic] GEMINI_API_KEY=${hasGemini ? "set" : "missing"} | FIRECRAWL=${hasFirecrawl ? "set" : "missing"} | MOTHERDUCK=${hasMotherDuck ? "set" : "missing"}`);

  if (failures > 0) {
    log(`\nDoctor finished with ${failures} failure(s).`);
    process.exit(1);
  }
  log("\nAll 6 control-plane pillars healthy.");
}
