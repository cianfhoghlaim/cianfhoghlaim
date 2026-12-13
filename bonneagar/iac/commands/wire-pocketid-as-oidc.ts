// bonneagar/iac/commands/wire-pocketid-as-oidc.ts — Idempotent Pocket ID <-> Pangolin 1.28.3 OIDC wiring
//
// Replaces the missing scripts/wire-pocketid-pangolin-komodo.sh wrapper with a
// native TypeScript orchestrator backed by:
//   1. Live Pocket ID OIDC discovery (`https://auth.<domain>/.well-known/openid-configuration`)
//   2. Pocket ID v2.19+ admin API (`X-API-Key: $POCKETID_API_KEY`) to ensure OIDC clients
//      for Pangolin, Komodo, and bons-iac
//   3. Pangolin 1.28.3 Integrations API (`GET /v1/idp`, `PUT /v1/idp/oidc`,
//      `POST /v1/idp/{idpId}/oidc`, `PUT /v1/idp/{idpId}/org/{orgId}`)
//   4. Infisical REST + local `.env` credential writeback

import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { log, logStep, logOk, logError, logWarn, CLI_FLAGS } from "../cli.ts";
import { ensurePangolinAuth } from "../auth.ts";
import {
  pocketIdListOidcClients,
  pocketIdCreateOidcClient,
} from "../auth-pocketid-admin.ts";
import {
  discoverInfisicalUrl,
  infisicalCreateSecret,
  infisicalUpdateSecret,
} from "../clients/infisical-rest.ts";
import { CONFIG } from "../config.ts";

interface OidcDiscovery {
  issuer: string;
  authorization_endpoint: string;
  token_endpoint: string;
  userinfo_endpoint?: string;
}

const ENV_PATH = join(import.meta.dir, "../../../.env");

export async function wirePocketIdAsOidc(opts?: Partial<{
  domain: string;
  force: boolean;
  dryRun: boolean;
}>) {
  const domainArg = process.argv.find((a) => a.startsWith("--domain="))?.slice("--domain=".length);
  const domain = opts?.domain || domainArg || process.env.PANGOLIN_DOMAIN || "cianfhoghlaim.ie";
  const force = opts?.force ?? process.argv.includes("--force");
  const dryRun = opts?.dryRun ?? CLI_FLAGS.dryRun ?? process.argv.includes("--dry-run");
  const issuerBase = (process.env.POCKETID_URL ?? `https://auth.${domain}`).replace(/\/$/, "");
  const pangolinCallback = `https://pangolin.${domain}/api/v1/auth/oidc/callback`;
  const komodoCallback = `https://komodo.${domain}/auth/oidc/callback`;

  logStep(`wire-pocketid-as-oidc (domain=${domain}, dryRun=${dryRun})`);

  // 1. Live OIDC discovery from Pocket ID (prevents wrong authUrl/tokenUrl drift)
  const discResp = await fetch(`${issuerBase}/.well-known/openid-configuration`, {
    signal: AbortSignal.timeout(8000),
  });
  if (!discResp.ok) {
    throw new Error(`Pocket ID OIDC discovery failed (${discResp.status}) at ${issuerBase}`);
  }
  const disc = (await discResp.json()) as OidcDiscovery;
  logOk(`Pocket ID discovery OK: authUrl=${disc.authorization_endpoint}, tokenUrl=${disc.token_endpoint}`);

  if (dryRun) {
    log(`  --dry-run: would ensure Pocket ID OIDC clients for:`);
    log(`    - pangolin (callback: ${pangolinCallback})`);
    log(`    - komodo   (callback: ${komodoCallback})`);
    log(`  --dry-run: would upsert Pangolin IdP 'pocketid' via /v1/idp/{idpId}/oidc and link to org '${CONFIG.pangolinOrgId}'`);
    return { dryRun: true, discovery: disc };
  }

  // 2. Ensure Pocket ID OIDC clients exist
  const pocketIdApiKey = process.env.POCKETID_API_KEY ?? "";
  let pangolinClientId = process.env.POCKETID_PANGOLIN_CLIENT_ID ?? "";
  let pangolinClientSecret = process.env.POCKETID_PANGOLIN_CLIENT_SECRET ?? "";

  if (pocketIdApiKey) {
    const clients = await pocketIdListOidcClients("", pocketIdApiKey);
    const existingPangolin = clients.find((c) => c.name.toLowerCase() === "pangolin");
    if (existingPangolin && !force) {
      pangolinClientId = existingPangolin.clientId || existingPangolin.id;
      logOk(`Pocket ID client 'pangolin' already exists (id=${pangolinClientId})`);
    } else {
      const created = await pocketIdCreateOidcClient(
        "",
        {
          name: "pangolin",
          redirectUris: [pangolinCallback],
          grantTypes: ["authorization_code", "refresh_token"],
          scopes: ["openid", "profile", "email"],
          isPublic: false,
        },
        pocketIdApiKey,
      );
      pangolinClientId = created.clientId;
      pangolinClientSecret = created.clientSecret;
      logOk(`Created Pocket ID OIDC client 'pangolin' (clientId=${pangolinClientId})`);
      await writeOidcCreds("POCKETID_PANGOLIN", pangolinClientId, pangolinClientSecret, "/pocketid/clients/pangolin");
    }

    const existingKomodo = clients.find((c) => c.name.toLowerCase() === "komodo");
    if (existingKomodo && !force) {
      logOk(`Pocket ID client 'komodo' already exists (id=${existingKomodo.clientId || existingKomodo.id})`);
    } else {
      const created = await pocketIdCreateOidcClient(
        "",
        {
          name: "komodo",
          redirectUris: [komodoCallback],
          grantTypes: ["authorization_code", "refresh_token"],
          scopes: ["openid", "profile", "email"],
          isPublic: false,
        },
        pocketIdApiKey,
      );
      logOk(`Created Pocket ID OIDC client 'komodo' (clientId=${created.clientId})`);
      await writeOidcCreds("POCKETID_KOMODO", created.clientId, created.clientSecret, "/pocketid/clients/komodo");
    }
  } else {
    logWarn("POCKETID_API_KEY not set — reusing POCKETID_PANGOLIN_CLIENT_ID/SECRET from env");
  }

  if (!pangolinClientId) {
    throw new Error("Missing Pangolin OIDC clientId — set POCKETID_API_KEY or POCKETID_PANGOLIN_CLIENT_ID in .env");
  }

  // 3. Upsert Pocket ID OIDC IdP in Pangolin 1.28.3 Integrations API & link to org
  const pangolin = await ensurePangolinAuth();
  const { data: idpList } = await pangolin.listIdps();
  const idps = idpList?.idps ?? [];
  const existingIdp = idps.find((i) => i.name.toLowerCase() === "pocketid");

  const oidcPayload = {
    name: "pocketid",
    clientId: pangolinClientId,
    ...(pangolinClientSecret ? { clientSecret: pangolinClientSecret } : {}),
    authUrl: disc.authorization_endpoint,
    tokenUrl: disc.token_endpoint,
    identifierPath: "sub",
    emailPath: "email",
    namePath: "name",
    scopes: "openid profile email",
    autoProvision: true,
  };

  let idpId: number;
  if (existingIdp) {
    await pangolin.updateOidcIdp(existingIdp.idpId, oidcPayload);
    idpId = existingIdp.idpId;
    logOk(`Updated Pangolin OIDC IdP 'pocketid' (idpId=${idpId}) with authUrl=${disc.authorization_endpoint}`);
  } else {
    if (!pangolinClientSecret) {
      throw new Error("Creating a new Pangolin OIDC IdP requires clientSecret (set POCKETID_API_KEY or POCKETID_PANGOLIN_CLIENT_SECRET)");
    }
    const created = await pangolin.createOidcIdp({ ...oidcPayload, clientSecret: pangolinClientSecret });
    idpId = created.data.idpId;
    logOk(`Created Pangolin OIDC IdP 'pocketid' (idpId=${idpId})`);
  }

  // 4. Ensure IdP is linked to the target org
  try {
    await pangolin.linkIdpToOrg(idpId, CONFIG.pangolinOrgId);
    logOk(`Linked IdP ${idpId} ('pocketid') to org '${CONFIG.pangolinOrgId}'`);
  } catch (e) {
    logWarn(`linkIdpToOrg returned: ${(e as Error).message} (may already be linked)`);
  }

  const audit = {
    ts: new Date().toISOString(),
    domain,
    idpId,
    orgId: CONFIG.pangolinOrgId,
    authUrl: disc.authorization_endpoint,
    tokenUrl: disc.token_endpoint,
  };
  const auditPath = `/tmp/wire-pocketid-pangolin-komodo-${audit.ts.replace(/[:.]/g, "-")}.json`;
  writeFileSync(auditPath, JSON.stringify(audit, null, 2));
  logOk(`audit record: ${auditPath}`);
  return audit;
}

