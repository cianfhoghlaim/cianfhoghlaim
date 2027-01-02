import * as cloudflare from "@pulumi/cloudflare";
import * as pulumi from "@pulumi/pulumi";
import {
  AI_SCRAPER_TOKENS,
  ALLOWED_GEO_COUNTRIES,
  DEMO_VERTICAL_SUBDOMAINS,
  FREE_TIER_LIMITS,
  type ManagedZoneSpec,
  PRIVATE_API_PREFIXES,
  buildManagedZones,
  buildPangolinPrivateSubdomains,
} from "./zones.ts";

export { FREE_TIER_LIMITS } from "./zones.ts";

/**
 * Cianfhoghlaim & Companion Multi-Zone Cloudflare Free-Tier Edge Perimeter
 * (`bonneagar/iac/pulumi/cloudflare/index.ts`, `@pulumi/cloudflare ^6.11.0`)
 *
 * Implements all 10 controls from Cloudflare's Free Plan Hardening Guide across
 * all active zones (`cianfhoghlaim.ie`, `cianlyons.co.uk`, `ciandeacy.co.uk`,
 * `crypteolas.ie`, `carlcashman.org.uk`, plus optional `cianchosaint.ie`):
 *   1. 100% Orange-Clouded HTTP/HTTPS DNS (`cloudflare.DnsRecord` with comments & tags)
 *   2. 100% DNS Obscurity for Pangolin WireGuard (`0` public `wg.*`/`vpn.*` DNS records)
 *   3. Authenticated Origin Pulls (`AuthenticatedOriginPullsSettings`, fixing visitor `tls_client_auth`)
 *   4. DNSSEC (`ZoneDnssec`) + Full/Strict TLS, HSTS (1yr + includeSubDomains + nosniff), TLS 1.3 0-RTT, HTTP/3, Brotli
 *   5. Bot Fight Mode (`BotManagement` `fightMode: true` + JS Detections)
 *   6. 5/5 Free Custom WAF Rules (`http_request_firewall_custom`) per primary/campaign zone:
 *        - Slot 1/5: Out-of-region browser `managed_challenge` (`demo.*` GET/HEAD/OPTIONS global; OIDC/API/Newt machine paths exempted)
 *        - Slot 2/5: Full 54-host Pangolin Private-Surface & Mutation API Edge Shield (`block` unless `CF-Access-Client-Id`)
 *        - Slot 3/5: AI Crawl & Unlicensed Training Bot Control (`block`)
 *        - Slot 4/5: Dotfile, CMS, `/metrics`, `/debug/*`, and unauthenticated `/v1/org/*` scanner/fuzzing block
 *        - Slot 5/5: Non-browser automated `POST` & form anti-fuzzing `managed_challenge`
 *   7. 1/1 Free Rate Limiting Rule (`http_ratelimit`) per zone (API + Auth/Form POST bursts)
 *   8. 4/10 Free Cache Rules (`http_request_cache_settings`): HTTP 206 PDF/Parquet CDN, immutable demo bundles, control-plane & SSE bypass
 *   9. 2/10 Free Response Header Transform Rules (`http_response_headers_transform`): PDF.js byte-range CORS + baseline browser hardening headers
 *  10. Zero Trust Free Tier (`<= 50` seats): `cloudflared` tunnel, Pocket ID OIDC IdP (`PKCE S256`), Service Token, `demo.carlcashman.org.uk` Access gate, and cookie-free `WebAnalyticsSite`
 */

const config = new pulumi.Config();
const domain = config.get("cloudflareDomain") ?? "cianfhoghlaim.ie";
const accountId = config.get("cloudflareAccountId") ?? process.env.CLOUDFLARE_ACCOUNT_ID;
const ociPublicIp = config.get("ociPublicIp") ?? process.env.OCI_PUBLIC_IP;
const enableZeroTrustTunnel = config.getBoolean("enableZeroTrustTunnel") ?? false;
const tunnelSecret = config.getSecret("cloudflareTunnelSecret");
const enableBotFightMode = config.getBoolean("enableBotFightMode") ?? true;
const enableAuthenticatedOriginPulls = config.getBoolean("enableAuthenticatedOriginPulls") ?? true;
const enableDnssec = config.getBoolean("enableDnssec") ?? true;
const enableWebAnalytics = config.getBoolean("enableWebAnalytics") ?? false;
const carlcashmanApexRedirectUrl =
  config.get("carlcashmanApexRedirectUrl") ?? "https://www.facebook.com/CllrCarlCashman/";
const carlcashmanDemoPagesHost =
  config.get("carlcashmanDemoPagesHost") ?? "demo-carlcashman-org-uk.pages.dev";
const pocketIdAccessClientId = config.get("pocketIdAccessClientId");
const pocketIdAccessClientSecret = config.getSecret("pocketIdAccessClientSecret");
const operatorEmailDomain = config.get("operatorEmailDomain") ?? "cianfhoghlaim.ie";

