// bonneagar/iac/commands/sync-google-oauth.ts
// Zero-secret validator & Infisical contract check for Google Workspace Desktop OAuth credentials.

import * as fs from "node:fs";
import * as path from "node:path";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import { ensureInfisicalAuth } from "../auth.ts";

const REQUIRED_INFISICAL_REFS: ReadonlyArray<{ envVar: string; key: string; secretPath: string }> = [
  {
    envVar: "GOOGLE_WORKSPACE_OAUTH_CLIENT_JSON",
    key: "oauth_client_json",
    secretPath: "/google-workspace",
  },
  {
    envVar: "GOOGLE_WORKSPACE_OAUTH_CLIENT_ID",
    key: "oauth_client_id",
    secretPath: "/google-workspace",
  },
  {
    envVar: "GOOGLE_WORKSPACE_OAUTH_CLIENT_SECRET",
    key: "oauth_client_secret",
    secretPath: "/google-workspace",
  },
];

export async function syncGoogleOauth(): Promise<void> {
  logStep("sync:google-oauth");

  const repoRoot = path.resolve(import.meta.dir, "../../..");
  const templatePath = path.join(repoRoot, ".infisical.env");

  if (!fs.existsSync(templatePath)) {
    logError(`Missing ${templatePath}`);
    process.exitCode = 1;
    return;
  }

  const templateContent = fs.readFileSync(templatePath, "utf8");
  let missingRefs = 0;
  for (const ref of REQUIRED_INFISICAL_REFS) {
    const expectedUri = `infisical://dev-baile${ref.secretPath}/${ref.key}`;
    if (templateContent.includes(`${ref.envVar}=${expectedUri}`)) {
      logOk(`.infisical.env declares ${ref.envVar} -> ${expectedUri}`);
    } else {
      logError(`.infisical.env missing ${ref.envVar}=${expectedUri}`);
      missingRefs++;
    }
  }

  if (missingRefs > 0) {
    process.exitCode = 1;
    return;
  }

  if (CLI_FLAGS.dryRun) {
    log("  --dry-run: verified .infisical.env Google OAuth contract (skipping live Infisical query)");
    return;
  }

  const projectId = process.env.INFISICAL_PROJECT_ID || "";
  if (!projectId) {
    logWarn("INFISICAL_PROJECT_ID not set; skipping live Infisical vault check");
    return;
  }

  const client = await ensureInfisicalAuth();
  let missingSecrets = 0;
  for (const envSlug of ["dev-baile", "dev"]) {
    for (const ref of REQUIRED_INFISICAL_REFS) {
      try {
        const existing = await client.getSecret({
          projectId,
          environment: envSlug,
          secretName: ref.key,
          secretPath: ref.secretPath,
        });
        if (existing) {
          logOk(`[${envSlug}] ${ref.secretPath}/${ref.key} present (zero-secret check)`);
        } else {
          logWarn(`[${envSlug}] ${ref.secretPath}/${ref.key} missing — run 'mise run secrets:google-oauth'`);
          missingSecrets++;
        }
      } catch (err) {
        logError(`[${envSlug}] ${ref.secretPath}/${ref.key} lookup failed`, err);
        missingSecrets++;
      }
    }
  }

  if (missingSecrets > 0) {
    process.exitCode = 1;
  }
}
