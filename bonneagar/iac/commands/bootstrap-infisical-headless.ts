// =============================================================================
// bonneagar/iac/commands/bootstrap-infisical-headless.ts
// =============================================================================
// Zero-UI, 100% headless bootstrap for Infisical v0.167+ using the native
// `POST /api/v1/admin/bootstrap` endpoint.
//
// Goes from a running Infisical instance on http://localhost:8081 to:
//   1. Admin account + organization (`cianfhoghlaim`)
//   2. Secrets Management project `dev-baile` + environment slug `dev-baile`
//   3. Universal Auth Machine Identity `bons-iac` with `admin` role on `dev-baile`
//   4. Persisted credentials in repo `.env` (mode 0600) AND `~/.locket/infisical_secret`
//      (mode 0600) — never printing raw secret values.
//
// Usage:
//   cd bonneagar && bun run iac/cli.ts infisical:bootstrap-headless [--url=http://localhost:8081] [--reset-local] [--dry-run]
// =============================================================================

import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { log, logOk, logStep, logWarn } from "../cli.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const ENV_PATH = resolve(REPO_ROOT, ".env");
const LOCKET_DIR = join(homedir(), ".locket");
const LOCKET_SECRET_FILE = join(LOCKET_DIR, "infisical_secret");

function getFlagValue(args: string[], name: string): string | undefined {
  for (const a of args) {
    if (a.startsWith(`--${name}=`)) return a.slice(name.length + 3);
  }
  const idx = args.indexOf(`--${name}`);
  return idx !== -1 ? args[idx + 1] : undefined;
}

function parseEnvFile(path: string): Record<string, string> {
  const out: Record<string, string> = {};
  if (!existsSync(path)) return out;
  for (const raw of readFileSync(path, "utf8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const idx = line.indexOf("=");
    const k = line.slice(0, idx).trim();
    let v = line.slice(idx + 1).trim();
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
      v = v.slice(1, -1);
    }
    out[k] = v;
  }
  return out;
}

function upsertEnvKeys(path: string, updates: Record<string, string>): void {
  const existing = existsSync(path) ? readFileSync(path, "utf8") : "";
  const lines = existing ? existing.split(/\r?\n/) : [];
  const seen = new Set<string>();
  const nextLines = lines.map((line) => {
    const m = line.match(/^([A-Z0-9_]+)=/);
    if (m && m[1] in updates) {
      seen.add(m[1]);
      return `${m[1]}=${updates[m[1]]}`;
    }
    return line;
  });
  for (const [k, v] of Object.entries(updates)) {
    if (!seen.has(k)) nextLines.push(`${k}=${v}`);
  }
  const content = nextLines.join("\n").replace(/\n*$/, "\n");
  writeFileSync(path, content, { mode: 0o600 });
  try {
    chmodSync(path, 0o600);
  } catch {
    // ignore
  }
}

