// bonneagar/iac/commands/gitops-verify.ts — Komodo v2.4+ & Pangolin GitOps Ethos Verifier
// Also exports `komodoSync()` and `komodoDeployStack()` backed by official `komodo_client@2.4.0`.

import { existsSync, readdirSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join, resolve } from "node:path";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import { KomodoClient } from "../clients/komodo-client.ts";
import { PangolinClient } from "../clients/pangolin-client.ts";
import { CONFIG } from "../config.ts";

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const RESOURCE_SYNCS_DIR = join(REPO_ROOT, "bonneagar", "komodo", "resource-syncs");
const BLUEPRINT_PATH = join(REPO_ROOT, "bonneagar", "pangolin", "private-resources.blueprint.yaml");

function hasKomodoCreds(): boolean {
  return Boolean(
    process.env.KOMODO_SIGNING_PRIVATE_KEY ||
      (process.env.KOMODO_API_KEY && process.env.KOMODO_API_SECRET) ||
      CONFIG.komodoJwt,
  );
}

export async function komodoSync() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  const targetSync = process.argv.find((a) => a.startsWith("--sync="))?.slice(7) ?? "arm1-oci";
  logStep(`komodo:sync (sdk=komodo_client@2.4.0, target=${targetSync}, dryRun=${dryRun})`);

  if (dryRun || !hasKomodoCreds()) {
    logWarn(
      dryRun
        ? `DRY-RUN: would execute RunSync('${targetSync}') against ${CONFIG.komodoUrl}`
        : `KOMODO_API_KEY/KOMODO_API_SECRET (or KOMODO_SIGNING_PRIVATE_KEY) unset — skipping live RunSync`,
    );
    return { status: "skipped", targetSync, dryRun };
  }

  const kc = new KomodoClient();
  log(`  Auth mode: ${kc.authMode} (post-quantum ready: ${KomodoClient.postQuantumReady()})`);
  const res = await kc.runSync(targetSync);
  logOk(`RunSync('${targetSync}') triggered: ${JSON.stringify(res)}`);
  return res;
}

export async function komodoRunProcedure() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  const procedure = process.argv.find((a) => a.startsWith("--procedure="))?.slice(12);
  if (!procedure) {
    throw new Error("Usage: bun run iac/cli.ts komodo:run-procedure --procedure=<name>");
  }
  logStep(`komodo:run-procedure (procedure=${procedure}, dryRun=${dryRun})`);
  if (dryRun || !hasKomodoCreds()) {
    logWarn(`DRY-RUN / no Komodo credentials: would call RunProcedure(${procedure})`);
    return { status: "skipped", procedure, dryRun };
  }
  const kc = new KomodoClient();
  const res = await kc.runProcedure(procedure);
  logOk(`RunProcedure('${procedure}') queued via ${kc.authMode}`);
  return res;
}

export async function komodoDeployStack() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  const stack =
    CLI_FLAGS.stack ??
    process.argv.find((a) => a.startsWith("--stack="))?.slice(8) ??
    process.argv[3];
  const server = process.argv.find((a) => a.startsWith("--server="))?.slice(9) ?? "arm1-oci";

  if (!stack || stack.startsWith("--")) {
    throw new Error("Usage: bun run iac:komodo:deploy-stack --stack=<name> [--server=arm1-oci]");
  }
  logStep(`komodo:deploy-stack (stack=${stack}, server=${server}, dryRun=${dryRun})`);

  if (dryRun || !hasKomodoCreds()) {
    logWarn(`DRY-RUN / no Komodo credentials: would call DeployStack(${stack}, ${server})`);
    return { status: "skipped", stack, server, dryRun };
  }

  const kc = new KomodoClient();
  const res = await kc.deployStack(stack, server);
  logOk(`DeployStack('${stack}', '${server}') queued via ${kc.authMode}`);
  return res;
}