// Auth precedence: scoped multi-zone API token (preferred) -> Global API key + email fallback
const useApiKeyFallback =
  config.getBoolean("useApiKeyFallback") ?? process.env.CLOUDFLARE_USE_API_KEY === "true";
if (useApiKeyFallback) {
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
const rulesetOpts = { provider: cfProvider, deleteBeforeReplace: true };

export const PANGOLIN_PRIVATE_SUBDOMAINS = buildPangolinPrivateSubdomains(domain);
const managedZoneSpecs = buildManagedZones(domain, carlcashmanApexRedirectUrl);

async function discoverLiveZoneMap(): Promise<Record<string, string>> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (!useApiKeyFallback && process.env.CLOUDFLARE_API_TOKEN) {
    headers.Authorization = `Bearer ${process.env.CLOUDFLARE_API_TOKEN}`;
  } else if (process.env.CLOUDFLARE_API_KEY && email) {
    headers["X-Auth-Key"] = process.env.CLOUDFLARE_API_KEY;
    headers["X-Auth-Email"] = email;
  } else {
    return {};
  }
  const qs = new URLSearchParams({ per_page: "50" });
  if (accountId) qs.set("account.id", accountId);
  const res = await fetch(`https://api.cloudflare.com/client/v4/zones?${qs.toString()}`, { headers });
  if (!res.ok) return {};
  const body = (await res.json()) as {
    success?: boolean;
    result?: Array<{ id: string; name: string; status?: string }>;
  };
  const map: Record<string, string> = {};
  for (const z of body.result ?? []) {
    if (z.name && z.id) map[z.name] = z.id;
  }
  return map;
}

const liveZoneMap = await discoverLiveZoneMap();

function resolveZoneIdSync(spec: ManagedZoneSpec): string | undefined {
  const found = liveZoneMap[spec.domain];
  if (found) return found;
  if (spec.requiredInAccount && Object.keys(liveZoneMap).length > 0) {
    throw new Error(
      `Required Cloudflare zone '${spec.domain}' was not found in account. Verify API token scope or onboard the zone first.`,
    );
  }
  // Offline dry-run fallback when no live Cloudflare credentials are present
  return spec.requiredInAccount ? `dryrun-zone-${spec.key}` : undefined;
}

