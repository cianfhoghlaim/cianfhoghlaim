/**
 * Route lineage registry — "how this page is built".
 *
 * Maps every demo route to the repo paths that inform it across the
 * repo -> data -> infra -> web -> model layers, so the demo teaches how it was
 * built (demo -> repo -> pipeline -> demo). All `path` values are repo-relative
 * and verified by `scripts/check-lineage-paths.mjs`.
 *
 * Note: `src/lib/lineage-registry.ts` is a separate, generated PDF-lineage
 * registry and is intentionally left untouched.
 */

export type LineageLayer = "repo" | "data" | "infra" | "web" | "model";

export interface LineageNode {
  layer: LineageLayer;
  label: string;
  /** Repo-relative path (file or directory). */
  path?: string;
  note: string;
}

export interface RouteLineage {
  routeId: string;
  title: string;
  summary: string;
  learnMore: string;
  nodes: LineageNode[];
  githubBase?: string;
}

export const GITHUB_BLOB_BASE = "https://github.com/cianfhoghlaim/cianfhoghlaim/blob/main/";

const APP = "web/apps/cianfhoghlaim-nua";

// ---- Shared node building blocks -----------------------------------------

const REPO_README: LineageNode = {
  layer: "repo",
  label: "Monorepo README",
  path: "README.md",
  note: "Entry point: layout of dlt_sources, orchestration, bonneagar and web.",
};
const DESIGN_DOC: LineageNode = {
  layer: "repo",
  label: "Design & theses",
  path: "docs/DESIGN-AND-THESES.md",
  note: "Why the platform is shaped this way.",
};
const DLT: LineageNode = {
  layer: "data",
  label: "DLT sources",
  path: "dlt_sources",
  note: "Offline-first, merge-keyed ingestion into DuckDB / DuckLake.",
};
const DLT_BI: LineageNode = {
  layer: "data",
  label: "British Isles pipelines",
  path: "dlt_sources/british_isles",
  note: "Per-jurisdiction pipelines and the party allowlist fixtures.",
};
const SCHEMAS_NODE: LineageNode = {
  layer: "data",
  label: "Pydantic v2 + HF 4.4 structured schemas",
  path: "schemas_src",
  note: "901 Pydantic v2 models, 452 StrEnums & 556 @structured_extractor specs shared by Python and TypeScript.",
};
const COCOINDEX: LineageNode = {
  layer: "data",
  label: "CocoIndex flows",
  path: "cocoindex_flows",
  note: "Incremental embedding / indexing flows into LanceDB.",
};
const DAGSTER: LineageNode = {
  layer: "infra",
  label: "Dagster definitions",
  path: "orchestration/defs",
  note: "Layered asset graph that schedules the pipelines.",
};
const STACKS: LineageNode = {
  layer: "infra",
  label: "Bonneagar stacks",
  path: "bonneagar/stacks",
  note: "Docker Compose stacks (Pangolin, Komodo, Dagster, LiteLLM, ...).",
};
const CF_IAC: LineageNode = {
  layer: "infra",
  label: "Cloudflare Pulumi IaC",
  path: "bonneagar/iac/pulumi/cloudflare",
  note: "Edge zone, WAF and redirect rules for demo.cianfhoghlaim.ie.",
};
const ROUTER: LineageNode = {
  layer: "web",
  label: "TanStack router",
  path: `${APP}/src/router.tsx`,
  note: "Explicit route tree for every page of this demo.",
};
const SHELL: LineageNode = {
  layer: "web",
  label: "App shell",
  path: `${APP}/src/components/CianfhoghlaimOS.tsx`,
  note: "Navigation, public-demo mode and live service pulse.",
};
const EDGE_WORKER: LineageNode = {
  layer: "web",
  label: "Edge worker",
  path: `${APP}/worker/edge-worker.ts`,
  note: "Serves read-only /api/* responses from the sanitized snapshot.",
};
const SNAPSHOT: LineageNode = {
  layer: "web",
  label: "Edge snapshot",
  path: `${APP}/public/edge-snapshots/showcase.v1.json`,
  note: "Sanitized, zero-vault JSON feeding the public edge demo.",
};
const SNAPSHOT_GEN: LineageNode = {
  layer: "data",
  label: "Snapshot generator",
  path: "scripts/generate-edge-showcase-snapshot.ts",
  note: "Builds showcase.v1.json from public fixtures only.",
};
const DEPLOY: LineageNode = {
  layer: "infra",
  label: "Edge deploy script",
  path: "scripts/deploy-web-edge.sh",
  note: "Schema check -> snapshot -> build -> wrangler deploy.",
};
const MODEL_TIERS: LineageNode = {
  layer: "model",
  label: "Model registry (Tier 1A/1B/1C, Tier 3)",
  path: "meaisinfhoghlaim/models",
  note: "Gemini 4 Carbon / Neon / Hydrogen, plus local Gemma 4 on :8888.",
};
const ADK: LineageNode = {
  layer: "model",
  label: "ADK agents & tools",
  path: "agents/adk",
  note: "Agent definitions and read-only analytical tools.",
};
const NOTEBOOKS: LineageNode = {
  layer: "data",
  label: "Marimo notebooks",
  path: "notebooks",
  note: "Reactive dashboards, exported to WASM for the public demo.",
};