async function writeOidcCreds(prefix: string, clientId: string, clientSecret: string, infisicalPath: string) {
  if (existsSync(ENV_PATH)) {
    let content = readFileSync(ENV_PATH, "utf8");
    content = upsertEnvVar(content, `${prefix}_CLIENT_ID`, clientId);
    content = upsertEnvVar(content, `${prefix}_CLIENT_SECRET`, clientSecret);
    writeFileSync(ENV_PATH, content);
    logOk(`  wrote ${prefix}_CLIENT_ID + _SECRET to .env`);
  }
  if (process.env.INFISICAL_PROJECT_ID) {
    const infisicalUrl = process.env.INFISICAL_URL ?? discoverInfisicalUrl();
    const environment = process.env.INFISICAL_ENVIRONMENT ?? "dev";
    const projectId = process.env.INFISICAL_PROJECT_ID;
    for (const [key, value] of [
      [`${prefix}_CLIENT_ID`, clientId],
      [`${prefix}_CLIENT_SECRET`, clientSecret],
    ] as const) {
      try {
        await infisicalCreateSecret({ projectId, environment, key, value, path: infisicalPath, type: "shared" }, infisicalUrl);
      } catch {
        try {
          await infisicalUpdateSecret({ projectId, environment, key, value, path: infisicalPath }, infisicalUrl);
        } catch (e) {
          logWarn(`  infisical write skipped for ${key}: ${(e as Error).message}`);
        }
      }
    }
  }
}

function upsertEnvVar(content: string, key: string, value: string): string {
  const escaped = value.replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/\n/g, "\\n");
  const line = `${key}="${escaped}"`;
  const regex = new RegExp(`^${key}=.*$`, "m");
  if (regex.test(content)) {
    return content.replace(regex, line);
  }
  return `${content.trimEnd()}\n${line}\n`;
}
