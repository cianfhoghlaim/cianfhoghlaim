/**
 * Unified Root Showcase & Consolidated Pathway (`/` — `demo.cianfhoghlaim.ie`).
 *
 * Mirrors the Cianfhoghlaim GitHub README structure:
 *   1. Prominent Rough-UI Notice Border & GitHub Link
 *   2. README-Aligned Hero Header & Key Monorepo Metrics
 *   3. Consolidated "Reuse What Fits Your Specialty" Entrypoints (Demo Route + GitHub Dir)
 *   4. Pillar 3: Four Bounded Domain Verticals + Consolidated Platform Tools Directory
 *   5. Pillar 2: 5-Stage Data/ML Core, Working Deep Research Preview, Instagram Official-Media
 *      Case Study & Dagster + OCI GitOps Card
 *   6. Pillar 4: 3-Tier Model Routing & Hard Privacy Boundaries
 *   7. Compact Marimo Notebooks Directory (GitHub .py sources; honest Pyodide export note)
 *   8. Live Sanitized Edge Snapshots (Track 1, Track 2 & Interactive Platform Explorer)
 */
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { InteractivePlatformExplorer } from "../components/architecture/InteractivePlatformExplorer";
import { Track1Sample } from "../components/education/Track1Sample";
import { Track2Preview } from "../components/education/Track2Preview";
import { LeabharlannCatalogExplorer } from "../components/showcase/LeabharlannCatalogExplorer";

const GITHUB_REPO = "https://github.com/cianfhoghlaim/cianfhoghlaim";

const MONOREPO_METRICS = [
  { value: "115", label: "Bonneagar Stacks", sub: "112 with compose.yaml" },
  { value: "901", label: "Pydantic Schemas", sub: "Python + Zod v4 codegen" },
  { value: "1,159", label: "Dagster Assets", sub: "145 defs.yaml components" },
  { value: "110", label: "Agent Skills", sub: "SKILL.md playbooks" },
  { value: "8", label: "Subnations", sub: "British Isles coverage" },
] as const;

const SPECIALTY_ENTRYPOINTS = [
  {
    specialty: "Zero-Trust DevOps & GitOps",
    demoTo: "/ops",
    demoLabel: "Open Ops",
    githubHref: `${GITHUB_REPO}/tree/main/bonneagar`,
    githubLabel: "bonneagar/",
    borrow:
      "6-file GOLD_STANDARD compose stacks, Pangolin EE 1.28.3, Komodo v2.4 Ed25519 GitOps, Infisical + RAM-only Locket sidecars, and self-hosted Pulumi.",
  },
  {
    specialty: "Local-First Lakehouse & DLT",
    demoTo: "/researcher",
    demoLabel: "Lakehouse Search",
    githubHref: `${GITHUB_REPO}/tree/main/dlt_sources`,
    githubLabel: "dlt_sources/",
    borrow:
      "ClickHouse-free ARM64 Lakehouse (DuckLake, Garage S3, Lakekeeper Iceberg, LanceDB EmbeddingGemma-2, FalkorDB/Memgraph), CocoIndex 1.4 & Códeolas.",
  },
  {
    specialty: "Multimodal PDF/OCR & Pydantic v2",
    demoTo: "/structured-lab",
    demoLabel: "Structured Lab",
    githubHref: `${GITHUB_REPO}/tree/main/schemas_src`,
    githubLabel: "schemas_src/",
    borrow:
      "LazyPDFFactory (Docling + VLM ensemble), 901 typed Pydantic v2 models + 556 @structured_extractor callables emitting Zod v4 + JSON Schema 2020-12, and RAGAS @asset_check gates.",
  },
  {
    specialty: "Agentic UI & Bombadil Fuzzing",
    demoTo: "/hitl",
    demoLabel: "HITL Studio",
    githubHref: `${GITHUB_REPO}/tree/main/web/apps/cianfhoghlaim-nua`,
    githubLabel: "cianfhoghlaim-nua/",
    borrow:
      "React 19 + TanStack Start + Hono/oRPC + CopilotKit + AG-UI 1.0 + A2UI catalogs, Cloudflare Free-Tier Edge Workers & Antithesis Bombadil LTL testing.",
  },
  {
    specialty: "Antigravity, Gemini 4 & Gemma 4",
    demoTo: "/admin",
    demoLabel: "Model Fleet",
    githubHref: `${GITHUB_REPO}/blob/main/docs/ANTIGRAVITY-AND-ECOSYSTEM.md`,
    githubLabel: "docs/ANTIGRAVITY",
    borrow:
      "110 progressive-disclosure skills, /run-workflow scripts, Paseo (agy acp) worktrees & strict 3-tier routing (Gemini 4 → Vertex → local Gemma 4 :8888).",
  },
  {
    specialty: "Celtic NLP, Law, OSINT & MMO",
    demoTo: "/ciancheiltis",
    demoLabel: "Ciancheiltis",
    githubHref: `${GITHUB_REPO}/tree/main/sruth`,
    githubLabel: "sruth/*",
    borrow:
      "8 British Isles vernaculars & HTR, ROI/NI/ENG comparative statutory matrix, Two-Zone OSINT & PR-STV/FPTP atlas, plus Rust SpacetimeDB + PixiJS MMO.",
  },
] as const;

