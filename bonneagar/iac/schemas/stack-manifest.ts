// bonneagar/iac/schemas/stack-manifest.ts — Typed `x-bonneagar` Compose manifest schema
// Single declarative metadata contract inside `bonneagar/stacks/<name>/compose.yaml`
// driving `stack:adopt`, `komodo:security-gate`, and cross-plane convergence checks.

export type StackTier = "security" | "core" | "data" | "agent" | "media" | "app";
export type StackHost = "arm1-oci" | "bunchloch";
export type StackExposure = "private-pangolin" | "public-tunnel" | "internal-only";
export type StackAuthMode = "pangolin-sso" | "pocketid-oidc" | "mtls-only" | "public-anubis" | "internal";
export type BotShieldMode = "none" | "anubis-forwardauth" | "anubis-tarpit-iocaine";
export type SandboxRuntime = "runc" | "runsc";
export type EgressProfile = "direct" | "agent-egress-guard" | "gluetun" | "airgap-zone-b";
export type DockerApiProfile = "none" | "socket-proxy-readonly" | "socket-proxy-deploy";
export type MtlsProfile = "none" | "step-ca-internal";

export interface BonneagarSecretSpec {
  env: string;
  key?: string;
  folder?: string;
  example?: string;
}

export interface BonneagarSecurityProfile {
  bot_shield: BotShieldMode;
  sandbox_runtime: SandboxRuntime;
  egress: EgressProfile;
  docker_api: DockerApiProfile;
  mtls: MtlsProfile;
}

export interface BonneagarOidcSpec {
  pkce: "S256";
  callback_paths: string[];
  allowed_groups: string[];
}

export interface BonneagarStackManifest {
  name: string;
  display_name: string;
  description: string;
  primary_service: string;
  network: string;
  tier: StackTier;
  hosts: StackHost[];
  exposure: StackExposure;
  subdomain?: string;
  port?: number;
  scheme: "http" | "https";
  health_path?: string;
  auth: StackAuthMode;
  oidc?: BonneagarOidcSpec;
  noop_reason?: string;
  identity_scope: string;
  security_profile: BonneagarSecurityProfile;
  secrets: BonneagarSecretSpec[];
}

const VALID_TIERS = new Set<StackTier>(["security", "core", "data", "agent", "media", "app"]);
const VALID_HOSTS = new Set<StackHost>(["arm1-oci", "bunchloch"]);
const VALID_EXPOSURES = new Set<StackExposure>(["private-pangolin", "public-tunnel", "internal-only"]);
const TIER0_DEDICATED_IDENTITY_STACKS = new Set([
  "pangolin",
  "komodo",
  "pocket-id",
  "technitium",
  "step-ca",
  "anubis",
  "infisical",
]);

export function defaultIdentityScopeForStack(stackName: string, tier: StackTier): string {
  if (TIER0_DEDICATED_IDENTITY_STACKS.has(stackName)) {
    return `stack-${stackName}`;
  }
  return `tier-${tier}`;
}

/**
 * Parse and validate `x-bonneagar` from a parsed `compose.yaml` document.
 * Returns `null` if the stack has not opted into `x-bonneagar:` yet.
 */
