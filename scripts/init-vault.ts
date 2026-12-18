// =============================================================================
// scripts/init-vault.ts — Canonical `.env` <-> Infisical Vault Synchronizer
// =============================================================================
// Uses direct Infisical v0.167+ REST APIs (form-encoded Universal Auth login,
// recursive `/api/v1/folders` creation, and camelCase `/api/v4/secrets` CRUD)
// to avoid `@infisical/sdk` v5.0.2 parameter quirks.
//
// Features:
//   - Parses `.infisical.env` (`KEY=infisical://<env>/<path>/<name>`)
//   - Recursively creates nested folders top-down
//   - Upserts secrets from `.env` into `<env>` (e.g., `dev-baile`) AND mirrors
//     into `dev` by default so Locket sidecars defaulting to `dev` resolve live!
//   - Supports `--pull` / `--rehydrate` to pull vault values back into `.env`
//   - Never prints raw secret values.
// =============================================================================

import * as fs from "node:fs";
import * as path from "node:path";

const IN_DOCKER = fs.existsSync("/.dockerenv") || process.env.IN_DOCKER === "1";

function normalizeHostInfisicalUrl(rawUrl: string): string {
  const clean = rawUrl.replace(/\/+$/, "");
  if (!IN_DOCKER && clean.includes("host.docker.internal")) {
    return clean.replace("host.docker.internal", "localhost");
  }
  return clean;
}

function loadEnvFile(filePath: string): Record<string, string> {
  const out: Record<string, string> = {};
  if (!fs.existsSync(filePath)) return out;
  for (const raw of fs.readFileSync(filePath, "utf8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const idx = line.indexOf("=");
    const key = line.slice(0, idx).trim();
    let val = line.slice(idx + 1).trim();
    if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
      val = val.slice(1, -1);
    }
    out[key] = val;
  }
  return out;
}

const CANONICAL_PORT_OVERRIDES: Record<string, string> = {
  GRAPHITI_PORT: "8101",
  FALKORDB_PORT: "6379",
  UNSLOTH_BASE_URL: IN_DOCKER ? "http://host.docker.internal:8888/v1" : "http://localhost:8888/v1",
};

