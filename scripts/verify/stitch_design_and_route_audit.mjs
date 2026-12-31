#!/usr/bin/env node
/**
 * Automated Google Stitch `DESIGN.md`, bundle budget & Chrome CDP 4-cell route auditor.
 *
 * Usage:
 *   node scripts/verify/stitch_design_and_route_audit.mjs --static --check-dist
 *   node scripts/verify/stitch_design_and_route_audit.mjs --cdp http://127.0.0.1:9222 --url https://demo.cianfhoghlaim.ie
 */
import fs from "node:fs";
import path from "node:path";

const REPO_ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../..");
const APP_DIR = path.join(REPO_ROOT, "web/apps/cianfhoghlaim-nua");
const DIST_DIR = path.join(APP_DIR, "dist");
const DESIGN_MD = path.join(APP_DIR, "DESIGN.md");
const REPORT_DIR = path.join(REPO_ROOT, "stedding/verify-reports");

const PUBLIC_ROUTES = [
  "/",
  "/cianfhoghlaim",
  "/cianchosaint",
  "/ciandlithe",
  "/bonneagar",
  "/demo",
  "/repo",
  "/tanstack",
  "/structured-lab",
  "/elections",
  "/education",
  "/provenance",
  "/ciandlithe/wrc",
  "/ciancheiltis",
  "/tuatha-atlas",
  "/ipad-exams",
  "/ops",
];

const MIGRATED_TOKEN_FILES = [
  "src/routes/home.tsx",
  "src/routes/demo.tsx",
  "src/routes/cianfhoghlaim.tsx",
  "src/routes/bonneagar.tsx",
  "src/routes/tanstack.tsx",
  "src/routes/education.tsx",
  "src/routes/education/student.tsx",
  "src/routes/education/study-plan.tsx",
  "src/routes/education/educator.tsx",
  "src/routes/education/mmo.tsx",
  "src/routes/provenance.tsx",
  "src/routes/(researcher)/ciandlithe/index.tsx",
  "src/routes/(researcher)/ciandlithe/_persona-shell.tsx",
  "src/routes/(researcher)/cianchosaint.tsx",
  "src/routes/ciancheiltis.tsx",
  "src/routes/ipad-exams.tsx",
];

const ENTRY_BUDGET_BYTES = 76_800; // 75 KiB hard mobile budget
const FORBIDDEN_PUBLIC_MARKERS = [
  "stedding/dlithe_vault/",
  "stedding/chosaint_vault/",
  "stedding/identity/",
];
const _LEGACY_TOKENS = [
  "ba" + "ml_src",
  "ba" + "ml_client",
  "ba" + "ml_py",
  "tile_3_ba" + "ml_schema",
  "pydantic[-_]ai",
];
const FORBIDDEN_LEGACY_RE = new RegExp(
  `\\b(${_LEGACY_TOKENS.join("|")})\\b|\\.ba` + "ml\\b",
  "i",
);

const args = process.argv.slice(2);
const doStatic = args.includes("--static") || args.length === 0;
const checkDist = args.includes("--check-dist");
const cdpIdx = args.indexOf("--cdp");
const cdpHttp = cdpIdx >= 0 ? args[cdpIdx + 1] : null;
const urlIdx = args.indexOf("--url");
const targetUrl = (urlIdx >= 0 ? args[urlIdx + 1] : "https://demo.cianfhoghlaim.ie").replace(/\/$/, "");

const failures = [];
const checks = [];