export function parseStackManifest(
  stackName: string,
  composeDoc: Record<string, unknown>,
): BonneagarStackManifest | null {
  const raw = composeDoc["x-bonneagar"];
  if (!raw || typeof raw !== "object") return null;
  const cfg = raw as Record<string, unknown>;

  const services = (composeDoc.services && typeof composeDoc.services === "object")
    ? Object.keys(composeDoc.services as Record<string, unknown>)
    : [];
  const networks = (composeDoc.networks && typeof composeDoc.networks === "object")
    ? Object.keys(composeDoc.networks as Record<string, unknown>)
    : [];

  const tierRaw = String(cfg.tier ?? "app") as StackTier;
  if (!VALID_TIERS.has(tierRaw)) {
    throw new Error(`[${stackName}] x-bonneagar.tier invalid: ${tierRaw}`);
  }

  const hostsRaw = Array.isArray(cfg.hosts) ? cfg.hosts.map(String) : ["bunchloch"];
  const hosts: StackHost[] = [];
  for (const h of hostsRaw) {
    if (!VALID_HOSTS.has(h as StackHost)) {
      throw new Error(`[${stackName}] x-bonneagar.hosts contains invalid host: ${h}`);
    }
    hosts.push(h as StackHost);
  }

  const exposureRaw = String(cfg.exposure ?? "internal-only") as StackExposure;
  if (!VALID_EXPOSURES.has(exposureRaw)) {
    throw new Error(`[${stackName}] x-bonneagar.exposure invalid: ${exposureRaw}`);
  }

  const primaryService = String(
    cfg.primary_service ??
      (services.includes(stackName) ? stackName : services.find((s) => s !== "locket") ?? stackName),
  );
  const network = String(cfg.network ?? networks[0] ?? "default");
  const secRaw = (cfg.security_profile && typeof cfg.security_profile === "object")
    ? (cfg.security_profile as Record<string, unknown>)
    : {};

  const secretsList: BonneagarSecretSpec[] = [];
  if (Array.isArray(cfg.secrets)) {
    for (const item of cfg.secrets) {
      if (typeof item === "string") {
        secretsList.push({ env: item, key: item.toLowerCase(), folder: `/${stackName}` });
      } else if (item && typeof item === "object") {
        const s = item as Record<string, unknown>;
        const env = String(s.env ?? "");
        if (!env) continue;
        secretsList.push({
          env,
          key: String(s.key ?? env.toLowerCase()),
          folder: String(s.folder ?? `/${stackName}`),
          example: s.example !== undefined ? String(s.example) : undefined,
        });
      }
    }
  }

  let oidc: BonneagarOidcSpec | undefined;
  if (cfg.oidc && typeof cfg.oidc === "object") {
    const o = cfg.oidc as Record<string, unknown>;
    oidc = {
      pkce: "S256",
      callback_paths: Array.isArray(o.callback_paths) ? o.callback_paths.map(String) : ["/oauth2/callback"],
      allowed_groups: Array.isArray(o.allowed_groups) ? o.allowed_groups.map(String) : ["admin"],
    };
  }

  const subdomain = cfg.subdomain ? String(cfg.subdomain) : undefined;
  const port = cfg.port !== undefined ? Number(cfg.port) : undefined;
  if (exposureRaw === "private-pangolin" && (!subdomain || !port)) {
    throw new Error(`[${stackName}] private-pangolin exposure requires both subdomain and port in x-bonneagar`);
  }

  return {
    name: stackName,
    display_name: String(cfg.display_name ?? stackName),
    description: String(cfg.description ?? `Bonneagar hardened stack ${stackName}`),
    primary_service: primaryService,
    network,
    tier: tierRaw,
    hosts,
    exposure: exposureRaw,
    subdomain,
    port,
    scheme: cfg.scheme === "https" ? "https" : "http",
    health_path: cfg.health_path ? String(cfg.health_path) : undefined,
    auth: (cfg.auth as StackAuthMode | undefined) ?? (exposureRaw === "private-pangolin" ? "pangolin-sso" : "internal"),
    oidc,
    noop_reason: cfg.noop_reason ? String(cfg.noop_reason) : undefined,
    identity_scope: String(cfg.identity_scope ?? defaultIdentityScopeForStack(stackName, tierRaw)),
    security_profile: {
      bot_shield: (secRaw.bot_shield as BotShieldMode | undefined) ?? "none",
      sandbox_runtime: (secRaw.sandbox_runtime as SandboxRuntime | undefined) ?? "runc",
      egress: (secRaw.egress as EgressProfile | undefined) ?? "direct",
      docker_api: (secRaw.docker_api as DockerApiProfile | undefined) ?? "none",
      mtls: (secRaw.mtls as MtlsProfile | undefined) ?? "none",
    },
    secrets: secretsList,
  };
}