async function loginUniversalAuth(
  baseUrl: string,
  clientId: string,
  clientSecret: string,
): Promise<string> {
  const res = await fetch(`${baseUrl}/api/v1/auth/universal-auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ clientId, clientSecret }).toString(),
  });
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(`Universal Auth login failed (${res.status}): ${txt.slice(0, 250)}`);
  }
  const data = (await res.json()) as { accessToken?: string };
  if (!data.accessToken) throw new Error("Universal Auth login returned no accessToken");
  return data.accessToken;
}

async function ensureFolderRecursive(
  baseUrl: string,
  token: string,
  projectId: string,
  environment: string,
  fullPath: string,
  createdCache: Set<string>,
): Promise<void> {
  const segments = fullPath.split("/").filter(Boolean);
  let parentPath = "/";
  for (const seg of segments) {
    const nextPath = parentPath === "/" ? `/${seg}` : `${parentPath}/${seg}`;
    const cacheKey = `${environment}:${nextPath}`;
    if (!createdCache.has(cacheKey)) {
      const res = await fetch(`${baseUrl}/api/v1/folders`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          workspaceId: projectId,
          environment,
          name: seg,
          path: parentPath,
        }),
      });
      if (!res.ok && res.status !== 400 && res.status !== 409) {
        const txt = await res.text();
        if (!txt.toLowerCase().includes("already exists")) {
          console.warn(`  warn: folder ${nextPath} in ${environment}: ${res.status} ${txt.slice(0, 120)}`);
        }
      }
      createdCache.add(cacheKey);
    }
    parentPath = nextPath;
  }
}

async function upsertSecret(
  baseUrl: string,
  token: string,
  projectId: string,
  environment: string,
  secretPath: string,
  secretName: string,
  secretValue: string,
): Promise<"created" | "updated" | "failed"> {
  const encodedName = encodeURIComponent(secretName);
  const createRes = await fetch(`${baseUrl}/api/v4/secrets/${encodedName}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      projectId,
      environment,
      secretPath,
      secretValue,
      type: "shared",
    }),
  });
  if (createRes.ok) return "created";

  // Already exists -> PATCH update
  const patchRes = await fetch(`${baseUrl}/api/v4/secrets/${encodedName}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      projectId,
      environment,
      secretPath,
      secretValue,
      type: "shared",
    }),
  });
  if (patchRes.ok) return "updated";
  const errTxt = await patchRes.text();
  console.warn(`  warn: [${environment}] ${secretPath}/${secretName} -> ${patchRes.status} ${errTxt.slice(0, 120)}`);
  return "failed";
}

async function getSecret(
  baseUrl: string,
  token: string,
  projectId: string,
  environment: string,
  secretPath: string,
  secretName: string,
): Promise<string | null> {
  const qs = new URLSearchParams({
    projectId,
    environment,
    secretPath,
    type: "shared",
    expandSecretReferences: "true",
    includeImports: "true",
  });
  const res = await fetch(
    `${baseUrl}/api/v4/secrets/${encodeURIComponent(secretName)}?${qs.toString()}`,
    { headers: { Authorization: `Bearer ${token}` } },
  );
  if (!res.ok) return null;
  const data = (await res.json()) as { secret?: { secretValue?: string } };
  return data.secret?.secretValue ?? null;
}

async function main(): Promise<void> {
  const envLocalPath = path.join(process.cwd(), ".env");
  const infisicalEnvPath = path.join(process.cwd(), ".infisical.env");
  const localEnv = loadEnvFile(envLocalPath);

  const clientId =
    localEnv.INFISICAL_CLIENT_ID ||
    localEnv.INFISICAL_UNIVERSAL_AUTH_CLIENT_ID ||
    process.env.INFISICAL_CLIENT_ID ||
    process.env.INFISICAL_UNIVERSAL_AUTH_CLIENT_ID ||
    "";
  const clientSecret =
    localEnv.INFISICAL_CLIENT_SECRET ||
    localEnv.INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET ||
    process.env.INFISICAL_CLIENT_SECRET ||
    process.env.INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET ||
    "";
  const projectId = localEnv.INFISICAL_PROJECT_ID || process.env.INFISICAL_PROJECT_ID || "";
  const baseUrl = normalizeHostInfisicalUrl(
    localEnv.INFISICAL_URL || process.env.INFISICAL_URL || "http://localhost:8081",
  );

  const missing: string[] = [];
  if (!clientId) missing.push("INFISICAL_CLIENT_ID");
  if (!clientSecret) missing.push("INFISICAL_CLIENT_SECRET");
  if (!projectId) missing.push("INFISICAL_PROJECT_ID");
  if (missing.length > 0) {
    console.error("Missing required Infisical environment variables:");
    for (const m of missing) console.error(`  - ${m}`);
    console.error("\nRun `mise run devops:infisical:bootstrap-local` to bootstrap headless.");
    process.exit(1);
  }

  console.log(`Authenticating to Infisical at ${baseUrl} (project=${projectId})...`);
  const token = await loginUniversalAuth(baseUrl, clientId, clientSecret);
  console.log("  ✓ Authenticated via Universal Auth");

  // Parse mappings from `.infisical.env`
  const mappings: Array<{ envKey: string; env: string; path: string; name: string }> = [];
  if (fs.existsSync(infisicalEnvPath)) {
    const templateContent = fs.readFileSync(infisicalEnvPath, "utf8");
    for (const raw of templateContent.split(/\r?\n/)) {
      const line = raw.trim();
      if (!line || line.startsWith("#")) continue;
      const match = line.match(/^([A-Z0-9_]+)=.*?infisical:\/\/([^\/]+)\/(.*?)\/([^\/\s]+)$/i);
      if (match) {
        const [, envKey, targetEnv, targetPath, targetName] = match;
        mappings.push({
          envKey,
          env: targetEnv,
          path: "/" + targetPath.replace(/^\/+|\/+$/g, ""),
          name: targetName,
        });
      }
    }
  }

  // Also ensure core control-plane secrets (Komodo + Pangolin + MotherDuck) are always hydrated
  const coreExtras: Array<{ envKey: string; path: string; name: string }> = [
    { envKey: "KOMODO_API_KEY", path: "/komodo", name: "api_key" },
    { envKey: "KOMODO_API_SECRET", path: "/komodo", name: "api_secret" },
    { envKey: "PANGOLIN_API_KEY", path: "/pangolin", name: "api_key" },
    { envKey: "MOTHERDUCK_TOKEN", path: "/oideachais", name: "motherduck_token" },
    { envKey: "GEMINI_API_KEY", path: "/oideachais", name: "gemini_api_key" },
    { envKey: "FIRECRAWL_API_KEY", path: "/oideachais", name: "firecrawl_api_key" },
    { envKey: "CLOUDFLARE_API_TOKEN", path: "/cloudflare", name: "api_token" },
    { envKey: "CLOUDFLARE_ACCOUNT_ID", path: "/cloudflare", name: "account_id" },
  ];
  const seenKeys = new Set(mappings.map((m) => m.envKey));
  for (const extra of coreExtras) {
    if (!seenKeys.has(extra.envKey)) {
      mappings.push({ envKey: extra.envKey, env: "dev-baile", path: extra.path, name: extra.name });
    }
  }

  const pullMode = process.argv.includes("--pull") || process.argv.includes("--rehydrate");
  if (pullMode) {
    console.log("Pulling secrets from Infisical into local .env (--pull)...");
    let pulled = 0;
    for (const m of mappings) {
      const val = await getSecret(baseUrl, token, projectId, m.env, m.path, m.name);
      if (val) {
        localEnv[m.envKey] = val;
        pulled++;
      }
    }
    for (const [k, v] of Object.entries(CANONICAL_PORT_OVERRIDES)) {
      localEnv[k] = v;
    }
    if (fs.existsSync(envLocalPath)) {
      const lines = fs.readFileSync(envLocalPath, "utf8").split(/\r?\n/);
      const seen = new Set<string>();
      const updated = lines.map((line) => {
        if (!line.trim() || line.startsWith("#") || !line.includes("=")) return line;
        const key = line.split("=")[0].trim();
        seen.add(key);
        return localEnv[key] !== undefined ? `${key}=${localEnv[key]}` : line;
      });
      for (const [k, v] of Object.entries(CANONICAL_PORT_OVERRIDES)) {
        if (!seen.has(k)) updated.push(`${k}=${v}`);
      }
      fs.writeFileSync(envLocalPath, updated.join("\n"), { mode: 0o600 });
    }
    console.log(`Rehydrated ${pulled} secret(s) into .env.`);
    return;
  }

  const mirrorDev = !process.argv.includes("--no-mirror-dev");
  const toSeed = mappings.filter((m) => {
    const val = localEnv[m.envKey];
    return Boolean(val && !val.startsWith("infisical://") && !val.startsWith("{{"));
  });

  console.log(`Hydrating ${toSeed.length} secret(s) from .env into Infisical (mirrorDev=${mirrorDev})...`);
  const folderCache = new Set<string>();
  let created = 0;
  let updated = 0;
  let failed = 0;

  for (const item of toSeed) {
    const val = localEnv[item.envKey];
    const targetEnvs =
      mirrorDev && item.env === "dev-baile" ? ["dev-baile", "dev"] : [item.env];

    for (const targetEnv of targetEnvs) {
      await ensureFolderRecursive(baseUrl, token, projectId, targetEnv, item.path, folderCache);
      const status = await upsertSecret(baseUrl, token, projectId, targetEnv, item.path, item.name, val);
      if (status === "created") created++;
      else if (status === "updated") updated++;
      else failed++;
    }
  }

  console.log(
    `\nVault hydration complete: created=${created}, updated=${updated}, failed=${failed} (values redacted).`,
  );
  if (failed > 0) process.exit(1);
}

main().catch((err) => {
  console.error("ERROR:", err instanceof Error ? err.message : err);
  process.exit(1);
});
