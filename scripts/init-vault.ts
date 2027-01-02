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

import { execFileSync, spawnSync } from "node:child_process";
import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";

const IN_DOCKER = fs.existsSync("/.dockerenv") || process.env.IN_DOCKER === "1";

async function canReachInfisical(url: string): Promise<boolean> {
  try {
    const r = await fetch(`${url}/api/status`, { signal: AbortSignal.timeout(1800) });
    return r.ok;
  } catch {
    return false;
  }
}

function discoverRemoteAdminAuth(sshHost: string): { clientId: string; clientSecret: string; projectId: string } | null {
  try {
    const py = [
      "import json, subprocess",
      "from pathlib import Path",
      "insp = json.loads(subprocess.check_output(['docker', 'inspect', 'pangolin-locket']).decode())[0]",
      "env_map = dict(item.split('=', 1) for item in insp['Config']['Env'] if '=' in item)",
      "cid = env_map.get('INFISICAL_CLIENT_ID', '')",
      "pid = env_map.get('INFISICAL_DEFAULT_PROJECT_ID', '0475b198-2eca-4a20-8b89-e5550db8ac1b')",
      "csec = ''",
      "for m in insp.get('Mounts', []):",
      "    if m.get('Destination') == '/run/secrets/infisical_secret':",
      "        csec = Path(m['Source']).read_text().strip()",
      "        break",
      "print(json.dumps({'clientId': cid, 'clientSecret': csec, 'projectId': pid}))",
    ].join("\n");
    const b64 = Buffer.from(py, "utf8").toString("base64");
    const raw = execFileSync(
      "ssh",
      ["-o", "BatchMode=yes", "-o", "ConnectTimeout=8", sshHost, `sudo python3 -c 'import base64; exec(base64.b64decode("${b64}").decode())'`],
      { encoding: "utf8", timeout: 15_000 },
    );
    const parsed = JSON.parse(raw.trim()) as { clientId?: string; clientSecret?: string; projectId?: string };
    if (parsed.clientId && parsed.clientSecret && parsed.projectId) {
      return { clientId: parsed.clientId, clientSecret: parsed.clientSecret, projectId: parsed.projectId };
    }
  } catch {
    return null;
  }
  return null;
}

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
  MLFLOW_HOST_PORT: "5050",
  MLFLOW_TRACKING_URI: IN_DOCKER ? "http://mlflow:5000" : "http://127.0.0.1:5050",
  CIANFHOGHLAIM_MLFLOW_URL: IN_DOCKER ? "http://mlflow:5000" : "http://127.0.0.1:5050",
  OTEL_EXPORTER_OTLP_ENDPOINT: IN_DOCKER ? "http://cianfhoghlaim-logfire-otel:4318" : "http://127.0.0.1:4318",
  CIANFHOGHLAIM_OTEL_URL: IN_DOCKER ? "http://cianfhoghlaim-logfire-otel:4318" : "http://127.0.0.1:4318",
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
    workspaceId: projectId,
    environment,
    secretPath,
    type: "shared",
    expandSecretReferences: "true",
    includeImports: "true",
  });
  for (const endpoint of [
    `${baseUrl}/api/v4/secrets/${encodeURIComponent(secretName)}?${qs.toString()}`,
    `${baseUrl}/api/v3/secrets/raw/${encodeURIComponent(secretName)}?${qs.toString()}`,
  ]) {
    const res = await fetch(endpoint, { headers: { Authorization: `Bearer ${token}` } });
    if (res.ok) {
      const data = (await res.json()) as { secret?: { secretValue?: string } };
      if (data.secret?.secretValue !== undefined) return data.secret.secretValue;
    }
  }
  return null;
}