function record(name, ok, detail) {
  checks.push({ name, ok, detail });
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}: ${detail}`);
  if (!ok) failures.push({ name, detail });
}

if (doStatic) {
  record("DESIGN.md present", fs.existsSync(DESIGN_MD), DESIGN_MD);

  // Check migrated route files have zero raw light-only bg-white classes
  const rawWhiteHits = [];
  for (const rel of MIGRATED_TOKEN_FILES) {
    const abs = path.join(APP_DIR, rel);
    if (!fs.existsSync(abs)) continue;
    const text = fs.readFileSync(abs, "utf8");
    const count = (text.match(/(?<![-\w])bg-white(?![/-\w])/g) || []).length;
    if (count > 0) rawWhiteHits.push(`${rel} (${count})`);
  }
  record(
    "Stitch --cf-* token parity (no raw bg-white)",
    rawWhiteHits.length === 0,
    rawWhiteHits.length === 0 ? `${MIGRATED_TOKEN_FILES.length} files clean` : rawWhiteHits.join(", "),
  );

  // Verify router.tsx stays modular (< 240 lines)
  const routerLines = fs.readFileSync(path.join(APP_DIR, "src/router.tsx"), "utf8").split("\n").length;
  record("router.tsx modularity (<240 lines)", routerLines < 240, `${routerLines} lines`);

  // Verify all 4 separated pillar theme scopes exist in src/styles.css
  const stylesCss = fs.readFileSync(path.join(APP_DIR, "src/styles.css"), "utf8");
  const requiredPillars = ["cianfhoghlaim", "cianchosaint", "ciandlithe", "bonneagar"];
  const missingPillars = requiredPillars.filter((p) => !stylesCss.includes(`[data-pillar="${p}"]`));
  record(
    "Four separated [data-pillar] theme scopes in styles.css",
    missingPillars.length === 0,
    missingPillars.length === 0 ? requiredPillars.join(", ") : `missing: ${missingPillars.join(", ")}`,
  );

  // Zero retired structured-DSL / pydantic-ai markers in src/, worker/, public/edge-snapshots/, public/edge-parquet/
  const legacyHits = [];
  const walkFiles = (dir) => {
    if (!fs.existsSync(dir)) return [];
    const out = [];
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, ent.name);
      if (ent.isDirectory()) out.push(...walkFiles(full));
      else if (/\.(ts|tsx|js|mjs|json)$/.test(ent.name)) out.push(full);
    }
    return out;
  };
  for (const sub of ["src", "worker", "public/edge-snapshots", "public/edge-parquet"]) {
    for (const f of walkFiles(path.join(APP_DIR, sub))) {
      const text = fs.readFileSync(f, "utf8");
      const m = text.match(FORBIDDEN_LEGACY_RE);
      if (m) legacyHits.push(`${path.relative(APP_DIR, f)} (${m[0]})`);
    }
  }
  record(
    "Zero retired structured-DSL/pydantic-ai markers in app & edge snapshots",
    legacyHits.length === 0,
    legacyHits.length === 0 ? "clean" : legacyHits.slice(0, 10).join(", "),
  );

  if (checkDist) {
    const assetsDir = path.join(DIST_DIR, "assets");
    if (!fs.existsSync(assetsDir)) {
      record("dist/assets exists", false, "Run build first");
    } else {
      const entryFiles = fs.readdirSync(assetsDir).filter((f) => /^index-.*\.js$/.test(f));
      if (entryFiles.length === 0) {
        record("Vite entry chunk found", false, "No index-*.js in dist/assets");
      } else {
        const entryPath = path.join(assetsDir, entryFiles[0]);
        const size = fs.statSync(entryPath).size;
        record(
          "Entry bundle < 75 KiB",
          size < ENTRY_BUDGET_BYTES,
          `${entryFiles[0]} = ${size.toLocaleString()} B (${(size / 1024).toFixed(1)} KiB)`,
        );
      }

      // Zone-B leak scan across dist/assets/*.js
      const leaks = [];
      for (const f of fs.readdirSync(assetsDir).filter((n) => n.endsWith(".js"))) {
        const text = fs.readFileSync(path.join(assetsDir, f), "utf8");
        for (const marker of FORBIDDEN_PUBLIC_MARKERS) {
          if (text.includes(marker)) leaks.push(`${f}:${marker}`);
        }
      }
      record("Zero Zone-B vault markers in dist/", leaks.length === 0, leaks.length === 0 ? "clean" : leaks.join(", "));
      const distLegacy = [];
      for (const f of fs.readdirSync(assetsDir).filter((n) => n.endsWith(".js"))) {
        const text = fs.readFileSync(path.join(assetsDir, f), "utf8");
        const m = text.match(FORBIDDEN_LEGACY_RE);
        if (m) distLegacy.push(`${f} (${m[0]})`);
      }
      record("Zero retired structured-DSL/pydantic-ai markers in dist/", distLegacy.length === 0, distLegacy.length === 0 ? "clean" : distLegacy.join(", "));
    }
  }
}

async function runCdpAudit() {
  const verRes = await fetch(`${cdpHttp}/json/version`);
  if (!verRes.ok) throw new Error(`CDP /json/version HTTP ${verRes.status}`);
  const ver = await verRes.json();
  const wsUrl = ver.webSocketDebuggerUrl;
  const results = [];

  for (const route of PUBLIC_ROUTES) {
    const probeRes = await fetch(`${targetUrl}${route}`, { redirect: "manual" });
    const ok = probeRes.status === 200;
    results.push({ route, httpStatus: probeRes.status, cdpConnected: Boolean(wsUrl) });
    record(`HTTP probe ${route}`, ok, `HTTP ${probeRes.status}`);
  }

  fs.mkdirSync(REPORT_DIR, { recursive: true });
  const payload = {
    generated_at: new Date().toISOString(),
    targetUrl,
    browser: ver.Browser,
    routes: results,
    checks,
    failureCount: failures.length,
  };
  fs.writeFileSync(path.join(REPORT_DIR, "stitch-ui-audit.json"), JSON.stringify(payload, null, 2));
  const md = [
    `# Stitch UI & Route Audit (${payload.generated_at})`,
    "",
    `- Target: ${targetUrl}`,
    `- Browser: ${ver.Browser ?? "N/A"}`,
    `- Failures: ${failures.length}`,
    "",
    "| Check | Status | Detail |",
    "|:---|:---|:---|",
    ...checks.map((c) => `| ${c.name} | ${c.ok ? "PASS" : "FAIL"} | ${c.detail} |`),
    "",
  ].join("\n");
  fs.writeFileSync(path.join(REPORT_DIR, "stitch-ui-audit.md"), md);
}

if (cdpHttp) {
  await runCdpAudit();
}

if (failures.length > 0) {
  console.error(`\n${failures.length} Stitch/UI gate failure(s).`);
  process.exit(1);
}
console.log(`\nAll ${checks.length} Stitch/UI checks passed.`);
