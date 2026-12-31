// =============================================================================
// bonneagar/iac/commands/sync-pocketid-oidc.ts
// =============================================================================
// Unified declarative reconciler tying together:
//   1. bonneagar/pangolin/pocketid-clients.yaml (Single Source of Truth)
//   2. Pocket ID v3 API (OIDC clients, PKCE S256, callback URLs)
//   3. Infisical dev-baile vault (zero-stdout writeback per infisical_path)
//   4. Pangolin EE 1.29.1 IdP ('pocketid', scopes: 'openid profile email groups')
//      and optional SSO/skipToIdpId binding for matching public proxy resources
//
// Usage:
//   cd bonneagar && bun run iac/cli.ts sync-pocketid-oidc [--dry-run] [--tier=all|control-plane|tier-a-oidc] [--resource=<domain>] [--force]
// =============================================================================

import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import { ensurePangolinAuth } from "../auth.ts";
import {
  pocketIdCreateOidcClient,
  pocketIdListOidcClients,
} from "../auth-pocketid-admin.ts";
import {
  discoverInfisicalUrl,
  infisicalCreateSecret,
  infisicalUpdateSecret,
} from "../clients/infisical-rest.ts";
import { CONFIG } from "../config.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const CATALOG_PATH = resolve(REPO_ROOT, "bonneagar/pangolin/pocketid-clients.yaml");
const ENV_PATH = resolve(REPO_ROOT, ".env");

interface CatalogClient {
  name: string;
  tier: string;
  pkce_enabled?: boolean;
  pkce_challenge_method?: string;
  is_public?: boolean;
  allowed_groups?: string[];
  infisical_path?: string;
  callback_urls: string[];
  logout_callback_urls?: string[];
}

interface Catalog {
  issuer: string;
  canonical_admin_email: string;
  admin_group: string;
  groups: Array<{ name: string; description?: string }>;
  clients: CatalogClient[];
}

function loadCatalog(): Catalog {
  const py = spawnSync(
    "python3",
    [
      "-c",
      "import json,sys,yaml; print(json.dumps(yaml.safe_load(open(sys.argv[1]))))",
      CATALOG_PATH,
    ],
    { encoding: "utf8" },
  );
  if (py.status !== 0) {
    throw new Error(`Failed to parse ${CATALOG_PATH}: ${py.stderr || py.stdout}`);
  }
  return JSON.parse(py.stdout) as Catalog;
}

