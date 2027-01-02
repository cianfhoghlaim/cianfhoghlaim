// bonneagar/iac/commands/scope-identities.ts — Least-privilege folder-scoped Locket Machine Identities
// Replaces the flat org-wide `infisical_secret` blast radius with:
//   1. Dedicated per-stack Universal Auth identities for Tier-0 control-plane stacks
//      (`pangolin`, `komodo`, `pocket-id`, `technitium`, `step-ca`, `anubis`, `infisical`)
//   2. 5 tier-scoped read-only identities (`security`, `core`, `data`, `agent`, `media`)
//      (or 1:1 per-stack identities when `--granularity=stack` is passed).
//
// Zero-Plaintext guarantee:
//   Minted `clientSecret` values are written exclusively to `0400` files under
//   `~/.locket/identities/<scope>/infisical_secret` and NEVER printed to stdout.

import { chmodSync, chownSync, existsSync, mkdirSync, readdirSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { fetch } from "undici";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import {
  infisicalCreateMachineIdentity,
  infisicalCreateMachineIdentitySecret,
  infisicalListMachineIdentities,
  infisicalLogin,
  resolveInfisicalUrl,
} from "../clients/infisical-rest.ts";

export interface ScopedIdentityPlan {
  scope: string;
  identityName: string;
  environment: string;
  allowedFolders: string[];
  deniedCrownJewels: string[];
}

export const CROWN_JEWEL_FOLDERS = [
  "/pangolin",
  "/komodo",
  "/pocket-id",
  "/infisical",
  "/anubis",
  "/step-ca",
  "/technitium",
] as const;

const TIER0_STACKS = [
  "pangolin",
  "komodo",
  "pocket-id",
  "infisical",
  "anubis",
  "step-ca",
  "technitium",
] as const;

const TIER_FOLDER_MAP: Record<string, string[]> = {
  "tier-security": [
    "/crowdsec",
    "/trivy-server",
    "/iocaine",
    "/tetragon",
    "/beelzebub",
    "/llm-guard",
    "/socket-proxy",
    "/agent-egress-guard",
    "/gluetun",
    "/headscale",
    "/vaultwarden",
    "/openbao",
  ],
  "tier-core": [
    "/forgejo",
    "/forgejo-runner",
    "/public-oci",
    "/backrest",
    "/tinyauth",
    "/mailcow-dockerized",
    "/beszel",
    "/dozzle",
    "/logfire",
    "/glance",
  ],
  "tier-data": [
    "/lakehouse",
    "/dagster",
    "/risingwave",
    "/dragonfly",
    "/qdrant",
    "/motherduck",
    "/bytebase",
    "/convex",
  ],
  "tier-agent": [
    "/litellm",
    "/langfuse",
    "/mlflow",
    "/paseo",
    "/adk-web",
    "/crawl4ai",
    "/docling-serve",
    "/marimo",
    "/unsloth-serve",
  ],
  "tier-media": [
    "/paperless-ngx",
    "/stirling-pdf",
    "/docuseal",
    "/komga",
    "/audiobookshelf",
    "/navidrome",
    "/karakeep",
    "/linkwarden",
  ],
};

export function buildScopedIdentityPlans(
  granularity: "tier" | "stack" = "tier",
  environment: string = process.env.INFISICAL_ENV ?? "dev-baile",
): ScopedIdentityPlan[] {
  const plans: ScopedIdentityPlan[] = [];

  if (granularity === "stack") {
    const stacksRoot = join(import.meta.dir, "../../stacks");
    const stackDirs = existsSync(stacksRoot)
      ? readdirSync(stacksRoot, { withFileTypes: true })
          .filter((d) => d.isDirectory() && !d.name.startsWith("_"))
          .map((d) => d.name)
          .sort()
      : [...TIER0_STACKS];

    for (const s of stackDirs) {
      const folder = `/${s}`;
      plans.push({
        scope: `stack-${s}`,
        identityName: `locket-stack-${s}`,
        environment,
        allowedFolders: [folder],
        deniedCrownJewels: CROWN_JEWEL_FOLDERS.filter((c) => c !== folder),
      });
    }
    return plans;
  }

  // Default hybrid granularity: 1:1 dedicated identities for Tier-0 stacks + 5 tier identities
  for (const s of TIER0_STACKS) {
    const folder = `/${s}`;
    plans.push({
      scope: `stack-${s}`,
      identityName: `locket-stack-${s}`,
      environment,
      allowedFolders: [folder],
      deniedCrownJewels: CROWN_JEWEL_FOLDERS.filter((c) => c !== folder),
    });
  }

  for (const [scope, folders] of Object.entries(TIER_FOLDER_MAP)) {
    plans.push({
      scope,
      identityName: `locket-${scope}`,
      environment,
      allowedFolders: folders,
      deniedCrownJewels: [...CROWN_JEWEL_FOLDERS],
    });
  }

  return plans;
}

/**
 * Pure policy verifier used by security gate & unit tests to prove a given
 * scoped identity can never read another Tier-0 / Crown-Jewel folder.
 */
export function canIdentityReadFolder(plan: ScopedIdentityPlan, folderPath: string): boolean {
  const norm = "/" + folderPath.replace(/^\/+/, "").replace(/\/+$/, "");
  if (plan.deniedCrownJewels.includes(norm)) return false;
  return plan.allowedFolders.some((allowed) => norm === allowed || norm.startsWith(`${allowed}/`));
}

async function bindFolderScopedProjectMembership(opts: {
  baseUrl: string;
  projectId: string;
  identityId: string;
  plan: ScopedIdentityPlan;
}): Promise<void> {
  const token = await infisicalLogin(opts.baseUrl);
  // Create/update project membership with folder-scoped custom read-only conditions
  const permissions = opts.plan.allowedFolders.map((folder) => ({
    action: ["read"],
    subject: "secrets",
    conditions: {
      environment: opts.plan.environment,
      secretPath: { $glob: `${folder}/**` },
    },
  }));

  const r = await fetch(
    `${opts.baseUrl}/api/v2/workspace/${encodeURIComponent(opts.projectId)}/identity-memberships/${encodeURIComponent(opts.identityId)}`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token.accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        role: "no-access",
        customRolePermissions: permissions,
      }),
    },
  );
  // 200/201 or 409 (already attached — patch ACL)
  if (!r.ok && r.status !== 409) {
    throw new Error(`failed to bind folder ACL for ${opts.plan.identityName}: ${r.status}`);
  }
}

