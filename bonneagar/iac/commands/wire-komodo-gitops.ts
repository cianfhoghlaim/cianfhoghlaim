// =============================================================================
// bonneagar/iac/commands/wire-komodo-gitops.ts
// =============================================================================
// Idempotently wires Komodo Core v2.4+ on `arm1-oci` with:
//   - Managed Servers (`arm1-oci`, `bunchloch`)
//   - Pull-based ResourceSync (`arm1-oci` -> `cianfhoghlaim/cianfhoghlaim` `main`
//     at `bonneagar/komodo/resource-syncs/arm1-oci.toml`, managed=true, delete=false)
//
// Connects directly to KOMODO_URL if API-reachable, otherwise opens a short-lived
// SSH tunnel `127.0.0.1:19121 -> arm1-oci:127.0.0.1:9120`.
//
// Usage:
//   cd bonneagar && bun run iac/cli.ts komodo:wire [--dry-run]
// =============================================================================

import { existsSync, readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { resolve } from "node:path";
import { KomodoClient } from "komodo_client";
import { log, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const ENV_PATH = resolve(REPO_ROOT, ".env");
const OCI_HOST = process.env.OCI_HOST ?? "arm1-oci";
const TUNNEL_PORT = 19121;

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

async function waitForPort(url: string, attempts = 25): Promise<boolean> {
  for (let i = 0; i < attempts; i++) {
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(1500) });
      if (res.status < 500) return true;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  return false;
}

export async function wireKomodoGitops(): Promise<void> {
  const dryRun = process.argv.includes("--dry-run");
  logStep("komodo:wire — Idempotently register Servers + ResourceSync in Komodo Core v2.4+");

  const envMap = loadEnv(ENV_PATH);
  const key = envMap.KOMODO_API_KEY || process.env.KOMODO_API_KEY || "";
  const secret = envMap.KOMODO_API_SECRET || process.env.KOMODO_API_SECRET || "";
  if (!key || !secret) {
    throw new Error("KOMODO_API_KEY / KOMODO_API_SECRET missing. Run `mise run devops:komodo:mint-key` first.");
  }

  if (dryRun) {
    log("[dry-run] Would ensure Servers 'arm1-oci' & 'bunchloch' exist in Komodo Core v2.4+");
    log("[dry-run] Would ensure ResourceSync 'arm1-oci' points to cianfhoghlaim/cianfhoghlaim (main, bonneagar/komodo/resource-syncs/arm1-oci.toml)");
    return;
  }

  const tunnel = spawn(
    "ssh",
    [
      "-o",
      "ConnectTimeout=10",
      "-o",
      "BatchMode=yes",
      "-o",
      "ExitOnForwardFailure=yes",
      "-N",
      "-L",
      `127.0.0.1:${TUNNEL_PORT}:127.0.0.1:9120`,
      OCI_HOST,
    ],
    { stdio: "ignore" },
  );

  const localUrl = `http://127.0.0.1:${TUNNEL_PORT}`;
  try {
    if (!(await waitForPort(localUrl))) {
      throw new Error(`SSH tunnel to ${OCI_HOST}:9120 did not become ready`);
    }

    const client = KomodoClient(localUrl, { type: "api-key", params: { key, secret } });
    const ver = (await client.read("GetVersion", {})) as { version?: string };
    logOk(`Connected to Komodo Core v${ver.version ?? "2.4+"} on ${OCI_HOST}`);

    // 1. Ensure Servers exist
    const servers = (await client.read("ListServers", {})) as Array<{ name: string; id: string }>;
    const existingServerNames = new Set(servers.map((s) => s.name));
    for (const srv of ["arm1-oci", "bunchloch"]) {
      if (existingServerNames.has(srv)) {
        logOk(`Server '${srv}' already registered`);
      } else {
        await client.write("CreateServer", {
          name: srv,
          config: { address: "", enabled: true },
        } as never);
        logOk(`Registered Server '${srv}' (outbound Periphery mode)`);
      }
    }

    // 2. Ensure ResourceSync `arm1-oci` exists and points to cianfhoghlaim/cianfhoghlaim
    const syncs = (await client.read("ListResourceSyncs", {})) as Array<{ name: string; id: string }>;
    const existingSync = syncs.find((s) => s.name === "arm1-oci");
    const syncConfig = {
      repo: "cianfhoghlaim/cianfhoghlaim",
      branch: "main",
      resource_path: [
        "bonneagar/komodo/stacks/arm1-oci-control-plane.toml",
        "bonneagar/komodo/stacks/arm1-oci-devtools.toml",
        "bonneagar/komodo/stacks/infisical-arm1-oci.toml",
        "bonneagar/komodo/stacks/paseo-arm1-oci.toml",
        "bonneagar/komodo/stacks/adk-web-arm1-oci.toml",
        "bonneagar/komodo/procedures",
        "bonneagar/komodo/servers",
      ],
      managed: true,
      delete: false,
      webhook_enabled: true,
    };

    let syncId = existingSync?.id;
    if (!existingSync) {
      const created = (await client.write("CreateResourceSync", {
        name: "arm1-oci",
        config: syncConfig,
      } as never)) as { _id?: { $oid?: string }; id?: string };
      syncId = created?.id ?? created?._id?.$oid;
      logOk(`Created ResourceSync 'arm1-oci' (id=${syncId ?? "ok"})`);
    } else {
      await client.write("UpdateResourceSync", {
        id: existingSync.id,
        config: syncConfig,
      } as never);
      logOk(`Updated ResourceSync 'arm1-oci' (id=${existingSync.id})`);
    }

    // 3. Trigger RefreshResourceSyncPending so Komodo Core parses the TOML immediately
    try {
      await client.write("RefreshResourceSyncPending", { sync: "arm1-oci" } as never);
      logOk("Triggered RefreshResourceSyncPending for 'arm1-oci'");
    } catch (e) {
      logWarn(`RefreshResourceSyncPending note: ${(e as Error).message}`);
    }
  } finally {
    try {
      tunnel.kill("SIGTERM");
    } catch {
      // ignore
    }
  }
}
