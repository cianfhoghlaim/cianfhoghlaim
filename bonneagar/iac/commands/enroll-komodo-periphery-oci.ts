// =============================================================================
// bonneagar/iac/commands/enroll-komodo-periphery-oci.ts
// =============================================================================
// Idempotently enrolls and starts `komodo-periphery` (v2 Ed25519 PKI outbound
// mode) on `arm1-oci`, connecting directly to `http://komodo-core:9120` over
// the shared `pangolin` Docker network.
//
// Usage:
//   cd bonneagar && bun run iac/cli.ts komodo:periphery:oci [--dry-run]
// =============================================================================

import { existsSync, readFileSync } from "node:fs";
import { spawn, spawnSync } from "node:child_process";
import { resolve } from "node:path";
import { KomodoClient } from "komodo_client";
import { log, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const ENV_PATH = resolve(REPO_ROOT, ".env");
const OCI_HOST = process.env.OCI_HOST ?? "arm1-oci";
const TUNNEL_PORT = 19122;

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

export async function enrollKomodoPeripheryOci(): Promise<void> {
  const dryRun = process.argv.includes("--dry-run");
  logStep("komodo:periphery:oci — Enroll & start outbound PKI Komodo Periphery on arm1-oci");

  const envMap = loadEnv(ENV_PATH);
  const key = envMap.KOMODO_API_KEY || process.env.KOMODO_API_KEY || "";
  const secret = envMap.KOMODO_API_SECRET || process.env.KOMODO_API_SECRET || "";
  if (!key || !secret) {
    throw new Error("KOMODO_API_KEY / KOMODO_API_SECRET missing. Run `mise run devops:komodo:mint-key` first.");
  }

  if (dryRun) {
    log("[dry-run] Would check arm1-oci Server state, mint OnboardingKey if needed, write /etc/komodo/periphery.env (0600), and start periphery.yaml on arm1-oci");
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

    // Check if arm1-oci is already connected
    const servers = (await client.read("ListServers", {})) as Array<{
      name: string;
      info?: { state?: string };
    }>;
    const arm1 = servers.find((s) => s.name === "arm1-oci");
    if (arm1?.info?.state === "Ok") {
      logOk("Server 'arm1-oci' is already connected (state=Ok).");
    } else {
      log("Minting Komodo v2.4 OnboardingKey for 'arm1-oci'...");
      const created = (await client.write("CreateOnboardingKey", {
        name: `arm1-oci-${Date.now()}`,
        expires: 0,
      } as never)) as { private_key?: string; key?: string } | string;

      const onboardingKey =
        typeof created === "string"
          ? created
          : (created?.private_key ?? created?.key ?? "");
      if (!onboardingKey) {
        throw new Error(`CreateOnboardingKey returned no key (shape=${JSON.stringify(Object.keys(created || {}))})`);
      }

      // Fetch Core public key so Periphery pins Core's Ed25519 identity
      let corePubKey = "";
      try {
        const pk = (await client.read("GetCoreInfo", {})) as { public_key?: string };
        corePubKey = pk?.public_key ?? "";
      } catch {
        // optional
      }

      log("Deploying komodo-periphery on arm1-oci (connecting to http://komodo-core:9120)...");
      const envPayload = [
        "KOMODO_IMAGE_TAG=2",
        "PERIPHERY_PORT=8120",
        "CORE_ADDRESS=http://komodo-core:9120",
        "CONNECT_AS=arm1-oci",
        "CORE_TLS_INSECURE=true",
        "PERIPHERY_ROOT=/etc/komodo",
        `PERIPHERY_ONBOARDING_KEY=${onboardingKey}`,
        ...(corePubKey ? [`PERIPHERY_CORE_PUBLIC_KEYS=${corePubKey}`] : []),
      ].join("\n") + "\n";

      const writeEnv = spawnSync(
        "ssh",
        [
          "-o",
          "ConnectTimeout=10",
          "-o",
          "BatchMode=yes",
          OCI_HOST,
          "sudo mkdir -p /etc/komodo/keys && sudo install -m 600 -o root -g root /dev/null /etc/komodo/periphery.env && sudo tee /etc/komodo/periphery.env >/dev/null",
        ],
        { input: envPayload, encoding: "utf8" },
      );
      if (writeEnv.status !== 0) {
        throw new Error(`Failed writing /etc/komodo/periphery.env: ${writeEnv.stderr.trim()}`);
      }
      const startUp = spawnSync(
        "ssh",
        [
          "-o",
          "ConnectTimeout=10",
          "-o",
          "BatchMode=yes",
          OCI_HOST,
          "cd /home/ubuntu/cianfhoghlaim/bonneagar/stacks/komodo && sudo docker compose -f periphery.yaml --env-file /etc/komodo/periphery.env up -d --force-recreate",
        ],
        { stdio: "inherit" },
      );
      if (startUp.status !== 0) {
        throw new Error("Failed starting komodo-periphery on arm1-oci");
      }

      // Pin Periphery's generated Ed25519+PQ public key on the Server record in Core
      await new Promise((r) => setTimeout(r, 2000));
      const pubRead = spawnSync(
        "ssh",
        ["-o", "ConnectTimeout=10", "-o", "BatchMode=yes", OCI_HOST, "sudo cat /etc/komodo/keys/periphery.pub"],
        { encoding: "utf8" },
      );
      const peripheryPubKey = pubRead.stdout.trim();
      if (pubRead.status === 0 && peripheryPubKey) {
        await client.write("UpdateServerPublicKey", {
          server: "arm1-oci",
          public_key: peripheryPubKey,
        } as never);
        logOk("Pinned arm1-oci Periphery Ed25519+PQ public key via UpdateServerPublicKey");
        spawnSync(
          "ssh",
          ["-o", "ConnectTimeout=10", "-o", "BatchMode=yes", OCI_HOST, "sudo docker restart komodo-periphery >/dev/null"],
          { stdio: "ignore" },
        );
      }

      // Poll ListServers for arm1-oci == Ok
      let connected = false;
      for (let i = 0; i < 15; i++) {
        await new Promise((r) => setTimeout(r, 2000));
        const cur = (await client.read("ListServers", {})) as Array<{
          name: string;
          info?: { state?: string };
        }>;
        const st = cur.find((s) => s.name === "arm1-oci")?.info?.state;
        if (st === "Ok") {
          connected = true;
          logOk(`Server 'arm1-oci' connected to Komodo Core v2.4.0 (state=Ok, attempt ${i + 1})`);
          break;
        }
      }
      if (!connected) {
        logWarn("Server 'arm1-oci' started; state has not reported 'Ok' yet (check `docker logs komodo-periphery` on arm1-oci).");
      }
    }

    // Report ResourceSync status
    try {
      const syncs = (await client.read("ListResourceSyncs", {})) as Array<{
        name: string;
        info?: { state?: string; repo?: string; branch?: string };
      }>;
      const s = syncs.find((x) => x.name === "arm1-oci");
      if (s) {
        logOk(`ResourceSync 'arm1-oci': state=${s.info?.state ?? "unknown"} repo=${s.info?.repo ?? ""} branch=${s.info?.branch ?? ""}`);
      }
    } catch (e) {
      logWarn(`ListResourceSyncs check: ${(e as Error).message}`);
    }
  } finally {
    try {
      tunnel.kill("SIGTERM");
    } catch {
      // ignore
    }
  }
}