function lineage(
  routeId: string,
  title: string,
  summary: string,
  learnMore: string,
  nodes: LineageNode[],
): RouteLineage {
  return { routeId, title, summary, learnMore, nodes, githubBase: GITHUB_BLOB_BASE };
}

function routeFile(file: string, note: string): LineageNode {
  return { layer: "web", label: `Route: ${file.split("/").pop()}`, path: `${APP}/src/routes/${file}`, note };
}

const CIANCHOSAINT_ROUTE_NODES: LineageNode[] = [
  {
    layer: "data",
    label: "Instagram profile case study",
    path: "dlt_sources/instagram_profile_case_study.py",
    note: "Offline manifests -> profiles, posts, media_items, discourse_records.",
  },
  {
    layer: "data",
    label: "Unified party evidence",
    path: "dlt_sources/british_isles/unified_party_evidence.py",
    note: "Website + Instagram + PUBLIC Deep Research merged per party.",
  },
  {
    layer: "model",
    label: "Party analytics tools",
    path: "agents/adk/tools/british_isles_party_analytics.py",
    note: "Neutral counts, date ranges and attributed excerpts.",
  },
  {
    layer: "model",
    label: "Party discourse statistics",
    path: "agents/adk/tools/party_discourse_statistics.py",
    note: "Source-diversity entropy and Jaccard term overlap.",
  },
  {
    layer: "infra",
    label: "Dagster instagram_case_study",
    path: "orchestration/defs/1_ingestion/instagram_case_study",
    note: "Assets, attribution check, STOPPED sensor and weekly schedule.",
  },
  {
    layer: "repo",
    label: "Self-directed research guide",
    path: "sruth/cianchosaint/docs/SELF_DIRECTED_POLITICAL_RESEARCH.md",
    note: "Multi-source balance protocol anyone can reproduce.",
  },
];

