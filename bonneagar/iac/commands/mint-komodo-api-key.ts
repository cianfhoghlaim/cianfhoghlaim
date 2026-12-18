// =============================================================================
// bonneagar/iac/commands/mint-komodo-api-key.ts
// =============================================================================
// Idempotently ensures local `.env` has working `KOMODO_API_KEY` and
// `KOMODO_API_SECRET` for Komodo Core v2.4+ on `arm1-oci`, without ever
// printing raw secret values.
//
// Flow:
//   1. If `.env` already has KOMODO_API_KEY + KOMODO_API_SECRET, verify them
//      against KOMODO_URL (or via SSH tunnel to arm1-oci:9120). If valid -> exit 0.
//   2. Otherwise, open a short-lived SSH tunnel `127.0.0.1:19120 -> 127.0.0.1:9120`
//      to `arm1-oci`, read `KOMODO_INIT_ADMIN_USERNAME` + `KOMODO_INIT_ADMIN_PASSWORD`
//      from `arm1-oci:/etc/komodo/.env`, authenticate via Komodo v2 `/auth`
//      `LoginLocalUser`, and call `/auth` `CreateApiKey`.
//   3. Upsert `KOMODO_URL`, `KOMODO_API_KEY`, `KOMODO_API_SECRET` into repo `.env`
//      (chmod 600), never echoing values.
//
// Usage:
//   cd bonneagar && bun run iac/cli.ts komodo:mint-key [--dry-run] [--force]
// =============================================================================

