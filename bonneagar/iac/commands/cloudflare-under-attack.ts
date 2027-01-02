// =============================================================================
// bonneagar/iac/commands/cloudflare-under-attack.ts
// =============================================================================
// Break-glass incident response CLI implementing the Cloudflare Free Plan PDF
// ("If under attack, enable 'Under Attack Mode'" -> security_level=under_attack).
// Supports scoped API token or Global API Key + Email fallback, single zone or
// --zone=all across all active zones in the account, and --dry-run safety.
// =============================================================================

import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const CF_API = "https://api.cloudflare.com/client/v4";

function loadDotEnvFallback(): Record<string, string> {
  const out: Record<string, string> = {};
  const p = resolve(REPO_ROOT, ".env");
  if (!existsSync(p)) return out;
  for (const raw of readFileSync(p, "utf8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const idx = line.indexOf("=");
    const k = line.slice(0, idx).trim();
    const v = line.slice(idx + 1).trim().replace(/^['"]|['"]$/g, "");
    if (v && !v.startsWith("infisical://")) out[k] = v;
  }
  return out;
}

function getCfHeaders(): Record<string, string> {
  const dotenv = loadDotEnvFallback();
  const useKey = process.env.CLOUDFLARE_USE_API_KEY === "true";
  const token = !useKey ? (process.env.CLOUDFLARE_API_TOKEN || dotenv.CLOUDFLARE_API_TOKEN || "") : "";
  const apiKey = process.env.CLOUDFLARE_API_KEY || dotenv.CLOUDFLARE_API_KEY || "";
  const email = process.env.CLOUDFLARE_EMAIL || dotenv.CLOUDFLARE_EMAIL || "";

  if (token && !token.startsWith("infisical://")) {
    return { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };
  }
  if (apiKey && email && !apiKey.startsWith("infisical://")) {
    return { "X-Auth-Key": apiKey, "X-Auth-Email": email, "Content-Type": "application/json" };
  }
  throw new Error("Missing Cloudflare credentials (set CLOUDFLARE_API_TOKEN or CLOUDFLARE_API_KEY + CLOUDFLARE_EMAIL).");
}

async function getCfHeadersWithFallback(): Promise<Record<string, string>> {
  const primary = getCfHeaders();
  if (primary.Authorization) {
    const verify = await fetch(`${CF_API}/user/tokens/verify`, { headers: primary }).catch(() => null);
    if (!verify || !verify.ok) {
      const dotenv = loadDotEnvFallback();
      const apiKey = process.env.CLOUDFLARE_API_KEY || dotenv.CLOUDFLARE_API_KEY || "";
      const email = process.env.CLOUDFLARE_EMAIL || dotenv.CLOUDFLARE_EMAIL || "";
      if (apiKey && email && !apiKey.startsWith("infisical://")) {
        logWarn("CLOUDFLARE_API_TOKEN invalid/expired; falling back to Global API Key auth.");
        return { "X-Auth-Key": apiKey, "X-Auth-Email": email, "Content-Type": "application/json" };
      }
    }
  }
  return primary;
}

export async function cloudflareUnderAttack() {
  const argv = process.argv.slice(3);
  const dryRun = CLI_FLAGS.dryRun || argv.includes("--dry-run");
  let zoneFilter = "cianfhoghlaim.ie";
  let mode: "status" | "enable" | "disable" = "status";

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--zone=")) zoneFilter = a.slice("--zone=".length);
    else if (a === "--zone" && argv[i + 1]) zoneFilter = argv[++i];
    else if (a === "--enable") mode = "enable";
    else if (a === "--disable") mode = "disable";
    else if (a === "--status") mode = "status";
  }

  logStep(`cloudflare:under-attack (zone=${zoneFilter}, mode=${mode}, dryRun=${dryRun})`);
  const headers = await getCfHeadersWithFallback();

  const zResp = await fetch(`${CF_API}/zones?per_page=50`, { headers });
  const zJson = (await zResp.json()) as {
    success?: boolean;
    result?: Array<{ id: string; name: string; status: string }>;
    errors?: Array<{ message?: string }>;
  };
  if (!zJson.success || !zJson.result) {
    logError(`Failed to list Cloudflare zones: ${JSON.stringify(zJson.errors ?? zJson)}`);
    process.exit(1);
  }

  const targets =
    zoneFilter === "all"
      ? zJson.result.filter((z) => z.status === "active")
      : zJson.result.filter((z) => z.name === zoneFilter);

  if (targets.length === 0) {
    logError(`No matching active Cloudflare zone found for '${zoneFilter}'.`);
    process.exit(1);
  }

  const desiredValue = mode === "enable" ? "under_attack" : "medium";

  for (const z of targets) {
    let activeHeaders = headers;
    let curResp = await fetch(`${CF_API}/zones/${z.id}/settings/security_level`, { headers: activeHeaders });
    if (curResp.status === 403 && activeHeaders.Authorization) {
      const dotenv = loadDotEnvFallback();
      const apiKey = process.env.CLOUDFLARE_API_KEY || dotenv.CLOUDFLARE_API_KEY || "";
      const email = process.env.CLOUDFLARE_EMAIL || dotenv.CLOUDFLARE_EMAIL || "";
      if (apiKey && email && !apiKey.startsWith("infisical://")) {
        activeHeaders = { "X-Auth-Key": apiKey, "X-Auth-Email": email, "Content-Type": "application/json" };
        curResp = await fetch(`${CF_API}/zones/${z.id}/settings/security_level`, { headers: activeHeaders });
      }
    }
    const curJson = (await curResp.json()) as { result?: { value?: string } };
    const current = curJson.result?.value ?? "unknown";

    if (mode === "status") {
      logOk(`${z.name}: security_level=${current}`);
      continue;
    }

    if (dryRun) {
      log(`  [dry-run] ${z.name}: security_level ${current} -> ${desiredValue}`);
      continue;
    }

    const patchResp = await fetch(`${CF_API}/zones/${z.id}/settings/security_level`, {
      method: "PATCH",
      headers: activeHeaders,
      body: JSON.stringify({ value: desiredValue }),
    });
    const patchJson = (await patchResp.json()) as {
      success?: boolean;
      result?: { value?: string };
      errors?: Array<{ message?: string }>;
    };
    if (!patchJson.success) {
      logError(`${z.name}: failed to update security_level: ${JSON.stringify(patchJson.errors)}`);
      process.exit(1);
    }
    logOk(`${z.name}: security_level ${current} -> ${patchJson.result?.value ?? desiredValue}`);
  }
}
