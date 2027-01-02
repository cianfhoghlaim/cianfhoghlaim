// bonneagar/iac/commands/stack-adopt.ts — Single-manifest stack compiler & GOLD_STANDARD verifier
// Compiles or audits the 6 GOLD_STANDARD stack files + Komodo per-host stack TOMLs
// from the declarative `x-bonneagar:` block in `bonneagar/stacks/<name>/compose.yaml`.
//
// Usage:
//   bun run iac/cli.ts stack:adopt --stack=anubis          # compile/update downstream files
//   bun run iac/cli.ts stack:adopt --all --check           # audit all stacks (exit 1 on drift)

import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import YAML from "yaml";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import {
  parseStackManifest,
  type BonneagarStackManifest,
  type StackHost,
} from "../schemas/stack-manifest.ts";

const BONNEAGAR_ROOT = join(import.meta.dir, "../..");
const STACKS_ROOT = join(BONNEAGAR_ROOT, "stacks");
const KOMODO_STACKS_ROOT = join(BONNEAGAR_ROOT, "komodo", "stacks");

const REQUIRED_GOLD_FILES = [
  "compose.yaml",
  "sidecar.yaml",
  "secrets.env",
  "pangolin.yaml",
  "blueprint.yaml",
  ".env.example",
] as const;

const KNOWN_LEGACY_EXEMPTIONS = new Set([
  "_archived",
  "_shared",
  "browser",
  "ludusavi",
  "moonlight",
  "storybook",
  "pulumi",
]);

export function renderSecretsEnv(m: BonneagarStackManifest): string {
  const lines = [
    `# ${m.name} — Locket v0.4.0 secret template (resolved zero-plaintext at runtime)`,
  ];
  if (m.secrets.length === 0) {
    lines.push(
      `# Internal/stateless stack placeholder ref (keeps Locket tmpfs probe non-empty)`,
      `STACK_LOCKET_SENTINEL=infisical://dev-baile/${m.name}/locket_sentinel`,
    );
  } else {
    for (const s of m.secrets) {
      const folder = (s.folder ?? `/${m.name}`).replace(/^\/+/, "");
      const key = s.key ?? s.env.toLowerCase();
      lines.push(`${s.env}=infisical://dev-baile/${folder}/${key}`);
    }
  }
  return lines.join("\n") + "\n";
}

export function renderEnvExample(m: BonneagarStackManifest): string {
  const lines = [
    `# ${m.name} — Example non-secret environment overrides`,
    `COMPOSE_PROJECT_NAME=${m.name}`,
  ];
  if (m.port) {
    lines.push(`${m.name.replace(/-/g, "_").toUpperCase()}_PORT=${m.port}`);
  }
  if (m.security_profile.sandbox_runtime === "runsc") {
    lines.push(`OCI_SANDBOX_RUNTIME=runc`);
  }
  for (const s of m.secrets) {
    lines.push(`# Hydrated via Locket v0.4.0 (/run/secrets/locket/secrets.env): ${s.env}=${s.example ?? "<from-infisical>"}`);
  }
  return lines.join("\n") + "\n";
}

export function renderSidecarYaml(m: BonneagarStackManifest): string {
  const scopedSecretDefault = `~/.locket/identities/${m.identity_scope}/infisical_secret`;
  return `# =============================================================================
# ${m.name} — Locket v0.4.0 Multi-Provider sidecar (scope: ${m.identity_scope})
# =============================================================================
services:
  locket:
    image: \${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.4.0}
    container_name: \${COMPOSE_PROJECT_NAME:-${m.name}}-locket
    restart: unless-stopped
    user: "65532:65532"
    read_only: true
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    secrets:
      - infisical_secret
    environment:
      LOCKET_FALLBACK_FILE: /run/secrets/locket/env-fallback.env
      INFISICAL_URL: \${INFISICAL_URL:-https://infisical.cianfhoghlaim.ie}
      INFISICAL_CLIENT_ID: \${INFISICAL_CLIENT_ID:-}
      INFISICAL_DEFAULT_PROJECT_ID: \${INFISICAL_PROJECT_ID:-0475b198-2eca-4a20-8b89-e5550db8ac1b}
      INFISICAL_DEFAULT_ENVIRONMENT: \${INFISICAL_ENV:-dev-baile}
      INFISICAL_DEFAULT_PATH: /${m.name}
      LOCKET_CLIENT_SECRET_FILE: /run/secrets/infisical_secret
      LOCKET_FAILOVER_PROVIDERS: \${LOCKET_FAILOVER_PROVIDERS:-infisical}
      LOCKET_MODE: \${LOCKET_MODE:-watch}
      LOCKET_FILE_MODE: \${LOCKET_FILE_MODE:-0400}
      LOCKET_ALLOW_OFFLINE: \${LOCKET_ALLOW_OFFLINE:-false}
    command:
      - "--mode=\${LOCKET_MODE:-watch}"
    volumes:
      - ./secrets.env:/templates/secrets.env:ro
      - \${INFISICAL_FALLBACK_FILE:-/dev/null}:/run/secrets/locket/env-fallback.env:ro
      - stack-secrets:/run/secrets/locket
    extra_hosts:
      - "host.docker.internal:host-gateway"
    healthcheck:
      test: ["CMD-SHELL", "test -s /run/secrets/locket/secrets.env"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 5s
    networks:
      - ${m.network}

  ${m.primary_service}:
    depends_on:
      locket:
        condition: service_healthy
    volumes:
      - stack-secrets:/run/secrets/locket:ro

secrets:
  infisical_secret:
    file: \${INFISICAL_SECRET_FILE:-\${LOCKET_SECRET_FILE:-${scopedSecretDefault}}}

volumes:
  stack-secrets:
    driver: local
    driver_opts:
      type: tmpfs
      device: tmpfs
      o: rw,noexec,nosuid,size=1m,uid=65532,gid=65532,mode=755
`;
}

