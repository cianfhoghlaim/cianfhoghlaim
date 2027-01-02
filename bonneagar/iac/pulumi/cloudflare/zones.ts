/**
 * Canonical Multi-Zone & Pangolin Private-Surface Manifest (`bonneagar/iac/pulumi/cloudflare/zones.ts`)
 *
 * Single source of truth for:
 *   1. Official Cloudflare Edge IPv4 & IPv6 CIDRs (shared with OCI VCN SecurityList & firewall audits)
 *   2. All 46+ Pangolin Private `siteResources` FQDNs shielded at Cloudflare Edge (WAF Slot 2)
 *   3. All managed Cloudflare Free-Tier zones (`cianfhoghlaim.ie`, `cianlyons.co.uk`,
 *      `ciandeacy.co.uk`, `crypteolas.ie`, `carlcashman.org.uk`, and optional `cianchosaint.ie`)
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

export const CLOUDFLARE_IPV4_CIDRS = [
  "173.245.48.0/20",
  "103.21.244.0/22",
  "103.22.200.0/22",
  "103.31.4.0/22",
  "141.101.64.0/18",
  "108.162.192.0/18",
  "190.93.240.0/20",
  "188.114.96.0/20",
  "197.234.240.0/22",
  "198.41.128.0/17",
  "162.158.0.0/15",
  "104.16.0.0/13",
  "104.24.0.0/14",
  "172.64.0.0/13",
  "131.0.72.0/22",
] as const;

export const CLOUDFLARE_IPV6_CIDRS = [
  "2400:cb00::/32",
  "2606:4700::/32",
  "2803:f800::/32",
  "2405:b500::/32",
  "2405:8100::/32",
  "2a06:98c0::/29",
  "2c0f:f248::/32",
] as const;

export const ALLOWED_GEO_COUNTRIES = [
  "IE", // Republic of Ireland
  "GB", // United Kingdom (includes Northern Ireland)
  // European Union (except HU / RS per policy)
  "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
  "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
  "US", "CN", "JP", "KR", "TW", "NP",
  // Common mobile iCloud Private Relay / WARP / roaming exit jurisdictions
  "CH", "NO", "IS", "CA", "AU", "NZ",
] as const;

export const AI_SCRAPER_TOKENS = [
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
] as const;

/**
 * Every Pangolin private `siteResource` declared in `bonneagar/pangolin/private-resources.blueprint.yaml`
 * and `bonneagar/stacks/pangolin/blueprint.yaml`.
 * Enrolled Olm/Newt WireGuard peers resolve these directly via `100.96.128.1:53 -> 100.96.x.x`
 * over Gerbil UDP without touching Cloudflare HTTP; public internet probes are dropped at
 * Cloudflare Edge by WAF Slot 2 unless carrying a valid Cloudflare Access Service Token.
 */
export function buildPangolinPrivateSubdomains(domain: string): string[] {
  return [
    `komodo.${domain}`,
    `komodo-local.${domain}`,
    `paseo.${domain}`,
    `paseo-mac.${domain}`,
    `paseo-alt.${domain}`,
    `git.${domain}`,
    `forgejo.${domain}`,
    `adk.${domain}`,
    `infisical.${domain}`,
    `api.infisical.${domain}`,
    `unsloth.${domain}`,
    `jupyter.${domain}`,
    `marimo.${domain}`,
    `convex.${domain}`,
    `convex-site.${domain}`,
    `convex-dashboard.${domain}`,
    `cognee.${domain}`,
    `graphiti.${domain}`,
    `lance-api.${domain}`,
    `lance-viewer.${domain}`,
    `lakekeeper.${domain}`,
    `s3.${domain}`,
    `s3.lakehouse.${domain}`,
    `garage.${domain}`,
    `litellm.${domain}`,
    `llama-swap.${domain}`,
    `mylar3.${domain}`,
    `codex.${domain}`,
    `komga.${domain}`,
    `tuatha.${domain}`,
    `archipelago.${domain}`,
    `biep.${domain}`,
    `gradio.${domain}`,
    `learning-graph.${domain}`,
    `grader.${domain}`,
    `dagster.${domain}`,
    `mlflow.${domain}`,
    `changes.${domain}`,
    `crawl4ai-mcp.${domain}`,
    `docling.${domain}`,
    `falkordb.${domain}`,
    `memgraph.${domain}`,
    `files.${domain}`,
    `stirling.${domain}`,
    `forms.${domain}`,
    `paperless.${domain}`,
    `dns.${domain}`,
    `ca.${domain}`,
    `vault.${domain}`,
    `hs.${domain}`,
    `crowdsec.${domain}`,
    `anubis.${domain}`,
    `middleware.${domain}`,
    `backrest.${domain}`,
    `beszel.${domain}`,
    `dozzle.${domain}`,
    `pocketid.${domain}`,
    `clu.${domain}`,
    `music.${domain}`,
    `glance.${domain}`,
    `langfuse.${domain}`,
    `lakehouse-admin.${domain}`,
    `nimtable.${domain}`,
    `olake.${domain}`,
    `unsloth-api.${domain}`,
    `audiobookshelf.${domain}`,
  ];
}

