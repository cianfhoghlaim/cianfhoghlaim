import * as cloudflare from "@pulumi/cloudflare";
import * as pulumi from "@pulumi/pulumi";

/**
 * Cianfhoghlaim Cloudflare Free-Tier Declarative Edge Perimeter (`bonneagar/iac/pulumi/cloudflare`)
 *
 * Maximises every relevant Cloudflare Free Tier capability while enforcing strict
 * $0/month resource ceilings and Two-Zone Split-Horizon isolation with Pangolin.net:
 *   - DNS Split-Horizon: grey-cloud `wg` (Gerbil UDP :51820/:21820) vs orange-cloud public hosts
 *   - WAF Custom Ruleset (5/5 free slots):
 *       1. Geo-Allowlist perimeter
 *       2. Pangolin Private-Surface Edge Shield (blocks public probes to private subdomains & mutation APIs)
 *       3. AI Crawl Control (blocks unlicensed AI training bots on docs.* & api.*)
 *       4. Scanner / Dotfile / Blueprint API probe block
 *       5. Managed Challenge on anomalous non-browser POST bursts to public simulators
 *   - Rate Limiting (1/1 free rule): 60 req/min per IP on api.* /api/ paths
 *   - Cache Rules (2/10 free rules): Immutable HTTP 206 byte-range PDF/Parquet CDN + dynamic API bypass
 *   - Response Header Transform (1/10 free rules): CORS + Byte-Range expose headers on docs.*
 *   - Zone Hardening & Speed: Full (Strict) TLS, Always HTTPS, TLS 1.3 0-RTT, HTTP/3, Brotli, Speed Brain
 *   - Zero Trust Free Tier (<=50 seats): Declarative `cloudflared` tunnel ingress for `arm1-oci`
 *
 * Ownership & follow-up notes:
 *   - `demo.cianfhoghlaim.ie` is managed as a Workers Static Assets `custom_domain` in
 *     `web/apps/cianfhoghlaim-nua/wrangler.toml` (intentionally not duplicated as an A record here).
 *   - Follow-up: deduplicate overlapping `@`/`app`/`api`/`docs`/`wg` DNS records currently also
 *     declared in `bonneagar/iac/pulumi/oci/index.ts` (consume `oci`'s `publicIp` via StackReference)
 *     and switch tunneled hostnames from origin `A` records to proxied `CNAME <tunnel-id>.cfargotunnel.com`.
 */

export const FREE_TIER_LIMITS = {
  maxCustomWafRules: 5,
  maxRateLimitRules: 1,
  maxCacheRules: 10,
  maxTransformRules: 10,
  r2FreeStorageGb: 10,
  r2SoftCapGb: 8.5,
  d1FreeStorageGb: 5,
  d1SoftCapMb: 4000,
  zeroTrustFreeSeats: 50,
} as const;

const config = new pulumi.Config();
const domain = config.get("cloudflareDomain") ?? "cianfhoghlaim.ie";
const accountId = config.get("cloudflareAccountId") ?? process.env.CLOUDFLARE_ACCOUNT_ID;

// Auth precedence: scoped API token (preferred) -> Global API key + email fallback
// Set `CLOUDFLARE_USE_API_KEY=true` (or Pulumi config `useApiKeyFallback: true`)
// to force the fallback when an expired CLOUDFLARE_API_TOKEN is still in env.
const useApiKeyFallback =
  config.getBoolean("useApiKeyFallback") ?? process.env.CLOUDFLARE_USE_API_KEY === "true";
if (useApiKeyFallback) {
  // Prevent Bun/mise-hydrated CLOUDFLARE_API_TOKEN from leaking into the Go provider subprocess.
  delete process.env.CLOUDFLARE_API_TOKEN;
}
const apiToken = !useApiKeyFallback
  ? config.getSecret("cloudflareApiToken") ??
    (process.env.CLOUDFLARE_API_TOKEN ? pulumi.secret(process.env.CLOUDFLARE_API_TOKEN) : undefined)
  : undefined;
const apiKey =
  config.getSecret("cloudflareApiKey") ??
  (process.env.CLOUDFLARE_API_KEY ? pulumi.secret(process.env.CLOUDFLARE_API_KEY) : undefined);
const email = config.get("cloudflareEmail") ?? process.env.CLOUDFLARE_EMAIL;