async function main(): Promise<void> {
  const envLocalPath = path.join(process.cwd(), ".env");
  const infisicalEnvPath = path.join(process.cwd(), ".infisical.env");
  const localEnv = loadEnvFile(envLocalPath);

  let clientId =
    localEnv.INFISICAL_CLIENT_ID ||
    localEnv.INFISICAL_UNIVERSAL_AUTH_CLIENT_ID ||
    process.env.INFISICAL_CLIENT_ID ||
    process.env.INFISICAL_UNIVERSAL_AUTH_CLIENT_ID ||
    "";
  let clientSecret =
    localEnv.INFISICAL_CLIENT_SECRET ||
    localEnv.INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET ||
    process.env.INFISICAL_CLIENT_SECRET ||
    process.env.INFISICAL_UNIVERSAL_AUTH_CLIENT_SECRET ||
    "";
  let projectId = localEnv.INFISICAL_PROJECT_ID || process.env.INFISICAL_PROJECT_ID || "";
  let baseUrl = normalizeHostInfisicalUrl(
    localEnv.INFISICAL_URL || process.env.INFISICAL_URL || "http://localhost:8081",
  );

  const sshHost = process.env.OCI_SSH_HOST || "oci.arm1";
  let tunnelSock: string | null = null;
  const cleanupTunnel = () => {
    if (tunnelSock) {
      spawnSync("ssh", ["-S", tunnelSock, "-O", "exit", sshHost], { stdio: "ignore" });
      tunnelSock = null;
    }
  };
  process.on("exit", cleanupTunnel);

  if (!(await canReachInfisical(baseUrl)) && !IN_DOCKER) {
    const localTunPort = 18081;
    const sock = path.join(os.tmpdir(), `inf_vault_tun_${process.pid}.sock`);
    const tun = spawnSync(
      "ssh",
      ["-M", "-S", sock, "-fnNT", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-L", `${localTunPort}:127.0.0.1:8081`, sshHost],
      { stdio: "ignore" },
    );
    if (tun.status === 0 && (await canReachInfisical(`http://127.0.0.1:${localTunPort}`))) {
      tunnelSock = sock;
      baseUrl = `http://127.0.0.1:${localTunPort}`;
      console.log(`  ✓ Opened ephemeral SSH loopback tunnel to ${sshHost} -> ${baseUrl}`);
      const remoteAuth = discoverRemoteAdminAuth(sshHost);
      if (remoteAuth) {
        clientId = remoteAuth.clientId;
        clientSecret = remoteAuth.clientSecret;
        projectId = remoteAuth.projectId;
      }
    }
  }

  let token = "";
  try {
    if (clientId && clientSecret && projectId) {
      token = await loginUniversalAuth(baseUrl, clientId, clientSecret);
    }
  } catch {
    token = "";
  }

  if (!token && !IN_DOCKER) {
    const remoteAuth = discoverRemoteAdminAuth(sshHost);
    if (remoteAuth) {
      clientId = remoteAuth.clientId;
      clientSecret = remoteAuth.clientSecret;
      if (!projectId) projectId = remoteAuth.projectId;
      token = await loginUniversalAuth(baseUrl, clientId, clientSecret);
    }
  }

  const missing: string[] = [];
  if (!clientId) missing.push("INFISICAL_CLIENT_ID");
  if (!clientSecret) missing.push("INFISICAL_CLIENT_SECRET");
  if (!projectId) missing.push("INFISICAL_PROJECT_ID");
  if (missing.length > 0 || !token) {
    cleanupTunnel();
    console.error("Missing or invalid Infisical Universal Auth credentials:");
    for (const m of missing) console.error(`  - ${m}`);
    console.error("\nRun `mise run devops:infisical:bootstrap-local` or verify SSH access to `oci.arm1`.");
    process.exit(1);
  }

  console.log(`Authenticated to Infisical at ${baseUrl} (project=${projectId})`);

  // Parse BOTH secret mappings AND non-secret literal config defaults from `.infisical.env`
  const mappings: Array<{ envKey: string; env: string; path: string; name: string }> = [];
  const templateLiterals: Record<string, string> = {};
  if (fs.existsSync(infisicalEnvPath)) {
    const templateContent = fs.readFileSync(infisicalEnvPath, "utf8");
    for (const raw of templateContent.split(/\r?\n/)) {
      const line = raw.trim();
      if (!line || line.startsWith("#") || !line.includes("=")) continue;
      const eqIdx = line.indexOf("=");
      const envKey = line.slice(0, eqIdx).trim();
      const rawVal = line.slice(eqIdx + 1).trim();
      if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(envKey)) continue;
      const match = line.match(/^([A-Z0-9_]+)=.*?infisical:\/\/([^\/]+)\/(.*?)\/([^\/\s]+)$/i);
      if (match && !rawVal.startsWith("disabled-infisical://")) {
        const [, k, targetEnv, targetPath, targetName] = match;
        mappings.push({
          envKey: k,
          env: targetEnv,
          path: "/" + targetPath.replace(/^\/+|\/+$/g, ""),
          name: targetName,
        });
      } else if (!rawVal.includes("infisical://")) {
        const expanded = rawVal.replace(/\$\{HOME\}/g, os.homedir());
        templateLiterals[envKey] = expanded;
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
    console.log("Pulling secrets & merging canonical config defaults into local .env (--rehydrate)...");
    // 1. Seed non-secret template literals where missing or empty in local .env
    let mergedLiterals = 0;
    for (const [k, v] of Object.entries(templateLiterals)) {
      if (!localEnv[k] && v !== "") {
        localEnv[k] = v;
        mergedLiterals++;
      }
    }
    if (!localEnv.INFISICAL_PROJECT_ID && projectId) {
      localEnv.INFISICAL_PROJECT_ID = projectId;
    }

    // 2. Pull vault secrets (zero-plaintext stdout)
    let pulled = 0;
    for (const m of mappings) {
      const val = await getSecret(baseUrl, token, projectId, m.env, m.path, m.name);
      if (val) {
        localEnv[m.envKey] = val;
        pulled++;
      }
    }
    // Bridge GOOGLE_API_KEY <-> GEMINI_API_KEY if one resolved and the other did not
    if (!localEnv.GEMINI_API_KEY && localEnv.GOOGLE_API_KEY) {
      localEnv.GEMINI_API_KEY = localEnv.GOOGLE_API_KEY;
    } else if (!localEnv.GOOGLE_API_KEY && localEnv.GEMINI_API_KEY) {
      localEnv.GOOGLE_API_KEY = localEnv.GEMINI_API_KEY;
    }
    if (!localEnv.GOOGLE_CLOUD_PROJECT) {
      localEnv.GOOGLE_CLOUD_PROJECT = "520539692103";
    }

    for (const [k, v] of Object.entries(CANONICAL_PORT_OVERRIDES)) {
      localEnv[k] = v;
    }
    delete localEnv.NODE_TLS_REJECT_UNAUTHORIZED;

    const existingLines = fs.existsSync(envLocalPath)
      ? fs.readFileSync(envLocalPath, "utf8").split(/\r?\n/)
      : ["# Auto-hydrated by scripts/init-vault.ts --rehydrate (DO NOT COMMIT)"];
    const seen = new Set<string>();
    const updated: string[] = [];
    for (const line of existingLines) {
      if (!line.trim() || line.startsWith("#") || !line.includes("=")) {
        updated.push(line);
        continue;
      }
      const key = line.split("=")[0].trim();
      if (key === "NODE_TLS_REJECT_UNAUTHORIZED") continue;
      seen.add(key);
      updated.push(localEnv[key] !== undefined ? `${key}=${localEnv[key]}` : line);
    }
    for (const [k, v] of Object.entries(localEnv)) {
      if (!seen.has(k) && v !== undefined) {
        updated.push(`${k}=${v}`);
        seen.add(k);
      }
    }
    fs.writeFileSync(envLocalPath, updated.join("\n") + "\n", { mode: 0o600 });
    cleanupTunnel();
    console.log(
      `Rehydrated ${pulled} vault secret(s) and merged ${mergedLiterals} config default(s) into .env (${seen.size} total keys, mode 0600).`,
    );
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