export const ROUTE_LINEAGE: Record<string, RouteLineage> = {
  showcase: lineage(
    "showcase",
    "Platform showcase",
    "The guided tour: every card links back to the repo path that produced it.",
    "docs/DESIGN-AND-THESES.md",
    [
      REPO_README, DLT, SCHEMAS_NODE, COCOINDEX, DAGSTER, STACKS,
      SNAPSHOT_GEN, SNAPSHOT, EDGE_WORKER, DEPLOY, MODEL_TIERS,
      routeFile("showcase.tsx", "This page."),
    ],
  ),
  ops: lineage(
    "ops",
    "Platform ops",
    "Two-node control pane: stack catalogue, architecture planes and dry-run actions.",
    "bonneagar/stacks",
    [
      STACKS, CF_IAC,
      { layer: "infra", label: "Dagster OCI compose", path: "bonneagar/stacks/dagster/compose.oci.yaml", note: "Orchestrator on arm1-oci." },
      { layer: "infra", label: "Pangolin stack", path: "bonneagar/stacks/pangolin", note: "Identity-aware tunnelling." },
      { layer: "infra", label: "Komodo stack", path: "bonneagar/stacks/komodo", note: "GitOps deployment control." },
      EDGE_WORKER,
      routeFile("ops.tsx", "Read-only on the public edge; mutations stay behind Pangolin."),
    ],
  ),
  education: lineage(
    "education",
    "British Isles education hub",
    "Curricula and exam material across eight jurisdictions.",
    "dlt_sources/british_isles",
    [
      DLT_BI, SCHEMAS_NODE, COCOINDEX, NOTEBOOKS, DAGSTER, SNAPSHOT,
      routeFile("education.tsx", "Education hub page."),
    ],
  ),
  cianchosaint: lineage(
    "cianchosaint",
    "Cianchosaint public OSINT",
    "Zone A public-source research hub with a multi-source balance protocol.",
    "sruth/cianchosaint/docs/SELF_DIRECTED_POLITICAL_RESEARCH.md",
    [
      ...CIANCHOSAINT_ROUTE_NODES,
      { layer: "repo", label: "Cianchosaint vertical", path: "sruth/cianchosaint", note: "Vertical package for this hub." },
      routeFile("(researcher)/cianchosaint.tsx", "Hub page; Zone B content is edge-gated."),
    ],
  ),
  "cianchosaint-workbench": lineage(
    "cianchosaint-workbench",
    "Cianchosaint workbench",
    "Analyst workbench; sensitive tabs are available only over a private network.",
    "sruth/cianchosaint",
    [
      { layer: "repo", label: "Cianchosaint vertical", path: "sruth/cianchosaint", note: "Vertical package." },
      { layer: "data", label: "Cianchosaint DLT sources", path: "sruth/cianchosaint/dlt_sources", note: "Vertical-local pipelines." },
      EDGE_WORKER,
      routeFile("cianchosaint-workbench.tsx", "Edge-snapshot aware workbench."),
    ],
  ),
  "cianchosaint-elections": lineage(
    "cianchosaint-elections",
    "Elections & census atlas",
    "Electoral and census geography for upcoming British Isles elections.",
    "sruth/cianchosaint",
    [
      { layer: "repo", label: "Cianchosaint vertical", path: "sruth/cianchosaint", note: "Election and census sources." },
      NOTEBOOKS,
      routeFile("cianchosaint-elections.tsx", "Atlas page."),
    ],
  ),
  ciandlithe: lineage(
    "ciandlithe",
    "Ciandlithe statutory hub",
    "Statutory cross-walks and jurisprudence across three jurisdictions.",
    "sruth/ciandlithe",
    [
      { layer: "repo", label: "Ciandlithe vertical", path: "sruth/ciandlithe", note: "Vertical package." },
      DLT, SCHEMAS_NODE, SNAPSHOT,
      routeFile("(researcher)/ciandlithe.tsx", "Hub page."),
    ],
  ),
  "ciandlithe-workbench": lineage(
    "ciandlithe-workbench",
    "Ciandlithe case workbench",
    "Case workbench; vault-backed tabs are not served on the public edge.",
    "sruth/ciandlithe",
    [
      { layer: "repo", label: "Ciandlithe vertical", path: "sruth/ciandlithe", note: "Vertical package." },
      EDGE_WORKER,
      routeFile("ciandlithe-workbench.tsx", "Workbench page."),
    ],
  ),
  ciancheiltis: lineage(
    "ciancheiltis",
    "Ciancheiltis languages",
    "Celtic and vernacular language corpora, HTR and dialect-aware speech.",
    "sruth/ciancheiltis",
    [
      { layer: "repo", label: "Ciancheiltis vertical", path: "sruth/ciancheiltis", note: "Vertical package." },
      DLT, SCHEMAS_NODE, MODEL_TIERS,
      routeFile("ciancheiltis.tsx", "Workbench page."),
    ],
  ),
  provenance: lineage(
    "provenance",
    "Syllabus provenance",
    "Source lineage and verification for every syllabus document.",
    "dlt_sources/british_isles",
    [
      DLT_BI, SCHEMAS_NODE,
      { layer: "web", label: "Generated PDF lineage registry", path: `${APP}/src/lib/lineage-registry.ts`, note: "Generated by schema:generate; drift-gated in CI." },
      routeFile("provenance.tsx", "Provenance page."),
    ],
  ),
  portfolio: lineage(
    "portfolio",
    "Portfolio",
    "Public portfolio view backed by the same lakehouse conventions.",
    "dlt_sources",
    [DLT, SNAPSHOT, routeFile("portfolio/index.tsx", "Portfolio page.")],
  ),
  "tuatha-atlas": lineage(
    "tuatha-atlas",
    "Túatha atlas",
    "Dual-world historical atlas tied to syllabus content.",
    "sruth/tuatha",
    [
      { layer: "repo", label: "Túatha vertical", path: "sruth/tuatha", note: "Game and atlas package." },
      DLT_BI, routeFile("tuatha-atlas.tsx", "Atlas page."),
    ],
  ),
  "ipad-exams": lineage(
    "ipad-exams",
    "iPad exam studio",
    "Handwriting-first exam annotation over rendered PDF pages.",
    "meaisinfhoghlaim",
    [
      { layer: "model", label: "OCR / VLM toolkit", path: "meaisinfhoghlaim", note: "Converters and model registry." },
      MODEL_TIERS,
      { layer: "web", label: "Pencil canvas", path: `${APP}/src/components/workbench/ApplePencilExamCanvas.tsx`, note: "Pointer-event ink capture." },
      routeFile("ipad-exams.tsx", "Studio page."),
    ],
  ),
  hitl: lineage(
    "hitl",
    "HITL studio",
    "Human review of extracted records before they enter the lakehouse.",
    "schemas_src",
    [SCHEMAS_NODE, DAGSTER, MODEL_TIERS, routeFile("hitl.tsx", "Review workbench.")],
  ),
  media: lineage(
    "media",
    "Media studio",
    "Tagging and curation of media descriptors.",
    "dlt_sources",
    [DLT, MODEL_TIERS, routeFile("media.tsx", "Studio page.")],
  ),
  admin: lineage(
    "admin",
    "Admin fleet",
    "Service directory and model registry for the deployed demo fleet.",
    "bonneagar/stacks",
    [STACKS, MODEL_TIERS, DAGSTER, routeFile("(admin)/index.tsx", "Admin landing page.")],
  ),
  author: lineage(
    "author",
    "Author studio",
    "Document conversion factory and review studios.",
    "meaisinfhoghlaim",
    [
      { layer: "model", label: "Document converters", path: "meaisinfhoghlaim", note: "Docling / PyMuPDF4LLM based extraction." },
      SCHEMAS_NODE, routeFile("(author)/index.tsx", "Author landing page."),
    ],
  ),
  researcher: lineage(
    "researcher",
    "Researcher search",
    "Hybrid full-text and vector search over the curriculum corpus.",
    "cocoindex_flows",
    [DLT_BI, COCOINDEX, NOTEBOOKS, routeFile("(researcher)/index.tsx", "Researcher landing page.")],
  ),
  crypteolas: lineage(
    "crypteolas",
    "Crypteolas",
    "On-chain, DeFi and Web3 documentation research vertical.",
    "sruth/crypteolas",
    [
      { layer: "repo", label: "Crypteolas vertical", path: "sruth/crypteolas", note: "Vertical package." },
      DLT, routeFile("(researcher)/crypteolas.tsx", "Hub page."),
    ],
  ),
  student: lineage(
    "student",
    "Student explorer",
    "NI and ROI secondary subjects with study plans.",
    "dlt_sources/british_isles",
    [DLT_BI, SCHEMAS_NODE, ROUTER],
  ),
  educator: lineage(
    "educator",
    "Educator parity",
    "Cross-border equivalency between qualification frameworks.",
    "dlt_sources/british_isles",
    [DLT_BI, SCHEMAS_NODE, ROUTER],
  ),
  mmo: lineage(
    "mmo",
    "Túatha MMO",
    "Formative-assessment realms tied to curriculum content.",
    "sruth/tuatha",
    [{ layer: "repo", label: "Túatha vertical", path: "sruth/tuatha", note: "Game package." }, DLT_BI, SHELL],
  ),
};

// Every route also shares the design doc and router as repo/web context.
for (const entry of Object.values(ROUTE_LINEAGE)) {
  if (!entry.nodes.some((n) => n.path === DESIGN_DOC.path)) entry.nodes.unshift(DESIGN_DOC);
  if (!entry.nodes.some((n) => n.path === ROUTER.path)) entry.nodes.push(ROUTER);
}

export function getRouteLineage(routeId: string): RouteLineage | undefined {
  return ROUTE_LINEAGE[routeId];
}

export { ADK as ADK_LINEAGE_NODE };
