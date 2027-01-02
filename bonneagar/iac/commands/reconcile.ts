// bonneagar/iac/commands/reconcile.ts — Closed-Loop 4-Plane Reconciler
//
// Converges ALL expected deployments declared in `deployment-choice.yaml` (`enabled_stacks`) across:
//   1. Declarative Intent (`deployment-choice.yaml` + `bonneagar/stacks/*` + `bonneagar/komodo/stacks/*`)
//   2. Local Workload Containers (`docker compose -f compose.yaml -f sidecar.yaml up -d`, skipped with --skip-docker)
//   3. Pangolin 1.28.3 Integrations API (`PUT /v1/org/{orgId}/blueprint` + standalone health checks)
//   4. Lakehouse State Hydration (`dlt_sources.infrastructure.infra_catalog --write-duckdb`)
//
// Usage:
//   bun run iac:reconcile --dry-run
//   bun run iac:reconcile --only=docuseal,webdav-ipad,stirling-pdf --write-lakehouse
//   bun run iac:reconcile --skip-docker --emit-md=/tmp/reconcile-report.md

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join, resolve } from "node:path";
import YAML from "yaml";
import { CLI_FLAGS, log, logError, logOk, logStep, logWarn } from "../cli.ts";
import { PangolinClient } from "../clients/pangolin-client.ts";
import { CONFIG } from "../config.ts";

interface StackReconcileRow {
  stack: string;
  enabled: boolean;
  hasCompose: boolean;
  hasBlueprint: boolean;
  hasKomodoToml: boolean;
  dockerRunning: boolean;
  pangolinDomain: string;
  pangolinAction: "applied" | "dry-run" | "skipped" | "failed";
  dockerAction: "started" | "running" | "dry-run" | "skipped" | "failed";
  note: string;
}

const REPO_ROOT = resolve(import.meta.dir, "../../..");
const STACKS_DIR = join(REPO_ROOT, "bonneagar", "stacks");
const KOMODO_STACKS_DIR = join(REPO_ROOT, "bonneagar", "komodo", "stacks");
const DEPLOYMENT_CHOICE = join(REPO_ROOT, "deployment-choice.yaml");

function getFlagValue(name: string): string | undefined {
  for (let i = 0; i < process.argv.length; i++) {
    const arg = process.argv[i];
    if (arg === `--${name}`) return process.argv[i + 1];
    if (arg.startsWith(`--${name}=`)) return arg.slice(name.length + 3);
  }
  return undefined;
}

function runningContainers(): Set<string> {
  const res = spawnSync("docker", ["ps", "--format", "{{.Names}}"], { encoding: "utf8" });
  if (res.status !== 0) return new Set();
  return new Set(
    (res.stdout ?? "")
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean),
  );
}

function renderTemplate(raw: string, vars: Record<string, string>): string {
  return raw.replace(/\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}/g, (_m, k: string, def: string | undefined) => {
    const val = vars[k] ?? process.env[k] ?? "";
    if (val) return val;
    return def !== undefined ? def : _m;
  });
}

function extractDomain(doc: Record<string, unknown>): string {
  const sec = (doc["private-resources"] ?? doc["client-resources"]) as Record<string, Record<string, unknown>> | undefined;
  if (!sec || typeof sec !== "object") return "";
  for (const spec of Object.values(sec)) {
    if (spec && typeof spec === "object" && typeof spec["full-domain"] === "string") {
      return spec["full-domain"];
    }
  }
  return "";
}