const cfProvider = new cloudflare.Provider(
  "cloudflare-provider",
  apiToken
    ? { apiToken }
    : apiKey && email
      ? { apiKey, email }
      : apiKey
        ? (() => {
            throw new Error(
              "CLOUDFLARE_API_KEY fallback requires CLOUDFLARE_EMAIL (or Pulumi config cloudflareEmail).",
            );
          })()
        : {},
);
const providerOpts = { provider: cfProvider };

const resolveZoneIdViaApiKey = async (): Promise<string> => {
  const qs = new URLSearchParams({ name: domain });
  if (accountId) qs.set("account.id", accountId);
  const res = await fetch(`https://api.cloudflare.com/client/v4/zones?${qs.toString()}`, {
    headers: {
      "X-Auth-Email": email!,
      "X-Auth-Key": process.env.CLOUDFLARE_API_KEY ?? "",
    },
  });
  const body = (await res.json()) as {
    success?: boolean;
    result?: Array<{ id: string }>;
    errors?: Array<{ message?: string }>;
  };
  if (!body.success || !body.result?.length) {
    throw new Error(
      `Failed to resolve Cloudflare zone '${domain}': ${JSON.stringify(body.errors ?? body)}`,
    );
  }
  return body.result[0].id;
};

const zoneId =
  config.getSecret("cloudflareZoneId") ??
  (process.env.CLOUDFLARE_ZONE_ID
    ? pulumi.secret(process.env.CLOUDFLARE_ZONE_ID)
    : !apiToken && apiKey && email && !config.getSecret("cloudflareApiKey")
      ? pulumi.secret(resolveZoneIdViaApiKey())
      : cloudflare.getZoneOutput(
          {
            filter: {
              name: domain,
              ...(accountId ? { account: { id: accountId } } : {}),
            },
          },
          providerOpts,
        ).id);
const ociPublicIp = config.get("ociPublicIp");
const enableZeroTrustTunnel = config.getBoolean("enableZeroTrustTunnel") ?? Boolean(accountId);
const tunnelSecret = config.getSecret("cloudflareTunnelSecret");

const allowedCountries = [
  "IE", // Republic of Ireland
  "GB", // United Kingdom (includes Northern Ireland)
  // European Union (Except HU / RS per policy)
  "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
  "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
  "US", "CN", "JP", "KR", "TW", "NP",
  // Common mobile iCloud Private Relay / WARP / roaming exit jurisdictions
  "CH", "NO", "IS", "CA", "AU", "NZ",
];

// Private-only subdomains served exclusively via Pangolin/Olm WireGuard (100.96.x.x)
export const PANGOLIN_PRIVATE_SUBDOMAINS = [
  `files.${domain}`,
  `unsloth.${domain}`,
  `infisical.${domain}`,
  `paseo.${domain}`,
  `adk.${domain}`,
  `marimo.${domain}`,
  `forms.${domain}`,
  `stirling.${domain}`,
  `komodo-local.${domain}`,
  `dagster.${domain}`,
  `docling.${domain}`,
  `falkordb.${domain}`,
  `memgraph.${domain}`,
  `lance-viewer.${domain}`,
  `litellm.${domain}`,
  `llama-swap.${domain}`,
  `mylar3.${domain}`,
  `codex.${domain}`,
  `komga.${domain}`,
  `dns.${domain}`,
  `ca.${domain}`,
  `vault.${domain}`,
  `hs.${domain}`,
  `crowdsec.${domain}`,
  `anubis.${domain}`,
  `s3.lakehouse.${domain}`,
] as const;

// Mutation & local-vault API prefixes blocked at Cloudflare Edge (public internet)
export const PRIVATE_API_PREFIXES = [
  "/api/hitl/",
  "/api/ipad-exams/",
  "/api/render/",
  "/api/ops/",
  "/api/bonneagar/",
  "/api/control-panel/",
  "/api/media/",
] as const;

const AI_SCRAPER_TOKENS = [
  "GPTBot",
  "CCBot",
  "Bytespider",
  "ClaudeBot",
  "Amazonbot",
  "Applebot-Extended",
  "Google-Extended",
  "FacebookBot",
  "Meta-ExternalAgent",
  "Omgilibot",
];