import { existsSync, readFileSync, writeFileSync, chmodSync } from "node:fs";
import { spawn, spawnSync } from "node:child_process";
import { resolve } from "node:path";
import { KomodoClient } from "komodo_client";
import { log, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const ENV_PATH = resolve(REPO_ROOT, ".env");
const OCI_HOST = process.env.OCI_HOST ?? "arm1-oci";
const TUNNEL_PORT = 19120;

function parseEnvFile(path: string): Record<string, string> {
  const out: Record<string, string> = {};
  if (!existsSync(path)) return out;
  for (const raw of readFileSync(path, "utf8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const idx = line.indexOf("=");
    const k = line.slice(0, idx).trim();
    let v = line.slice(idx + 1).trim();
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
      v = v.slice(1, -1);
    }
    out[k] = v;
  }
  return out;
}

function upsertEnvKeys(path: string, updates: Record<string, string>): void {
  const existing = existsSync(path) ? readFileSync(path, "utf8") : "";
  const lines = existing ? existing.split(/\r?\n/) : [];
  const seen = new Set<string>();
  const nextLines = lines.map((line) => {
    const m = line.match(/^([A-Z0-9_]+)=/);
    if (m && m[1] in updates) {
      seen.add(m[1]);
      return `${m[1]}=${updates[m[1]]}`;
    }
    return line;
  });
  for (const [k, v] of Object.entries(updates)) {
    if (!seen.has(k)) {
      nextLines.push(`${k}=${v}`);
    }
  }
  const content = nextLines.join("\n").replace(/\n*$/, "\n");
  writeFileSync(path, content, { mode: 0o600 });
  try {
    chmodSync(path, 0o600);
  } catch {
    // ignore on platforms that restrict chmod
  }
}

async function testKey(url: string, key: string, secret: string): Promise<boolean> {
  try {
    const client = KomodoClient(url, { type: "api-key", params: { key, secret } });
    const ver = await client.read("GetVersion", {});
    return Boolean(ver && (ver as { version?: string }).version);
  } catch {
    return false;
  }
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

function readRemoteKomodoAdmin(): { username: string; password: string } {
  const r = spawnSync(
    "ssh",
    [
      "-o",
      "ConnectTimeout=10",
      "-o",
      "BatchMode=yes",
      OCI_HOST,
      "sudo grep -E '^KOMODO_INIT_ADMIN_(USERNAME|PASSWORD)=' /etc/komodo/.env",
    ],
    { encoding: "utf8" },
  );
  if (r.status !== 0) {
    throw new Error(`Failed to read /etc/komodo/.env from ${OCI_HOST}: ${r.stderr.trim()}`);
  }
  let username = "ciansedai";
  let password = "";
  for (const line of r.stdout.split(/\r?\n/)) {
    if (line.startsWith("KOMODO_INIT_ADMIN_USERNAME=")) {
      username = line.slice("KOMODO_INIT_ADMIN_USERNAME=".length).trim();
    } else if (line.startsWith("KOMODO_INIT_ADMIN_PASSWORD=")) {
      password = line.slice("KOMODO_INIT_ADMIN_PASSWORD=".length).trim();
    }
  }
  if (!password) {
    throw new Error(`KOMODO_INIT_ADMIN_PASSWORD not found in ${OCI_HOST}:/etc/komodo/.env`);
  }
  return { username, password };
}

export async function mintKomodoApiKey(): Promise<void> {
  const args = process.argv.slice(2);
  const dryRun = args.includes("--dry-run");
  const force = args.includes("--force");

  logStep("komodo:mint-key — Idempotent Komodo Core v2.4+ API key minting");

  const envMap = parseEnvFile(ENV_PATH);
  const komodoUrl = process.env.KOMODO_URL ?? envMap.KOMODO_URL ?? "https://komodo.cianfhoghlaim.ie";
  const existingKey = process.env.KOMODO_API_KEY ?? envMap.KOMODO_API_KEY ?? "";
  const existingSecret = process.env.KOMODO_API_SECRET ?? envMap.KOMODO_API_SECRET ?? "";

  if (!force && existingKey && existingSecret) {
    log("Checking existing KOMODO_API_KEY / KOMODO_API_SECRET...");
    if (await testKey(komodoUrl, existingKey, existingSecret)) {
      logOk(`Existing Komodo API key verified against ${komodoUrl} (skipping mint).`);
      return;
    }
  }

  if (dryRun) {
    log(`[dry-run] Would SSH-tunnel 127.0.0.1:${TUNNEL_PORT} -> ${OCI_HOST}:127.0.0.1:9120`);
    log("[dry-run] Would LoginLocalUser + CreateApiKey ('bons-iac-automation') and write to .env (0600)");
    return;
  }

  // Open short-lived SSH tunnel to arm1-oci:127.0.0.1:9120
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
    const ready = await waitForPort(localUrl);
    if (!ready) {
      throw new Error(`SSH tunnel to ${OCI_HOST}:9120 did not become ready on ${localUrl}`);
    }

    // Re-check existing key over the tunnel in case Pangolin DNS wasn't reachable locally
    if (!force && existingKey && existingSecret) {
      if (await testKey(localUrl, existingKey, existingSecret)) {
        logOk(`Existing Komodo API key verified via SSH tunnel to ${OCI_HOST}:9120.`);
        return;
      }
    }

    const { username, password } = readRemoteKomodoAdmin();
    log(`Authenticating to Komodo Core v2 as '${username}' via SSH tunnel...`);

    // Komodo v2 /auth LoginLocalUser
    const loginRes = await fetch(`${localUrl}/auth`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        type: "LoginLocalUser",
        params: { username, password },
      }),
    });
    if (!loginRes.ok) {
      const txt = await loginRes.text();
      throw new Error(`LoginLocalUser failed (${loginRes.status}): ${txt.slice(0, 200)}`);
    }
    const loginJson = (await loginRes.json()) as { type?: string; data?: { jwt?: string }; jwt?: string };
    const jwt = loginJson.jwt ?? loginJson.data?.jwt;
    if (!jwt) {
      throw new Error("LoginLocalUser succeeded but returned no JWT");
    }

    // CreateApiKey via /auth with Bearer JWT
    const keyName = `bons-iac-automation-${new Date().toISOString().slice(0, 10)}`;
    const createRes = await fetch(`${localUrl}/auth`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: jwt,
      },
      body: JSON.stringify({
        type: "CreateApiKey",
        params: { name: keyName, expires: 0 },
      }),
    });
    if (!createRes.ok) {
      const txt = await createRes.text();
      throw new Error(`CreateApiKey failed (${createRes.status}): ${txt.slice(0, 200)}`);
    }
    const created = (await createRes.json()) as { key?: string; secret?: string };
    if (!created.key || !created.secret) {
      throw new Error("CreateApiKey did not return key + secret");
    }

    // Verify minted key immediately
    const ok = await testKey(localUrl, created.key, created.secret);
    if (!ok) {
      throw new Error("Minted Komodo API key failed immediate GetVersion verification");
    }

    upsertEnvKeys(ENV_PATH, {
      KOMODO_URL: komodoUrl,
      KOMODO_API_KEY: created.key,
      KOMODO_API_SECRET: created.secret,
    });
    logOk(`Minted and verified Komodo API key '${keyName}' -> saved to .env (mode 0600, values redacted).`);
  } finally {
    try {
      tunnel.kill("SIGTERM");
    } catch {
      // ignore
    }
  }
}
