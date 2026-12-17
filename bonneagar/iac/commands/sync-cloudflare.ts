// bonneagar/iac/commands/sync-cloudflare.ts — Free-Tier Cloudflare Perimeter & Edge Validator
// Audits declarative Cloudflare Free-Tier limits in `bonneagar/iac/pulumi/cloudflare/index.ts`,
// `web/apps/cianfhoghlaim-nua/wrangler.toml`, and optional live Cloudflare REST posture.

import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const CF_PULUMI_FILE = join(REPO_ROOT, "bonneagar", "iac", "pulumi", "cloudflare", "index.ts");
const WRANGLER_TOML = join(REPO_ROOT, "web", "apps", "cianfhoghlaim-nua", "wrangler.toml");

export async function syncCloudflare() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  logStep(`sync:cloudflare (dryRun=${dryRun})`);

  if (!existsSync(CF_PULUMI_FILE)) {
    logError(`Missing Cloudflare Pulumi module: ${CF_PULUMI_FILE}`);
    process.exit(1);
  }
  const src = readFileSync(CF_PULUMI_FILE, "utf8");

  const wafSlotMatches = src.match(/Slot \d+\/5:/g) ?? [];
  const hasRateLimit = src.includes('phase: "http_ratelimit"');
  const hasCacheRules = src.includes('phase: "http_request_cache_settings"');
  const hasCorsTransform = src.includes('phase: "http_response_headers_transform"');
  const hasPrivateShield = src.includes("/api/ipad-exams/") && src.includes("/api/hitl/");
  const hasAiCrawlControl = src.includes("GPTBot") && src.includes("ClaudeBot");
  const hasTunnel = src.includes("ZeroTrustTunnelCloudflared");

  logOk(`Pulumi WAF custom slots declared: ${wafSlotMatches.length}/5 (Free Tier max: 5)`);
  logOk(`Free-Tier Rate Limit (1/1): ${hasRateLimit ? "configured" : "MISSING"}`);
  logOk(`Free-Tier PDF Cache Rules: ${hasCacheRules ? "configured" : "MISSING"}`);
  logOk(`Free-Tier CORS Transform Rules: ${hasCorsTransform ? "configured" : "MISSING"}`);
  logOk(`Pangolin Private-Surface Edge Shield: ${hasPrivateShield ? "configured" : "MISSING"}`);
  logOk(`AI Crawl Control: ${hasAiCrawlControl ? "configured" : "MISSING"}`);
  logOk(`Declarative Zero Trust cloudflared Tunnel: ${hasTunnel ? "configured" : "MISSING"}`);

  if (wafSlotMatches.length > 5) {
    logError("Cloudflare Free Tier WAF limit exceeded (>5 custom rules)");
    process.exit(1);
  }

  if (existsSync(WRANGLER_TOML)) {
    const wText = readFileSync(WRANGLER_TOML, "utf8");
    logOk(`Wrangler Edge Worker config found (R2 soft cap=${wText.includes("8.5") ? "8.5 GB" : "check"})`);
  }

  const cfToken = process.env.CLOUDFLARE_API_TOKEN ?? "";
  const cfZone = process.env.CLOUDFLARE_ZONE_ID ?? "";
  if (!cfToken || !cfZone) {
    logWarn("CLOUDFLARE_API_TOKEN / CLOUDFLARE_ZONE_ID not set — completed declarative Free-Tier audit.");
    log("  To apply live: cd bonneagar/iac/pulumi/cloudflare && pulumi preview");
    return;
  }

  try {
    const resp = await fetch(`https://api.cloudflare.com/client/v4/zones/${cfZone}/rulesets`, {
      headers: { Authorization: `Bearer ${cfToken}` },
    });
    if (resp.ok) {
      const payload = (await resp.json()) as { result?: Array<{ phase?: string; name?: string }> };
      const phases = (payload.result ?? []).map((r) => r.phase).filter(Boolean);
      logOk(`Live Cloudflare Zone rulesets (${phases.length}): ${[...new Set(phases)].join(", ")}`);
    } else {
      logWarn(`Cloudflare API returned HTTP ${resp.status}`);
    }
  } catch (e) {
    logWarn(`Cloudflare live probe skipped (${(e as Error).message})`);
  }
}