// ---------------------------------------------------------------------------
// 1. Split-Horizon DNS Records (Optional when ociPublicIp is supplied here)
// ---------------------------------------------------------------------------
const splitHorizonDns = ociPublicIp
  ? {
      wireguardUdp: new cloudflare.Record("cf-wg-dns", {
        zoneId,
        name: "wg",
        type: "A",
        content: ociPublicIp,
        ttl: 300,
        proxied: false, // Grey-cloud required for Gerbil/Newt/Olm WireGuard UDP :51820/:21820
      }, providerOpts),
      apex: new cloudflare.Record("cf-apex-dns", {
        zoneId,
        name: "@",
        type: "A",
        content: ociPublicIp,
        ttl: 1,
        proxied: true,
      }, providerOpts),
      app: new cloudflare.Record("cf-app-dns", {
        zoneId,
        name: "app",
        type: "A",
        content: ociPublicIp,
        ttl: 1,
        proxied: true,
      }, providerOpts),
      api: new cloudflare.Record("cf-api-dns", {
        zoneId,
        name: "api",
        type: "A",
        content: ociPublicIp,
        ttl: 1,
        proxied: true,
      }, providerOpts),
      docs: new cloudflare.Record("cf-docs-dns", {
        zoneId,
        name: "docs",
        type: "A",
        content: ociPublicIp,
        ttl: 1,
        proxied: true,
      }, providerOpts),
      notebooks: new cloudflare.Record("cf-notebooks-dns", {
        zoneId,
        name: "notebooks",
        type: "A",
        content: ociPublicIp,
        ttl: 1,
        proxied: true,
      }, providerOpts),
    }
  : undefined;

// ---------------------------------------------------------------------------
// 2. WAF Custom Ruleset (5/5 Free-Tier Slots)
// ---------------------------------------------------------------------------
const privateSubdomainList = PANGOLIN_PRIVATE_SUBDOMAINS.map((h) => `"${h}"`).join(" ");
const privateApiExpr = PRIVATE_API_PREFIXES.map((p) => `starts_with(http.request.uri.path, "${p}")`).join(" or ");
const aiScraperExpr = AI_SCRAPER_TOKENS.map((bot) => `http.user_agent contains "${bot}"`).join(" or ");

const customWafRules = [
  {
    action: "block",
    description: "Slot 1/5: Geo-allowlist across Cianfhoghlaim & Crypteolas zones (read-only demo.* globally reachable for mobile Private Relay/VPN)",
    expression: `(http.host eq "${domain}" or ends_with(http.host, ".${domain}") or http.host eq "crypteolas.ie" or ends_with(http.host, ".crypteolas.ie") or http.host in {"cianlyons.co.uk" "ciandeacy.co.uk"}) and not (http.host eq "demo.${domain}" and http.request.method in {"GET" "HEAD" "OPTIONS"}) and not (ip.geoip.country in {${allowedCountries.map((c) => `"${c}"`).join(" ")}})`,
    enabled: true,
  },
  {
    action: "block",
    description: "Slot 2/5: Pangolin Private-Surface Edge Shield (block public hits to private hosts & mutation APIs)",
    expression: `((http.host in {${privateSubdomainList}}) or (${privateApiExpr})) and not (len(http.request.headers["cf-access-client-id"][0]) > 0) and not (http.host eq "demo.${domain}" and http.request.method eq "GET" and http.request.uri.path in {"/api/ops/stacks" "/api/ops/architecture" "/api/ops/storage-map" "/api/ops/observability" "/api/control-panel/datasets"})`,
    enabled: true,
  },
  {
    action: "block",
    description: "Slot 3/5: AI Crawl Control — block unlicensed AI training scrapers on docs & api",
    expression: `(http.host eq "docs.${domain}" or http.host eq "api.${domain}") and (${aiScraperExpr})`,
    enabled: true,
  },
  {
    action: "block",
    description: "Slot 4/5: Block dotfile, secret, CMS, and unauthenticated blueprint API scanner probes",
    expression: `starts_with(http.request.uri.path, "/.env") or starts_with(http.request.uri.path, "/.git") or starts_with(http.request.uri.path, "/wp-") or starts_with(http.request.uri.path, "/phpmyadmin") or (starts_with(http.request.uri.path, "/v1/org/") and not (http.host eq "pangolin.${domain}"))`,
    enabled: true,
  },
  {
    action: "managed_challenge",
    description: "Slot 5/5: Managed Challenge for non-browser automated POSTs to public simulators",
    expression: `http.request.method eq "POST" and starts_with(http.request.uri.path, "/api/sruth/cianchosaint/elections-simulate") and not (http.user_agent contains "Mozilla/")`,
    enabled: true,
  },
];

