// =============================================================================
// bonneagar/iac/commands/reconcile-public-resources.ts
// =============================================================================
// Audits and locks down unguarded public proxy resources (`resources` table)
// via the Pangolin Integrations API (`--dry-run` default-safe reporting).
// =============================================================================

import { CLI_FLAGS, log, logOk, logStep, logWarn } from "../cli.ts";
import { ensurePangolinAuth } from "../auth.ts";
import { CONFIG } from "../config.ts";

export async function reconcilePublicResources() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  const org = CONFIG.pangolinOrgId;
  logStep(`pangolin:lock-public-resources (org=${org}, dryRun=${dryRun})`);

  const pangolin = await ensurePangolinAuth();
  const res = (await (pangolin as unknown as {
    request: (method: string, path: string, body?: unknown) => Promise<{
      data?: { resources?: Array<{ resourceId: number; niceId: string; fullDomain: string; enabled: boolean; sso?: boolean; mtlsEnabled?: boolean; applyRules?: boolean }> };
    }>;
  }).request("GET", `/org/${org}/resources`)) ?? {};

  const rows = res.data?.resources ?? [];
  const exposed = rows.filter(
    (r) => r.enabled && !r.sso && !r.mtlsEnabled && !r.applyRules,
  );
  if (exposed.length === 0) {
    logOk(`All ${rows.length} public proxy resource(s) have SSO, mTLS, or rules enabled.`);
    return { total: rows.length, exposed: 0 };
  }

  for (const r of exposed) {
    if (dryRun) {
      logWarn(`  [dry-run] would enable sso=true on '${r.niceId}' (${r.fullDomain}, id=${r.resourceId})`);
    } else {
      await (pangolin as unknown as {
        request: (method: string, path: string, body?: unknown) => Promise<unknown>;
      }).request("POST", `/resource/${r.resourceId}`, { sso: true });
      logOk(`  enabled sso=true on '${r.niceId}' (${r.fullDomain})`);
    }
  }
  log(`Done: ${exposed.length}/${rows.length} public resource(s) flagged.`);
  return { total: rows.length, exposed: exposed.length };
}
