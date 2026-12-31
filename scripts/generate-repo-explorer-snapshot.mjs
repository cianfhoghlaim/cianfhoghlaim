#!/usr/bin/env node
/**
 * Generates sanitized public repository explorer snapshots for demo.cianfhoghlaim.ie:
 *   web/apps/cianfhoghlaim-nua/public/repo-explorer/tree.v1.json
 *   web/apps/cianfhoghlaim-nua/public/repo-explorer/index.v1.json
 *   web/apps/cianfhoghlaim-nua/public/repo-explorer/readmes/<slug>.md
 *   web/apps/cianfhoghlaim-nua/public/repo-explorer/allowlist-report.v1.json
 *
 * Security & privacy invariants:
 *   - Strictly excludes stedding/, leabharlann/, .git, node_modules, .venv,
 *     secrets.env, vault paths, identity/, dotenv files, and build outputs.
 *   - Redacts absolute /Users/... paths and personal handle `whistlingmilk`.
 *   - Caps every exported README copy at 200 KB.
 */

import { execSync } from "node:child_process";
import {
  mkdirSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { dirname, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const OUT_DIR = join(
  REPO_ROOT,
  "web/apps/cianfhoghlaim-nua/public/repo-explorer",
);
const READMES_DIR = join(OUT_DIR, "readmes");
const PREVIEWS_DIR = join(OUT_DIR, "previews");

const MAX_DEPTH = 6;
const MAX_README_BYTES = 200 * 1024; // 200 KB

const PREVIEW_ROOTS = [
  "dlt_sources",
  "orchestration",
  "cocoindex_flows",
  "schemas_src",
  "packages/structured-output",
  "web/packages/structured-output",
  "agents",
  "notebooks",
  "packages",
  "motherduck",
  "sruth",
];
const PREVIEW_EXTS = new Set([
  ".py",
  ".ts",
  ".tsx",
  ".yaml",
  ".yml",
  ".sql",
  ".toml",
  ".sh",
]);
const MAX_PREVIEW_BUNDLES = 500;
const MAX_FILES_PER_BUNDLE = 15;
const MAX_PREVIEW_LINES = 75;
const MAX_PREVIEW_BYTES = 3584; // 3.5 KB
const GITHUB_BLOB_BASE =
  "https://github.com/cianfhoghlaim/cianfhoghlaim/blob/main/";

const EXCLUDED_DIR_NAMES = new Set([
  ".git",
  ".github-cache",
  ".venv",
  "venv",
  "node_modules",
  "_dormant_international",
  "stedding",
  "leabharlann",
  "identity",
  "__pycache__",
  ".pytest_cache",
  ".ruff_cache",
  ".mypy_cache",
  ".dlt",
  ".turbo",
  ".next",
  ".output",
  ".wrangler",
  "dist",
  "build",
  "target",
  "coverage",
  ".cache",
  ".cocoindex_code",
  "repo-explorer",
  ".DS_Store",
]);

const EXCLUDED_FILE_NAMES = new Set([
  "secrets.env",
  ".DS_Store",
]);

const EXT_TO_LANG = new Map([
  [".py", "Python"],
  [".ts", "TypeScript"],
  [".tsx", "TSX"],
  [".js", "JavaScript"],
  [".mjs", "JavaScript"],
  [".cjs", "JavaScript"],
  [".jsx", "JSX"],
  [".md", "Markdown"],
  [".mdx", "MDX"],
  [".yaml", "YAML"],
  [".yml", "YAML"],
  [".toml", "TOML"],
  [".json", "JSON"],
  [".sql", "SQL"],
  [".sh", "Shell"],
  [".rs", "Rust"],
  [".css", "CSS"],
  [".html", "HTML"],
]);

/** Curated descriptions and demo section IDs for top-level directories/files. */
const CURATED_META = {
  "README.md": {
    description:
      "Monorepo overview covering the sovereign two-node platform, ingestion pipelines, orchestration, and public demo.",
    feeds: ["pipeline", "infra", "education", "research", "catalog", "notebooks", "atlas", "cianchosaint"],
  },
  dlt_sources: {
    description:
      "Offline-first DLT ingestion pipelines for British Isles curricula, public political-party evidence, Instagram case studies, and local corpora.",
    feeds: ["pipeline", "education", "research", "cianchosaint"],
  },
  schemas_src: {
    description:
      "Canonical Pydantic v2 extraction models (901 classes, 452 enums) and 556 @structured_extractor prompt specifications.",
    feeds: ["pipeline", "education"],
  },
  "packages/structured-output": {
    description:
      "Python 3-tier Pydantic AI + Hugging Face Transformers 5.x response-parsing and thinking-aware constrained decoding runtime.",
    feeds: ["pipeline", "education"],
  },
  "web/packages/structured-output": {
    description:
      "TypeScript / WebGPU Transformers.js 4.4 StructuredOutputProcessor, scoped host env isolation, and AG-UI 1.0 region streaming bridge.",
    feeds: ["pipeline", "education"],
  },
  cocoindex_flows: {
    description:
      "Incremental CocoIndex embedding and hybrid search indexing flows backed by LanceDB.",
    feeds: ["pipeline", "research"],
  },
  orchestration: {
    description:
      "Dagster 1.13+ 5-layer asset graph, schedules, sensors, and asset checks (including instagram_case_study).",
    feeds: ["pipeline", "infra", "education", "cianchosaint"],
  },
  agents: {
    description:
      "Google ADK specialist agents and neutral, read-only DuckDB analytical tools (party coverage, diversity entropy, discourse overlap).",
    feeds: ["pipeline", "research", "cianchosaint"],
  },
  bonneagar: {
    description:
      "Self-hosted infrastructure-as-code: Docker Compose stacks, Pangolin/Komodo GitOps, and Cloudflare Pulumi edge rules.",
    feeds: ["infra"],
  },
  meaisinfhoghlaim: {
    description:
      "Document conversion toolkit, OCR/VLM model registry, and 3-tier Gemini / local Gemma 4 routing.",
    feeds: ["pipeline", "education"],
  },
  packages: {
    description:
      "Shared Python substrate libraries reused across DLT sources, orchestration, and tooling.",
    feeds: ["pipeline"],
  },
  sruth: {
    description:
      "Bounded domain verticals: Cianchosaint (OSINT & elections), Ciandlithe (law), Ciancheiltis (Celtic languages), and Túatha (atlas/MMO).",
    feeds: ["cianchosaint", "atlas", "education", "research"],
  },
  web: {
    description:
      "Frontend monorepo including cianfhoghlaim-nua (demo.cianfhoghlaim.ie), shared UI packages, and Cloudflare edge worker.",
    feeds: ["pipeline", "infra", "education", "research", "catalog", "notebooks", "atlas", "cianchosaint"],
  },
  notebooks: {
    description:
      "Reactive marimo dashboards exported to static WebAssembly bundles for client-side preview.",
    feeds: ["notebooks", "education", "research"],
  },
  scripts: {
    description:
      "Automation, snapshot generators (showcase, leabharlann catalog, repo explorer), schema validators, and edge deploy scripts.",
    feeds: ["infra", "pipeline", "catalog"],
  },
  openspec: {
    description:
      "Spec-driven architecture proposals, capability contracts, and change history.",
    feeds: ["pipeline", "research"],
  },
  docs: {
    description:
      "Architecture guides, design theses, research notes, and operational runbooks.",
    feeds: ["pipeline", "infra", "research"],
  },
  tests: {
    description:
      "Offline pytest suites covering DLT sources, Dagster definitions, ADK analytics tools, and export sanitizers.",
    feeds: ["pipeline", "cianchosaint"],
  },
  motherduck: {
    description:
      "Analytical SQL queries, dives, and DuckLake/MotherDuck modeling references.",
    feeds: ["pipeline", "education"],
  },
};

function isExcludedName(name, isDir) {
  const lower = name.toLowerCase();
  if (lower.includes("vault")) return true;
  if (lower.startsWith(".env")) return true;
  if (isDir) {
    return EXCLUDED_DIR_NAMES.has(name);
  }
  return EXCLUDED_FILE_NAMES.has(name);
}

function isReadmeFile(name) {
  return name.toLowerCase() === "readme.md";
}

function dirToSlug(relDir) {
  if (!relDir) return "ROOT";
  return relDir.replaceAll("/", "__");
}

function redactText(text) {
  return text
    .replaceAll(/\/Users\/[^\s`'")\]>]+/g, "[local-path]")
    .replaceAll(/whistlingmilk/gi, "[redacted-handle]")
    .replaceAll(/\bsk-[A-Za-z0-9_-]{12,}/g, "[redacted-key]")
    .replaceAll(/\bghp_[A-Za-z0-9]{12,}/g, "[redacted-token]")
    .replaceAll(/\bAIza[A-Za-z0-9_-]{12,}/g, "[redacted-key]")
    .replaceAll(/\bAKIA[0-9A-Z]{12,}/g, "[redacted-key]");
}

function getPreviewPriority(relDir) {
  if (!relDir) return -1;
  const top = relDir.split("/")[0];
  return PREVIEW_ROOTS.indexOf(top);
}

function extractFileSummary(text, ext) {
  const cleaned = redactText(text);
  if (ext === ".py") {
    const doc = cleaned.match(/^\s*(?:"""([\s\S]*?)"""|'''([\s\S]*?)''')/);
    if (doc) {
      const firstLine = (doc[1] ?? doc[2] ?? "")
        .split(/\r?\n/)
        .map((l) => l.trim())
        .find((l) => l.length > 0);
      if (firstLine) return firstLine.slice(0, 240);
    }
  }
  const commentLines = [];
  for (const rawLine of cleaned.split(/\r?\n/).slice(0, 12)) {
    const line = rawLine.trim();
    if (!line || line.startsWith("#!")) continue;
    if (line.startsWith("#") || line.startsWith("//")) {
      const stripped = line.replace(/^(?:#+|\/\/+)\s*/, "").trim();
      if (stripped && !/^[-=]{3,}$/.test(stripped)) {
        commentLines.push(stripped);
      }
      if (commentLines.join(" ").length >= 160) break;
    } else if (commentLines.length > 0) {
      break;
    } else {
      break;
    }
  }
  return commentLines.join(" ").slice(0, 240);
}

function extractSymbolsFromText(text, ext, bucket) {
  if (ext === ".py") {
    for (const m of text.matchAll(/@(?:dlt\.)?source(?:\([^)]*\))?\s*\ndef\s+([A-Za-z_][A-Za-z0-9_]*)/g)) {
      bucket.dlt_sources.add(m[1]);
    }
    for (const m of text.matchAll(/@(?:dlt\.)?resource(?:\([^)]*\))?\s*\ndef\s+([A-Za-z_][A-Za-z0-9_]*)/g)) {
      bucket.dlt_resources.add(m[1]);
    }
    for (const m of text.matchAll(/@(?:dg\.)?asset(?:\([^)]*\))?\s*\ndef\s+([A-Za-z_][A-Za-z0-9_]*)/g)) {
      bucket.assets.add(m[1]);
    }
    for (const m of text.matchAll(/@coco\.fn\b[^\n]*\n(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)/g)) {
      bucket.coco_flows.add(m[1]);
    }
  }
}

function firstReadmeParagraph(readmePath) {
  try {
    const raw = redactText(readFileSync(readmePath, "utf8"));
    for (const line of raw.split(/\r?\n/)) {
      const t = line.trim();
      if (
        !t ||
        t.startsWith("#") ||
        t.startsWith("|") ||
        t.startsWith("```") ||
        t.startsWith("<!--") ||
        t.startsWith("![") ||
        t === "---"
      ) {
        continue;
      }
      const clean = t.replace(/^[>\-*]\s*/, "").replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").trim();
      if (clean.length >= 24) return clean.slice(0, 260);
    }
  } catch {
    return "";
  }
  return "";
}

function buildPreviewBundle(absDir, relDir) {
  let entries;
  try {
    entries = readdirSync(absDir, { withFileTypes: true }).sort((a, b) =>
      a.name.localeCompare(b.name),
    );
  } catch {
    return null;
  }

  const candidateFiles = [];
  for (const entry of entries) {
    if (!entry.isFile() || entry.isSymbolicLink()) continue;
    if (isExcludedName(entry.name, false)) continue;
    const ext = extname(entry.name).toLowerCase();
    if (!PREVIEW_EXTS.has(ext)) continue;
    candidateFiles.push({
      name: entry.name,
      abs: join(absDir, entry.name),
      relPath: `${relDir}/${entry.name}`,
      ext,
    });
  }
  if (candidateFiles.length === 0) return null;

  const symbols = {
    dlt_sources: new Set(),
    dlt_resources: new Set(),
    assets: new Set(),
    schema_defs: new Set(),
    coco_flows: new Set(),
  };

  let initSummary = "";
  const files = [];
  for (const item of candidateFiles.slice(0, MAX_FILES_PER_BUNDLE)) {
    let raw;
    let st;
    try {
      st = statSync(item.abs);
      if (st.size > 512 * 1024) continue;
      raw = readFileSync(item.abs, "utf8");
    } catch {
      continue;
    }
    extractSymbolsFromText(raw, item.ext, symbols);
    const summary = extractFileSummary(raw, item.ext);
    if (item.name === "__init__.py" && summary && !initSummary) {
      initSummary = summary;
    }
    const allLines = raw.split(/\r?\n/);
    let snippet = redactText(allLines.slice(0, MAX_PREVIEW_LINES).join("\n"));
    const buf = Buffer.from(snippet, "utf8");
    if (buf.byteLength > MAX_PREVIEW_BYTES) {
      snippet = `${buf.subarray(0, MAX_PREVIEW_BYTES).toString("utf8")}\n... [truncated]`;
    }
    files.push({
      name: item.name,
      relPath: item.relPath,
      ext: item.ext.replace(/^\./, ""),
      sizeKb: roundKb(st.size),
      lines: allLines.length,
      summary,
      preview: snippet,
      githubUrl: `${GITHUB_BLOB_BASE}${item.relPath
        .split("/")
        .map((s) => encodeURIComponent(s))
        .join("/")}`,
    });
  }
  if (files.length === 0) return null;

  const symbolObj = {
    dlt_sources: [...symbols.dlt_sources].sort().slice(0, 12),
    dlt_resources: [...symbols.dlt_resources].sort().slice(0, 12),
    assets: [...symbols.assets].sort().slice(0, 12),
    schema_defs: [...symbols.schema_defs].sort().slice(0, 12),
    coco_flows: [...symbols.coco_flows].sort().slice(0, 12),
  };

  let explanation = initSummary || firstReadmeParagraph(join(absDir, "README.md"));
  if (explanation) {
    explanation = explanation
      .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
      .replace(/`([^`]+)`/g, "$1")
      .replace(/\*\*([^*]+)\*\*/g, "$1")
      .replace(/\*([^*]+)\*/g, "$1")
      .replace(/\s+/g, " ")
      .trim();
  }
  if (!explanation) {
    const parts = [];
    if (symbolObj.dlt_sources.length) parts.push(`${symbolObj.dlt_sources.length} DLT source(s)`);
    if (symbolObj.dlt_resources.length) parts.push(`${symbolObj.dlt_resources.length} DLT resource(s)`);
    if (symbolObj.assets.length) parts.push(`${symbolObj.assets.length} Dagster asset(s)`);
    if (symbolObj.schema_defs.length) parts.push(`${symbolObj.schema_defs.length} schema def(s)`);
    if (symbolObj.coco_flows.length) parts.push(`${symbolObj.coco_flows.length} CocoIndex flow(s)`);
    explanation = parts.length
      ? `Directory \`${relDir}\` contains ${candidateFiles.length} code file(s) defining ${parts.join(", ")}.`
      : `Directory \`${relDir}\` contains ${candidateFiles.length} code/config file(s) (${files
          .slice(0, 3)
          .map((f) => f.name)
          .join(", ")}).`;
  }

  return {
    path: relDir,
    explanation,
    symbols: symbolObj,
    fileCount: candidateFiles.length,
    files,
  };
}