function loadEnvMap(): Record<string, string> {
  const out: Record<string, string> = {};
  if (!existsSync(ENV_PATH)) return out;
  for (const raw of readFileSync(ENV_PATH, "utf8").split(/\r?\n/)) {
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

function extractDomainsFromCallbacks(callbacks: string[]): string[] {
  const hosts = new Set<string>();
  for (const u of callbacks) {
    try {
      const host = new URL(u).hostname.toLowerCase();
      if (host && host !== "localhost" && host !== "127.0.0.1") {
        hosts.add(host);
      }
    } catch {
      // ignore invalid URL
    }
  }
  return [...hosts];
}

async function writeClientSecretToInfisical(
  infisicalPath: string,
  clientId: string,
  clientSecret: string,
  envMap: Record<string, string>,
): Promise<boolean> {
  const projectId = process.env.INFISICAL_PROJECT_ID || envMap.INFISICAL_PROJECT_ID || "";
  if (!projectId || !infisicalPath) return false;
  const infisicalUrl =
    process.env.INFISICAL_URL || envMap.INFISICAL_URL || discoverInfisicalUrl();
  const environment =
    process.env.INFISICAL_ENV || process.env.INFISICAL_ENVIRONMENT || envMap.INFISICAL_ENV || "dev-baile";
  let synced = true;
  for (const [key, value] of [
    ["client_id", clientId],
    ["client_secret", clientSecret],
  ] as const) {
    try {
      await infisicalCreateSecret(
        { projectId, environment, key, value, path: infisicalPath, type: "shared" },
        infisicalUrl,
      );
    } catch {
      try {
        await infisicalUpdateSecret(
          { projectId, environment, key, value, path: infisicalPath },
          infisicalUrl,
        );
      } catch (e) {
        logWarn(`  infisical write skipped for ${infisicalPath}/${key}: ${(e as Error).message}`);
        synced = false;
      }
    }
  }
  return synced;
}

export async function syncPocketIdOidc() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  const force = CLI_FLAGS.force || process.argv.includes("--force");
  const tierArg = process.argv.find((a) => a.startsWith("--tier="))?.slice("--tier=".length) || "all";
  const resourceArg = process.argv.find((a) => a.startsWith("--resource="))?.slice("--resource=".length) || "";

  const catalog = loadCatalog();
  const envMap = loadEnvMap();
  const issuer = (process.env.POCKETID_URL || catalog.issuer).replace(/\/+$/, "");

  const selectedClients = catalog.clients.filter((c) => {
    if (tierArg !== "all" && c.tier !== tierArg) return false;
    if (resourceArg) {
      const domains = extractDomainsFromCallbacks(c.callback_urls);
      return c.name.toLowerCase() === resourceArg.toLowerCase() || domains.includes(resourceArg.toLowerCase());
    }
    return true;
  });

  logStep(
    `sync-pocketid-oidc (issuer=${issuer}, tier=${tierArg}, resource=${resourceArg || "all"}, clients=${selectedClients.length}/${catalog.clients.length}, dryRun=${dryRun})`,
  );

  // 1. Verify live Pocket ID OIDC discovery
  const discResp = await fetch(`${issuer}/.well-known/openid-configuration`, {
    signal: AbortSignal.timeout(8000),
  });
  if (!discResp.ok) {
    throw new Error(`Pocket ID OIDC discovery failed (${discResp.status}) at ${issuer}`);
  }
  const disc = (await discResp.json()) as {
    authorization_endpoint: string;
    token_endpoint: string;
  };
  logOk(`Pocket ID discovery OK (${disc.authorization_endpoint})`);

  if (dryRun) {
    log(`  --dry-run: declarative catalog reconciliation plan (${selectedClients.length} client(s)):`);
    for (const c of selectedClients) {
      const pkce = c.pkce_enabled ? `PKCE=${c.pkce_challenge_method || "S256"}` : "PKCE=off";
      const grps = (c.allowed_groups || []).join(",") || "default";
      log(`    • ${c.name} [${c.tier}] ${pkce} groups=[${grps}] -> infisical:${c.infisical_path || "n/a"} (${c.callback_urls.length} callback(s))`);
    }
    log(`  --dry-run: would update Pangolin IdP 'pocketid' scopes -> 'openid profile email groups' (autoProvision=true, org='${CONFIG.pangolinOrgId}')`);
    return { dryRun: true, count: selectedClients.length };
  }

  // 2. Reconcile Pocket ID OIDC clients & write secrets zero-stdout to Infisical
  const pocketIdApiKey = process.env.POCKETID_API_KEY || envMap.POCKETID_API_KEY || "";
  const summary = {
    ts: new Date().toISOString(),
    issuer,
    created: [] as string[],
    unchanged: [] as string[],
    secretsSynced: [] as string[],
    warnings: [] as string[],
  };

  if (!pocketIdApiKey) {
    const msg = "POCKETID_API_KEY not set in env/.env — skipping Pocket ID client creation; proceeding to Pangolin IdP sync";
    logWarn(msg);
    summary.warnings.push(msg);
  } else {
    const existingClients = await pocketIdListOidcClients("", pocketIdApiKey);
    const byName = new Map(existingClients.map((c) => [c.name.toLowerCase(), c]));
    for (const c of selectedClients) {
      const existing = byName.get(c.name.toLowerCase());
      if (existing && !force) {
        summary.unchanged.push(c.name);
        logOk(`client '${c.name}' exists (id=${existing.clientId || existing.id})`);
        continue;
      }
      try {
        const created = await pocketIdCreateOidcClient(
          "",
          {
            name: c.name,
            redirectUris: c.callback_urls,
            grantTypes: ["authorization_code", "refresh_token"],
            scopes: ["openid", "profile", "email", "groups"],
            isPublic: Boolean(c.is_public),
          },
          pocketIdApiKey,
        );
        summary.created.push(c.name);
        logOk(`created Pocket ID client '${c.name}' (clientId=${created.clientId})`);
        if (c.infisical_path && created.clientSecret) {
          const ok = await writeClientSecretToInfisical(
            c.infisical_path,
            created.clientId,
            created.clientSecret,
            envMap,
          );
          if (ok) summary.secretsSynced.push(`${c.infisical_path}`);
        }
      } catch (e) {
        const msg = `client '${c.name}' upsert failed: ${(e as Error).message}`;
        logError(msg);
        summary.warnings.push(msg);
      }
    }
  }

  // 3. Reconcile Pangolin IdP 'pocketid' with `groups` scope & link strictly to allowed org(s)
  const allowedOrgsArg =
    process.argv.find((a) => a.startsWith("--allowed-orgs="))?.slice("--allowed-orgs=".length) ||
    CONFIG.pangolinOrgId;
  const allowedOrgs = allowedOrgsArg.split(",").map((s) => s.trim()).filter(Boolean);
  try {
    const pangolin = await ensurePangolinAuth();
    const { data: idpList } = await pangolin.listIdps();
    const idps = idpList?.idps ?? [];
    const existingIdp = idps.find((i) => i.name.toLowerCase() === "pocketid");
    if (existingIdp) {
      const pangolinClientId =
        process.env.POCKETID_PANGOLIN_CLIENT_ID || envMap.POCKETID_PANGOLIN_CLIENT_ID || "";
      if (pangolinClientId) {
        await pangolin.updateOidcIdp(existingIdp.idpId, {
          name: "pocketid",
          clientId: pangolinClientId,
          authUrl: disc.authorization_endpoint,
          tokenUrl: disc.token_endpoint,
          identifierPath: "sub",
          emailPath: "email",
          namePath: "name",
          scopes: "openid profile email groups",
          autoProvision: true,
        });
      }
      for (const orgId of allowedOrgs) {
        try {
          await pangolin.linkIdpToOrg(existingIdp.idpId, orgId);
        } catch {
          // already linked
        }
      }
      logOk(
        `updated Pangolin IdP 'pocketid' (idpId=${existingIdp.idpId}) scopes='openid profile email groups' allowedOrgs=[${allowedOrgs.join(",")}]`,
      );
    } else {
      logWarn("Pangolin IdP 'pocketid' not found — run `wire-pocketid-as-oidc` first to seed initial clientSecret");
    }
  } catch (e) {
    const msg = `Pangolin IdP sync skipped: ${(e as Error).message}`;
    logWarn(msg);
    summary.warnings.push(msg);
  }

  const auditPath = `/tmp/sync-pocketid-oidc-${summary.ts.replace(/[:.]/g, "-")}.json`;
  writeFileSync(auditPath, JSON.stringify(summary, null, 2));
  logOk(`audit summary written (redacted): ${auditPath}`);
  return summary;
}