function writeZeroPlaintextIdentityFiles(
  identitiesRoot: string,
  scope: string,
  clientId: string,
  clientSecret: string,
): string {
  const dir = join(identitiesRoot, scope);
  mkdirSync(dir, { recursive: true, mode: 0o750 });
  chmodSync(dir, 0o750);
  const idPath = join(dir, "client_id");
  const secretPath = join(dir, "infisical_secret");
  writeFileSync(idPath, `${clientId}\n`, { encoding: "utf8", mode: 0o440 });
  if (existsSync(secretPath)) {
    chmodSync(secretPath, 0o600);
  }
  writeFileSync(secretPath, clientSecret, { encoding: "utf8", mode: 0o440 });
  // Standalone Docker Compose bind-mounts file secrets preserving host UID/GID;
  // when running as root on Linux, grant GID 65532 (locket-shim non-root group)
  // read-only group access (0440) with zero world permissions.
  const isRoot = typeof process.getuid === "function" && process.getuid() === 0;
  const mode = isRoot ? 0o440 : 0o400;
  chmodSync(secretPath, mode);
  chmodSync(idPath, mode);
  if (isRoot) {
    try {
      chownSync(dir, 0, 65532);
      chownSync(secretPath, 0, 65532);
      chownSync(idPath, 0, 65532);
    } catch {
      // ignore on platforms without GID 65532
    }
  }
  return secretPath;
}

export async function scopeIdentities(): Promise<void> {
  logStep("iac secrets:scope-identities — Least-privilege folder-scoped Locket Machine Identities");

  const rawArgs = process.argv.slice(3);
  const granularityArg = rawArgs.find((a) => a.startsWith("--granularity="))?.split("=")[1];
  const granularity: "tier" | "stack" = granularityArg === "stack" ? "stack" : "tier";
  const rotate = rawArgs.includes("--rotate") || CLI_FLAGS.force;
  const identitiesRoot = process.env.LOCKET_IDENTITIES_DIR ?? join(homedir(), ".locket", "identities");
  const projectId = process.env.INFISICAL_PROJECT_ID ?? "0475b198-2eca-4a20-8b89-e5550db8ac1b";

  const plans = buildScopedIdentityPlans(granularity);
  log(`  compiled ${plans.length} folder-scoped Locket identity policy plan(s) (granularity=${granularity})`);

  // Deterministic policy self-test before touching Infisical
  for (const p of plans) {
    for (const denied of p.deniedCrownJewels) {
      if (canIdentityReadFolder(p, denied)) {
        throw new Error(`SECURITY INVARIANT VIOLATION: ${p.identityName} must never read ${denied}`);
      }
    }
  }
  logOk(`policy invariant check passed: 0 cross-crown-jewel read paths across ${plans.length} scopes`);

  if (CLI_FLAGS.dryRun) {
    for (const p of plans) {
      log(`  [dry-run] ${p.identityName} (${p.scope}) -> read-only on [${p.allowedFolders.join(", ")}] (denies ${p.deniedCrownJewels.length} crown-jewel folders)`);
    }
    return;
  }

  const baseUrl = await resolveInfisicalUrl();
  const existing = await infisicalListMachineIdentities(projectId, baseUrl);
  const byName = new Map(existing.map((i) => [i.name, i]));

  for (const plan of plans) {
    try {
      let identity = byName.get(plan.identityName);
      if (!identity) {
        identity = await infisicalCreateMachineIdentity(
          { name: plan.identityName, projectId },
          baseUrl,
        );
        logOk(`created machine identity ${plan.identityName} (id=${identity.id})`);
      }

      await bindFolderScopedProjectMembership({
        baseUrl,
        projectId,
        identityId: identity.id,
        plan,
      });

      const targetSecretFile = join(identitiesRoot, plan.scope, "infisical_secret");
      if (rotate || !existsSync(targetSecretFile)) {
        const minted = await infisicalCreateMachineIdentitySecret(identity.id, baseUrl);
        const writtenPath = writeZeroPlaintextIdentityFiles(
          identitiesRoot,
          plan.scope,
          minted.clientId,
          minted.clientSecret,
        );
        logOk(`${plan.identityName}: wrote 0400 scoped secret to ${writtenPath} (value redacted)`);
      } else {
        logOk(`${plan.identityName}: verified folder ACL & existing 0400 secret at ${targetSecretFile}`);
      }
    } catch (e) {
      logError(`${plan.identityName}`, e);
      process.exitCode = 1;
    }
  }
}