function extractTitle(markdown, fallback) {
  for (const line of markdown.split(/\r?\n/)) {
    const m = line.match(/^#\s+(.+?)\s*$/);
    if (m) return m[1].trim().slice(0, 120);
  }
  return fallback;
}

function getCommitSha() {
  try {
    return execSync("git rev-parse --short HEAD", {
      cwd: REPO_ROOT,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
  } catch {
    return "unknown";
  }
}

function mergeLanguages(target, source) {
  for (const [lang, count] of Object.entries(source)) {
    target[lang] = (target[lang] || 0) + count;
  }
}

function roundKb(bytes) {
  return Math.round((bytes / 1024) * 10) / 10;
}

function main() {
  // Clean previous snapshot output so deleted READMEs never linger.
  rmSync(OUT_DIR, { recursive: true, force: true });
  mkdirSync(READMES_DIR, { recursive: true });
  mkdirSync(PREVIEWS_DIR, { recursive: true });

  const readmeIndex = [];
  const skippedDirs = [];
  const skippedFiles = [];
  const truncatedReadmes = [];
  const previewCandidates = [];

  function saveReadme(relDir, fullFilePath) {
    const slug = dirToSlug(relDir);
    const relReadmePath = relDir ? `${relDir}/README.md` : "README.md";
    const raw = readFileSync(fullFilePath, "utf8");
    let sanitized = redactText(raw);
    let buf = Buffer.from(sanitized, "utf8");

    if (buf.byteLength > MAX_README_BYTES) {
      sanitized =
        buf.subarray(0, MAX_README_BYTES).toString("utf8") +
        "\n\n---\n\n> _Truncated at 200 KB in the public Repo Explorer snapshot._\n";
      buf = Buffer.from(sanitized, "utf8");
      truncatedReadmes.push(relReadmePath);
    }

    const outPath = join(READMES_DIR, `${slug}.md`);
    writeFileSync(outPath, buf);

    const urlPath = `/repo-explorer/readmes/${slug}.md`;
    readmeIndex.push({
      path: relReadmePath,
      slug,
      title: extractTitle(sanitized, relDir || "cianfhoghlaim"),
      bytes: buf.byteLength,
    });
    return urlPath;
  }

  function walkDir(absDir, relDir, depth) {
    const name = relDir ? relDir.split("/").pop() : "cianfhoghlaim";
    const node = {
      path: relDir,
      name,
      kind: "dir",
      fileCount: 0,
      sizeKb: 0,
      languages: {},
    };

    const topMeta = relDir ? CURATED_META[relDir] : CURATED_META["README.md"];
    if (topMeta) {
      node.description = topMeta.description;
      node.feeds = [...topMeta.feeds];
    }

    let totalBytes = 0;
    const children = [];

    let entries;
    try {
      entries = readdirSync(absDir, { withFileTypes: true }).sort((a, b) =>
        a.name.localeCompare(b.name),
      );
    } catch {
      skippedDirs.push({ path: relDir || ".", reason: "unreadable" });
      return node;
    }

    for (const entry of entries) {
      const entryName = entry.name;
      const entryRel = relDir ? `${relDir}/${entryName}` : entryName;
      const entryAbs = join(absDir, entryName);

      if (entry.isSymbolicLink()) {
        skippedFiles.push({ path: entryRel, reason: "symlink" });
        continue;
      }

      if (entry.isDirectory()) {
        if (isExcludedName(entryName, true)) {
          skippedDirs.push({ path: entryRel, reason: "excluded_rule" });
          continue;
        }
        if (depth >= MAX_DEPTH) {
          // Still count stats lightly without recursing children into tree output.
          const sub = walkStatsOnly(entryAbs, entryRel);
          node.fileCount += sub.fileCount;
          totalBytes += sub.bytes;
          mergeLanguages(node.languages, sub.languages);
          continue;
        }
        const childNode = walkDir(entryAbs, entryRel, depth + 1);
        node.fileCount += childNode.fileCount;
        totalBytes += Math.round(childNode.sizeKb * 1024);
        mergeLanguages(node.languages, childNode.languages);
        children.push(childNode);
      } else if (entry.isFile()) {
        if (isExcludedName(entryName, false)) {
          skippedFiles.push({ path: entryRel, reason: "excluded_rule" });
          continue;
        }
        let st;
        try {
          st = statSync(entryAbs);
        } catch {
          skippedFiles.push({ path: entryRel, reason: "stat_failed" });
          continue;
        }
        node.fileCount += 1;
        totalBytes += st.size;

        const ext = extname(entryName).toLowerCase();
        const lang = EXT_TO_LANG.get(ext);
        if (lang) {
          node.languages[lang] = (node.languages[lang] || 0) + 1;
        }

        if (isReadmeFile(entryName)) {
          node.readme = saveReadme(relDir, entryAbs);
        }

        // Contract: omit individual files below depth 2 except READMEs.
        const includeFile = depth < 2 || isReadmeFile(entryName);
        if (includeFile) {
          const fileNode = {
            path: entryRel,
            name: entryName,
            kind: "file",
            fileCount: 1,
            sizeKb: roundKb(st.size),
            languages: lang ? { [lang]: 1 } : {},
          };
          const fileMeta = !relDir ? CURATED_META[entryName] : undefined;
          if (fileMeta) {
            fileNode.description = fileMeta.description;
            fileNode.feeds = [...fileMeta.feeds];
          }
          children.push(fileNode);
        }
      }
    }

    node.sizeKb = roundKb(totalBytes);
    // Keep directories sorted before files, then alphabetically.
    children.sort((a, b) => {
      if (a.kind !== b.kind) return a.kind === "dir" ? -1 : 1;
      return a.name.localeCompare(b.name);
    });
    if (children.length > 0) {
      node.children = children;
    }
    const prio = getPreviewPriority(relDir);
    if (prio >= 0) {
      previewCandidates.push({ prio, absDir, relDir, node });
    }
    return node;
  }

  function walkStatsOnly(absDir, relDir) {
    let fileCount = 0;
    let bytes = 0;
    const languages = {};
    let entries;
    try {
      entries = readdirSync(absDir, { withFileTypes: true });
    } catch {
      return { fileCount, bytes, languages };
    }
    for (const entry of entries) {
      if (entry.isSymbolicLink()) continue;
      const entryRel = `${relDir}/${entry.name}`;
      const entryAbs = join(absDir, entry.name);
      if (entry.isDirectory()) {
        if (isExcludedName(entry.name, true)) {
          skippedDirs.push({ path: entryRel, reason: "excluded_rule" });
          continue;
        }
        const sub = walkStatsOnly(entryAbs, entryRel);
        fileCount += sub.fileCount;
        bytes += sub.bytes;
        mergeLanguages(languages, sub.languages);
      } else if (entry.isFile()) {
        if (isExcludedName(entry.name, false)) {
          skippedFiles.push({ path: entryRel, reason: "excluded_rule" });
          continue;
        }
        try {
          const st = statSync(entryAbs);
          fileCount += 1;
          bytes += st.size;
          const lang = EXT_TO_LANG.get(extname(entry.name).toLowerCase());
          if (lang) languages[lang] = (languages[lang] || 0) + 1;
        } catch {
          // ignore unreadable file
        }
      }
    }
    return { fileCount, bytes, languages };
  }

  const rootNode = walkDir(REPO_ROOT, "", 0);
  readmeIndex.sort((a, b) => a.path.localeCompare(b.path));

  // Emit up to MAX_PREVIEW_BUNDLES code preview JSONs in root priority order.
  previewCandidates.sort((a, b) => a.prio - b.prio || a.relDir.localeCompare(b.relDir));
  let previewCount = 0;
  let totalPreviewBytes = 0;
  for (const cand of previewCandidates) {
    if (previewCount >= MAX_PREVIEW_BUNDLES) break;
    const bundle = buildPreviewBundle(cand.absDir, cand.relDir);
    if (!bundle) continue;
    const slug = dirToSlug(cand.relDir);
    const outPath = join(PREVIEWS_DIR, `${slug}.json`);
    const payload = JSON.stringify(bundle);
    writeFileSync(outPath, payload);
    cand.node.previewUrl = `/repo-explorer/previews/${slug}.json`;
    previewCount += 1;
    totalPreviewBytes += Buffer.byteLength(payload, "utf8");
  }

  const generatedAt = new Date().toISOString();
  const commit = getCommitSha();

  const treePayload = {
    schema_version: 1,
    generated_at: generatedAt,
    commit,
    root: rootNode,
  };

  const allowlistReport = {
    schema_version: 1,
    generated_at: generatedAt,
    commit,
    readme_count: readmeIndex.length,
    truncated_readmes: truncatedReadmes,
    skipped_dir_count: skippedDirs.length,
    skipped_file_count: skippedFiles.length,
    skipped_dirs: skippedDirs.slice(0, 500),
  };

  writeFileSync(
    join(OUT_DIR, "tree.v1.json"),
    JSON.stringify(treePayload, null, 2),
  );
  writeFileSync(
    join(OUT_DIR, "index.v1.json"),
    JSON.stringify(readmeIndex, null, 2),
  );
  writeFileSync(
    join(OUT_DIR, "allowlist-report.v1.json"),
    JSON.stringify(allowlistReport, null, 2),
  );

  const treeBytes = statSync(join(OUT_DIR, "tree.v1.json")).size;
  const indexBytes = statSync(join(OUT_DIR, "index.v1.json")).size;
  const totalReadmeBytes = readmeIndex.reduce((acc, r) => acc + r.bytes, 0);

  console.log(
    [
      `✓ Generated repo-explorer snapshot (commit=${commit})`,
      `  files indexed: ${rootNode.fileCount} (${rootNode.sizeKb} KB total)`,
      `  tree.v1.json:  ${roundKb(treeBytes)} KB`,
      `  index.v1.json: ${roundKb(indexBytes)} KB (${readmeIndex.length} READMEs, ${roundKb(totalReadmeBytes)} KB total)`,
      `  previews:      ${previewCount} bundles (${roundKb(totalPreviewBytes)} KB total, cap=${MAX_PREVIEW_BUNDLES})`,
      `  truncated:     ${truncatedReadmes.length}`,
      `  skipped dirs:  ${skippedDirs.length} | skipped files: ${skippedFiles.length}`,
    ].join("\n"),
  );
}

main();