async function universalAuthLogin(
  baseUrl: string,
  clientId: string,
  clientSecret: string,
): Promise<string | null> {
  if (!clientId || !clientSecret) return null;
  try {
    const res = await fetch(`${baseUrl}/api/v1/auth/universal-auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ clientId, clientSecret }).toString(),
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) return null;
    const data = (await res.json()) as { accessToken?: string };
    return data.accessToken ?? null;
  } catch {
    return null;
  }
}

async function apiJson<T>(
  url: string,
  init: RequestInit & { token?: string } = {},
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init.headers as Record<string, string> | undefined),
  };
  if (init.token) {
    headers.Authorization = `Bearer ${init.token}`;
  }
  const res = await fetch(url, { ...init, headers });
  const text = await res.text();
  if (!res.ok) {
    throw new Error(`${init.method ?? "GET"} ${url} -> ${res.status}: ${text.slice(0, 300)}`);
  }
  return text ? (JSON.parse(text) as T) : ({} as T);
}

export async function bootstrapInfisicalHeadless(): Promise<void> {
  const args = process.argv.slice(2);
  const dryRun = args.includes("--dry-run");
  const resetLocal = args.includes("--reset-local");
  const baseUrl = (getFlagValue(args, "url") ?? "http://localhost:8081").replace(/\/+$/, "");

  logStep(`infisical:bootstrap-headless — zero-UI bootstrap for ${baseUrl}`);

  const envMap = parseEnvFile(ENV_PATH);
  const existingId = process.env.INFISICAL_CLIENT_ID ?? envMap.INFISICAL_CLIENT_ID ?? "";
  const existingSecret = process.env.INFISICAL_CLIENT_SECRET ?? envMap.INFISICAL_CLIENT_SECRET ?? "";
  const existingProject = process.env.INFISICAL_PROJECT_ID ?? envMap.INFISICAL_PROJECT_ID ?? "";

  // 1. Idempotency check (unless --reset-local was explicitly requested)
  if (!resetLocal && existingId && existingSecret && existingProject) {
    const tok = await universalAuthLogin(baseUrl, existingId, existingSecret);
    if (tok) {
      logOk(`Existing Universal Auth credentials already valid against ${baseUrl} (project=${existingProject}).`);
      return;
    }
  }

  if (dryRun) {
    log(`[dry-run] Would resetLocal=${resetLocal} (localhost-only guard)`);
    log(`[dry-run] Would POST ${baseUrl}/api/v1/admin/bootstrap`);
    log("[dry-run] Would create project 'dev-baile', environment slug 'dev-baile', and identity 'bons-iac'");
    log("[dry-run] Would write canonical INFISICAL_* keys to .env (0600) and ~/.locket/infisical_secret (0600)");
    return;
  }

  // 2. Optional clean reset (strictly localhost-only guard!)
  if (resetLocal) {
    if (!/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(baseUrl)) {
      throw new Error(`Refusing --reset-local against non-localhost URL: ${baseUrl}`);
    }
    log("Resetting local Infisical stack volumes cleanly (localhost-only)...");
    const stackDir = join(REPO_ROOT, "bonneagar/stacks/infisical");
    const down = spawnSync("docker", ["compose", "down", "-v"], {
      cwd: stackDir,
      stdio: "inherit",
    });
    if (down.status !== 0) {
      throw new Error("docker compose down -v failed in bonneagar/stacks/infisical");
    }
    const rmEnv = spawnSync("rm", ["-f", join(stackDir, ".env.dev")]);
    if (rmEnv.status !== 0) {
      throw new Error("Failed to remove stale .env.dev");
    }
    const up = spawnSync(
      "bash",
      [join(REPO_ROOT, "bonneagar/scripts/bootstrap-infisical-oci.sh"), "--local-only"],
      { cwd: REPO_ROOT, stdio: "inherit" },
    );
    if (up.status !== 0) {
      throw new Error("bootstrap-infisical-oci.sh --local-only failed");
    }
  }

  // 3. Call POST /api/v1/admin/bootstrap
  const adminEmail = envMap.INFISICAL_ADMIN_EMAIL ?? "admin@cianfhoghlaim.ie";
  const adminPassword =
    envMap.INFISICAL_ADMIN_PASSWORD ||
    `Cian!${randomBytes(12).toString("base64url")}9a`;
  const orgName = "cianfhoghlaim";

  log(`Calling POST ${baseUrl}/api/v1/admin/bootstrap (email=${adminEmail}, org=${orgName})...`);
  const boot = await apiJson<{
    identity?: {
      id?: string;
      credentials?: { token?: string };
    };
    organization?: { id?: string; name?: string };
    user?: { id?: string; email?: string };
    token?: string;
  }>(`${baseUrl}/api/v1/admin/bootstrap`, {
    method: "POST",
    body: JSON.stringify({
      email: adminEmail,
      password: adminPassword,
      organization: orgName,
    }),
  });

  const adminToken = boot.identity?.credentials?.token ?? boot.token ?? "";
  const orgId = boot.organization?.id ?? "";
  if (!adminToken || !orgId) {
    throw new Error(
      `admin/bootstrap returned unexpected shape (hasToken=${Boolean(adminToken)}, hasOrgId=${Boolean(orgId)})`,
    );
  }
  logOk(`Bootstrapped Infisical org '${orgName}' (orgId=${orgId})`);

  // 4. Create Secrets Management project `dev-baile`
  log("Creating Secrets Management project 'dev-baile'...");
  const projRes = await apiJson<{ project?: { id: string; slug?: string }; workspace?: { id: string } }>(
    `${baseUrl}/api/v2/workspace`,
    {
      method: "POST",
      token: adminToken,
      body: JSON.stringify({
        projectName: "dev-baile",
        type: "secret-manager",
      }),
    },
  );
  const projectId = projRes.project?.id ?? projRes.workspace?.id ?? "";
  if (!projectId) {
    throw new Error("Failed to obtain projectId from POST /api/v2/workspace");
  }
  logOk(`Created project 'dev-baile' (projectId=${projectId})`);

  // 5. Create `dev-baile` environment slug inside the project (so `.infisical.env` URIs resolve cleanly)
  log("Creating environment slug 'dev-baile' inside project...");
  try {
    await apiJson(`${baseUrl}/api/v1/workspace/${projectId}/environments`, {
      method: "POST",
      token: adminToken,
      body: JSON.stringify({ name: "Dev Baile", slug: "dev-baile" }),
    });
    logOk("Created environment slug 'dev-baile' (alongside default 'dev', 'staging', 'prod')");
  } catch (e) {
    logWarn(`Environment 'dev-baile' creation note: ${(e as Error).message}`);
  }

  // 6. Create `bons-iac` Machine Identity + attach Universal Auth + mint client secret
  log("Creating Machine Identity 'bons-iac' with Universal Auth...");
  const identRes = await apiJson<{ identity?: { id: string } }>(`${baseUrl}/api/v1/identities`, {
    method: "POST",
    token: adminToken,
    body: JSON.stringify({
      name: "bons-iac",
      organizationId: orgId,
      role: "admin",
    }),
  });
  const identityId = identRes.identity?.id ?? "";
  if (!identityId) {
    throw new Error("Failed to create Machine Identity 'bons-iac'");
  }

  const uaRes = await apiJson<{ identityUniversalAuth?: { clientId: string } }>(
    `${baseUrl}/api/v1/auth/universal-auth/identities/${identityId}`,
    {
      method: "POST",
      token: adminToken,
      body: JSON.stringify({
        clientSecretTrustedIps: [{ ipAddress: "0.0.0.0/0" }, { ipAddress: "::/0" }],
        accessTokenTrustedIps: [{ ipAddress: "0.0.0.0/0" }, { ipAddress: "::/0" }],
        accessTokenTTL: 2592000,
        accessTokenMaxTTL: 2592000,
        accessTokenNumUsesLimit: 0,
      }),
    },
  );
  const clientId = uaRes.identityUniversalAuth?.clientId ?? "";
  if (!clientId) {
    throw new Error("Failed to attach Universal Auth to 'bons-iac'");
  }

  const csRes = await apiJson<{ clientSecret?: string }>(
    `${baseUrl}/api/v1/auth/universal-auth/identities/${identityId}/client-secrets`,
    {
      method: "POST",
      token: adminToken,
      body: JSON.stringify({
        description: "bons-iac-headless",
        ttl: 0,
        numUsesLimit: 0,
      }),
    },
  );
  const clientSecret = csRes.clientSecret ?? "";
  if (!clientSecret) {
    throw new Error("Failed to mint Universal Auth clientSecret for 'bons-iac'");
  }

  // 7. Grant `bons-iac` admin role on `dev-baile` project
  log("Granting 'bons-iac' admin membership on project 'dev-baile'...");
  await apiJson(`${baseUrl}/api/v2/workspace/${projectId}/identity-memberships/${identityId}`, {
    method: "POST",
    token: adminToken,
    body: JSON.stringify({ role: "admin" }),
  });

  // 8. Verify live Universal Auth login immediately
  const verifiedTok = await universalAuthLogin(baseUrl, clientId, clientSecret);
  if (!verifiedTok) {
    throw new Error("Newly minted Universal Auth credentials failed immediate login verification");
  }
  logOk("Verified Universal Auth login for 'bons-iac' (HTTP 200)");

  // 9. Persist credentials to .env (0600) and ~/.locket/infisical_secret (0600)
  upsertEnvKeys(ENV_PATH, {
    INFISICAL_URL: baseUrl,
    INFISICAL_PROJECT_ID: projectId,
    INFISICAL_ENV: "dev-baile",
    INFISICAL_CLIENT_ID: clientId,
    INFISICAL_CLIENT_SECRET: clientSecret,
    INFISICAL_UNIVERSAL_AUTH_CLIENT_ID: clientId,
    INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET: clientSecret,
  });

  mkdirSync(LOCKET_DIR, { recursive: true, mode: 0o700 });
  writeFileSync(LOCKET_SECRET_FILE, `${clientSecret}\n`, { mode: 0o600 });
  try {
    chmodSync(LOCKET_SECRET_FILE, 0o600);
  } catch {
    // ignore
  }

  logOk("Saved canonical INFISICAL_* credentials to .env (0600) and ~/.locket/infisical_secret (0600) — values redacted.");
}
