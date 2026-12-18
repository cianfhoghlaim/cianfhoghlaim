// =============================================================================
// bonneagar/iac/commands/pangolin-verify-upstreams.ts
// =============================================================================
// Maximizes the Pangolin Integrations API (`/v1/org/{org}/sites`,
// `/v1/org/{org}/site-resources`, `DELETE /v1/site-resource/{id}`) + live
// in-Newt TCP/HTTP upstream probing to eliminate `502 Bad Gateway` errors at
// deploy time.
//
// Usage:
//   cd bonneagar && bun run iac/cli.ts pangolin:verify-upstreams [--core-only] [--fix] [--prune-orphans]
// =============================================================================

import { existsSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { resolve } from "node:path";
import { parse as parseYaml } from "yaml";
import { log, logError, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const ENV_PATH = resolve(REPO_ROOT, ".env");
const BLUEPRINT_PATH = resolve(REPO_ROOT, "bonneagar/pangolin/private-resources.blueprint.yaml");
const OCI_HOST = process.env.OCI_HOST ?? "arm1-oci";

const ALWAYS_ON_CORE = new Set([
  "komodo",
  "infisical",
  "paseo",
  "forgejo",
  "lance-viewer",
  "lakekeeper",
  "garage-s3",
  "falkordb",
  "memgraph",
  "mlflow",
  "dagster",
  "changedetection",
  "adk-web",
  "cianfhoghlaim-api",
  "docuseal",
  "webdav-ipad",
]);

const RETIRED_ORPHANS = new Set(["openchamber", "openclaw", "calcom"]);

interface SiteResource {
  siteResourceId: number;
  niceId: string;
  name: string;
  fullDomain?: string;
  destination: string;
  destinationPort: number;
  scheme?: string;
  ssl?: boolean;
  enabled?: boolean;
  siteNames?: string[];
  aliasAddress?: string;
}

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

async function fetchAllSiteResources(api: string, org: string, key: string): Promise<SiteResource[]> {
  const seen = new Map<number, SiteResource>();
  for (let page = 1; page <= 10; page++) {
    const res = await fetch(`${api}/org/${org}/site-resources?page=${page}&pageSize=100`, {
      headers: { Authorization: `Bearer ${key}` },
      signal: AbortSignal.timeout(10000),
    });
    if (!res.ok) throw new Error(`GET /org/${org}/site-resources page=${page} -> HTTP ${res.status}`);
    const data = (await res.json()) as { data?: { siteResources?: SiteResource[] } };
    const batch = data.data?.siteResources ?? [];
    if (batch.length === 0) break;
    for (const item of batch) seen.set(item.siteResourceId, item);
    if (batch.length < 20) break;
  }
  return [...seen.values()].sort((a, b) => a.siteResourceId - b.siteResourceId);
}

function probeFromNewt(
  site: "oci.arm1" | "macbook",
  dest: string,
  port: number,
): { ok: boolean; detail: string } {
  // Probe TCP reachability from the exact network namespace of the site's `newt` container
  // using a tiny alpine/busybox container sharing `--network container:newt` (works even when newt is distroless).
  const probeCmd = `nc -z -w 3 ${dest} ${port}`;
  if (site === "oci.arm1") {
    const r = spawnSync(
      "ssh",
      [
        "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", OCI_HOST,
        `docker run --rm --network container:newt busybox:1.36 ${probeCmd} 2>&1`,
      ],
      { encoding: "utf8" },
    );
    return { ok: r.status === 0, detail: (r.stdout + r.stderr).trim() || (r.status === 0 ? "TCP OK" : "TCP FAIL") };
  }
  const r = spawnSync(
    "docker",
    ["run", "--rm", "--network", "container:newt", "busybox:1.36", "sh", "-c", probeCmd],
    { encoding: "utf8" },
  );
  return { ok: r.status === 0, detail: (r.stdout + r.stderr).trim() || (r.status === 0 ? "TCP OK" : "TCP FAIL") };
}

export async function pangolinVerifyUpstreams(): Promise<void> {
  const args = process.argv.slice(2);
  const coreOnly = args.includes("--core-only");
  const fix = args.includes("--fix");
  const pruneOrphans = args.includes("--prune-orphans");

  logStep(`pangolin:verify-upstreams (coreOnly=${coreOnly}, fix=${fix}, pruneOrphans=${pruneOrphans})`);

  const envMap = loadEnv(ENV_PATH);
  const key = envMap.PANGOLIN_API_KEY || process.env.PANGOLIN_API_KEY || "";
  const org = envMap.PANGOLIN_ORG_ID || process.env.PANGOLIN_ORG_ID || "cianfhoghlaim";
  const api = (envMap.PANGOLIN_API || "https://pangolin.cianfhoghlaim.ie/v1").replace(/\/+$/, "");
  if (!key) throw new Error("PANGOLIN_API_KEY missing in .env");

  const blueprintDoc = parseYaml(readFileSync(BLUEPRINT_PATH, "utf8")) as {
    "private-resources"?: Record<string, unknown>;
  };
  const declaredKeys = new Set(Object.keys(blueprintDoc["private-resources"] ?? {}));

  const resources = await fetchAllSiteResources(api, org, key);
  logOk(`Fetched ${resources.length} live private site-resource(s) via Pangolin Integrations API`);

  // 1. Prune retired orphans if requested
  for (const r of resources) {
    if (!declaredKeys.has(r.niceId)) {
      if (pruneOrphans && RETIRED_ORPHANS.has(r.niceId)) {
        const del = await fetch(`${api}/site-resource/${r.siteResourceId}`, {
          method: "DELETE",
          headers: { Authorization: `Bearer ${key}` },
        });
        if (del.ok) {
          logOk(`Pruned retired orphan [${r.siteResourceId}] ${r.niceId} (${r.fullDomain ?? ""})`);
        } else {
          logWarn(`Could not delete orphan [${r.siteResourceId}] ${r.niceId}: HTTP ${del.status}`);
        }
      } else {
        logWarn(`Orphan in Pangolin DB (not in blueprint): [${r.siteResourceId}] ${r.niceId} -> ${r.destination}:${r.destinationPort} (sites=${(r.siteNames ?? []).join(",")})`);
      }
    }
  }

  // 2. Verify bindings & live in-Newt TCP reachability
  let coreFailures = 0;
  for (const r of resources) {
    if (!declaredKeys.has(r.niceId)) continue;
    const isCore = ALWAYS_ON_CORE.has(r.niceId);
    if (coreOnly && !isCore) continue;

    const sites = r.siteNames ?? [];
    if (sites.includes("oracle")) {
      logError(`502_WRONG_SITE [${r.niceId}] (${r.fullDomain}) bound to legacy 'oracle' instead of 'oci.arm1'!`);
      if (isCore) coreFailures++;
      continue;
    }

    if (r.scheme === "https" && r.ssl === false) {
      logError(`502_SCHEME_MISMATCH [${r.niceId}] scheme=https with ssl=false`);
      if (isCore) coreFailures++;
      continue;
    }

    const targetSite = sites.includes("oci.arm1")
      ? "oci.arm1"
      : sites.includes("macbook")
        ? "macbook"
        : null;
    if (!targetSite) {
      logWarn(`Skipping probe for [${r.niceId}] (site=${sites.join(",") || "none"})`);
      continue;
    }

    let probe = probeFromNewt(targetSite, r.destination, r.destinationPort);
    if (!probe.ok && fix && targetSite === "oci.arm1" && r.destination !== "host.docker.internal") {
      logWarn(`Attempting --fix: connecting ${r.destination} -> newt_default on ${OCI_HOST}...`);
      spawnSync(
        "ssh",
        ["-o", "ConnectTimeout=8", "-o", "BatchMode=yes", OCI_HOST, `docker network connect newt_default ${r.destination} 2>/dev/null || true`],
        { stdio: "ignore" },
      );
      probe = probeFromNewt(targetSite, r.destination, r.destinationPort);
    }

    if (probe.ok) {
      logOk(`OK_UPSTREAM [${r.niceId}] (${r.fullDomain}) via ${targetSite} -> ${r.destination}:${r.destinationPort}`);
    } else if (isCore) {
      logError(`502_UNREACHABLE [${r.niceId}] (${r.fullDomain}) via ${targetSite} -> ${r.destination}:${r.destinationPort} (${probe.detail})`);
      coreFailures++;
    } else {
      logWarn(`ONDEMAND_STOPPED [${r.niceId}] (${r.fullDomain}) via ${targetSite} -> ${r.destination}:${r.destinationPort}`);
    }
  }

  if (coreFailures > 0) {
    logError(`\nUpstream 502 gate FAILED: ${coreFailures} always-on core resource(s) unreachable from Newt.`);
    process.exit(1);
  }
  logOk("\nUpstream 502 gate PASSED: 0 unreachable core resources.");
}