const VERTICAL_GROUPS = [
  {
    id: "cianfhoghlaim",
    badge: "ROOT · ALL 8 BRITISH ISLES SUBNATIONS",
    badgeClass: "bg-emerald-100 text-emerald-900",
    title: "Cianfhoghlaim · Education & Túatha",
    summary:
      "IE, NIR, ENG, SCT, WLS, IMN, JEY & GGY across Early Years to Higher Ed — 5,194 hydrated PDFs, 48 NCCE equivalencies, 26 NI↔ROI crosswalks & Túatha 2.5D/3D realms.",
    githubHref: `${GITHUB_REPO}/tree/main/sruth/tuatha`,
    links: [
      { to: "/education", label: "Education Hub" },
      { to: "/student", label: "NI+ROI Student" },
      { to: "/educator", label: "Educator Parity" },
      { to: "/provenance", label: "Provenance" },
      { to: "/ipad-exams", label: "iPad Exams" },
      { to: "/tuatha-atlas", label: "Túatha Atlas" },
      { to: "/mmo", label: "Túatha MMO" },
    ],
  },
  {
    id: "cianchosaint",
    badge: "ROI · NI · ENGLAND · TWO-ZONE",
    badgeClass: "bg-amber-100 text-amber-900",
    title: "Cianchosaint · OSINT, Policing & HMGCC",
    summary:
      "Zone-A public OSINT across Oireachtas/Garda, Stormont/PSNI & Westminster/HMGCC Counterfeit Phone Deep Research, 2027–2029 Elections Atlas & Zone-B Vault (:8888).",
    githubHref: `${GITHUB_REPO}/tree/main/sruth/cianchosaint`,
    links: [
      { to: "/cianchosaint", label: "OSINT Hub" },
      { to: "/cianchosaint-elections", label: "2027 Elections" },
      { to: "/cianchosaint-workbench", label: "Zone-B Workbench" },
    ],
  },
  {
    id: "ciancheiltis",
    badge: "ALL 8 INSULAR VERNACULARS",
    badgeClass: "bg-teal-100 text-teal-900",
    title: "Ciancheiltis · Languages, HTR & Speech",
    summary:
      "Gaeilge (3 dialects), Gàidhlig, Cymraeg, Gaelg, Kernewek, Ulster-Scots/Scots, Jèrriais/Guernésiais & Brezhoneg via Gaois, Dúchas Seanchló HTR & CLARIN-UK.",
    githubHref: `${GITHUB_REPO}/tree/main/sruth/ciancheiltis`,
    links: [
      { to: "/ciancheiltis", label: "8-Vernacular Workbench" },
      { to: "/researcher", label: "Hybrid Search" },
      { to: "/mmo", label: "1.5× ANAM Bonus" },
    ],
  },
  {
    id: "ciandlithe",
    badge: "ROI · NI · ENGLAND · BLIG v1",
    badgeClass: "bg-indigo-100 text-indigo-900",
    title: "Ciandlithe · Statutory & Jurisprudence",
    summary:
      "Comparative statutory cross-walk across 6 domains (AI/Copyright TDM, Higher Ed/Ombudsman, Windsor Framework/GFA, Disability, GDPR/FOI, Housing) & 634-citation graph.",
    githubHref: `${GITHUB_REPO}/tree/main/sruth/ciandlithe`,
    links: [
      { to: "/ciandlithe", label: "Law Hub" },
      { to: "/ciandlithe-workbench", label: "Zone-B Case Vault" },
    ],
  },
] as const;

const PLATFORM_TOOLS = [
  { to: "/ops", label: "Two-Node Ops", desc: "arm1-oci ↔ bunchloch, Bonneagar stacks & storage map" },
  { to: "/admin", label: "Admin Fleet", desc: "Self-hosted UIs, endpoints & MODEL_REGISTRY" },
  { to: "/researcher", label: "Lakehouse & Flows", desc: "DuckLake/LanceDB search & DLT/CocoIndex status" },
  { to: "/author", label: "Author Studio", desc: "Docling/PyMuPDF extraction & Gradio fleet" },
  { to: "/media", label: "Media Studio", desc: "Visual tagging & curation pipeline" },
  { to: "/hitl", label: "HITL Studio", desc: "Human-in-the-loop review workbench" },
] as const;