export const PRIVATE_API_PREFIXES = [
  "/api/hitl/",
  "/api/ipad-exams/",
  "/api/render/",
  "/api/ops/",
  "/api/bonneagar/",
  "/api/control-panel/",
  "/api/media/",
] as const;

export const DEMO_VERTICAL_SUBDOMAINS = [
  "demo",
  "cianchosaint",
  "ciandlithe",
  "ciancheiltis",
  "bonneagar",
] as const;

export type ManagedZoneRole =
  | "primary-platform"
  | "redirect-companion"
  | "vertical-companion"
  | "campaign-tenant";

export interface ManagedZoneSpec {
  key: string;
  domain: string;
  role: ManagedZoneRole;
  /** If false, skip cleanly when the domain is not yet onboarded to the Cloudflare account. */
  requiredInAccount: boolean;
  /** SSL mode: 'strict' when backed by valid Origin/Tunnel TLS; 'full' for pure serverless 301 edge redirects. */
  sslMode: "strict" | "full";
  /** Enable Cloudflare -> Origin mTLS Authenticated Origin Pulls. */
  authenticatedOriginPulls: boolean;
  /** Target URL when role is redirect-companion / vertical-companion / campaign apex redirect. */
  redirectTargetUrl?: string;
}

export function buildManagedZones(
  primaryDomain: string,
  carlcashmanApexRedirectUrl: string,
): ManagedZoneSpec[] {
  const demoBase = `https://demo.${primaryDomain}`;
  return [
    {
      key: "cianfhoghlaim-ie",
      domain: primaryDomain,
      role: "primary-platform",
      requiredInAccount: true,
      sslMode: "strict",
      authenticatedOriginPulls: true,
      redirectTargetUrl: demoBase,
    },
    {
      key: "cianlyons-co-uk",
      domain: "cianlyons.co.uk",
      role: "redirect-companion",
      requiredInAccount: true,
      sslMode: "full",
      authenticatedOriginPulls: false,
      redirectTargetUrl: demoBase,
    },
    {
      key: "ciandeacy-co-uk",
      domain: "ciandeacy.co.uk",
      role: "redirect-companion",
      requiredInAccount: true,
      sslMode: "full",
      authenticatedOriginPulls: false,
      redirectTargetUrl: demoBase,
    },
    {
      key: "crypteolas-ie",
      domain: "crypteolas.ie",
      role: "vertical-companion",
      requiredInAccount: true,
      sslMode: "full",
      authenticatedOriginPulls: false,
      redirectTargetUrl: `${demoBase}/crypteolas`,
    },
    {
      key: "carlcashman-org-uk",
      domain: "carlcashman.org.uk",
      role: "campaign-tenant",
      requiredInAccount: true,
      sslMode: "full",
      authenticatedOriginPulls: false,
      redirectTargetUrl: carlcashmanApexRedirectUrl,
    },
    {
      key: "cianchosaint-ie",
      domain: "cianchosaint.ie",
      role: "vertical-companion",
      requiredInAccount: false, // Auto-activates once cianchosaint.ie is onboarded to Cloudflare
      sslMode: "full",
      authenticatedOriginPulls: false,
      redirectTargetUrl: `https://cianchosaint.${primaryDomain}`,
    },
  ];
}
