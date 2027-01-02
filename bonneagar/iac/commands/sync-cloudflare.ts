// bonneagar/iac/commands/sync-cloudflare.ts — Multi-Zone Free-Tier Cloudflare Perimeter & Edge Validator
// Audits declarative Cloudflare Free-Tier limits in `bonneagar/iac/pulumi/cloudflare/{index,zones}.ts`,
// `web/apps/cianfhoghlaim-nua/wrangler.toml`, and live multi-zone Cloudflare REST posture.

import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import {
  DEMO_VERTICAL_SUBDOMAINS,
  FREE_TIER_LIMITS,
  buildManagedZones,
  buildPangolinPrivateSubdomains,
} from "../pulumi/cloudflare/zones.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const CF_PULUMI_FILE = join(REPO_ROOT, "bonneagar", "iac", "pulumi", "cloudflare", "index.ts");
const CF_ZONES_FILE = join(REPO_ROOT, "bonneagar", "iac", "pulumi", "cloudflare", "zones.ts");
const WRANGLER_TOML = join(REPO_ROOT, "web", "apps", "cianfhoghlaim-nua", "wrangler.toml");
const CF_API = "https://api.cloudflare.com/client/v4";

function loadDotEnv(): Record<string, string> {
  const out: Record<string, string> = {};
  const p = join(REPO_ROOT, ".env");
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

export async function syncCloudflare() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  logStep(`sync:cloudflare (dryRun=${dryRun})`);

  if (!existsSync(CF_PULUMI_FILE) || !existsSync(CF_ZONES_FILE)) {
    logError(`Missing Cloudflare Pulumi modules: ${CF_PULUMI_FILE}`);
    process.exit(1);
  }
  const src = readFileSync(CF_PULUMI_FILE, "utf8");
  const zonesSrc = readFileSync(CF_ZONES_FILE, "utf8");

  const primaryWafBlock = src.split("const customWafRules = [")[1]?.split("];")[0] ?? "";
  const wafSlotMatches = primaryWafBlock.match(/Slot \d+\/5:/g) ?? [];
  const hasRateLimit = src.includes('phase: "http_ratelimit"');
  const hasCacheRules = src.includes('phase: "http_request_cache_settings"');
  const hasCorsTransform = src.includes('phase: "http_response_headers_transform"');
  const hasBotFight = src.includes("cloudflare.BotManagement");
  const hasOriginPulls = src.includes("cloudflare.AuthenticatedOriginPullsSettings");
  const hasDnssec = src.includes("cloudflare.ZoneDnssec");
  const hasZeroTrustAccess = src.includes("cloudflare.ZeroTrustAccessApplication");
  const hasTunnel = src.includes("ZeroTrustTunnelCloudflared");
  const hasNoLegacyVisitorMtls = !src.includes("tls_client_auth:");
  const hasZeroWgDnsLeak = !src.includes('name: "wg"');

  const privateSubs = buildPangolinPrivateSubdomains("cianfhoghlaim.ie");
  const managedZones = buildManagedZones("cianfhoghlaim.ie", "https://www.facebook.com/CllrCarlCashman/");

  logOk(`Managed zones declared in zones.ts: ${managedZones.length} (${managedZones.map((z) => z.domain).join(", ")})`);
  logOk(`Primary Pulumi WAF custom slots: ${wafSlotMatches.length}/${FREE_TIER_LIMITS.maxCustomWafRules}`);
  logOk(`Pangolin private siteResources shielded in WAF Slot 2: ${privateSubs.length}`);
  logOk(`Zero public wg.* VPN DNS record (100% DNS obscurity): ${hasZeroWgDnsLeak ? "PASS" : "FAIL"}`);
  logOk(`Free-Tier Rate Limit (1/1): ${hasRateLimit ? "configured" : "MISSING"}`);
  logOk(`Free-Tier Cache Rules (<=10): ${hasCacheRules ? "configured" : "MISSING"}`);
  logOk(`Free-Tier Response Header Transform Rules (<=10): ${hasCorsTransform ? "configured" : "MISSING"}`);
  logOk(`Bot Fight Mode (BotManagement): ${hasBotFight ? "configured" : "MISSING"}`);
  logOk(`Authenticated Origin Pulls (Cloudflare->Origin mTLS): ${hasOriginPulls && hasNoLegacyVisitorMtls ? "configured" : "CHECK"}`);
  logOk(`DNSSEC & Zero Trust Access (<=50 seats) + cloudflared Tunnel: ${hasDnssec && hasZeroTrustAccess && hasTunnel ? "configured" : "CHECK"}`);

  if (wafSlotMatches.length > FREE_TIER_LIMITS.maxCustomWafRules) {
    logError(`Cloudflare Free Tier WAF limit exceeded (>${FREE_TIER_LIMITS.maxCustomWafRules} custom rules)`);
    process.exit(1);
  }
  if (!hasZeroWgDnsLeak || !hasNoLegacyVisitorMtls || !zonesSrc.includes("CLOUDFLARE_IPV4_CIDRS")) {
    logError("Cloudflare declarative security invariant failed (wg.* DNS leak or legacy tls_client_auth present).");
    process.exit(1);
  }

  if (existsSync(WRANGLER_TOML)) {
    const wText = readFileSync(WRANGLER_TOML, "utf8");
    const missingVerticals = DEMO_VERTICAL_SUBDOMAINS.filter(
      (sub) => !wText.includes(`${sub}.cianfhoghlaim.ie`),
    );
    logOk(
      `Wrangler Edge Worker config found (R2 soft cap=${wText.includes("8.5") ? "8.5 GB" : "check"}, vertical domains=${DEMO_VERTICAL_SUBDOMAINS.length - missingVerticals.length}/${DEMO_VERTICAL_SUBDOMAINS.length})`,
    );
  }

  const dotenv = loadDotEnv();
  const apiToken = process.env.CLOUDFLARE_API_TOKEN || dotenv.CLOUDFLARE_API_TOKEN || "";
  const apiKey = process.env.CLOUDFLARE_API_KEY || dotenv.CLOUDFLARE_API_KEY || "";
  const email = process.env.CLOUDFLARE_EMAIL || dotenv.CLOUDFLARE_EMAIL || "";

  let headers: Record<string, string> | null = null;
  if (apiKey && email) {
    headers = { "X-Auth-Key": apiKey, "X-Auth-Email": email, "Content-Type": "application/json" };
  } else if (apiToken) {
    headers = { Authorization: `Bearer ${apiToken}`, "Content-Type": "application/json" };
  }

  if (!headers) {
    logWarn("Cloudflare credentials not set in env/.env — completed declarative Free-Tier audit.");
    return;
  }

  try {
    const zResp = await fetch(`${CF_API}/zones?per_page=50`, { headers });
    if (!zResp.ok) {
      logWarn(`Cloudflare API /zones returned HTTP ${zResp.status}`);
      return;
    }
    const zPayload = (await zResp.json()) as {
      result?: Array<{ id: string; name: string; status: string }>;
    };
    const liveByDomain = new Map((zPayload.result ?? []).map((z) => [z.name, z]));

    for (const spec of managedZones) {
      const live = liveByDomain.get(spec.domain);
      if (!live) {
        if (spec.requiredInAccount) {
          logWarn(`Live zone '${spec.domain}' NOT FOUND in Cloudflare account`);
        } else {
          log(`  ℹ Optional zone '${spec.domain}' not yet onboarded (skipped)`);
        }
        continue;
      }

      const [rsResp, dnsResp, aopResp] = await Promise.all([
        fetch(`${CF_API}/zones/${live.id}/rulesets`, { headers }),
        fetch(`${CF_API}/zones/${live.id}/dns_records?per_page=100`, { headers }),
        fetch(`${CF_API}/zones/${live.id}/origin_tls_client_auth/settings`, { headers }),
      ]);

      const rsJson = rsResp.ok
        ? ((await rsResp.json()) as { result?: Array<{ phase?: string }> })
        : {};
      const dnsJson = dnsResp.ok
        ? ((await dnsResp.json()) as {
            result?: Array<{ type: string; name: string; proxied?: boolean }>;
          })
        : {};
      const aopJson = aopResp.ok
        ? ((await aopResp.json()) as { result?: { enabled?: boolean } })
        : {};

      const phases = new Set((rsJson.result ?? []).map((r) => r.phase).filter(Boolean));
      const unproxiedWeb = (dnsJson.result ?? []).filter(
        (r) =>
          (r.type === "A" || r.type === "AAAA" || r.type === "CNAME") &&
          !r.proxied &&
          !r.name.includes("_domainkey") &&
          !r.name.startsWith("_"),
      );
      const hasManagedWaf = phases.has("http_request_firewall_managed");
      const aopState = aopJson.result?.enabled ? "on" : "off";

      if (unproxiedWeb.length > 0) {
        logWarn(
          `[${spec.domain}] ${unproxiedWeb.length} unproxied web DNS record(s): ${unproxiedWeb.map((r) => `${r.type}:${r.name}`).join(", ")}`,
        );
      } else {
        logOk(
          `[${spec.domain}] 0 unproxied web DNS leaks | FreeManagedWAF=${hasManagedWaf} | OriginPulls=${aopState} | phases=${[...phases].join(",")}`,
        );
      }
    }
  } catch (e) {
    logWarn(`Cloudflare live probe skipped (${(e as Error).message})`);
  }
}