const PIPELINE_STAGES = [
  { stage: "1. Ingest", pkg: "dlt 1.33+", path: "dlt_sources/", detail: "Cache-first portals, APIs & filesystem" },
  { stage: "2. Extract", pkg: "Pydantic v2 + HF", path: "schemas_src/", detail: "LazyPDFFactory + 901 typed schemas" },
  { stage: "3. Index", pkg: "CocoIndex 1.4", path: "cocoindex_flows/", detail: "embeddinggemma-2 (768-d) incremental" },
  { stage: "4. Store", pkg: "DuckLake 1.0+", path: "bonneagar/stacks/lakehouse/", detail: "DuckDB + Garage S3 + LanceDB + Graph" },
  { stage: "5. Serve", pkg: "Dagster 1.13+", path: "orchestration/", detail: "Marimo, ADK 2.16+ & TanStack Start" },
] as const;

interface InstagramCaseStudyAccount {
  handle: string;
  entity: string;
  kind: string;
  followers: string;
  postsObserved: number;
  note: string;
}

interface InstagramCaseStudySnapshot {
  snapshotDate: string;
  verifiedAccounts: number;
  observedPosts: number;
  accounts: InstagramCaseStudyAccount[];
}

const DEFAULT_INSTAGRAM_CASE_STUDY: InstagramCaseStudySnapshot = {
  snapshotDate: "2026-12-24",
  verifiedAccounts: 3,
  observedPosts: 18,
  accounts: [
    {
      handle: "@thesnp",
      entity: "Scottish National Party",
      kind: "Political Party · Scotland (Holyrood)",
      followers: "95.1k",
      postsObserved: 6,
      note: "Verified handle in allowlist_parties.yaml (corrected 2026-12-24).",
    },
    {
      handle: "@plaidcymruwales",
      entity: "Plaid Cymru — Party of Wales",
      kind: "Political Party · Wales (Senedd)",
      followers: "73.4k",
      postsObserved: 6,
      note: "Verified handle linked from plaid.cymru (corrected 2026-12-24).",
    },
    {
      handle: "@welshgovernment",
      entity: "Welsh Government",
      kind: "Executive / Civil Service · Wales (distinct from Plaid Cymru & Welsh Labour)",
      followers: "21.2k",
      postsObserved: 6,
      note: "Public-service & bilingual cultural communications.",
    },
  ],
};

const MODEL_TIERS = [
  { tier: "Tier 1A", name: "Gemini 4 Carbon", role: "Architecture, OpenSpec v2.3, legal/security reasoning" },
  { tier: "Tier 1B", name: "Gemini 4 Neon", role: "Default multimodal, Vision/OCR & structured extraction" },
  { tier: "Tier 1C", name: "Gemini 4 Hydrogen", role: "High-fan-out sweeps, YAML migrations & link checks" },
  { tier: "Tier 2", name: "Vertex AI Gemini", role: "Enterprise cloud fallback via ADC" },
  { tier: "Tier 3", name: "Local Gemma 4 (:8888)", role: "Zero-egress private stedding/ vaults & offline OCR" },
] as const;

const NOTEBOOK_SOURCES = [
  "19_ireland_pipeline_dashboard",
  "20_england_pipeline_dashboard",
  "21_sct_wls_ni_pipeline_dashboard",
  "22_crown_dependencies_dashboard",
  "23_8_jurisdiction_overview",
  "24_deployment_control_panel",
  "26_aistear_dashboard",
  "27_primary_dashboard",
  "40_leaving_cert_subject_panel",
  "43_tuatha_historical_and_syllabus_atlas",
  "44_cianchosaint_elections_and_census_atlas",
  "46_deep_research_e2e_pipeline_ducklake",
  "celtic_languages",
  "corpus_overview",
  "irish_law",
  "sync_health",
] as const;

type TourLayer = "repo" | "data" | "infra" | "web" | "model";