export function renderPangolinYaml(m: BonneagarStackManifest): string {
  if (m.exposure !== "private-pangolin" || !m.subdomain || !m.port) {
    const reason = m.noop_reason ?? `${m.exposure} (${m.description})`;
    return `pangolin:
  private-resources: {}
  noop: true
  noop-reason: ${JSON.stringify(reason)}
`;
  }
  const fqdn = `${m.subdomain}.cianfhoghlaim.ie`;
  return `services:
  ${m.primary_service}:
    labels:
      - "pangolin.private-resources.${m.name}.name=${m.display_name}"
      - "pangolin.private-resources.${m.name}.mode=http"
      - "pangolin.private-resources.${m.name}.full-domain=${fqdn}"
      - "pangolin.private-resources.${m.name}.destination-port=${m.port}"
      - "pangolin.private-resources.${m.name}.protocol=${m.scheme}"
      - "pangolin.private-resources.${m.name}.roles[0]=Admin"
`;
}

export function renderBlueprintYaml(m: BonneagarStackManifest): string {
  if (m.exposure !== "private-pangolin" || !m.subdomain || !m.port) {
    const reason = m.noop_reason ?? `${m.exposure} (${m.description})`;
    return `pangolin:
  private-resources: {}
  noop: true
  noop-reason: ${JSON.stringify(reason)}
`;
  }
  const fqdn = `${m.subdomain}.cianfhoghlaim.ie`;
  const sslLine = m.scheme === "https" ? "    ssl: true\n" : "    ssl: false\n";
  return `private-resources:
  ${m.name}:
    name: ${JSON.stringify(m.display_name)}
    mode: http
    scheme: ${m.scheme}
${sslLine}    destination: host.docker.internal
    destination-port: ${m.port}
    full-domain: ${JSON.stringify(fqdn)}
    enabled: true
    users:
      - "\${ADMIN_EMAIL:-admin@example.com}"
    roles: []
    machines: []
    sites:
      - \${PANGOLIN_SITE_NICE_ID:-your-site-nice-id}
`;
}

export function renderKomodoStackToml(m: BonneagarStackManifest, host: StackHost): string {
  const stackTomlName = `${m.name}-${host}`;
  return `# =============================================================================
# ${stackTomlName.toUpperCase()} — declarative Komodo stack (compiled by stack:adopt)
# =============================================================================
# Source: bonneagar/stacks/${m.name}/compose.yaml (x-bonneagar manifest)
# Tier: ${m.tier} | Identity scope: ${m.identity_scope} | Exposure: ${m.exposure}
# =============================================================================

[[stack]]
name = ${JSON.stringify(stackTomlName)}
description = ${JSON.stringify(`${m.display_name} (${m.description}) on ${host}`)}
tags = [
  ${JSON.stringify(`host:${host}`)},
  ${JSON.stringify(`tier:${m.tier}`)},
  ${JSON.stringify(`scope:${m.identity_scope}`)},
  ${JSON.stringify(`stack:${m.name}`)},
]

[stack.config]
server_id = ${JSON.stringify(host)}
project_name = ${JSON.stringify(m.name)}
repo = "cianfhoghlaim/cianfhoghlaim"
branch = "main"
run_directory = ${JSON.stringify(`bonneagar/stacks/${m.name}`)}
file_paths = [
  "compose.yaml",
  "sidecar.yaml",
]
poll_for_updates = false
auto_update = false
`;
}

