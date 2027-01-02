// bonneagar/iac/commands/sync-split-dns.ts — Technitium Split-Horizon Internal Zone Reconciler
// Compiles private `full-domain` entries from `bonneagar/pangolin/private-resources.blueprint.yaml`
// into internal split-horizon `A` records on hardened Technitium DNS (`127.0.0.1:5380`) so agents,
// containers, and WireGuard peers resolve private `*.cianfhoghlaim.ie` endpoints directly over
// the Pangolin WireGuard/internal VIP (`100.89.128.1`) without public DNS hairpins.
//
// Zero-Plaintext guarantee: Technitium API token is fetched in-memory from Infisical `/technitium`
// and never printed to stdout or written to disk.

import { readFileSync } from "node:fs";
import { join } from "node:path";
import YAML from "yaml";
import { fetch } from "undici";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import { infisicalGetSecret, resolveInfisicalUrl } from "../clients/infisical-rest.ts";

const BLUEPRINT_PATH = join(import.meta.dir, "../../pangolin/private-resources.blueprint.yaml");

export interface SplitDnsRecordPlan {
  zone: string;
  fqdn: string;
  targetVip: string;
  resourceKey: string;
}

export function buildSplitDnsPlan(
  blueprintYamlText: string,
  targetVip: string = process.env.TECHNITIUM_PRIVATE_VIP ?? "100.89.128.1",
  zone: string = process.env.TECHNITIUM_SPLIT_ZONE ?? "cianfhoghlaim.ie",
): SplitDnsRecordPlan[] {
  const doc = (YAML.parse(blueprintYamlText) as Record<string, unknown>) ?? {};
  const priv = (doc["private-resources"] as Record<string, Record<string, unknown>> | undefined) ?? {};
  const seen = new Set<string>();
  const records: SplitDnsRecordPlan[] = [];

  for (const [key, entry] of Object.entries(priv)) {
    if (!entry || entry.enabled === false) continue;
    const fqdn = typeof entry["full-domain"] === "string" ? entry["full-domain"].trim().toLowerCase() : "";
    if (!fqdn || !fqdn.endsWith(`.${zone}`) || seen.has(fqdn)) continue;
    seen.add(fqdn);
    records.push({
      zone,
      fqdn,
      targetVip,
      resourceKey: key,
    });
  }

  return records.sort((a, b) => a.fqdn.localeCompare(b.fqdn));
}

async function resolveTechnitiumToken(): Promise<string> {
  if (process.env.TECHNITIUM_API_TOKEN?.trim()) {
    return process.env.TECHNITIUM_API_TOKEN.trim();
  }
  const projectId = process.env.INFISICAL_PROJECT_ID ?? "0475b198-2eca-4a20-8b89-e5550db8ac1b";
  const environment = process.env.INFISICAL_ENV ?? "dev-baile";
  const baseUrl = await resolveInfisicalUrl();
  const sec =
    (await infisicalGetSecret({ projectId, environment, secretName: "api_token", secretPath: "/technitium" }, baseUrl)) ??
    (await infisicalGetSecret({ projectId, environment, secretName: "TECHNITIUM_API_TOKEN", secretPath: "/technitium" }, baseUrl));
  if (!sec?.value) {
    throw new Error("Technitium API token not found in TECHNITIUM_API_TOKEN or Infisical /technitium");
  }
  return sec.value;
}

export async function syncSplitDns(): Promise<void> {
  logStep("iac sync:split-dns — Technitium Split-Horizon Internal Zone Reconciler");

  const technitiumUrl = (process.env.TECHNITIUM_URL ?? "http://127.0.0.1:5380").replace(/\/$/, "");
  const zone = process.env.TECHNITIUM_SPLIT_ZONE ?? "cianfhoghlaim.ie";
  const targetVip = process.env.TECHNITIUM_PRIVATE_VIP ?? "100.89.128.1";
  const rawBp = readFileSync(BLUEPRINT_PATH, "utf8");
  const plan = buildSplitDnsPlan(rawBp, targetVip, zone);

  log(`  compiled ${plan.length} split-horizon private DNS record(s) in zone '${zone}' -> ${targetVip}`);

  if (CLI_FLAGS.dryRun) {
    for (const rec of plan) {
      log(`  [dry-run] A ${rec.fqdn} -> ${rec.targetVip} (resource=${rec.resourceKey})`);
    }
    logOk(`split-DNS plan verified (${plan.length} private FQDNs; public Cloudflare Tunnel hostnames untouched)`);
    return;
  }

  let token: string;
  try {
    token = await resolveTechnitiumToken();
  } catch (e) {
    logWarn(`${(e as Error).message} — run with --dry-run to preview split-DNS records`);
    process.exitCode = 1;
    return;
  }

  // 1. Ensure conditional/primary internal zone exists
  const createZoneParams = new URLSearchParams({
    token,
    zone,
    type: "Forwarder",
    protocol: "Https",
    forwarder: "https://1.1.1.2/dns-query",
    dnssecValidation: "true",
  });
  await fetch(`${technitiumUrl}/api/zones/create?${createZoneParams.toString()}`).catch(() => null);

  // 2. Upsert split-horizon A overrides for private Pangolin resources only
  let applied = 0;
  for (const rec of plan) {
    try {
      const params = new URLSearchParams({
        token,
        zone: rec.zone,
        domain: rec.fqdn,
        type: "A",
        ipAddress: rec.targetVip,
        ttl: "60",
        overwrite: "true",
        comments: `bonneagar:iac:sync-split-dns (${rec.resourceKey})`,
      });
      const r = await fetch(`${technitiumUrl}/api/zones/records/add?${params.toString()}`);
      const body = (await r.json()) as { status?: string; errorMessage?: string };
      if (r.ok && body.status === "ok") {
        applied++;
      } else {
        logError(`${rec.fqdn}: ${body.errorMessage ?? r.status}`);
      }
    } catch (e) {
      logError(rec.fqdn, e);
    }
  }
  logOk(`Technitium split-horizon DNS converged: ${applied}/${plan.length} private A record(s) active`);
}