const RECURSIVE_TOUR: ReadonlyArray<{
  layer: TourLayer;
  title: string;
  what: string;
  paths: ReadonlyArray<{ label: string; path: string }>;
  pages: ReadonlyArray<{ to: string; label: string }>;
}> = [
  {
    layer: "repo",
    title: "1 · The monorepo is the source of truth",
    what: "One polyglot repo (bun + uv + turbo + mise) holds code, schemas, infra and 110 agent skills. Every page in this demo names the files that produced it.",
    paths: [
      { label: "README.md", path: "README.md" },
      { label: "docs/DESIGN-AND-THESES.md", path: "docs/DESIGN-AND-THESES.md" },
      { label: "openspec/", path: "openspec" },
    ],
    pages: [{ to: "/provenance", label: "Provenance" }],
  },
  {
    layer: "data",
    title: "2 · Pipelines turn documents into typed data",
    what: "dlt ingests, Pydantic v2 + HF Transformers extract typed records, CocoIndex embeds, DuckLake + LanceDB store, Dagster schedules. The results are what the education and research pages read.",
    paths: [
      { label: "dlt_sources/", path: "dlt_sources" },
      { label: "schemas_src/", path: "schemas_src" },
      { label: "cocoindex_flows/", path: "cocoindex_flows" },
      { label: "orchestration/", path: "orchestration" },
    ],
    pages: [
      { to: "/researcher", label: "Lakehouse & Flows" },
      { to: "/education", label: "Education" },
      { to: "/cianchosaint", label: "Public research" },
    ],
  },
  {
    layer: "infra",
    title: "3 · Infrastructure runs it, declaratively",
    what: "Compose stacks with GitOps (Komodo), zero-trust access (Pangolin) and secrets (Infisical + Locket) on a 24/7 ARM node, paired with a local GPU workstation.",
    paths: [
      { label: "bonneagar/stacks/", path: "bonneagar/stacks" },
      { label: "bonneagar/iac/", path: "bonneagar/iac" },
    ],
    pages: [
      { to: "/ops", label: "Two-Node Ops" },
      { to: "/admin", label: "Self-Hosted UIs" },
    ],
  },
  {
    layer: "web",
    title: "4 · The web layer renders sanitized snapshots",
    what: "TanStack Start + React 19 with CopilotKit/AG-UI. The public edge serves a read-only JSON snapshot; private vault data never leaves the local node.",
    paths: [
      { label: "web/apps/cianfhoghlaim-nua/", path: "web/apps/cianfhoghlaim-nua" },
      { label: "showcase.v1.json", path: "web/apps/cianfhoghlaim-nua/public/edge-snapshots/showcase.v1.json" },
    ],
    pages: [
      { to: "/author", label: "Author Studio" },
      { to: "/hitl", label: "HITL Studio" },
    ],
  },
  {
    layer: "model",
    title: "5 · Models are routed in tiers",
    what: "Gemini 4 Carbon / Neon / Hydrogen for cloud work, Vertex as fallback, and local Gemma 4 on :8888 for anything that must stay on the machine.",
    paths: [{ label: "docs/ANTIGRAVITY-AND-ECOSYSTEM.md", path: "docs/ANTIGRAVITY-AND-ECOSYSTEM.md" }],
    pages: [{ to: "/admin", label: "Model Fleet" }],
  },
];

