// bonneagar/iac/config.ts — single env loader
// Reads all env vars needed by the IaC (Komodo + Pangolin + Infisical).
// Supports `mise` directory hooks (the .env is auto-hydrated by mise on cd).

function envOr(key: string, fallback: string): string {
  return process.env[key] ?? fallback;
}

function envRequired(key: string): string {
  const v = process.env[key];
  if (!v) {
    throw new Error(`Missing required env var: ${key}`);
  }
  return v;
}

const IS_LOCAL_DEV = (process.env.DEV_LOCAL ?? "1") !== "0";

export function normalizePangolinApiBase(raw: string): string {
  let base = raw.trim().replace(/\/+$/, "");
  if (base.endsWith("/v1/docs")) {
    base = base.slice(0, -"/docs".length);
  } else if (base.endsWith("/docs")) {
    base = base.slice(0, -"/docs".length);
  }
  base = base.replace(/\/+$/, "");
  if (!base.endsWith("/v1")) {
    base = `${base}/v1`;
  }
  return base;
}

const RAW_PANGOLIN_API_BASE =
  process.env.PANGOLIN_API_BASE ||
  process.env.PANGOLIN_INTEGRATION_API_URL ||
  process.env.PANGOLIN_INTEGRATIONS_API_URL ||
  "https://pangolin.cianfhoghlaim.ie/v1";

export const CONFIG = {
  // Komodo Core (defaults to local dev :9120 on bunchloch)
  komodoUrl: envOr("KOMODO_URL", "http://127.0.0.1:9120"),
  komodoJwt: envOr("KOMODO_JWT", ""),
  komodoPassword: envOr("KOMODO_PASSWORD", ""),

  // Pangolin (Enterprise Edition — Integrations API at /v1/...)
  pangolinUrl: envOr("PANGOLIN_URL", "https://pangolin.cianfhoghlaim.ie"),
  pangolinApiBase: normalizePangolinApiBase(RAW_PANGOLIN_API_BASE),
  pangolinApiKey: envOr("PANGOLIN_API_KEY", ""),
  pangolinOrgId: envOr("PANGOLIN_ORG_ID", "cianfhoghlaim"),
  pangolinLicence: envOr("PANGOLIN_LICENCE", ""),
  pangolinMacbookSiteNiceId: envOr(
    "PANGOLIN_MACBOOK_SITE_NICE_ID",
    "worried-upper-galilee-mountains-blind-mole-rat",
  ),

  // Infisical (defaults to permanent local dev vault on :8081 when DEV_LOCAL!=0)
  infisicalUrl: envOr(
    "INFISICAL_URL",
    IS_LOCAL_DEV ? "http://127.0.0.1:8081" : "https://infisical.cianfhoghlaim.ie",
  ),
  infisicalToken: envOr("INFISICAL_TOKEN", ""),
  infisicalClientId: envOr("INFISICAL_CLIENT_ID", "7177c4ef-2688-4afa-982b-cc749d3ea3ad"),
  infisicalClientSecret: envOr("INFISICAL_CLIENT_SECRET", ""),
  infisicalProjectId: envOr("INFISICAL_PROJECT_ID", "d900f50a-acbf-446b-b4f6-e439710253e4"),
  infisicalEnvironment: envOr("INFISICAL_ENVIRONMENT", IS_LOCAL_DEV ? "dev" : "dev-baile"),

  // Locket (used by the sidecar pattern, not by the IaC directly)
  locketToken: envOr("LOCKET_TOKEN", ""),

  // Git provider for resource-syncs
  gitProvider: envOr("GIT_PROVIDER", "forgejo.cianfhoghlaim.ie"),
  gitRepo: envOr("GIT_REPO", "cianfhoghlaim"),
  gitBranch: envOr("GIT_BRANCH", "main"),

  // Crossover flags
  dryRun: envOr("IAC_DRY_RUN", "false") === "true",
  verbose: envOr("IAC_VERBOSE", "false") === "true",
};

export function requireKomodoAuth(): { jwt: string } | { password: string } {
  if (CONFIG.komodoJwt) return { jwt: CONFIG.komodoJwt };
  if (CONFIG.komodoPassword) return { password: CONFIG.komodoPassword };
  throw new Error("KOMODO_JWT or KOMODO_PASSWORD required");
}

export function requirePangolinAuth(): { apiKey: string } {
  if (!CONFIG.pangolinApiKey) {
    throw new Error("PANGOLIN_API_KEY required");
  }
  return { apiKey: CONFIG.pangolinApiKey };
}

export function requireInfisicalAuth(): { token: string } | { clientId: string; clientSecret: string } {
  if (CONFIG.infisicalToken) return { token: CONFIG.infisicalToken };
  if (CONFIG.infisicalClientId && CONFIG.infisicalClientSecret) {
    return { clientId: CONFIG.infisicalClientId, clientSecret: CONFIG.infisicalClientSecret };
  }
  throw new Error("INFISICAL_TOKEN or INFISICAL_CLIENT_ID+CLIENT_SECRET required");
}
