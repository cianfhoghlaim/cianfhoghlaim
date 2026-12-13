// bonneagar/iac/commands/sync-sites.ts — Sync Pangolin sites via Integrations API
// The missing 3rd layer of the IaC:
//   - iac:sync:secrets    → secrets
//   - iac:sync:resources  → private resources
//   - iac:sync:sites      → sites (this file)
//
// Walks stacks/*/site.yaml; for each site declared:
//   1. Check if the site already exists via GET /org/{orgId}/site/{niceId}
//   2. If not, POST /org/{orgId}/site → returns { id, newtId, newtSecret }
//   3. Write newtId + newtSecret back to .infisical.env as
//      {infisicalSecretPrefix}_ID + {infisicalSecretPrefix}_SECRET
//      (or via the Infisical client if a machine identity is configured)
//
// The returned credentials are what deploy-newt-bunchloch-v2 /
// deploy-pangolin-newt-arm1-oci read at startup time (via Locket from
// Infisical).
//
// Companion openspec change: 2026-07-14-iac-sync-sites-pangolin-integrations-api-v1
// =============================================================================

import { log, logStep, logOk, logError, logWarn } from "../cli.ts";
import { discoverSites } from "../sources/discover-sites.ts";
import { ensurePangolinAuth } from "../auth.ts";
import { discoverInfisicalUrl, infisicalCreateSecret, infisicalUpdateSecret } from "../clients/infisical-rest.ts";
import { CONFIG } from "../config.ts";
import { CLI_FLAGS } from "../cli.ts";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";

export async function syncSites() {
  logStep("sync-sites");

  const sites = discoverSites();
  if (sites.length === 0) {
    logWarn("no sites discovered in any stack's site.yaml");
    return;
  }
  log(`  discovered ${sites.length} site(s)`);

  if (CLI_FLAGS.dryRun) {
    for (const s of sites) {
      log(`    --dry-run: would provision site ${s.niceId} (${s.name})`);
    }
    return;
  }

  const pangolin = await ensurePangolinAuth();

  for (const s of sites) {
    try {
      const existing = await pangolin.getSite(s.niceId).catch(() => null);
      let siteId: number;
      let newtId: string;
      let newtSecret: string;

      if (existing) {
        logOk(`${s.niceId} (already exists, id=${existing.id ?? (existing as { siteId?: number }).siteId})`);
        siteId = existing.id ?? (existing as { siteId?: number }).siteId ?? 0;
        newtId = "(existing — see Pangolin UI or use Site Provisioning Key)";
        newtSecret = "(existing — see Pangolin UI or use Site Provisioning Key)";
      } else {
        const { data: defaults } = await pangolin.pickSiteDefaults();
        const created = await pangolin.createSite({
          name: s.name,
          niceId: s.niceId,
          address: s.address ?? defaults.clientAddress,
          subnet: defaults.subnet,
          newtId: defaults.newtId,
          secret: defaults.newtSecret,
          type: (s.type as "newt" | "wireguard" | "local") ?? "newt",
        });
        siteId = created.data?.siteId ?? created.data?.id ?? 0;
        newtId = created.data?.newtId ?? defaults.newtId ?? "";
        newtSecret = created.data?.newtSecret ?? defaults.newtSecret ?? "";
        logOk(`${s.niceId} (created, id=${siteId}, newtId=${newtId.slice(0, 8)}...)`);

        if (s.infisicalSecretPrefix && (newtId || newtSecret)) {
          await writebackCredentials(s, newtId, newtSecret);
        }
      }
    } catch (e) {
      logError(`${s.niceId}`, e);
    }
  }
}

async function writebackCredentials(
  site: { niceId: string; infisicalSecretPrefix?: string; infisicalSecretPath?: string },
  newtId: string,
  newtSecret: string,
) {
  const prefix = site.infisicalSecretPrefix ?? `PANGOLIN_NEWT_${site.niceId.toUpperCase().replace(/-/g, "_")}`;
  const path = site.infisicalSecretPath ?? `/pangolin/sites/${site.niceId}`;
  const idVar = `${prefix}_ID`;
  const secretVar = `${prefix}_SECRET`;

  // 1. Always write to local .env (fixed double-write bug)
  const envPath = join(import.meta.dir, "../../../.env");
  if (existsSync(envPath)) {
    let content = readFileSync(envPath, "utf8");
    content = upsertEnvVar(content, idVar, newtId);
    content = upsertEnvVar(content, secretVar, newtSecret);
    writeFileSync(envPath, content);
    logOk(`  wrote ${idVar} + ${secretVar} to local .env`);
  }

  // 2. Write to Infisical vault via infisical-rest.ts (so Locket sidecars pick it up)
  const projectId = CONFIG.infisicalProjectId || process.env.INFISICAL_PROJECT_ID;
  if (projectId) {
    const infisicalUrl = process.env.INFISICAL_URL ?? discoverInfisicalUrl();
    const environment = CONFIG.infisicalEnvironment || process.env.INFISICAL_ENVIRONMENT || "dev";
    for (const [key, value] of [
      [idVar, newtId],
      [secretVar, newtSecret],
    ] as const) {
      try {
        await infisicalCreateSecret({ projectId, environment, key, value, path, type: "shared" }, infisicalUrl);
      } catch {
        try {
          await infisicalUpdateSecret({ projectId, environment, key, value, path }, infisicalUrl);
        } catch (e) {
          logWarn(`  infisical writeback skipped for ${key}: ${(e as Error).message}`);
        }
      }
    }
    logOk(`  synced ${idVar} + ${secretVar} to Infisical ${path}`);
  } else {
    logWarn("  INFISICAL_PROJECT_ID not set — skipped Infisical writeback");
  }
}

function upsertEnvVar(content: string, key: string, value: string): string {
  const escaped = value.replace(/\\/g, "\\\\").replace(/"/g, '\\"');
  const line = `${key}="${escaped}"`;
  const regex = new RegExp(`^${key}=.*$`, "m");
  if (regex.test(content)) {
    return content.replace(regex, line);
  }
  return content + "\n" + line;
}
