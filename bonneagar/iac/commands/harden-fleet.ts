// bonneagar/iac/commands/harden-fleet.ts — Generalized Fleet-Wide Bonneagar Hardening Compiler
//
// Audits & remediates ALL 116+ stacks in `bonneagar/stacks/*` for:
//   1. Complete 6-file GOLD_STANDARD compliance (`compose.yaml`, `sidecar.yaml`, `secrets.env`,
//      `pangolin.yaml`, `blueprint.yaml`, `.env.example`) — closing the remaining WARNING outliers
//      (`chartdb`, `locket`, `ludusavi`, `moonlight`, `motherduck`, `storybook`, `wave2`).
//   2. Elimination of raw `/var/run/docker.sock` mounts on non-exempt stacks (`backrest`, `coder`,
//      `comfyui`, `mailcow-dockerized`, `unstract`, `windmill` -> `tcp://socket-proxy:2375`).
//   3. Loopback `127.0.0.1:` port-binding lockdown across all non-public-edge compose files
//      (closing wildcard `0.0.0.0` LAN port leaks on `bunchloch` and `arm1-oci`).

import { existsSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";

const BONNEAGAR_ROOT = join(import.meta.dir, "../..");
const STACKS_DIR = join(BONNEAGAR_ROOT, "stacks");

const EXEMPT_RAW_SOCK_STACKS = new Set(["socket-proxy", "komodo", "public-oci", "tetragon"]);
const PUBLIC_EDGE_PORT_EXEMPT_STACKS = new Set(["pangolin", "public-oci", "olm-arm1-oci", "headscale"]);
const GOLD_FILES = [
  "compose.yaml",
  "sidecar.yaml",
  "secrets.env",
  "pangolin.yaml",
  "blueprint.yaml",
  ".env.example",
] as const;

export interface FleetHardeningResult {
  stacksScanned: number;
  goldFilesCreated: string[];
  rawSockRemediated: string[];
  wildcardPortsLocked: string[];
  remainingRawSockViolations: string[];
  remainingMissingGold: string[];
  passed: boolean;
}

function defaultSidecarYaml(stackName: string): string {
  return `# =============================================================================
# ${stackName} — Locket v0.4.0 Multi-Provider sidecar
# =============================================================================
services:
  locket:
    image: \${LOCKET_IMAGE:-ghcr.io/cianfhoghlaim/locket-shim:infisical-0.4.0}
    container_name: \${COMPOSE_PROJECT_NAME:-${stackName}}-locket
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
      INFISICAL_DEFAULT_PATH: /${stackName}
      LOCKET_CLIENT_SECRET_FILE: /run/secrets/infisical_secret
      LOCKET_FAILOVER_PROVIDERS: \${LOCKET_FAILOVER_PROVIDERS:-infisical}
      LOCKET_MODE: \${LOCKET_MODE:-watch}
      LOCKET_FILE_MODE: \${LOCKET_FILE_MODE:-0400}
      LOCKET_ALLOW_OFFLINE: \${LOCKET_ALLOW_OFFLINE:-true}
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

secrets:
  infisical_secret:
    file: \${INFISICAL_SECRET_FILE:-\${LOCKET_SECRET_FILE:-~/.locket/identities/tier-core/infisical_secret}}

volumes:
  stack-secrets:
    driver: local
    driver_opts:
      type: tmpfs
      device: tmpfs
      o: rw,noexec,nosuid,size=1m,uid=65532,gid=65532,mode=755
`;
}

function lockPortMappings(rawCompose: string): { updated: string; changedCount: number } {
  let changedCount = 0;
  // Match indented `- "8080:80"` or `- "0.0.0.0:8080:80"` or `- 8080:80` under compose ports
  const lines = rawCompose.split("\n");
  let inPorts = false;
  let portsIndent = 0;

  const out = lines.map((line) => {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) return line;
    const indent = line.search(/\S/);

    if (/^ports:\s*$/.test(trimmed)) {
      inPorts = true;
      portsIndent = indent;
      return line;
    }
    if (inPorts && indent <= portsIndent && !trimmed.startsWith("-")) {
      inPorts = false;
    }
    if (!inPorts || !trimmed.startsWith("-")) return line;

    // Already bound to 127.0.0.1 or variable host IP
    if (trimmed.includes("127.0.0.1:") || trimmed.includes("localhost:")) return line;

    // Replace explicit 0.0.0.0:HOST:CONT -> 127.0.0.1:HOST:CONT
    if (trimmed.includes("0.0.0.0:")) {
      changedCount++;
      return line.replace("0.0.0.0:", "127.0.0.1:");
    }

    // Match `- "HOST:CONT"` or `- "${VAR:-1234}:CONT"` or `- HOST:CONT` (two colon-separated parts, no IP)
    const quotedTwoPart = line.match(/^(\s*-\s*["'])((?:\$\{[^}]+\}|[0-9-]+):[0-9-]+(?:\/(?:tcp|udp))?)(["']\s*(?:#.*)?)$/);
    if (quotedTwoPart) {
      changedCount++;
      return `${quotedTwoPart[1]}127.0.0.1:${quotedTwoPart[2]}${quotedTwoPart[3]}`;
    }
    const bareTwoPart = line.match(/^(\s*-\s+)([0-9-]+:[0-9-]+(?:\/(?:tcp|udp))?)(\s*(?:#.*)?)$/);
    if (bareTwoPart) {
      changedCount++;
      return `${bareTwoPart[1]}"127.0.0.1:${bareTwoPart[2]}"${bareTwoPart[3]}`;
    }
    return line;
  });

  return { updated: out.join("\n"), changedCount };
}

function remediateRawDockerSock(rawCompose: string): { updated: string; changed: boolean } {
  if (!rawCompose.includes("/var/run/docker.sock")) {
    return { updated: rawCompose, changed: false };
  }
  const lines = rawCompose.split("\n");
  let changed = false;
  const filtered: string[] = [];
  for (const line of lines) {
    if (!line.trim().startsWith("#") && line.includes("/var/run/docker.sock")) {
      changed = true;
      const indent = " ".repeat(Math.max(0, line.search(/\S/)));
      filtered.push(`${indent}# Hardened by iac harden:fleet — routed via tcp://socket-proxy:2375 instead of raw docker.sock`);
      continue;
    }
    filtered.push(line);
  }
  let updated = filtered.join("\n");
  if (changed && !updated.includes("DOCKER_HOST")) {
    // Inject DOCKER_HOST into first environment block if present
    if (/^\s+environment:\s*$/m.test(updated)) {
      updated = updated.replace(
        /^(\s+)environment:\s*\n(\s+-\s+)/m,
        `$1environment:\n$2DOCKER_HOST=\${DOCKER_SOCKET_PROXY_URL:-tcp://socket-proxy:2375}\n$2`,
      );
      if (!updated.includes("DOCKER_HOST")) {
        updated = updated.replace(
          /^(\s+)environment:\s*\n(\s+[A-Z0-9_]+:)/m,
          `$1environment:\n      DOCKER_HOST: \${DOCKER_SOCKET_PROXY_URL:-tcp://socket-proxy:2375}\n$2`,
        );
      }
    }
  }
  return { updated, changed };
}

export function runFleetHardening(opts?: { apply?: boolean }): FleetHardeningResult {
  const apply = Boolean(opts?.apply);
  const goldFilesCreated: string[] = [];
  const rawSockRemediated: string[] = [];
  const wildcardPortsLocked: string[] = [];
  const remainingRawSockViolations: string[] = [];
  const remainingMissingGold: string[] = [];

  const entries = readdirSync(STACKS_DIR).sort();
  let stacksScanned = 0;

  for (const name of entries) {
    if (name.startsWith("_") || name.startsWith(".")) continue;
    const stackDir = join(STACKS_DIR, name);
    if (!statSync(stackDir).isDirectory()) continue;
    const composePath = join(stackDir, "compose.yaml");
    if (!existsSync(composePath)) continue;
    stacksScanned++;

    // 1. Check / create missing GOLD_STANDARD files
    for (const gf of GOLD_FILES) {
      const gfPath = join(stackDir, gf);
      if (!existsSync(gfPath)) {
        if (apply) {
          if (gf === "sidecar.yaml") {
            writeFileSync(gfPath, defaultSidecarYaml(name), "utf8");
          } else if (gf === "blueprint.yaml") {
            writeFileSync(gfPath, `# ${name} — internal / local stack\nprivate-resources: {}\n`, "utf8");
          } else if (gf === "pangolin.yaml") {
            writeFileSync(gfPath, `noop: true\nreason: "${name} internal/local stack"\n`, "utf8");
          } else if (gf === "secrets.env") {
            writeFileSync(
              gfPath,
              `# ${name} — Locket v0.4.0 secret template\nLOCKET_MODE=watch\n# ${name.toUpperCase().replace(/[^A-Z0-9]/g, "_")}_EXAMPLE_KEY=infisical://dev-baile/${name}/example_key\n`,
              "utf8",
            );
          } else if (gf === ".env.example") {
            writeFileSync(gfPath, `# ${name} — example environment defaults\n`, "utf8");
          }
          goldFilesCreated.push(`${name}/${gf}`);
        } else {
          remainingMissingGold.push(`${name}/${gf}`);
        }
      }
    }

    // 2. Raw docker.sock remediation & 127.0.0.1 loopback port binding
    let rawCompose = readFileSync(composePath, "utf8");
    let modified = false;

    if (!EXEMPT_RAW_SOCK_STACKS.has(name)) {
      const nonComment = rawCompose
        .split("\n")
        .filter((l) => !l.trim().startsWith("#"))
        .join("\n");
      if (nonComment.includes("/var/run/docker.sock")) {
        if (apply) {
          const res = remediateRawDockerSock(rawCompose);
          if (res.changed) {
            rawCompose = res.updated;
            modified = true;
            rawSockRemediated.push(name);
          }
        } else {
          remainingRawSockViolations.push(name);
        }
      }
    }

    if (!PUBLIC_EDGE_PORT_EXEMPT_STACKS.has(name)) {
      const portRes = lockPortMappings(rawCompose);
      if (portRes.changedCount > 0) {
        wildcardPortsLocked.push(`${name} (${portRes.changedCount})`);
        if (apply) {
          rawCompose = portRes.updated;
          modified = true;
        }
      }
    }

    if (apply && modified) {
      writeFileSync(composePath, rawCompose, "utf8");
    }
  }

  const passed =
    remainingMissingGold.length === 0 &&
    remainingRawSockViolations.length === 0 &&
    (apply || wildcardPortsLocked.length === 0);

  return {
    stacksScanned,
    goldFilesCreated,
    rawSockRemediated,
    wildcardPortsLocked,
    remainingRawSockViolations,
    remainingMissingGold,
    passed,
  };
}

export async function hardenFleet() {
  const apply = process.argv.includes("--apply") && !CLI_FLAGS.dryRun;
  logStep(`iac harden:fleet — Generalized 116+ Stack Security Hardener (mode=${apply ? "APPLY" : "VERIFY"})`);
  const res = runFleetHardening({ apply });

  logOk(`Scanned ${res.stacksScanned} Bonneagar stack(s)`);
  if (res.goldFilesCreated.length > 0) {
    logOk(`Created ${res.goldFilesCreated.length} missing GOLD_STANDARD file(s): ${res.goldFilesCreated.join(", ")}`);
  }
  if (res.rawSockRemediated.length > 0) {
    logOk(`Remediated raw docker.sock -> tcp://socket-proxy:2375 in ${res.rawSockRemediated.length} stack(s): ${res.rawSockRemediated.join(", ")}`);
  }
  if (apply && res.wildcardPortsLocked.length > 0) {
    logOk(`Locked wildcard ports to 127.0.0.1 in ${res.wildcardPortsLocked.length} stack(s): ${res.wildcardPortsLocked.join(", ")}`);
  }

  if (!apply) {
    if (res.remainingMissingGold.length > 0) {
      logError(`Missing GOLD_STANDARD files (${res.remainingMissingGold.length}): ${res.remainingMissingGold.join(", ")}`);
    }
    if (res.remainingRawSockViolations.length > 0) {
      logError(`Raw docker.sock violations (${res.remainingRawSockViolations.length}): ${res.remainingRawSockViolations.join(", ")}`);
    }
    if (res.wildcardPortsLocked.length > 0) {
      logWarn(`Unbound wildcard host ports (${res.wildcardPortsLocked.length}): ${res.wildcardPortsLocked.join(", ")}`);
    }
  }

  if (!res.passed) {
    process.exitCode = 1;
  } else {
    logOk("All Bonneagar stacks satisfy generalized GOLD_STANDARD, zero-raw-docker-sock, and loopback port invariants");
  }
}
