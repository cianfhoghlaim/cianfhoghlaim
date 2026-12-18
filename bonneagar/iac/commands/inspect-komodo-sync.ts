// =============================================================================
// bonneagar/iac/commands/inspect-komodo-sync.ts
// =============================================================================
// Inspects the pending ResourceSync diff for `arm1-oci` on Komodo Core v2.4.0
// (via SSH tunnel when behind Pangolin SSO) and optionally executes `RunSync`
// when `--apply` is explicitly passed.
//
// Usage:
//   cd bonneagar && bun run iac/cli.ts komodo:sync:diff [--sync=arm1-oci] [--apply]
// =============================================================================

import { existsSync, readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { resolve } from "node:path";
import { KomodoClient } from "komodo_client";
import { log, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const ENV_PATH = resolve(REPO_ROOT, ".env");
const OCI_HOST = process.env.OCI_HOST ?? "arm1-oci";
const TUNNEL_PORT = 19124;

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

async function waitForPort(url: string, attempts = 20): Promise<boolean> {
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

export async function inspectKomodoSync(): Promise<void> {
  const args = process.argv.slice(2);
  const apply = args.includes("--apply");
  const syncArg = args.find((a) => a.startsWith("--sync="))?.slice("--sync=".length) ?? "arm1-oci";

  logStep(`komodo:sync:diff — target=${syncArg} (apply=${apply})`);

  const envMap = loadEnv(ENV_PATH);
  const key = envMap.KOMODO_API_KEY || process.env.KOMODO_API_KEY || "";
  const secret = envMap.KOMODO_API_SECRET || process.env.KOMODO_API_SECRET || "";
  if (!key || !secret) {
    throw new Error("KOMODO_API_KEY / KOMODO_API_SECRET missing. Run `mise run devops:komodo:mint-key` first.");
  }

  const tunnel = spawn(
    "ssh",
    [
      "-o", "ConnectTimeout=10", "-o", "BatchMode=yes", "-o", "ExitOnForwardFailure=yes",
      "-N", "-L", `127.0.0.1:${TUNNEL_PORT}:127.0.0.1:9120`, OCI_HOST,
    ],
    { stdio: "ignore" },
  );

  const localUrl = `http://127.0.0.1:${TUNNEL_PORT}`;
  try {
    if (!(await waitForPort(localUrl))) {
      throw new Error(`SSH tunnel to ${OCI_HOST}:9120 did not become ready`);
    }
    const client = KomodoClient(localUrl, { type: "api-key", params: { key, secret } });

    await client.write("RefreshResourceSyncPending", { sync: syncArg } as never);
    const sync = (await client.read("GetResourceSync", { sync: syncArg } as never)) as {
      name: string;
      info?: {
        pending_error?: string;
        remote_errors?: Array<{ path?: string; contents?: string }>;
        resource_updates?: Array<{ target?: { type?: string; id?: string }; data?: { type?: string } }>;
        variable_updates?: unknown[];
        user_group_updates?: unknown[];
        pending_hash?: string;
        pending_message?: string;
      };
    };

    const info = sync.info ?? {};
    if (info.pending_error) {
      logWarn(`Pending parse error: ${info.pending_error.replace(/<[^>]+>/g, "")}`);
    }
    if (info.remote_errors?.length) {
      for (const err of info.remote_errors) {
        logWarn(`  [${err.path ?? "toml"}] ${(err.contents ?? "").replace(/<[^>]+>/g, "").slice(0, 300)}`);
      }
    }
    const updates = info.resource_updates ?? [];
    logOk(`ResourceSync '${syncArg}' @ ${info.pending_hash?.slice(0, 9) ?? "HEAD"}: ${updates.length} pending resource update(s)`);
    for (const u of updates.slice(0, 25)) {
      log(`  - ${u.data?.type ?? "Update"} ${u.target?.type ?? ""}:${u.target?.id ?? ""}`);
    }
    if (updates.length > 25) {
      log(`  ... and ${updates.length - 25} more`);
    }

    if (apply) {
      log(`Applying ResourceSync '${syncArg}' via RunSync...`);
      await client.execute_and_poll("RunSync", { sync: syncArg } as never);
      logOk(`ResourceSync '${syncArg}' applied cleanly!`);
    } else {
      log("\nDry-run preview only. Re-run with `--apply` to execute RunSync.");
    }
  } finally {
    try { tunnel.kill("SIGTERM"); } catch { /* ignore */ }
  }
}
