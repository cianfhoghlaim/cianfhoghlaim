// bonneagar/iac/commands/sync-pangolin-observability.ts
// Reconciles Pangolin 1.18+ standalone health checks and uptime alert rules
// declared in bonneagar/pangolin/health-and-alerts.yaml.

import { readFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import YAML from "yaml";
import { PangolinClient } from "../clients/pangolin-client.ts";
import { CONFIG } from "../config.ts";
import { CLI_FLAGS, log, logStep, logOk, logSkip, logWarn } from "../cli.ts";
import type { PangolinHealthCheck, PangolinAlertRule } from "../models/pangolin.ts";

interface ObservabilityManifest {
  "site-nice-id": string;
  "health-checks": PangolinHealthCheck[];
  "alert-rules": PangolinAlertRule[];
}

export async function syncPangolinObservability() {
  logStep("iac:sync:pangolin-observability — reconcile Pangolin 1.18+ standalone health checks & alert rules");

  const here = dirname(fileURLToPath(import.meta.url));
  const manifestPath = join(here, "..", "..", "pangolin", "health-and-alerts.yaml");
  if (!existsSync(manifestPath)) {
    throw new Error(`Manifest not found: ${manifestPath}`);
  }

  const rawYaml = readFileSync(manifestPath, "utf-8").replace(
    /\$\{([A-Z0-9_]+):-([^}]*)\}/g,
    (_m, name: string, fallback: string) => process.env[name] ?? fallback,
  );
  const manifest = YAML.parse(rawYaml) as ObservabilityManifest;
  const checks = manifest["health-checks"] ?? [];
  const rules = manifest["alert-rules"] ?? [];
  const rawSiteNiceId = manifest["site-nice-id"];
  const siteNiceId =
    !rawSiteNiceId || rawSiteNiceId === "your-site-nice-id"
      ? CONFIG.pangolinMacbookSiteNiceId
      : rawSiteNiceId;

  log(`  manifest: ${checks.length} standalone health check(s), ${rules.length} alert rule(s) on site '${siteNiceId}'`);

  if (CLI_FLAGS.dryRun || !CONFIG.pangolinApiKey) {
    if (!CONFIG.pangolinApiKey && !CLI_FLAGS.dryRun) {
      logWarn("PANGOLIN_API_KEY not set — falling back to dry-run validation mode");
    }
    for (const hc of checks) {
      logOk(`[dry-run] health-check '${hc.name}' (${hc.type.toUpperCase()} -> ${hc.target}, every ${hc.intervalSecs ?? 30}s)`);
    }
    for (const ar of rules) {
      logOk(`[dry-run] alert-rule '${ar.name}' (${ar.sourceType}:${ar.sourceNiceId ?? ar.sourceId} on ${ar.trigger} -> ${ar.actions.length} action(s))`);
    }
    return;
  }

  const client = new PangolinClient();
  const sitesResp = await client.listSites();
  const site = sitesResp.data.sites.find((s) => s.niceId === siteNiceId || s.name === siteNiceId);
  const resolvedSiteId = site?.siteId ?? site?.id;
  if (!resolvedSiteId) {
    throw new Error(`Could not resolve Pangolin site niceId '${siteNiceId}' in org '${CONFIG.pangolinOrgId}'`);
  }

  const existingChecksResp = await client.listHealthChecks().catch(() => ({ data: { healthChecks: [] } }));
  const existingCheckNames = new Set(existingChecksResp.data.healthChecks.map((c) => c.name));

  for (const hc of checks) {
    if (existingCheckNames.has(hc.name)) {
      logSkip(`health-check:${hc.name}`, "already exists");
      continue;
    }
    await client.createHealthCheck({ ...hc, siteId: resolvedSiteId, enabled: hc.enabled ?? true });
    logOk(`created standalone health-check '${hc.name}'`);
  }

  const existingRulesResp = await client.listAlertRules().catch(() => ({ data: { alertRules: [] } }));
  const existingRuleNames = new Set(existingRulesResp.data.alertRules.map((r) => r.name));

  for (const ar of rules) {
    if (existingRuleNames.has(ar.name)) {
      logSkip(`alert-rule:${ar.name}`, "already exists");
      continue;
    }
    await client.createAlertRule({ ...ar, enabled: ar.enabled ?? true });
    logOk(`created alert-rule '${ar.name}'`);
  }
}