if (customWafRules.length > FREE_TIER_LIMITS.maxCustomWafRules) {
  throw new Error(`Cloudflare Free Tier allows at most ${FREE_TIER_LIMITS.maxCustomWafRules} custom WAF rules.`);
}

const customWafRuleset = new cloudflare.Ruleset("cianfhoghlaim-waf-custom", {
  kind: "zone",
  name: "Cianfhoghlaim Free-Tier 5-Slot WAF Perimeter",
  description: "Geo-allowlist, Pangolin private-surface shield, AI Crawl Control, scanner block, and simulator challenge",
  phase: "http_request_firewall_custom",
  zoneId,
  rules: customWafRules,
}, providerOpts);

// ---------------------------------------------------------------------------
// 3. Free-Tier Rate Limiting Ruleset (1/1 Free Slot)
// ---------------------------------------------------------------------------
const apiRateLimitRuleset = new cloudflare.Ruleset("cianfhoghlaim-api-ratelimit", {
  kind: "zone",
  name: "Public API Rate Limit (60 req/min per IP)",
  description: "Protects api.cianfhoghlaim.ie/api/* within Cloudflare Free Tier rate-limiting quota",
  phase: "http_ratelimit",
  zoneId,
  rules: [
    {
      action: "block",
      description: "Slot 1/1: 10 req / 10s per IP on public API endpoints (60 req/min eq., Free Tier)",
      expression: `http.host eq "api.${domain}" and starts_with(http.request.uri.path, "/api/")`,
      ratelimit: {
        characteristics: ["cf.colo.id", "ip.src"],
        period: 10,
        requestsPerPeriod: 10,
        mitigationTimeout: 10,
      },
      enabled: true,
    },
  ],
}, providerOpts);

// ---------------------------------------------------------------------------
// 4. Free-Tier Cache Rules (2/10 Free Slots) — HTTP 206 Byte-Range PDFs + API Bypass
// ---------------------------------------------------------------------------
const cacheRuleset = new cloudflare.Ruleset("cianfhoghlaim-cache-rules", {
  kind: "zone",
  name: "Immutable Public PDF/Parquet CDN & Dynamic API Bypass",
  description: "Edge-caches public SEC/NCCA PDFs (supporting PDF.js Range: bytes) while bypassing dynamic auth/SSE routes",
  phase: "http_request_cache_settings",
  zoneId,
  rules: [
    {
      action: "set_cache_settings",
      description: "Cache public PDFs & GeoParquet on docs.* for 30 days at Edge / 1 day Browser",
      expression: `http.host eq "docs.${domain}" and (ends_with(http.request.uri.path, ".pdf") or ends_with(http.request.uri.path, ".parquet"))`,
      actionParameters: {
        cache: true,
        edgeTtl: {
          mode: "override_origin",
          default: 2592000, // 30 days
        },
        browserTtl: {
          mode: "override_origin",
          default: 86400, // 1 day
        },
      },
      enabled: true,
    },
    {
      action: "set_cache_settings",
      description: "Bypass edge cache for dynamic auth, AG-UI SSE, and CopilotKit streams",
      expression: `starts_with(http.request.uri.path, "/api/auth/") or starts_with(http.request.uri.path, "/api/agui/") or starts_with(http.request.uri.path, "/api/copilotkit/")`,
      actionParameters: {
        cache: false,
      },
      enabled: true,
    },
  ],
}, providerOpts);