export async function stackAdopt(): Promise<void> {
  logStep("iac stack:adopt — Single-manifest GOLD_STANDARD & Komodo compiler");

  const rawArgs = process.argv.slice(3);
  const checkOnly = rawArgs.includes("--check") || CLI_FLAGS.dryRun;
  const strictLegacy = rawArgs.includes("--strict-legacy");
  const adoptAll = rawArgs.includes("--all") || !CLI_FLAGS.stack;
  const positionalStack = rawArgs.find((a) => !a.startsWith("--"));
  const targetStack = CLI_FLAGS.stack ?? positionalStack;

  const entries = readdirSync(STACKS_ROOT, { withFileTypes: true })
    .filter((d) => d.isDirectory() && !KNOWN_LEGACY_EXEMPTIONS.has(d.name))
    .map((d) => d.name)
    .sort();

  const selected = targetStack && !rawArgs.includes("--all")
    ? entries.filter((n) => n === targetStack)
    : entries;

  if (targetStack && selected.length === 0) {
    logError(`stack not found under bonneagar/stacks/: ${targetStack}`);
    process.exit(1);
  }

  mkdirSync(KOMODO_STACKS_ROOT, { recursive: true });

  let manifestCount = 0;
  let goldVerified = 0;
  let filesWritten = 0;
  let driftCount = 0;
  let legacyWarnCount = 0;

  for (const name of selected) {
    const dir = join(STACKS_ROOT, name);
    const composePath = join(dir, "compose.yaml");
    if (!existsSync(composePath)) {
      if (strictLegacy || targetStack === name) {
        logWarn(`${name}: missing compose.yaml`);
        driftCount++;
      } else {
        legacyWarnCount++;
      }
      continue;
    }

    let doc: Record<string, unknown> = {};
    try {
      doc = (YAML.parse(readFileSync(composePath, "utf8")) as Record<string, unknown>) ?? {};
    } catch (e) {
      logError(`${name}: YAML parse error in compose.yaml`, e);
      driftCount++;
      continue;
    }

    const manifest = parseStackManifest(name, doc);
    if (manifest) {
      manifestCount++;
      const targets: Array<{ path: string; content: string; overwriteIfMissingOnly?: boolean }> = [
        { path: join(dir, "sidecar.yaml"), content: renderSidecarYaml(manifest), overwriteIfMissingOnly: true },
        { path: join(dir, "secrets.env"), content: renderSecretsEnv(manifest), overwriteIfMissingOnly: true },
        { path: join(dir, "pangolin.yaml"), content: renderPangolinYaml(manifest) },
        { path: join(dir, "blueprint.yaml"), content: renderBlueprintYaml(manifest) },
        { path: join(dir, ".env.example"), content: renderEnvExample(manifest), overwriteIfMissingOnly: true },
      ];
      for (const host of manifest.hosts) {
        targets.push({
          path: join(KOMODO_STACKS_ROOT, `${manifest.name}-${host}.toml`),
          content: renderKomodoStackToml(manifest, host),
        });
      }

      for (const t of targets) {
        const exists = existsSync(t.path);
        if (!exists) {
          if (checkOnly) {
            logWarn(`${name}: missing compiled artifact ${t.path}`);
            driftCount++;
          } else {
            writeFileSync(t.path, t.content, "utf8");
            filesWritten++;
          }
        } else if (!t.overwriteIfMissingOnly && !checkOnly && targetStack === name) {
          const cur = readFileSync(t.path, "utf8");
          if (cur !== t.content) {
            writeFileSync(t.path, t.content, "utf8");
            filesWritten++;
          }
        }
      }
    }

    // Verify the 6-file GOLD_STANDARD contract (fail on x-bonneagar stacks, target stack, or --strict-legacy)
    const missing = REQUIRED_GOLD_FILES.filter((f) => !existsSync(join(dir, f)));
    if (missing.length > 0) {
      if (manifest || strictLegacy || targetStack === name) {
        logWarn(`${name}: missing GOLD_STANDARD file(s): ${missing.join(", ")}`);
        driftCount++;
      } else {
        legacyWarnCount++;
      }
    } else {
      goldVerified++;
    }
  }

  logOk(
    `audited ${selected.length} stack(s): ${goldVerified} GOLD_STANDARD-complete, ${manifestCount} with x-bonneagar manifest, ${filesWritten} file(s) compiled (${legacyWarnCount} legacy non-manifest dir(s) noted)`,
  );

  if (driftCount > 0 && (checkOnly || adoptAll)) {
    logError(`stack:adopt detected ${driftCount} drift/missing-artifact issue(s)`);
    process.exitCode = 1;
  }
}