export async function reconcile() {
  const dryRun = CLI_FLAGS.dryRun || process.argv.includes("--dry-run");
  const skipDocker = process.argv.includes("--skip-docker");
  const writeLakehouse = process.argv.includes("--write-lakehouse");
  const onlyRaw = getFlagValue("only") ?? getFlagValue("stack") ?? "";
  const onlySet = new Set(
    onlyRaw
      .split(",")
      .map((s) => s.trim().replace(/_/g, "-"))
      .filter(Boolean),
  );
  const emitMdPath = getFlagValue("emit-md");

  logStep(`iac:reconcile (dryRun=${dryRun}, skipDocker=${skipDocker}, only=${onlyRaw || "all-enabled"})`);

  if (!existsSync(DEPLOYMENT_CHOICE)) {
    throw new Error(`deployment-choice.yaml not found at ${DEPLOYMENT_CHOICE}`);
  }
  const dcDoc = (YAML.parse(readFileSync(DEPLOYMENT_CHOICE, "utf8")) ?? {}) as {
    enabled_stacks?: Record<string, boolean>;
  };
  const enabledEntries = Object.entries(dcDoc.enabled_stacks ?? {})
    .filter(([, v]) => Boolean(v))
    .map(([k]) => k.replace(/_/g, "-"));

  const targets = onlySet.size > 0
    ? [...onlySet]
    : enabledEntries.filter((name) => existsSync(join(STACKS_DIR, name)));

  log(`  target stack(s): ${targets.join(", ")}`);

  // Live Pangolin metadata (best-effort in dry-run if API key absent)
  const hasApiKey = Boolean(CONFIG.pangolinApiKey);
  const pangolin = hasApiKey ? new PangolinClient() : null;
  let macbookNiceId = process.env.PANGOLIN_SITE_NICE_ID ?? "";
  let ociNiceId = process.env.PANGOLIN_OCI_SITE_NICE_ID ?? "";
  let adminEmail = process.env.ADMIN_EMAIL ?? "";
  const validSiteIds = new Set<string>();
  const onlineSiteIds = new Set<string>();

  if (pangolin) {
    try {
      const { data: sitesData } = await pangolin.listSites();
      for (const s of sitesData.sites ?? []) {
        if (s.niceId) validSiteIds.add(s.niceId);
        if (s.niceId && s.online) onlineSiteIds.add(s.niceId);
        const lname = (s.name ?? "").toLowerCase();
        if (!macbookNiceId && (lname === "macbook" || lname === "bunchloch") && s.niceId) {
          macbookNiceId = s.niceId;
        }
        if (
          !ociNiceId &&
          ["arm1-oci", "oci-arm1", "oci", "oci-free", "prod", "oracle", "arm1"].includes(lname) &&
          s.niceId
        ) {
          ociNiceId = s.niceId;
        }
      }
      const { data: usersData } = await pangolin.listUsers().catch(() => ({ data: { users: [] } }));
      if (!adminEmail) {
        const firstEmail = (usersData.users ?? []).find((u) => u.email)?.email;
        if (firstEmail) adminEmail = firstEmail;
      }
      logOk(
        `Pangolin live state: ${validSiteIds.size} sites (${onlineSiteIds.size} online), macbook=${macbookNiceId || "(unset)"}, oci=${ociNiceId || "(unset)"}`,
      );
    } catch (e) {
      logWarn(`Pangolin API probe failed (${(e as Error).message}) — continuing in offline validation mode`);
    }
  } else {
    logWarn("PANGOLIN_API_KEY not set — Pangolin apply will run in validation-only mode");
  }

  if (process.argv.includes("--komodo-sync")) {
    const { komodoSync } = await import("./gitops-verify.ts");
    await komodoSync();
  }

  const running = skipDocker ? new Set<string>() : runningContainers();
  const rows: StackReconcileRow[] = [];

  // Load the single authoritative org-wide Pangolin private-resources blueprint once
  // so reconciliation never overwrites org state with single-stack blueprint fragments.
  const unifiedBlueprintPath = join(import.meta.dir, "../../pangolin/private-resources.blueprint.yaml");
  const unifiedRendered = existsSync(unifiedBlueprintPath)
    ? renderTemplate(readFileSync(unifiedBlueprintPath, "utf8"), {
        PANGOLIN_SITE_NICE_ID: macbookNiceId,
        PANGOLIN_OCI_SITE_NICE_ID: ociNiceId || macbookNiceId,
        ADMIN_EMAIL: adminEmail,
      })
    : "";
  const unifiedBpDoc = (unifiedRendered ? YAML.parse(unifiedRendered) : {}) as Record<string, unknown>;
  const unifiedPrivMap =
    (unifiedBpDoc["private-resources"] as Record<string, Record<string, unknown>> | undefined) ?? {};
  let unifiedNeedsApply = false;

  for (const stack of targets) {
    const stackDir = join(STACKS_DIR, stack);
    const composePath = join(stackDir, "compose.yaml");
    const sidecarPath = join(stackDir, "sidecar.yaml");
    const blueprintPath = join(stackDir, "blueprint.yaml");
    const hasCompose = existsSync(composePath);
    const hasBlueprint = existsSync(blueprintPath) || Boolean(unifiedPrivMap[stack]);
    const hasKomodoToml =
      existsSync(join(KOMODO_STACKS_DIR, `${stack}-bunchloch.toml`)) ||
      existsSync(join(KOMODO_STACKS_DIR, `${stack}-arm1-oci.toml`)) ||
      existsSync(join(KOMODO_STACKS_DIR, `${stack}.toml`));

    const isRunning = [...running].some((c) => c === stack || c.startsWith(`${stack}-`) || c.startsWith(`${stack}_`));

    const row: StackReconcileRow = {
      stack,
      enabled: enabledEntries.includes(stack),
      hasCompose,
      hasBlueprint,
      hasKomodoToml,
      dockerRunning: isRunning,
      pangolinDomain: "",
      pangolinAction: "skipped",
      dockerAction: isRunning ? "running" : "skipped",
      note: "",
    };

    // 1. Local Docker convergence (bunchloch workload host)
    if (!skipDocker && hasCompose && !isRunning) {
      if (dryRun) {
        row.dockerAction = "dry-run";
      } else {
        const composeArgs = ["compose", "-f", "compose.yaml"];
        if (existsSync(sidecarPath)) composeArgs.push("-f", "sidecar.yaml");
        composeArgs.push("up", "-d");
        log(`  starting container stack '${stack}' ...`);
        const up = spawnSync("docker", composeArgs, { cwd: stackDir, stdio: "inherit" });
        if (up.status === 0) {
          row.dockerAction = "started";
          row.dockerRunning = true;
          logOk(`  started '${stack}'`);
        } else {
          row.dockerAction = "failed";
          row.note = `docker compose up failed (exit ${up.status})`;
          logError(`  failed to start '${stack}'`);
        }
      }
    }

    // 2. Pangolin 1.29+ Unified Blueprint resolution (single source of truth)
    const unifiedEntry = unifiedPrivMap[stack];
    if (unifiedEntry) {
      row.pangolinDomain = typeof unifiedEntry["full-domain"] === "string" ? unifiedEntry["full-domain"] : "";
      if (dryRun || !pangolin) {
        row.pangolinAction = "dry-run";
      } else {
        unifiedNeedsApply = true;
        row.pangolinAction = "applied";
      }
    } else if (existsSync(blueprintPath)) {
      const renderedText = renderTemplate(readFileSync(blueprintPath, "utf8"), {
        PANGOLIN_SITE_NICE_ID: macbookNiceId,
        ADMIN_EMAIL: adminEmail,
      });
      const bpDoc = (YAML.parse(renderedText) ?? {}) as Record<string, unknown>;
      row.pangolinDomain = extractDomain(bpDoc);
      row.pangolinAction = "skipped";
      row.note = row.note || "internal-only / not in unified private-resources.blueprint.yaml";
    }

    rows.push(row);
  }

  if (unifiedNeedsApply && pangolin && !dryRun) {
    try {
      const res = await pangolin.applyBlueprint(unifiedBpDoc);
      if (res.success && !(res.message ?? "").toLowerCase().includes("with errors")) {
        logOk(`applied unified private-resources.blueprint.yaml (${Object.keys(unifiedPrivMap).length} private resources)`);
      } else {
        logError(`unified blueprint applied with warnings/errors: ${res.message ?? "unknown"}`);
      }
    } catch (e) {
      logError("unified Pangolin blueprint apply failed", e);
    }
  }

  // 3. Emit Markdown report (for GitHub Actions PR comments or operator review)
  const mdLines = [
    `## Bonneagar 4-Plane Reconciliation Report (\`dryRun=${dryRun}\`)`,
    "",
    "| Stack | Enabled | Komodo TOML | Docker | Pangolin Route | Action | Notes |",
    "|:--|:--:|:--:|:--:|:--|:--|:--|",
    ...rows.map(
      (r) =>
        `| \`${r.stack}\` | ${r.enabled ? "yes" : "no"} | ${r.hasKomodoToml ? "yes" : "missing"} | ${r.dockerAction} | ${r.pangolinDomain ? `https://${r.pangolinDomain}` : "—"} | ${r.pangolinAction} | ${r.note || "—"} |`,
    ),
    "",
  ];
  const md = mdLines.join("\n");
  if (emitMdPath) {
    writeFileSync(emitMdPath, md);
    logOk(`wrote Markdown report to ${emitMdPath}`);
  }

  // 4. Write JSON audit summary
  const reportsDir = join(REPO_ROOT, "stedding", "sync-reports");
  if (existsSync(join(REPO_ROOT, "stedding"))) {
    mkdirSync(reportsDir, { recursive: true });
    const dateSlug = new Date().toISOString().slice(0, 10);
    const reportPath = join(reportsDir, `bonneagar-reconcile-${dateSlug}.json`);
    writeFileSync(reportPath, JSON.stringify({ ts: new Date().toISOString(), dryRun, rows }, null, 2));
    logOk(`audit report: ${reportPath}`);
  }

  // 5. Optionally hydrate Lakehouse DuckDB catalog
  if (writeLakehouse && !dryRun) {
    const py = existsSync(join(REPO_ROOT, ".venv/bin/python"))
      ? join(REPO_ROOT, ".venv/bin/python")
      : "python3";
    log("  hydrating Lakehouse DuckDB infra catalog ...");
    const lh = spawnSync(py, ["-m", "dlt_sources.infrastructure.infra_catalog", "--write-duckdb"], {
      cwd: REPO_ROOT,
      stdio: "inherit",
    });
    if (lh.status !== 0) {
      logWarn(`infra_catalog --write-duckdb exited ${lh.status}`);
    }
  }

  const failed = rows.filter((r) => r.dockerAction === "failed" || r.pangolinAction === "failed");
  if (failed.length > 0) {
    logError(`${failed.length} stack(s) failed reconciliation`);
    process.exit(1);
  }
  logOk(`iac:reconcile complete (${rows.length} stack(s) processed)`);
}