export async function gitopsVerify() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  logStep(`gitops:verify — verifying Komodo v2.4+ & Pangolin GitOps ethos (dryRun=${dryRun})`);

  let failures = 0;

  // 1. Verify all Komodo ResourceSync TOMLs enforce managed=true and delete=false
  //    AND lint all Komodo stack TOMLs for v2.4.0 [*.config.environment] map errors.
  const KOMODO_STACKS_DIR = join(REPO_ROOT, "bonneagar", "komodo", "stacks");
  if (existsSync(KOMODO_STACKS_DIR)) {
    const stackTomls = readdirSync(KOMODO_STACKS_DIR).filter((f) => f.endsWith(".toml"));
    let mapEnvErrors = 0;
    for (const file of stackTomls) {
      const content = readFileSync(join(KOMODO_STACKS_DIR, file), "utf8");
      if (/^\[[^\]]*\.config\.environment\]/m.test(content)) {
        logError(`Komodo stack ${file}: forbidden v1 map table [*.config.environment] — use multiline environment = """...""" for Komodo v2.4.0`);
        failures++;
        mapEnvErrors++;
      }
    }
    if (mapEnvErrors === 0) {
      logOk(`Komodo v2.4 TOML schema: ${stackTomls.length} stack file(s) clean (0 map-table environment errors)`);
    }
  }
  if (!existsSync(RESOURCE_SYNCS_DIR)) {
    logError(`Missing ${RESOURCE_SYNCS_DIR}`);
    failures++;
  } else {
    const files = readdirSync(RESOURCE_SYNCS_DIR).filter((f) => f.endsWith(".toml"));
    for (const file of files) {
      const content = readFileSync(join(RESOURCE_SYNCS_DIR, file), "utf8");
      if (!/managed\s*=\s*true/.test(content)) {
        logError(`${file}: missing managed = true`);
        failures++;
      } else if (!/delete\s*=\s*false/.test(content)) {
        logError(`${file}: missing delete = false safety guard`);
        failures++;
      } else {
        logOk(`ResourceSync ${file}: managed=true, delete=false`);
      }
    }
  }

  // 2. Verify Pangolin private-resources.blueprint.yaml has no nested ${A:-${B}} placeholders
  //    and validate every private resource declares sites, enabled, and binding keys.
  if (!existsSync(BLUEPRINT_PATH)) {
    logError(`Missing ${BLUEPRINT_PATH}`);
    failures++;
  } else {
    const bp = readFileSync(BLUEPRINT_PATH, "utf8");
    if (/\$\{[^}]*\$\{/.test(bp)) {
      logError("private-resources.blueprint.yaml contains forbidden nested ${A:-${B}} placeholders");
      failures++;
    } else {
      logOk("private-resources.blueprint.yaml placeholder grammar clean");
    }

    // Lightweight binding schema check (pure TS, non-breaking on empty lists)
    const lines = bp.split(/\r?\n/);
    let inPrivate = false;
    let currentName: string | null = null;
    let currentBlock: string[] = [];
    const resources: Array<{ name: string; block: string }> = [];
    const flush = () => {
      if (currentName) {
        resources.push({ name: currentName, block: currentBlock.join("\n") });
      }
      currentName = null;
      currentBlock = [];
    };
    for (const line of lines) {
      if (/^private-resources:\s*$/.test(line)) {
        inPrivate = true;
        continue;
      }
      if (!inPrivate) continue;
      if (/^[a-zA-Z]/.test(line)) {
        flush();
        inPrivate = false;
        continue;
      }
      const resMatch = /^  ([a-zA-Z0-9._-]+):\s*$/.exec(line);
      if (resMatch) {
        flush();
        currentName = resMatch[1];
      } else if (currentName) {
        currentBlock.push(line);
      }
    }
    flush();

    let missingSchema = 0;
    let emptyBindings = 0;
    for (const { name, block } of resources) {
      const hasSites = /^\s{4}sites:/m.test(block);
      const hasEnabled = /^\s{4}enabled:/m.test(block);
      const hasBindingKey = /^\s{4}(users|roles|machines):/m.test(block);
      if (!hasSites || !hasEnabled || !hasBindingKey) {
        logWarn(
          `private-resources.${name}: missing field(s) [${[!hasSites && "sites", !hasEnabled && "enabled", !hasBindingKey && "users|roles|machines"].filter(Boolean).join(", ")}]`,
        );
        missingSchema++;
      } else {
        const hasInlineUsers = /^\s{4}users:\s*\[\s*[^\s\]]/m.test(block) || /^\s{4}users:\s*\n\s{6}-/m.test(block);
        const hasInlineRoles = /^\s{4}roles:\s*\[\s*[^\s\]]/m.test(block) || /^\s{4}roles:\s*\n\s{6}-/m.test(block);
        const hasInlineMachines = /^\s{4}machines:\s*\[\s*[^\s\]]/m.test(block) || /^\s{4}machines:\s*\n\s{6}-/m.test(block);
        if (!hasInlineUsers && !hasInlineRoles && !hasInlineMachines) {
          emptyBindings++;
        }
      }
    }
    if (resources.length === 0) {
      logWarn("private-resources.blueprint.yaml: 0 private resources parsed");
    } else if (missingSchema === 0) {
      logOk(
        `private-resources.blueprint.yaml: ${resources.length} resource(s) declare sites/enabled/binding keys${emptyBindings > 0 ? ` (${emptyBindings} with empty bindings)` : ""}`,
      );
    } else {
      logWarn(
        `private-resources.blueprint.yaml: ${missingSchema}/${resources.length} resource(s) missing sites/enabled/binding keys`,
      );
    }
  }

  // 3. Verify Komodo Core & Pangolin OCI overlays exist
  for (const stack of ["komodo", "paseo", "forgejo"]) {
    const overlay = join(REPO_ROOT, "bonneagar", "stacks", stack, "compose.oci.yaml");
    if (!existsSync(overlay)) {
      logError(`Missing arm1-oci newt_default overlay: ${overlay}`);
      failures++;
    } else {
      logOk(`OCI newt_default overlay present: stacks/${stack}/compose.oci.yaml`);
    }
  }

  // 4. Optional live Komodo v2.4 SDK & Pangolin Integrations API checks
  if (!dryRun && hasKomodoCreds()) {
    try {
      const kc = new KomodoClient();
      const servers = await kc.listServers();
      const names = servers.map((s) => s.name);
      logOk(`Komodo Core (${kc.authMode}) reachable: ${servers.length} server(s) [${names.join(", ")}]`);
    } catch (e) {
      logWarn(`Komodo Core live probe failed: ${(e as Error).message}`);
    }
  } else {
    logWarn("Komodo live check skipped (dry-run or KOMODO_API_KEY/KOMODO_SIGNING_PRIVATE_KEY unset)");
  }

  if (!dryRun && CONFIG.pangolinApiKey) {
    try {
      const pc = new PangolinClient();
      const { data } = await pc.listSites();
      const online = (data.sites ?? []).filter((s) => s.online).map((s) => `${s.name}(${s.niceId})`);
      logOk(`Pangolin Integrations API reachable: ${online.length} online site(s) [${online.join(", ")}]`);
    } catch (e) {
      logWarn(`Pangolin live probe failed: ${(e as Error).message}`);
    }
  } else {
    logWarn("Pangolin live check skipped (dry-run or PANGOLIN_API_KEY unset)");
  }

  // 5. Verify core control-plane stacks compose cleanly & run stack-doctor summary
  for (const stack of ["komodo", "paseo", "forgejo", "infisical"]) {
    const stackDir = join(REPO_ROOT, "bonneagar", "stacks", stack);
    const cfg = spawnSync(
      "docker",
      ["compose", "-f", "compose.yaml", "--env-file", ".env.example", "config", "-q"],
      { cwd: stackDir, encoding: "utf8" },
    );
    if (cfg.status !== 0) {
      logError(`stacks/${stack}/compose.yaml failed docker compose config -q`);
      failures++;
    } else {
      logOk(`stacks/${stack}/compose.yaml valid`);
    }
  }

  if (process.argv.includes("--strict")) {
    const sd = spawnSync("bash", [join(REPO_ROOT, "scripts", "stack-doctor.sh")], {
      encoding: "utf8",
    });
    if (sd.status === 1) {
      logError("scripts/stack-doctor.sh reported CRITICAL failures (--strict)");
      failures++;
    } else {
      logOk("scripts/stack-doctor.sh: 0 CRITICAL failures");
    }
  }

  if (failures > 0) {
    throw new Error(`gitops:verify failed with ${failures} violation(s)`);
  }
  logOk("GitOps ethos verification PASSED");
}