// ---------------------------------------------------------------------------
// Per-Zone Baseline Hardening Helper (TLS, HSTS, HTTP/3, Brotli, DNSSEC, Bot Fight)
// ---------------------------------------------------------------------------
function applyBaselineZoneHardening(spec: ManagedZoneSpec, zId: pulumi.Input<string>) {
  const settingSpecs: Record<string, unknown> = {
    ssl: spec.sslMode,
    always_use_https: "on",
    min_tls_version: "1.2",
    tls_1_3: "zrt",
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

  const isPrimary = spec.role === "primary-platform";
  const settings = Object.fromEntries(
    Object.entries(settingSpecs).map(([settingId, value]) => [
      settingId,
      new cloudflare.ZoneSetting(
        isPrimary ? `cianfhoghlaim-zone-setting-${settingId}` : `cf-${spec.key}-setting-${settingId}`,
        {
          zoneId: zId,
          settingId,
          value,
        },
        providerOpts,
      ),
    ]),
  );

  const botMgmt = new cloudflare.BotManagement(
    `cf-${spec.key}-bot-fight`,
    {
      zoneId: zId,
      fightMode: enableBotFightMode,
      enableJs: enableBotFightMode,
    },
    providerOpts,
  );

  const dnssec = enableDnssec
    ? new cloudflare.ZoneDnssec(
        `cf-${spec.key}-dnssec`,
        {
          zoneId: zId,
          status: "active",
        },
        providerOpts,
      )
    : undefined;

  const originPulls =
    spec.authenticatedOriginPulls && enableAuthenticatedOriginPulls
      ? new cloudflare.AuthenticatedOriginPullsSettings(
          `cf-${spec.key}-origin-pulls`,
          {
            zoneId: zId,
            enabled: true,
          },
          providerOpts,
        )
      : undefined;

  const analytics =
    enableWebAnalytics && accountId
      ? new cloudflare.WebAnalyticsSite(
          `cf-${spec.key}-web-analytics`,
          {
            accountId,
            zoneTag: zId,
            autoInstall: true,
            enabled: true,
          },
          providerOpts,
        )
      : undefined;

  return { settings, botMgmt, dnssec, originPulls, analytics };
}

// ===========================================================================
// PRIMARY ZONE (`cianfhoghlaim.ie`) — Full 10-Control Free-Tier Perimeter
// ===========================================================================
const primarySpec = managedZoneSpecs[0]!;
const zoneId =
  config.getSecret("cloudflareZoneId") ??
  (process.env.CLOUDFLARE_ZONE_ID
    ? pulumi.secret(process.env.CLOUDFLARE_ZONE_ID)
    : pulumi.output(resolveZoneIdSync(primarySpec)!));

const primaryHardening = applyBaselineZoneHardening(primarySpec, zoneId);

// 1. Optional Declarative Zero Trust `cloudflared` Tunnel (`arm1-oci`)
const publicOciTunnel =
  enableZeroTrustTunnel && accountId && tunnelSecret
    ? (() => {
        const tunnel = new cloudflare.ZeroTrustTunnelCloudflared(
          "cianfhoghlaim-oci-public-tunnel",
          {
            accountId,
            name: "cianfhoghlaim-oci-public",
            tunnelSecret,
            configSrc: "cloudflare",
          },
          providerOpts,
        );

        const tunnelConfig = new cloudflare.ZeroTrustTunnelCloudflaredConfig(
          "cianfhoghlaim-oci-public-tunnel-cfg",
          {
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
          },
          providerOpts,
        );

        return { tunnelId: tunnel.id, tunnelConfigId: tunnelConfig.id };
      })()
    : undefined;

// 2. 100% Orange-Clouded DNS Records (`0` grey-cloud `wg.*` records for total DNS obscurity)
const primaryDnsRecords = ociPublicIp
  ? {
      apex: new cloudflare.DnsRecord(
        "cf-apex-dns",
        {
          zoneId,
          name: "@",
          type: "A",
          content: ociPublicIp,
          ttl: 1,
          proxied: true,
          comment: "Cianfhoghlaim apex (orange-clouded; 301 redirects to demo.cianfhoghlaim.ie)",
        },
        providerOpts,
      ),
      www: new cloudflare.DnsRecord(
        "cf-www-dns",
        {
          zoneId,
          name: "www",
          type: "A",
          content: ociPublicIp,
          ttl: 1,
          proxied: true,
          comment: "Cianfhoghlaim www (orange-clouded; 301 redirects to demo.cianfhoghlaim.ie)",
        },
        providerOpts,
      ),
      pangolin: new cloudflare.DnsRecord(
        "cf-pangolin-dns",
        {
          zoneId,
          name: "pangolin",
          type: "A",
          content: ociPublicIp,
          ttl: 1,
          proxied: true,
          comment: "Pangolin EE control plane & WebSocket signaling (Gerbil UDP decoupled to raw IP)",
        },
        providerOpts,
      ),
      auth: new cloudflare.DnsRecord(
        "cf-auth-dns",
        {
          zoneId,
          name: "auth",
          type: "A",
          content: ociPublicIp,
          ttl: 1,
          proxied: true,
          comment: "Pocket ID v3.0.0 passkey OIDC provider (PKCE S256)",
        },
        providerOpts,
      ),
      tinyauth: new cloudflare.DnsRecord(
        "cf-tinyauth-dns",
        {
          zoneId,
          name: "tinyauth",
          type: "A",
          content: ociPublicIp,
          ttl: 1,
          proxied: true,
          comment: "TinyAuth v5.2.0 OIDC ForwardAuth bouncer",
        },
        providerOpts,
      ),
      wildcard: new cloudflare.DnsRecord(
        "cf-wildcard-dns",
        {
          zoneId,
          name: "*",
          type: "A",
          content: ociPublicIp,
          ttl: 1,
          proxied: true,
          comment: "Orange-clouded wildcard shielding all Pangolin private siteResources via WAF Slot 2",
        },
        providerOpts,
      ),
      ...(!publicOciTunnel
        ? {
            api: new cloudflare.DnsRecord(
              "cf-api-dns",
              {
                zoneId,
                name: "api",
                type: "A",
                content: ociPublicIp,
                ttl: 1,
                proxied: true,
                comment: "Public read-only Hono API (rate-limited & mutation-shielded)",
              },
              providerOpts,
            ),
            docs: new cloudflare.DnsRecord(
              "cf-docs-dns",
              {
                zoneId,
                name: "docs",
                type: "A",
                content: ociPublicIp,
                ttl: 1,
                proxied: true,
                comment: "Public SEC/NCCA HTTP 206 byte-range PDF & GeoParquet CDN",
              },
              providerOpts,
            ),
            notebooks: new cloudflare.DnsRecord(
              "cf-notebooks-dns",
              {
                zoneId,
                name: "notebooks",
                type: "A",
                content: ociPublicIp,
                ttl: 1,
                proxied: true,
                comment: "TinyAuth-guarded research notebooks surface",
              },
              providerOpts,
            ),
          }
        : {}),
    }
  : undefined;

const tunnelCnames = publicOciTunnel
  ? Object.fromEntries(
      ["api", "docs", "notebooks"].map((sub) => [
        sub,
        new cloudflare.DnsRecord(
          `cf-${sub}-tunnel-cname`,
          {
            zoneId,
            name: sub,
            type: "CNAME",
            content: pulumi.interpolate`${publicOciTunnel.tunnelId}.cfargotunnel.com`,
            ttl: 1,
            proxied: true,
            comment: `Cloudflare Zero Trust Tunnel ingress for ${sub}.${domain}`,
          },
          providerOpts,
        ),
      ]),
    )
  : undefined;

// 3. WAF Custom Ruleset (`5/5` Free-Tier Slots on `cianfhoghlaim.ie`)
const privateSubdomainList = PANGOLIN_PRIVATE_SUBDOMAINS.map((h) => `"${h}"`).join(" ");
const demoPublicHosts = DEMO_VERTICAL_SUBDOMAINS.map((s) => `"${s}.${domain}"`).join(" ");
const privateApiExpr = PRIVATE_API_PREFIXES.map((p) => `starts_with(http.request.uri.path, "${p}")`).join(" or ");
const aiScraperExpr = AI_SCRAPER_TOKENS.map((bot) => `http.user_agent contains "${bot}"`).join(" or ");
const allowedCountryList = ALLOWED_GEO_COUNTRIES.map((c) => `"${c}"`).join(" ");

const customWafRules = [
  {
    action: "managed_challenge",
    description:
      "Slot 1/5: Geo Managed Challenge for out-of-region browser navigation (demo.* GET/HEAD global; machine OIDC/API/Newt exempted)",
    expression: `(http.host eq "${domain}" or ends_with(http.host, ".${domain}")) and not (http.host in {${demoPublicHosts}} and http.request.method in {"GET" "HEAD" "OPTIONS"}) and not (ip.geoip.country in {${allowedCountryList}}) and not cf.client.bot and not starts_with(http.request.uri.path, "/api/oidc/") and not starts_with(http.request.uri.path, "/oauth/") and not starts_with(http.request.uri.path, "/.well-known/") and not (http.host eq "pangolin.${domain}" and (starts_with(http.request.uri.path, "/api/v1/") or starts_with(http.request.uri.path, "/v1/")))`,
    enabled: true,
  },
  {
    action: "block",
    description:
      "Slot 2/5: Pangolin Private-Surface Edge Shield (block public internet hits to all 54 private siteResources & mutation APIs)",
    expression: `((http.host in {${privateSubdomainList}}) or (${privateApiExpr})) and not (len(http.request.headers["cf-access-client-id"][0]) > 0) and not (http.host in {${demoPublicHosts}} and http.request.method eq "GET" and http.request.uri.path in {"/api/ops/stacks" "/api/ops/architecture" "/api/ops/storage-map" "/api/ops/observability" "/api/control-panel/datasets" "/api/control-panel/stacks" "/api/bonneagar/two-node" "/api/bonneagar/services" "/api/ops/transfers"})`,
    enabled: true,
  },
  {
    action: "block",
    description:
      "Slot 3/5: AI Crawl Control — block unlicensed AI training scrapers across docs.*, api.*, and notebooks.*",
    expression: `(http.host in {"docs.${domain}" "api.${domain}" "notebooks.${domain}"}) and (${aiScraperExpr})`,
    enabled: true,
  },
  {
    action: "block",
    description:
      "Slot 4/5: Block dotfile, secret, CMS, metrics/debug, and unauthenticated blueprint API scanner/fuzzing probes",
    expression: `starts_with(http.request.uri.path, "/.env") or starts_with(http.request.uri.path, "/.git") or starts_with(http.request.uri.path, "/wp-") or http.request.uri.path eq "/xmlrpc.php" or starts_with(http.request.uri.path, "/phpmyadmin") or starts_with(http.request.uri.path, "/actuator") or http.request.uri.path eq "/metrics" or starts_with(http.request.uri.path, "/debug/") or (starts_with(http.request.uri.path, "/v1/org/") and not (http.host eq "pangolin.${domain}"))`,
    enabled: true,
  },
  {
    action: "managed_challenge",
    description:
      "Slot 5/5: Anti-fuzzing Managed Challenge for non-browser automated POST bursts to public simulators",
    expression: `http.request.method eq "POST" and (starts_with(http.request.uri.path, "/api/sruth/cianchosaint/elections-simulate") or starts_with(http.request.uri.path, "/api/edge/elections/simulate")) and not (http.user_agent contains "Mozilla/")`,
    enabled: true,
  },
];

if (customWafRules.length > FREE_TIER_LIMITS.maxCustomWafRules) {
  throw new Error(`Cloudflare Free Tier allows at most ${FREE_TIER_LIMITS.maxCustomWafRules} custom WAF rules.`);
}

const customWafRuleset = new cloudflare.Ruleset(
  "cianfhoghlaim-waf-custom",
  {
    kind: "zone",
    name: "Cianfhoghlaim Free-Tier 5-Slot WAF Perimeter",
    description:
      "Geo browser Managed Challenge, 54-host Pangolin private-surface shield, AI Crawl Control, scanner/exploit block, and POST anti-fuzzing",
    phase: "http_request_firewall_custom",
    zoneId,
    rules: customWafRules,
  },
  rulesetOpts,
);

// 4. Free-Tier Rate Limiting Ruleset (`1/1` Free Slot on `cianfhoghlaim.ie`)
const apiRateLimitRuleset = new cloudflare.Ruleset(
  "cianfhoghlaim-api-ratelimit",
  {
    kind: "zone",
    name: "Public API & Control-Plane Auth Rate Limit (Free Tier 1/1)",
    description: "Throttles API scraping/fuzzing and control-plane authentication bursts within Free-Tier 10s quota",
    phase: "http_ratelimit",
    zoneId,
    rules: [
      {
        action: "block",
        description:
          "Slot 1/1: 15 req / 10s per IP across public API endpoints and OIDC/Pangolin auth POSTs",
        expression: `(http.host eq "api.${domain}" and starts_with(http.request.uri.path, "/api/")) or (http.host in {"auth.${domain}" "tinyauth.${domain}" "pangolin.${domain}"} and http.request.method eq "POST" and not starts_with(http.request.uri.path, "/api/oidc/token"))`,
        ratelimit: {
          characteristics: ["cf.colo.id", "ip.src"],
          period: 10,
          requestsPerPeriod: 15,
          mitigationTimeout: 10,
        },
        enabled: true,
      },
    ],
  },
  rulesetOpts,
);

// 5. Free-Tier Cache Rules (`4/10` Free Slots on `cianfhoghlaim.ie`)
const cacheRuleset = new cloudflare.Ruleset(
  "cianfhoghlaim-cache-rules",
  {
    kind: "zone",
    name: "Immutable PDF/Parquet/Demo CDN & Control-Plane/SSE Cache Bypass",
    description:
      "Maximises Cloudflare edge caching on public PDFs, GeoParquet, and showcase snapshots while bypassing OIDC, Pangolin, and AG-UI SSE",
    phase: "http_request_cache_settings",
    zoneId,
    rules: [
      {
        action: "set_cache_settings",
        description: "Slot 1/10: Cache public PDFs & GeoParquet on docs.* for 30 days Edge / 1 day Browser (HTTP 206 Range)",
        expression: `http.host eq "docs.${domain}" and (ends_with(http.request.uri.path, ".pdf") or ends_with(http.request.uri.path, ".parquet"))`,
        actionParameters: {
          cache: true,
          edgeTtl: { mode: "override_origin", default: 2592000 },
          browserTtl: { mode: "override_origin", default: 86400 },
        },
        enabled: true,
      },
      {
        action: "set_cache_settings",
        description:
          "Slot 2/10: Cache immutable bundles, GeoJSON, DuckLake Parquet, and executed notebook snapshots on demo.*",
        expression: `(http.host in {${demoPublicHosts}}) and (starts_with(http.request.uri.path, "/assets/") or starts_with(http.request.uri.path, "/edge-geo/") or starts_with(http.request.uri.path, "/edge-parquet/") or starts_with(http.request.uri.path, "/edge-snapshots/") or starts_with(http.request.uri.path, "/notebook-outputs/") or starts_with(http.request.uri.path, "/repo-explorer/"))`,
        actionParameters: {
          cache: true,
          edgeTtl: { mode: "override_origin", default: 604800 },
          browserTtl: { mode: "override_origin", default: 14400 },
        },
        enabled: true,
      },
      {
        action: "set_cache_settings",
        description: "Slot 3/10: Hard cache bypass for Pangolin, Pocket ID OIDC, and TinyAuth control-plane traffic",
        expression: `http.host in {"pangolin.${domain}" "auth.${domain}" "tinyauth.${domain}"}`,
        actionParameters: {
          cache: false,
        },
        enabled: true,
      },
      {
        action: "set_cache_settings",
        description: "Slot 4/10: Bypass edge cache for dynamic auth, AG-UI SSE, CopilotKit streams, and telemetry",
        expression: `starts_with(http.request.uri.path, "/api/auth/") or starts_with(http.request.uri.path, "/api/agui/") or starts_with(http.request.uri.path, "/api/edge/agui/") or starts_with(http.request.uri.path, "/api/copilotkit/") or http.request.uri.path eq "/api/edge/health" or http.request.uri.path eq "/api/edge/telemetry"`,
        actionParameters: {
          cache: false,
        },
        enabled: true,
      },
    ],
  },
  rulesetOpts,
);

// 6. Free-Tier Response Header Transform Rules (`2/10` Free Slots on `cianfhoghlaim.ie`)
const docsCorsTransformRuleset = new cloudflare.Ruleset(
  "cianfhoghlaim-docs-cors-headers",
  {
    kind: "zone",
    name: "PDF.js Byte-Range CORS & Hardened Response Security Headers",
    description:
      "Enables zero-egress Mozilla PDF.js Range: bytes= fetching and enforces defensive browser security headers across proxied hosts",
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
  },
  rulesetOpts,
);

// 7. Primary Apex/WWW 301 Redirect to `https://demo.cianfhoghlaim.ie`
const primaryRedirectRuleset = new cloudflare.Ruleset(
  "cianfhoghlaim-redirect-cianfhoghlaim-ie",
  {
    kind: "zone",
    name: `301 Demo Redirect (${domain})`,
    description: `Redirect ${domain} and www.${domain} to https://demo.${domain} (301)`,
    phase: "http_request_dynamic_redirect",
    zoneId,
    rules: [
      {
        action: "redirect",
        description: `Redirect ${domain} and www.${domain} to https://demo.${domain} (301)`,
        expression: `(http.host eq "${domain}" or http.host eq "www.${domain}")`,
        actionParameters: {
          fromValue: {
            targetUrl: { value: `https://demo.${domain}` },
            statusCode: 301,
            preserveQueryString: true,
          },
        },
        enabled: true,
      },
    ],
  },
  rulesetOpts,
);

// ===========================================================================
// COMPANION & CAMPAIGN ZONES (`cianlyons.co.uk`, `ciandeacy.co.uk`,
// `crypteolas.ie`, `carlcashman.org.uk`, optional `cianchosaint.ie`)
// ===========================================================================
const companionOutputs: Record<string, Record<string, unknown>> = {};

for (const spec of managedZoneSpecs.slice(1)) {
  const maybeZId = resolveZoneIdSync(spec);
  if (!maybeZId) {
    companionOutputs[spec.key] = { enabled: false, reason: "zone_not_yet_onboarded" };
    continue;
  }

  const hardening = applyBaselineZoneHardening(spec, maybeZId);

  // Serverless orange-clouded apex + www records (`192.0.2.1` RFC 5737)
  // Ensures Cloudflare Edge terminates TLS cleanly and executes 301 Redirect Rulesets
  // without ever leaking `arm1-oci` origin IP or throwing SSL handshake errors.
  const apexRecord = new cloudflare.DnsRecord(
    `cf-${spec.key}-apex-a`,
    {
      zoneId: maybeZId,
      name: "@",
      type: "A",
      content: "192.0.2.1",
      ttl: 1,
      proxied: true,
      comment: `${spec.domain} orange-clouded edge redirect placeholder (zero origin IP exposure)`,
    },
    providerOpts,
  );

  const wwwRecord = new cloudflare.DnsRecord(
    `cf-${spec.key}-www-cname`,
    {
      zoneId: maybeZId,
      name: "www",
      type: "CNAME",
      content: spec.domain,
      ttl: 1,
      proxied: true,
      comment: `www.${spec.domain} orange-clouded alias`,
    },
    providerOpts,
  );

  const redirectRuleset = spec.redirectTargetUrl
    ? new cloudflare.Ruleset(
        `cianfhoghlaim-redirect-${spec.key}`,
        {
          kind: "zone",
          name: `301 Edge Redirect (${spec.domain})`,
          description: `Redirect ${spec.domain} and www.${spec.domain} to ${spec.redirectTargetUrl} (301)`,
          phase: "http_request_dynamic_redirect",
          zoneId: maybeZId,
          rules: [
            {
              action: "redirect",
              description: `Redirect ${spec.domain} and www.${spec.domain} to ${spec.redirectTargetUrl} (301)`,
              expression: `(http.host eq "${spec.domain}" or http.host eq "www.${spec.domain}")`,
              actionParameters: {
                fromValue: {
                  targetUrl: { value: spec.redirectTargetUrl },
                  statusCode: 301,
                  preserveQueryString: spec.role !== "campaign-tenant",
                },
              },
              enabled: true,
            },
          ],
        },
        rulesetOpts,
      )
    : undefined;

  if (spec.role === "campaign-tenant") {
    const demoRecord = new cloudflare.DnsRecord(
      `cf-${spec.key}-demo-cname`,
      {
        zoneId: maybeZId,
        name: "demo",
        type: "CNAME",
        content: carlcashmanDemoPagesHost,
        ttl: 1,
        proxied: true,
        comment: "Operator console on Cloudflare Pages (gated by Cloudflare Access + Pocket ID OIDC)",
      },
      providerOpts,
    );

    const campaignWaf = new cloudflare.Ruleset(
      `cf-${spec.key}-waf-custom`,
      {
        kind: "zone",
        name: "Carl Cashman Free-Tier 5-Slot UK Campaign WAF",
        description:
          "UK/IE Geo Managed Challenge, form challenge, scanner/exploit block, AI scraper block, and non-browser POST guard",
        phase: "http_request_firewall_custom",
        zoneId: maybeZId,
        rules: [
          {
            action: "managed_challenge",
            description: "Slot 1/5: Managed Challenge on non-UK/IE browser traffic (verified bots & Access tokens exempted)",
            expression: `not (ip.geoip.country in {"GB" "IE"}) and not cf.client.bot and not (len(http.request.headers["cf-access-client-id"][0]) > 0)`,
            enabled: true,
          },
          {
            action: "managed_challenge",
            description: "Slot 2/5: Managed Challenge on interactive /join and /volunteer campaign forms",
            expression: `http.request.uri.path in {"/join" "/volunteer"}`,
            enabled: true,
          },
          {
            action: "block",
            description: "Slot 3/5: AI Crawl Control — block unlicensed AI training scrapers",
            expression: aiScraperExpr,
            enabled: true,
          },
          {
            action: "block",
            description: "Slot 4/5: Block dotfile, WordPress/CMS, and admin brute-force probes",
            expression: `starts_with(http.request.uri.path, "/.env") or starts_with(http.request.uri.path, "/.git") or starts_with(http.request.uri.path, "/wp-") or http.request.uri.path eq "/xmlrpc.php" or starts_with(http.request.uri.path, "/phpmyadmin")`,
            enabled: true,
          },
          {
            action: "managed_challenge",
            description: "Slot 5/5: Anti-fuzzing Managed Challenge on non-browser POST requests to /api/*",
            expression: `http.request.method eq "POST" and starts_with(http.request.uri.path, "/api/") and not (http.user_agent contains "Mozilla/") and not (len(http.request.headers["cf-access-client-id"][0]) > 0)`,
            enabled: true,
          },
        ],
      },
      rulesetOpts,
    );

    const campaignRateLimit = new cloudflare.Ruleset(
      `cf-${spec.key}-ratelimit`,
      {
        kind: "zone",
        name: "Campaign API & Form Rate Limit (Free Tier 1/1)",
        description: "Limits /api/* and form POST bursts per IP within Cloudflare Free-Tier quota",
        phase: "http_ratelimit",
        zoneId: maybeZId,
        rules: [
          {
            action: "block",
            description: "Slot 1/1: 5 req / 10s per IP on /api/* and campaign form POSTs",
            expression: `starts_with(http.request.uri.path, "/api/") or (http.request.method eq "POST" and http.request.uri.path in {"/join" "/volunteer"})`,
            ratelimit: {
              characteristics: ["cf.colo.id", "ip.src"],
              period: 10,
              requestsPerPeriod: 5,
              mitigationTimeout: 10,
            },
            enabled: true,
          },
        ],
      },
      rulesetOpts,
    );

    const campaignCache = new cloudflare.Ruleset(
      `cf-${spec.key}-cache`,
      {
        kind: "zone",
        name: "Campaign Static Assets Cache & API Bypass",
        description: "Caches immutable static assets while bypassing dynamic API and form routes",
        phase: "http_request_cache_settings",
        zoneId: maybeZId,
        rules: [
          {
            action: "set_cache_settings",
            description: "Slot 1/10: Cache static bundles under /assets/* for 7 days Edge / 4h Browser",
            expression: `starts_with(http.request.uri.path, "/assets/")`,
            actionParameters: {
              cache: true,
              edgeTtl: { mode: "override_origin", default: 604800 },
              browserTtl: { mode: "override_origin", default: 14400 },
            },
            enabled: true,
          },
          {
            action: "set_cache_settings",
            description: "Slot 2/10: Bypass edge cache for /api/*, /join, and /volunteer",
            expression: `starts_with(http.request.uri.path, "/api/") or http.request.uri.path in {"/join" "/volunteer"}`,
            actionParameters: {
              cache: false,
            },
            enabled: true,
          },
        ],
      },
      rulesetOpts,
    );

    companionOutputs[spec.key] = {
      enabled: true,
      zoneId: maybeZId,
      apexRecordId: apexRecord.id,
      wwwRecordId: wwwRecord.id,
      demoRecordId: demoRecord.id,
      redirectRulesetId: redirectRuleset?.id,
      wafRulesetId: campaignWaf.id,
      rateLimitRulesetId: campaignRateLimit.id,
      cacheRulesetId: campaignCache.id,
      sslSettingId: hardening.settings.ssl.id,
    };
    continue;
  }

  const companionWaf = new cloudflare.Ruleset(
    `cf-${spec.key}-waf-custom`,
    {
      kind: "zone",
      name: `Free-Tier Edge Hygiene WAF (${spec.domain})`,
      description: "Blocks dotfile/CMS probes and unlicensed AI scrapers before redirect evaluation",
      phase: "http_request_firewall_custom",
      zoneId: maybeZId,
      rules: [
        {
          action: "block",
          description: "Slot 1/5: Block dotfile, CMS, and exploit scanner probes",
          expression: `starts_with(http.request.uri.path, "/.env") or starts_with(http.request.uri.path, "/.git") or starts_with(http.request.uri.path, "/wp-") or http.request.uri.path eq "/xmlrpc.php"`,
          enabled: true,
        },
        {
          action: "block",
          description: "Slot 2/5: Block unlicensed AI training scrapers",
          expression: aiScraperExpr,
          enabled: true,
        },
      ],
    },
    rulesetOpts,
  );

  companionOutputs[spec.key] = {
    enabled: true,
    zoneId: maybeZId,
    apexRecordId: apexRecord.id,
    wwwRecordId: wwwRecord.id,
    redirectRulesetId: redirectRuleset?.id,
    wafRulesetId: companionWaf.id,
    sslSettingId: hardening.settings.ssl.id,
  };
}

// ===========================================================================
// CLOUDFLARE ZERO TRUST ACCESS (<= 50 Free Seats) — Pocket ID OIDC + Service Token
// ===========================================================================
const zeroTrustAccess = accountId
  ? (() => {
      const serviceToken = new cloudflare.ZeroTrustAccessServiceToken(
        "cianfhoghlaim-ci-edge-service-token",
        {
          accountId,
          name: "cianfhoghlaim-bonneagar-ci-probe",
          duration: "8760h",
        },
        providerOpts,
      );

      const pocketIdIdp =
        pocketIdAccessClientId && pocketIdAccessClientSecret
          ? new cloudflare.ZeroTrustAccessIdentityProvider(
              "cianfhoghlaim-pocketid-access-idp",
              {
                accountId,
                name: "Pocket ID Passkey SSO (auth.cianfhoghlaim.ie)",
                type: "oidc",
                config: {
                  clientId: pocketIdAccessClientId,
                  clientSecret: pocketIdAccessClientSecret,
                  authUrl: `https://auth.${domain}/authorize`,
                  tokenUrl: `https://auth.${domain}/api/oidc/token`,
                  certsUrl: `https://auth.${domain}/.well-known/jwks.json`,
                  pkceEnabled: true,
                  scopes: ["openid", "email", "profile", "groups"],
                  emailClaimName: "email",
                  claims: ["groups"],
                },
              },
              providerOpts,
            )
          : undefined;

      const campaignDemoAccessApp = new cloudflare.ZeroTrustAccessApplication(
        "carlcashman-demo-access-app",
        {
          accountId,
          name: "Carl Cashman Operator Console (demo.carlcashman.org.uk)",
          domain: "demo.carlcashman.org.uk",
          type: "self_hosted",
          sessionDuration: "12h",
          httpOnlyCookieAttribute: true,
          sameSiteCookieAttribute: "lax",
          ...(pocketIdIdp
            ? {
                allowedIdps: [pocketIdIdp.id],
                autoRedirectToIdentity: true,
              }
            : {}),
          policies: [
            {
              name: "Allow Cianfhoghlaim Operators",
              decision: "allow",
              precedence: 1,
              includes: [{ emailDomain: { domain: operatorEmailDomain } }],
            },
            {
              name: "Allow Bonneagar CI Health Probe Service Token",
              decision: "non_identity",
              precedence: 2,
              includes: [{ serviceToken: { tokenId: serviceToken.id } }],
            },
          ],
        },
        providerOpts,
      );

      return {
        serviceTokenId: serviceToken.id,
        serviceTokenClientId: serviceToken.clientId,
        pocketIdIdpId: pocketIdIdp?.id,
        campaignDemoAccessAppId: campaignDemoAccessApp.id,
      };
    })()
  : undefined;

export const wafRuleId = customWafRuleset.id;
export const rateLimitRulesetId = apiRateLimitRuleset.id;
export const cacheRulesetId = cacheRuleset.id;
export const docsCorsRulesetId = docsCorsTransformRuleset.id;
export const primaryRedirectRulesetId = primaryRedirectRuleset.id;
export const zoneSettingsId = primaryHardening.settings.ssl.id;
export const zoneSettingIds = Object.fromEntries(
  Object.entries(primaryHardening.settings).map(([key, resource]) => [key, resource.id]),
);
export const authenticatedOriginPullsId = primaryHardening.originPulls?.id;
export const botManagementId = primaryHardening.botMgmt.id;
export const dnssecId = primaryHardening.dnssec?.id;
export const primaryDnsConfigured = Boolean(primaryDnsRecords);
export const publicOciTunnelId = publicOciTunnel?.tunnelId;
export const tunnelCnameIds = tunnelCnames
  ? Object.fromEntries(Object.entries(tunnelCnames).map(([k, r]) => [k, r.id]))
  : undefined;
export const companionZoneSummaries = companionOutputs;
export const zeroTrustAccessSummary = zeroTrustAccess;