// ---------------------------------------------------------------------------
// 5. Free-Tier Response Header Transform Rules (2/10 Free Slots) — PDF.js CORS + Security Headers
// ---------------------------------------------------------------------------
const docsCorsTransformRuleset = new cloudflare.Ruleset("cianfhoghlaim-docs-cors-headers", {
  kind: "zone",
  name: "PDF.js Byte-Range CORS & Hardened Response Security Headers",
  description: "Enables zero-egress Mozilla PDF.js Range: bytes= fetching and enforces defensive browser security headers across proxied hosts",
  phase: "http_response_headers_transform",
  zoneId,
  rules: [
    {
      action: "rewrite",
      description: "Slot 1/10: Inject CORS + Accept-Ranges expose headers for public blank PDFs on docs.*",
      expression: `http.host eq "docs.${domain}"`,
      actionParameters: {
        headers: {
          "Access-Control-Allow-Origin": {
            operation: "set",
            value: `https://demo.${domain}`,
          },
          "Access-Control-Allow-Methods": {
            operation: "set",
            value: "GET, HEAD, OPTIONS",
          },
          "Access-Control-Expose-Headers": {
            operation: "set",
            value: "Accept-Ranges, Content-Range, Content-Length, ETag",
          },
          "X-Content-Type-Options": {
            operation: "set",
            value: "nosniff",
          },
        },
      },
      enabled: true,
    },
    {
      action: "rewrite",
      description: "Slot 2/10: Baseline clickjacking, referrer, and permissions hardening headers across proxied zone traffic",
      expression: `(http.host eq "${domain}" or ends_with(http.host, ".${domain}"))`,
      actionParameters: {
        headers: {
          "X-Content-Type-Options": {
            operation: "set",
            value: "nosniff",
          },
          "Referrer-Policy": {
            operation: "set",
            value: "strict-origin-when-cross-origin",
          },
          "Permissions-Policy": {
            operation: "set",
            value: "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), payment=(), usb=()",
          },
          "X-Frame-Options": {
            operation: "set",
            value: "SAMEORIGIN",
          },
        },
      },
      enabled: true,
    },
  ],
}, providerOpts);

// ---------------------------------------------------------------------------
// 6. Free-Tier Zone TLS, Authenticated Origin Pulls, HTTP/3, Brotli & HSTS Hardening
//    (@pulumi/cloudflare v6 replaced ZoneSettingsOverride with ZoneSetting)
// ---------------------------------------------------------------------------
const zoneSettingSpecs: Record<string, unknown> = {
  ssl: "strict",
  always_use_https: "on",
  min_tls_version: "1.2",
  tls_1_3: "zrt",
  tls_client_auth: "on",
  http3: "on",
  brotli: "on",
  automatic_https_rewrites: "on",
  security_header: {
    strict_transport_security: {
      enabled: true,
      max_age: 31536000,
      include_subdomains: true,
      nosniff: true,
    },
  },
};

const zoneSettings = Object.fromEntries(
  Object.entries(zoneSettingSpecs).map(([settingId, value]) => [
    settingId,
    new cloudflare.ZoneSetting(`cianfhoghlaim-zone-setting-${settingId}`, {
      zoneId,
      settingId,
      value,
    }, providerOpts),
  ]),
);

// ---------------------------------------------------------------------------
// 7. Zero Trust Free Tier (<= 50 seats) — Declarative `cloudflared` Tunnel for `arm1-oci`
// ---------------------------------------------------------------------------
const publicOciTunnel =
  enableZeroTrustTunnel && accountId && tunnelSecret
    ? (() => {
        const tunnel = new cloudflare.ZeroTrustTunnelCloudflared("cianfhoghlaim-oci-public-tunnel", {
          accountId,
          name: "cianfhoghlaim-oci-public",
          tunnelSecret,
          configSrc: "cloudflare",
        }, providerOpts);

        const tunnelConfig = new cloudflare.ZeroTrustTunnelCloudflaredConfig("cianfhoghlaim-oci-public-tunnel-cfg", {
          accountId,
          tunnelId: tunnel.id,
          config: {
            ingresses: [
              {
                hostname: `api.${domain}`,
                service: "http://hono-api:4010",
              },
              {
                hostname: `docs.${domain}`,
                service: "http://garage-public:3903",
                originRequest: {
                  httpHostHeader: `public-pdfs.web.${domain}`,
                },
              },
              {
                hostname: `notebooks.${domain}`,
                service: "http://127.0.0.1:2718",
              },
              {
                service: "http_status:404",
              },
            ],
          },
        }, providerOpts);

        return { tunnelId: tunnel.id, tunnelConfigId: tunnelConfig.id };
      })()
    : undefined;