export function ShowcasePage(): React.ReactElement {
  const [igCaseStudy, setIgCaseStudy] = React.useState<InstagramCaseStudySnapshot>(
    DEFAULT_INSTAGRAM_CASE_STUDY,
  );

  React.useEffect(() => {
    const controller = new AbortController();
    fetch("/edge-snapshots/showcase.v1.json", { signal: controller.signal })
      .then((res) => (res.ok ? res.json() : null))
      .then(
        (
          data: {
            instagram_case_study?: {
              snapshot_date?: string;
              verified_accounts?: number;
              observed_posts?: number;
              accounts?: Array<{
                handle?: string;
                entity?: string;
                kind?: string;
                followers?: string;
                posts_observed?: number;
                note?: string;
              }>;
            };
          } | null,
        ) => {
          const ig = data?.instagram_case_study;
          if (!ig || !Array.isArray(ig.accounts) || ig.accounts.length === 0) return;
          setIgCaseStudy({
            snapshotDate: ig.snapshot_date ?? DEFAULT_INSTAGRAM_CASE_STUDY.snapshotDate,
            verifiedAccounts: ig.verified_accounts ?? ig.accounts.length,
            observedPosts:
              ig.observed_posts ??
              ig.accounts.reduce((sum, a) => sum + (a.posts_observed ?? 0), 0),
            accounts: ig.accounts.map((a) => ({
              handle: a.handle ?? "",
              entity: a.entity ?? "",
              kind: a.kind ?? "",
              followers: a.followers ?? "",
              postsObserved: a.posts_observed ?? 0,
              note: a.note ?? "",
            })),
          });
        },
      )
      .catch(() => {
        // Keep static SSR/fallback values when snapshot fetch is unavailable
      });
    return () => controller.abort();
  }, []);

  return (
    <div className="space-y-8">
      {/* 1. Prominent Top Notice Border — Rough UI Disclaimer & GitHub Link */}
      <aside
        aria-label="Project notice and GitHub repository"
        className="flex flex-col gap-3 rounded-xl border-2 border-amber-500 bg-amber-50 px-5 py-4 text-slate-900 shadow-sm sm:flex-row sm:items-center sm:justify-between"
      >
        <div className="space-y-1">
          <p className="text-xs font-bold uppercase tracking-wide text-amber-900">
            Rough Preview UI — Not an Indication of Future UI
          </p>
          <p className="text-sm leading-snug text-slate-800">
            This demo is a <strong>rough working interface</strong> shared to give useful
            information about the project, architecture, and data pipelines—it does not represent
            the final design or future UI.
          </p>
        </div>
        <a
          href={GITHUB_REPO}
          target="_blank"
          rel="noreferrer"
          className="inline-flex shrink-0 items-center justify-center rounded-lg border-2 border-slate-900 bg-slate-900 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:border-indigo-700 hover:bg-indigo-700"
        >
          github.com/cianfhoghlaim/cianfhoghlaim ↗
        </a>
      </aside>

      {/* 2. README-Aligned Hero Header & Monorepo Metrics */}
      <header className="rounded-2xl border border-slate-200 bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950 p-6 text-white shadow-sm space-y-5">
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
            <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-emerald-200 ring-1 ring-emerald-400/30">
              Living Research Monorepo · Active WIP through 2027
            </span>
            <span className="rounded-full bg-cyan-500/20 px-2.5 py-0.5 text-cyan-200 ring-1 ring-cyan-400/30">
              arm1-oci (24/7) ↔ bunchloch M4 Max (:8888)
            </span>
            <span className="rounded-full bg-indigo-500/20 px-2.5 py-0.5 text-indigo-200 ring-1 ring-indigo-400/30">
              Zero-Vault Public Edge Snapshot
            </span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Cianfhoghlaim
          </h1>
          <p className="max-w-4xl text-sm leading-relaxed text-slate-300">
            Polyglot monorepo (<code>bun</code> + <code>uv</code> + <code>turbo</code> +{" "}
            <code>mise</code>) for self-hosted zero-trust infrastructure, domain-transferable
            AI/data engineering, and bounded British Isles verticals—serving sanitized read-only
            snapshots at <code>demo.cianfhoghlaim.ie</code>.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {MONOREPO_METRICS.map((m) => (
            <div
              key={m.label}
              className="rounded-xl border border-white/10 bg-white/5 px-3.5 py-2.5"
            >
              <div className="text-xl font-bold tracking-tight text-white">{m.value}</div>
              <div className="text-[11px] font-semibold text-slate-200">{m.label}</div>
              <div className="text-[10px] text-slate-400">{m.sub}</div>
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          {[
            ["Documentation Hub", `${GITHUB_REPO}/blob/main/docs/README.md`],
            ["Infrastructure & Deployment", `${GITHUB_REPO}/blob/main/docs/INFRASTRUCTURE-AND-DEPLOYMENT.md`],
            ["Monorepo & sruth/*", `${GITHUB_REPO}/blob/main/docs/MONOREPO-AND-SRUTH.md`],
            ["Antigravity Playbook", `${GITHUB_REPO}/blob/main/docs/ANTIGRAVITY-AND-ECOSYSTEM.md`],
            ["OpenSpec Roadmap", `${GITHUB_REPO}/blob/main/openspec/ACTIVE_ROADMAP.md`],
          ].map(([label, href]) => (
            <a
              key={href}
              href={href}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg border border-white/15 bg-white/10 px-3 py-1.5 font-medium text-slate-100 transition hover:border-indigo-300 hover:bg-white/20"
            >
              {label} ↗
            </a>
          ))}
        </div>
      </header>

      {/* 0. Purpose + Guided Recursive Tour */}
      <section aria-labelledby="tour-heading" className="space-y-4">
        <div className="space-y-1">
          <p className="cf-eyebrow">Guided tour · demo → repo → pipeline → demo</p>
          <h2 id="tour-heading" className="cf-display text-2xl font-bold">
            Every page here shows how it was built
          </h2>
          <p className="cf-muted max-w-3xl text-sm">
            Follow the five layers below. Each links to the exact repo paths and to the pages that
            visualise that layer; every page also carries a “How this page is built” panel.
          </p>
        </div>
        <ol className="grid grid-cols-1 gap-3 lg:grid-cols-2">
          {RECURSIVE_TOUR.map((step) => (
            <li key={step.layer} className="cf-card space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-bold">{step.title}</h3>
                <span className={`cf-layer-${step.layer}`}>{step.layer}</span>
              </div>
              <p className="cf-muted text-xs leading-relaxed">{step.what}</p>
              <ul className="flex flex-wrap gap-1.5">
                {step.paths.map((p) => (
                  <li key={p.path}>
                    <a
                      href={`${GITHUB_REPO}/blob/main/${p.path}`}
                      target="_blank"
                      rel="noreferrer"
                      className="cf-chip font-mono hover:underline"
                    >
                      {p.label} ↗
                    </a>
                  </li>
                ))}
              </ul>
              <div className="flex flex-wrap gap-1.5 border-t pt-2.5" style={{ borderColor: "var(--cf-border)" }}>
                <span className="cf-muted self-center text-[11px] font-semibold">See it in the demo:</span>
                {step.pages.map((pg) => (
                  <Link key={pg.to} to={pg.to as never} className="cf-btn">
                    {pg.label} →
                  </Link>
                ))}
              </div>
            </li>
          ))}
        </ol>
      </section>


      {/* 3. Reuse What Fits Your Specialty (Consolidated Demo + GitHub Entrypoints) */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-lg font-bold text-slate-900">
            Reuse What Fits Your Specialty or Tangent
          </h2>
          <span className="text-xs text-slate-500">
            Each card pairs a live demo route with its standalone GitHub directory
          </span>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {SPECIALTY_ENTRYPOINTS.map((item) => (
            <div
              key={item.specialty}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-xs space-y-3"
            >
              <div className="space-y-1.5">
                <h3 className="text-sm font-bold text-slate-900">{item.specialty}</h3>
                <p className="text-xs leading-relaxed text-slate-600">{item.borrow}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <Link
                  to={item.demoTo as never}
                  className="rounded-lg bg-slate-900 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-indigo-700"
                >
                  {item.demoLabel} →
                </Link>
                <a
                  href={item.githubHref}
                  target="_blank"
                  rel="noreferrer"
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 font-mono text-[10px] font-semibold text-slate-700 hover:border-indigo-300 hover:text-indigo-700"
                >
                  {item.githubLabel} ↗
                </a>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 4. Pillar 3 — Four Bounded Domain Verticals + Platform Tools */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-lg font-bold text-slate-900">
            Bounded Domain Verticals (<code>sruth/*</code>) &amp; Consolidated Pages
          </h2>
          <span className="text-xs text-slate-500">
            Zero cross-imports between verticals · All demo routes grouped by domain
          </span>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {VERTICAL_GROUPS.map((v) => (
            <div
              key={v.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <span
                    className={
                      "inline-block rounded-full px-2.5 py-0.5 text-[10px] font-bold tracking-wide " +
                      v.badgeClass
                    }
                  >
                    {v.badge}
                  </span>
                  <a
                    href={v.githubHref}
                    target="_blank"
                    rel="noreferrer"
                    className="text-[11px] font-semibold text-slate-500 hover:text-indigo-700"
                  >
                    Source ↗
                  </a>
                </div>
                <h3 className="text-base font-bold text-slate-900">{v.title}</h3>
                <p className="text-xs leading-relaxed text-slate-600">{v.summary}</p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {v.links.map((lnk, idx) => (
                  <Link
                    key={lnk.to + lnk.label}
                    to={lnk.to as never}
                    className={
                      idx === 0
                        ? "rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                        : "rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-slate-700 hover:border-indigo-300 hover:text-indigo-700"
                    }
                  >
                    {lnk.label}
                    {idx === 0 ? " →" : ""}
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* Consolidated Platform & Data Tools Strip */}
        <div className="grid grid-cols-2 gap-2.5 md:grid-cols-3 lg:grid-cols-6">
          {PLATFORM_TOOLS.map((tool) => (
            <Link
              key={tool.to}
              to={tool.to as never}
              className="rounded-xl border border-slate-200 bg-white p-3 transition hover:border-indigo-300 hover:bg-indigo-50/30"
            >
              <div className="text-xs font-bold text-slate-900">{tool.label} →</div>
              <div className="mt-0.5 text-[10px] leading-snug text-slate-500">{tool.desc}</div>
            </Link>
          ))}
        </div>
      </section>

      {/* 5. Pillar 2 — 5-Stage Data Pipeline & Working Previews */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-lg font-bold text-slate-900">
            5-Stage Data Engineering, Lakehouse &amp; Case Studies
          </h2>
          <a
            href="/notebooks/deep-research-ducklake.html"
            target="_blank"
            rel="noreferrer"
            className="text-xs font-semibold text-indigo-700 hover:underline"
          >
            Open Working Deep Research DuckLake View ↗
          </a>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs space-y-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div className="text-xs font-bold uppercase tracking-wide text-slate-700">
              <code>github.com/cianfhoghlaim/leabharlann</code> — Read-Only Corpus &amp; Subdirectories
              (2,419 files · ~3.48 GB)
            </div>
            <a
              href="https://github.com/cianfhoghlaim/leabharlann"
              target="_blank"
              rel="noreferrer"
              className="text-[11px] font-medium text-indigo-700 hover:underline"
            >
              github.com/cianfhoghlaim/leabharlann ↗
            </a>
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {[
              {
                dir: "ollscoil_na_gaillimhe/",
                href: "https://github.com/cianfhoghlaim/leabharlann/tree/main/ollscoil_na_gaillimhe",
                stats: "1,885 files · 2.2G",
                sub: "education/ · irish/ · mata/ · past/ · software_development/",
                desc: "UoG archive (BA Maths & Education, HDip Software Design, Diploma sa Ghaeilge C1) feeding the Tertiary-Level Personal Archive Pipeline.",
              },
              {
                dir: "gemini_deep_research/",
                href: "https://github.com/cianfhoghlaim/leabharlann/tree/main/gemini_deep_research",
                stats: "235 files · 81M",
                sub: "culture/ · law/ · medical/ · politics/ · technology/",
                desc: "Two-zone AI research corpus indexed in notebook 46 — browse every subdirectory & file summary below.",
              },
              {
                dir: "zotero/",
                href: "https://github.com/cianfhoghlaim/leabharlann/tree/main/zotero",
                stats: "167 files · 381M",
                sub: "oideachas/",
                desc: "Curated Zotero research bibliography and education literature archive.",
              },
              {
                dir: "gaeilge/",
                href: "https://github.com/cianfhoghlaim/leabharlann/tree/main/gaeilge",
                stats: "78 files · 621M",
                sub: "previews/",
                desc: "Irish-language reference works, grammars, literature, and preview extracts.",
              },
              {
                dir: "aigne/",
                href: "https://github.com/cianfhoghlaim/leabharlann/tree/main/aigne",
                stats: "21 files · 46M",
                sub: "neurogenesis/",
                desc: "Mind, cognition, psychology, and neuroscience reference materials.",
              },
              {
                dir: "mata/",
                href: "https://github.com/cianfhoghlaim/leabharlann/tree/main/mata",
                stats: "17 files · 146M",
                sub: "(top-level mathematics library)",
                desc: "Pure & applied mathematics textbooks and study references.",
              },
            ].map((entry) => (
              <a
                key={entry.dir}
                href={entry.href}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-100 bg-slate-50 p-3 space-y-1 transition hover:border-indigo-300 hover:bg-indigo-50/30"
              >
                <div className="flex items-center justify-between gap-2">
                  <code className="font-bold text-slate-900">{entry.dir} ↗</code>
                  <span className="font-mono text-[10px] text-slate-500">{entry.stats}</span>
                </div>
                <div className="font-mono text-[10px] text-indigo-700">{entry.sub}</div>
                <p className="text-[11px] leading-snug text-slate-600">{entry.desc}</p>
              </a>
            ))}
          </div>
        </div>

        {/* Complete Subdirectory & File Summaries Catalog for gemini_deep_research & ollscoil_na_gaillimhe */}
        <LeabharlannCatalogExplorer />

        <div className="grid grid-cols-2 gap-2.5 md:grid-cols-5">
          {PIPELINE_STAGES.map((st) => (
            <a
              key={st.stage}
              href={`${GITHUB_REPO}/tree/main/${st.path}`}
              target="_blank"
              rel="noreferrer"
              className="rounded-xl border border-slate-200 bg-white p-3 transition hover:border-indigo-300"
            >
              <div className="text-[11px] font-bold text-indigo-700">{st.stage}</div>
              <div className="text-xs font-bold text-slate-900">{st.pkg}</div>
              <div className="mt-0.5 text-[10px] text-slate-500">{st.detail}</div>
            </a>
          ))}
        </div>

        {/* Instagram Official-Media Case Study + Dagster/OCI GitOps */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-block rounded-full bg-sky-100 px-2.5 py-0.5 text-[10px] font-bold tracking-wide text-sky-900">
                  PUBLIC SNAPSHOT · {igCaseStudy.snapshotDate}
                </span>
                <span className="inline-block rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-semibold text-slate-700">
                  {igCaseStudy.verifiedAccounts} Verified Accounts · {igCaseStudy.observedPosts}{" "}
                  Observed Posts
                </span>
              </div>
              <h3 className="text-base font-bold text-slate-900">
                Instagram Official-Media Case Study
              </h3>
              <p className="text-xs leading-relaxed text-slate-600">
                Source-attributed, neutral <code>discourse_records</code> schema grounded in
                verbatim captions and timestamps—distinguishing the{" "}
                <strong>Welsh Government</strong> executive account from{" "}
                <strong>Plaid Cymru</strong> and Welsh Labour. No subjective scores or private
                vault data.
              </p>
              <div className="space-y-2 pt-1">
                {igCaseStudy.accounts.map((acct) => (
                  <div
                    key={acct.handle}
                    className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
                  >
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <span className="font-bold text-slate-900">
                        {acct.handle}{" "}
                        <span className="font-normal text-slate-600">· {acct.entity}</span>
                      </span>
                      <span className="font-mono text-[10px] font-semibold text-slate-500">
                        {acct.followers} followers · {acct.postsObserved} posts
                      </span>
                    </div>
                    <div className="mt-0.5 text-[11px] text-slate-600">{acct.kind}</div>
                    <div className="text-[10px] text-slate-500">{acct.note}</div>
                  </div>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <a
                href={`${GITHUB_REPO}/blob/main/dlt_sources/instagram_profile_case_study.py`}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                DLT Source Code ↗
              </a>
              <a
                href={`${GITHUB_REPO}/blob/main/dlt_sources/british_isles/fixtures/allowlist_parties.yaml`}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-slate-700 hover:border-indigo-300 hover:text-indigo-700"
              >
                allowlist_parties.yaml ↗
              </a>
            </div>
          </div>

          <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-block rounded-full bg-violet-100 px-2.5 py-0.5 text-[10px] font-bold tracking-wide text-violet-900">
                  DAGSTER 1.13 · ORACLE CLOUD GITOPS
                </span>
                <span className="inline-block rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-900">
                  Auto-Discovered Layer 1
                </span>
              </div>
              <h3 className="text-base font-bold text-slate-900">
                Dagster + OCI GitOps Lakehouse Pipeline
              </h3>
              <p className="text-xs leading-relaxed text-slate-600">
                <code>instagram_case_study</code> integrates with{" "}
                <code>orchestration/definitions.py</code> via{" "}
                <code>dg.load_from_defs_folder</code> and runs offline-first against read-only{" "}
                <code>/srv/stedding</code> mounts on <code>arm1-oci</code>.
              </p>
              <dl className="grid grid-cols-1 gap-2 pt-1 text-xs sm:grid-cols-2">
                <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                  <dt className="text-[10px] font-bold uppercase tracking-wide text-slate-500">
                    Assets &amp; Check
                  </dt>
                  <dd className="mt-0.5 font-mono text-[11px] text-slate-800">
                    allowlist · manifests · duckdb · attribution_check
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                  <dt className="text-[10px] font-bold uppercase tracking-wide text-slate-500">
                    Sensor &amp; Schedule
                  </dt>
                  <dd className="mt-0.5 text-[11px] text-slate-800">
                    STOPPED by default · Mon 06:00 Europe/Dublin
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5 sm:col-span-2">
                  <dt className="text-[10px] font-bold uppercase tracking-wide text-slate-500">
                    OCI Mount Topology
                  </dt>
                  <dd className="mt-0.5 font-mono text-[11px] text-slate-800">
                    /srv/stedding:ro → /opt/dagster/storage/instagram_case_study.duckdb
                  </dd>
                </div>
              </dl>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Link
                to={"/ops" as never}
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                Open Platform Ops →
              </Link>
              <a
                href={`${GITHUB_REPO}/blob/main/bonneagar/stacks/dagster/compose.oci.yaml`}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-slate-700 hover:border-indigo-300 hover:text-indigo-700"
              >
                compose.oci.yaml ↗
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* 6. Pillar 4 — 3-Tier AI Routing & Hard Boundaries */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-base font-bold text-slate-900">
            Pillar 4 · 3-Tier Model Routing &amp; Hard Privacy Boundaries
          </h2>
          <span className="text-[11px] text-slate-500">
            <code>leabharlann/</code> read-only · <code>stedding/</code> zero cloud egress
          </span>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-5">
          {MODEL_TIERS.map((t) => (
            <div
              key={t.tier}
              className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
            >
              <div className="text-[10px] font-bold uppercase tracking-wide text-indigo-700">
                {t.tier}
              </div>
              <div className="font-bold text-slate-900">{t.name}</div>
              <div className="mt-0.5 text-[10px] leading-snug text-slate-600">{t.role}</div>
            </div>
          ))}
        </div>
      </section>

      {/* 7. Compact Marimo Notebooks Source Directory (No Broken WASM Toast Trap) */}
      <section className="rounded-xl border border-slate-200 bg-slate-50 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Marimo Reactive Notebooks (<code>notebooks/</code>)
            </h2>
            <p className="text-xs text-slate-600">
              Links open the Python source on GitHub. Static browser WASM exports are being
              rebuilt in CI to remove repo-local imports (<code>No module named &apos;notebooks&apos;</code>).
            </p>
          </div>
          <a
            href="/notebooks/deep-research-ducklake.html"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            Open Working HTML Preview ↗
          </a>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {NOTEBOOK_SOURCES.map((name) => (
            <a
              key={name}
              href={`${GITHUB_REPO}/blob/main/notebooks/${name}.py`}
              target="_blank"
              rel="noreferrer"
              className="rounded-md border border-slate-200 bg-white px-2.5 py-1 font-mono text-[10px] font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
            >
              {name}.py ↗
            </a>
          ))}
        </div>
      </section>

      {/* 8. Live Sanitized Edge Snapshots */}
      <Track1Sample />
      <Track2Preview />
      <InteractivePlatformExplorer />
    </div>
  );
}