// ---------------------------------------------------------------------------
// 8. Free-Tier Dynamic Redirect Rules (`http_request_dynamic_redirect`)
//    Codifies the 3 live Cloudflare 301 redirect rules pointing apex + `www`
//    variants to `https://demo.cianfhoghlaim.ie` with query strings preserved.
// ---------------------------------------------------------------------------
const DEMO_REDIRECT_TARGET = `https://demo.${domain}`;

const redirectTargets = [
  {
    key: "cianfhoghlaim-ie",
    host: domain,
    zoneId,
    description: `Redirect ${domain} and www.${domain} to ${DEMO_REDIRECT_TARGET} (301)`,
  },
  {
    key: "cianlyons-co-uk",
    host: "cianlyons.co.uk",
    zoneId:
      config.getSecret("cianlyonsZoneId") ??
      cloudflare.getZoneOutput(
        {
          filter: {
            name: "cianlyons.co.uk",
            ...(accountId ? { account: { id: accountId } } : {}),
          },
        },
        providerOpts,
      ).id,
    description: `Redirect cianlyons.co.uk and www.cianlyons.co.uk to ${DEMO_REDIRECT_TARGET} (301)`,
  },
  {
    key: "ciandeacy-co-uk",
    host: "ciandeacy.co.uk",
    zoneId:
      config.getSecret("ciandeacyZoneId") ??
      cloudflare.getZoneOutput(
        {
          filter: {
            name: "ciandeacy.co.uk",
            ...(accountId ? { account: { id: accountId } } : {}),
          },
        },
        providerOpts,
      ).id,
    description: `Redirect ciandeacy.co.uk and www.ciandeacy.co.uk to ${DEMO_REDIRECT_TARGET} (301)`,
  },
] as const;

const dynamicRedirectRulesets = Object.fromEntries(
  redirectTargets.map(({ key, host, zoneId: targetZoneId, description }) => [
    key,
    new cloudflare.Ruleset(
      `cianfhoghlaim-redirect-${key}`,
      {
        kind: "zone",
        name: `301 Demo Redirect (${host})`,
        description,
        phase: "http_request_dynamic_redirect",
        zoneId: targetZoneId,
        rules: [
          {
            action: "redirect",
            description,
            expression: `(http.host eq "${host}" or http.host eq "www.${host}")`,
            actionParameters: {
              fromValue: {
                targetUrl: {
                  value: DEMO_REDIRECT_TARGET,
                },
                statusCode: 301,
                preserveQueryString: true,
              },
            },
            enabled: true,
          },
        ],
      },
      providerOpts,
    ),
  ]),
);

// ---------------------------------------------------------------------------
// 7b. Proxied Tunnel CNAMEs (replaces raw origin A records when tunnel enabled)
// ---------------------------------------------------------------------------
const tunnelCnames =
  publicOciTunnel
    ? Object.fromEntries(
        ["api", "docs", "notebooks"].map((sub) => [
          sub,
          new cloudflare.Record(
            `cf-${sub}-tunnel-cname`,
            {
              zoneId,
              name: sub,
              type: "CNAME",
              content: pulumi.interpolate`${publicOciTunnel.tunnelId}.cfargotunnel.com`,
              ttl: 1,
              proxied: true,
            },
            providerOpts,
          ),
        ]),
      )
    : undefined;

export const wafRuleId = customWafRuleset.id;
export const tunnelCnameIds = tunnelCnames
  ? Object.fromEntries(Object.entries(tunnelCnames).map(([k, r]) => [k, r.id]))
  : undefined;
export const rateLimitRulesetId = apiRateLimitRuleset.id;
export const cacheRulesetId = cacheRuleset.id;
export const docsCorsRulesetId = docsCorsTransformRuleset.id;
export const zoneSettingsId = zoneSettings.ssl.id;
export const zoneSettingIds = Object.fromEntries(
  Object.entries(zoneSettings).map(([key, resource]) => [key, resource.id]),
);
export const dynamicRedirectRulesetIds = Object.fromEntries(
  Object.entries(dynamicRedirectRulesets).map(([key, resource]) => [key, resource.id]),
);
export const splitHorizonDnsConfigured = Boolean(splitHorizonDns);
export const publicOciTunnelId = publicOciTunnel?.tunnelId;
