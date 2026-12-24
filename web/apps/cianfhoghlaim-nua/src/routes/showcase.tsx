/**
 * Unified Command Center & Multi-Sruth Platform Showcase (`/`).
 *
 * Presents:
 *   1. Generalized Interactive Platform Infra, Two-Node & Agentic Visualiser
 *   2. Direct capability cards into all 4 Regional/Domain Pillars:
 *      - Cianfhoghlaim (Entire British Isles: all 8 subnations)
 *      - Cianchosaint (ROI + NI + England: OSINT, Policing, 2027 Elections & HMGCC)
 *      - Ciancheiltis (Entire British Isles: 8 vernaculars, Seanchló HTR & TTS)
 *      - Ciandlithe (ROI + NI + England: BLIG v1 Statutes, Deep Research & DocuSeal)
 */
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { InteractivePlatformExplorer } from "../components/architecture/InteractivePlatformExplorer";
import { Track1Sample } from "../components/education/Track1Sample";
import { Track2Preview } from "../components/education/Track2Preview";

const DOMAIN_PILLARS = [
  {
    id: "cianfhoghlaim",
    badge: "ENTIRE BRITISH ISLES · 8 SUBNATIONS",
    badgeClass: "bg-emerald-100 text-emerald-900",
    title: "Cianfhoghlaim · Oideachais & Túatha",
    summary:
      "All 8 British Isles jurisdictions (IE, NIR, ENG, SCT, WLS, IMN, JEY, GGY) across Early Years to Higher Ed, backed by 5,194 hydrated PDFs, 48 Phase-4 NCCE equivalencies, 26 NI↔ROI crosswalks, Gemini Decisions rubric scoring & Túatha 2.5D/3D realms.",
    primaryTo: "/education",
    primaryLabel: "Open 8-Subnation Education Hub →",
    secondaryLinks: [
      { to: "/student", label: "NI+ROI Subject Explorer" },
      { to: "/provenance", label: "Syllabus Provenance" },
      { to: "/tuatha-atlas", label: "Túatha Atlas" },
    ],
  },
  {
    id: "cianchosaint",
    badge: "ROI · NI · ENGLAND · TWO-ZONE",
    badgeClass: "bg-amber-100 text-amber-900",
    title: "Cianchosaint · OSINT, Policing & HMGCC",
    summary:
      "Zone-A staging Lakehouse across Oireachtas/Garda (ROI), Stormont/PSNI/NIPB (NI), and Westminster/NPCC/HMGCC Counterfeit Phone Hardware Anomaly Deep Research (ENG), plus 2027–2029 STV/FPTP Elections Atlas & Zone-B Zero-Egress Ulster Vault (:8888).",
    primaryTo: "/cianchosaint",
    primaryLabel: "Open Tri-Jurisdiction OSINT Hub →",
    secondaryLinks: [
      { to: "/cianchosaint-elections", label: "2027–2029 Elections Atlas" },
      { to: "/cianchosaint-workbench?tab=ulster_map", label: "H3 Road-Risk & HITL (Air-Gap)" },
      { to: "/cianchosaint-workbench", label: "Zone-B Photo Studio" },
    ],
  },
  {
    id: "ciancheiltis",
    badge: "ENTIRE BRITISH ISLES · 8 VERNACULARS",
    badgeClass: "bg-teal-100 text-teal-900",
    title: "Ciancheiltis · Languages, HTR & Folklore",
    summary:
      "Gaeilge (3 dialects), Gàidhlig, Cymraeg, Gaelg, Kernewek, Ulster-Scots/Scots, Jèrriais/Guernésiais & Brezhoneg across Gaois, Dúchas Seanchló HTR, CLARIN-UK, Logainm cognates, HiddenHeritages ATU & Pipecat dialect TTS.",
    primaryTo: "/ciancheiltis",
    primaryLabel: "Open 8-Vernacular Workbench →",
    secondaryLinks: [
      { to: "/mmo", label: "Túatha 1.5× ANAM Bonus" },
      { to: "/researcher", label: "Lakehouse & DLT Flows" },
    ],
  },
  {
    id: "ciandlithe",
    badge: "ROI · NI · ENGLAND · TWO-ZONE BLIG v1",
    badgeClass: "bg-indigo-100 text-indigo-900",
    title: "Ciandlithe · Statutory & Jurisprudence",
    summary:
      "Tri-Jurisdiction statutory cross-walk across 6 domains (AI/Copyright TDM CRRA vs CDPA s.29A, Higher-Ed/Ombudsman/NIPSO/OIA, Windsor Framework/GFA/CTA, Disability, GDPR/FOI, Housing), 634-citation Deep Research graph, DocuSeal templates & Zone-B Vault.",
    primaryTo: "/ciandlithe",
    primaryLabel: "Open Tri-Jurisdiction Law Hub →",
    secondaryLinks: [
      { to: "/ciandlithe-workbench", label: "Zone-B Case Vault (:8888)" },
    ],
  },
] as const;

interface NotebookManifestEntry {
  name: string;
  marimo_version: string;
  real_export: boolean;
  bundle_size_kb: number;
}

const LIVE_DEMO_ROUTES = [
  { to: "/", label: "Showcase", description: "Centralised platform overview, previews & architecture" },
  { to: "/education", label: "Education Hub", description: "All 8 British Isles subnations & curriculum crosswalks" },
  { to: "/student", label: "Student Explorer", description: "NI (CCEA) & ROI (NCCA/SEC) secondary subjects" },
  { to: "/educator", label: "Educator Parity", description: "Cross-border equivalency graph & assessment notes" },
  { to: "/researcher", label: "Researcher Search", description: "DuckLake & LanceDB hybrid corpus retrieval" },
  { to: "/cianchosaint", label: "Cianchosaint OSINT", description: "Tri-jurisdiction policing, HMGCC & public-body hub" },
  { to: "/cianchosaint-elections", label: "Elections Atlas", description: "2027–2029 STV/FPTP election mapping" },
  { to: "/cianchosaint-workbench", label: "OSINT Workbench", description: "Zone-B photo & H3 road-risk studio" },
  { to: "/ciancheiltis", label: "Ciancheiltis", description: "8 Celtic vernaculars, HTR & dialect TTS" },
  { to: "/ciandlithe", label: "Ciandlithe Law", description: "BLIG v1 statutory cross-walk & Deep Research" },
  { to: "/ciandlithe-workbench", label: "Law Vault", description: "Zone-B case workbench (:8888)" },
  { to: "/tuatha-atlas", label: "Túatha Atlas", description: "Dual-world historical Éire & syllabus atlas" },
  { to: "/mmo", label: "Túatha MMO", description: "2.5D formative assessment realms" },
  { to: "/author", label: "Author Studio", description: "Docling/PyMuPDF extraction & Gradio fleet" },
  { to: "/media", label: "Media Studio", description: "Media tagging & visual curation studio" },
  { to: "/provenance", label: "Provenance", description: "Syllabus source lineage & verification" },
  { to: "/hitl", label: "HITL Studio", description: "Human-in-the-loop review workbench" },
  { to: "/ipad-exams", label: "iPad Exams", description: "Handwritten exam review studio" },
  { to: "/ops", label: "Platform Ops", description: "Service health, runtime status & control panel" },
  { to: "/admin", label: "Admin Fleet", description: "Endpoints & canonical MODEL_REGISTRY" },
] as const;

const INSTAGRAM_CASE_STUDY_ACCOUNTS = [
  {
    handle: "@thesnp",
    entity: "Scottish National Party",
    kind: "Political Party (Scotland · Holyrood)",
    followers: "95.1k",
    postsObserved: 6,
    note: "Verified official party handle in allowlist_parties.yaml (updated 2026-12-24).",
  },
  {
    handle: "@plaidcymruwales",
    entity: "Plaid Cymru — Party of Wales",
    kind: "Political Party (Wales · Senedd)",
    followers: "73.4k",
    postsObserved: 6,
    note: "Verified party handle linked from plaid.cymru; distinct from Welsh Government and Welsh Labour.",
  },
  {
    handle: "@welshgovernment",
    entity: "Welsh Government",
    kind: "Devolved Executive (Civil Service)",
    followers: "21.2k",
    postsObserved: 6,
    note: "Official government executive communications account; separate from Plaid Cymru and Welsh Labour.",
  },
] as const;

const FALLBACK_NOTEBOOKS: NotebookManifestEntry[] = [
  { name: "19_ireland_pipeline_dashboard", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23012 },
  { name: "20_england_pipeline_dashboard", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23008 },
  { name: "21_sct_wls_ni_pipeline_dashboard", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23006 },
  { name: "22_crown_dependencies_dashboard", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23005 },
  { name: "23_8_jurisdiction_overview", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23009 },
  { name: "24_deployment_control_panel", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23023 },
  { name: "26_aistear_dashboard", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23007 },
  { name: "27_primary_dashboard", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23007 },
  { name: "40_leaving_cert_subject_panel", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23013 },
  { name: "meaisin_ops_console", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23007 },
  { name: "celtic_languages", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23006 },
  { name: "corpus_overview", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23006 },
  { name: "speedrun_mmo", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23006 },
  { name: "academic_history", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23006 },
  { name: "irish_law", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23006 },
  { name: "sync_health", marimo_version: "0.13+", real_export: true, bundle_size_kb: 23007 },
];

export function ShowcasePage(): React.ReactElement {
  const [notebooks, setNotebooks] = React.useState<NotebookManifestEntry[]>(FALLBACK_NOTEBOOKS);

  React.useEffect(() => {
    let active = true;
    fetch("/notebooks/manifest.json")
      .then((res) => (res.ok ? res.json() : null))
      .then((data: { notebooks?: NotebookManifestEntry[] } | null) => {
        if (active && data?.notebooks && data.notebooks.length > 0) {
          setNotebooks(data.notebooks);
        }
      })
      .catch(() => {
        // Keep static fallback list if manifest fetch is unavailable.
      });
    return () => {
      active = false;
    };
  }, []);
  return (
    <div className="space-y-8">
      {/* Prominent Top Notice Border — Rough UI Disclaimer & GitHub Link */}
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
          href="https://github.com/cianfhoghlaim/cianfhoghlaim"
          target="_blank"
          rel="noreferrer"
          className="inline-flex shrink-0 items-center justify-center rounded-lg border-2 border-slate-900 bg-slate-900 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-700 hover:border-indigo-700"
        >
          github.com/cianfhoghlaim/cianfhoghlaim ↗
        </a>
      </aside>

      {/* Hero Banner */}
      <header className="rounded-2xl border border-slate-200 bg-gradient-to-br from-slate-900 via-slate-900 to-indigo-950 p-6 text-white shadow-sm space-y-3">
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
          <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-emerald-200 ring-1 ring-emerald-400/30">
            GitHub Deployments · Cloudflare Edge
          </span>
          <span className="rounded-full bg-cyan-500/20 px-2.5 py-0.5 text-cyan-200 ring-1 ring-cyan-400/30">
            Pangolin · Komodo v2.4 · Forgejo Mirror
          </span>
          <span className="rounded-full bg-indigo-500/20 px-2.5 py-0.5 text-indigo-200 ring-1 ring-indigo-400/30">
            arm1-oci Lakehouse ↔ bunchloch M4 Max (:8888)
          </span>
          <span className="rounded-full bg-amber-500/20 px-2.5 py-0.5 text-amber-200 ring-1 ring-amber-400/30">
            A2UI v1.0 · AG-UI 1.0 · Bombadil LTL
          </span>
        </div>
        <h2 className="text-2xl font-bold tracking-tight">
          Cianfhoghlaim Unified Architecture, Staging Lakehouse &amp; Multi-Sruth Command Center
        </h2>
        <p className="max-w-4xl text-sm text-slate-300">
          Interactive visualization of our two-node sovereign platform — uniting 24/7 Oracle Cloud
          ARM64 GitOps &amp; ClickHouse-free DuckLake/LanceDB/Graph storage, Apple Silicon zero-egress
          Gemma 4 compute, Gemini 4 Deep Research pipelines, and four full-stack British Isles &amp;
          tri-jurisdiction <code>sruth/*</code> verticals.
        </p>
      </header>

      {/* Honest Living Research Workbench (WIP) & Pick-Your-Specialty Callout */}
      <section className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 text-xs text-slate-800 space-y-2.5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="font-bold text-amber-950">
            Living Research Monorepo (Active WIP through 2027) — Expect Frequent Change, Borrow Any Specialty
          </div>
          <a
            href="https://github.com/cianfhoghlaim/cianfhoghlaim"
            target="_blank"
            rel="noreferrer"
            className="rounded-md bg-slate-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-indigo-700"
          >
            View Source &amp; Deployments on GitHub ↗
          </a>
        </div>
        <p className="leading-relaxed text-slate-700">
          This demo and repository evolve continuously and will not remain static or &ldquo;finished&rdquo; for
          quite some time. Individual subsystems, however, are modular and reusable for your own
          specialty or tangent:
        </p>
        <div className="flex flex-wrap gap-1.5">
          {[
            ["bonneagar/ (DevOps · Pangolin · Komodo · Infisical)", "https://github.com/cianfhoghlaim/cianfhoghlaim/tree/main/bonneagar"],
            ["dlt_sources/ & cocoindex_flows/ (Lakehouse)", "https://github.com/cianfhoghlaim/cianfhoghlaim/tree/main/dlt_sources"],
            ["baml_src/ & meaisinfhoghlaim/ (OCR & BAML)", "https://github.com/cianfhoghlaim/cianfhoghlaim/tree/main/baml_src"],
            ["docs/ANTIGRAVITY-AND-ECOSYSTEM.md & .agents/skills/ (110 Skills)", "https://github.com/cianfhoghlaim/cianfhoghlaim/blob/main/docs/ANTIGRAVITY-AND-ECOSYSTEM.md"],
            ["tests/bombadil/ (LTL Browser Fuzzing)", "https://github.com/cianfhoghlaim/cianfhoghlaim/tree/main/web/apps/cianfhoghlaim-nua/tests/bombadil"],
            ["sruth/ (Celtic · Law · OSINT · MMO)", "https://github.com/cianfhoghlaim/cianfhoghlaim/tree/main/sruth"],
          ].map(([label, href]) => (
            <a
              key={href}
              href={href}
              target="_blank"
              rel="noreferrer"
              className="rounded-md border border-amber-300 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-800 hover:border-indigo-400 hover:text-indigo-700"
            >
              {label} ↗
            </a>
          ))}
        </div>
      </section>

      {/* 4 Domain Pillar Cards */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="text-lg font-bold text-slate-900">
            Four Regional &amp; Jurisdictional <code>sruth/*</code> Workbenches
          </h3>
          <span className="text-xs text-slate-500">
            Backed by arm1-oci:/srv/stedding/lakehouse/ (21.31 GB) + Cloudflare Edge Snapshots
          </span>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {DOMAIN_PILLARS.map((pillar) => (
            <div
              key={pillar.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4"
            >
              <div className="space-y-2">
                <span
                  className={
                    "inline-block rounded-full px-2.5 py-0.5 text-[10px] font-bold tracking-wide " +
                    pillar.badgeClass
                  }
                >
                  {pillar.badge}
                </span>
                <h4 className="text-base font-bold text-slate-900">{pillar.title}</h4>
                <p className="text-xs leading-relaxed text-slate-600">{pillar.summary}</p>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                <Link
                  to={pillar.primaryTo as never}
                  className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  {pillar.primaryLabel}
                </Link>
                <div className="flex flex-wrap gap-2">
                  {pillar.secondaryLinks.map((lnk) => (
                    <Link
                      key={lnk.to}
                      to={lnk.to as never}
                      className="text-xs font-medium text-indigo-700 hover:underline"
                    >
                      {lnk.label}
                    </Link>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* E2E Deep Research DuckLake Pipeline & Key Repository Pipelines */}
      <section className="rounded-xl border border-emerald-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2 text-[10px] font-bold tracking-wide">
              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-emerald-900">
                DUCKDB 1.5.5 · NATIVE DUCKLAKE
              </span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-slate-700">
                ZONE-A SAFE AGGREGATES · 0 PRIVATE TITLES
              </span>
              <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-indigo-900">
                5/5 QUALITY CHECKS PASS
              </span>
            </div>
            <h3 className="text-base font-bold text-slate-900">
              E2E Deep Research DuckLake Medallion Pipeline
            </h3>
          </div>
          <div className="font-mono text-[11px] text-slate-600">
            <code>notebooks/46_deep_research_e2e_pipeline_ducklake.py</code>
            {" · "}
            <code>notebooks/_shared/deep_research_lakehouse.py</code>
          </div>
        </div>

        <p className="text-xs leading-relaxed text-slate-600">
          Dual-mode interactive walkthrough and programmatic pipeline unifying ingestion, BAML
          extraction, fail-closed Zone-A/Zone-B classification, DuckLake medallion tables (
          <code>bronze</code> / <code>silver</code> / <code>gold</code> / <code>graph</code> /{" "}
          <code>audit</code>), and quality checks. Only Zone-A <code>PUBLIC</code> aggregate counts
          are exposed at the edge; all <code>PRIVATE_VAULT</code> rows remain air-gapped locally.
        </p>

        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
            <div className="text-[11px] font-medium text-slate-500">Total Indexed</div>
            <div className="mt-0.5 text-lg font-bold text-slate-900">887</div>
          </div>
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
            <div className="text-[11px] font-medium text-slate-500">Leabharlann</div>
            <div className="mt-0.5 text-lg font-bold text-slate-900">255</div>
          </div>
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
            <div className="text-[11px] font-medium text-slate-500">Google Drive</div>
            <div className="mt-0.5 text-lg font-bold text-slate-900">632</div>
          </div>
          <div className="rounded-lg border border-emerald-100 bg-emerald-50/70 p-3">
            <div className="text-[11px] font-medium text-emerald-800">PUBLIC (Zone-A)</div>
            <div className="mt-0.5 text-lg font-bold text-emerald-950">24</div>
          </div>
          <div className="rounded-lg border border-amber-100 bg-amber-50/70 p-3">
            <div className="text-[11px] font-medium text-amber-800">PRIVATE_VAULT (Air-Gapped)</div>
            <div className="mt-0.5 text-lg font-bold text-amber-950">863</div>
          </div>
          <div className="rounded-lg border border-indigo-100 bg-indigo-50/70 p-3">
            <div className="text-[11px] font-medium text-indigo-800">Quality Checks</div>
            <div className="mt-0.5 text-lg font-bold text-indigo-950">5/5 PASS</div>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          <a
            href="/notebooks/deep-research-ducklake.html"
            className="rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
          >
            Open Zone-A Static Report (Cloudflare Edge) →
          </a>
          <a
            href="https://notebooks.cianfhoghlaim.ie"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:border-indigo-400 hover:text-indigo-700"
          >
            notebooks.cianfhoghlaim.ie (Public OCI Marimo · 43/44/46-ZoneA) ↗
          </a>
          <a
            href="https://marimo.cianfhoghlaim.ie"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-800 hover:bg-indigo-100"
          >
            marimo.cianfhoghlaim.ie (Pangolin + OIDC Full Two-Zone) ↗
          </a>
        </div>

        {/* Embedded Live Notebook Views */}
        <div className="grid grid-cols-1 gap-4 pt-2 xl:grid-cols-2">
          <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
            <div className="flex items-center justify-between border-b border-slate-200 bg-white px-3 py-2 text-xs">
              <span className="font-semibold text-slate-800">
                Embedded · Zone-A Deep Research DuckLake Report
              </span>
              <a
                href="/notebooks/deep-research-ducklake.html"
                target="_blank"
                rel="noreferrer"
                className="font-medium text-emerald-700 hover:underline"
              >
                Open full page ↗
              </a>
            </div>
            <iframe
              src="/notebooks/deep-research-ducklake.html"
              title="Deep Research E2E DuckLake Pipeline (Zone-A Public Export)"
              className="h-[520px] w-full border-0 bg-white"
              loading="lazy"
            />
          </div>

          <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-50">
            <div className="flex items-center justify-between border-b border-slate-200 bg-white px-3 py-2 text-xs">
              <span className="font-semibold text-slate-800">
                Embedded · Public OCI Marimo (notebooks.cianfhoghlaim.ie)
              </span>
              <a
                href="https://notebooks.cianfhoghlaim.ie"
                target="_blank"
                rel="noreferrer"
                className="font-medium text-indigo-700 hover:underline"
              >
                Open full page ↗
              </a>
            </div>
            <iframe
              src="https://notebooks.cianfhoghlaim.ie"
              title="Public OCI Marimo Notebooks (notebooks.cianfhoghlaim.ie)"
              className="h-[520px] w-full border-0 bg-white"
              loading="lazy"
            />
          </div>
        </div>

        <div className="space-y-1.5 border-t border-slate-100 pt-3">
          <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
            Medallion Layers &amp; Core Pipeline Surfaces
          </div>
          <div className="flex flex-wrap gap-1.5 text-[11px]">
            {[
              "bronze / silver / gold / graph / audit",
              "cianfhoghlaim (education/BIEP)",
              "tuatha",
              "ciandlithe",
              "cianchosaint",
              "codeolas",
              "dlt_sources",
              "baml_src",
              "orchestration",
              "cocoindex_flows",
              "graphiti · falkordb · memgraph · cognee",
            ].map((item) => (
              <span
                key={item}
                className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-slate-700"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Instagram Official-Media Case Study & Dagster + OCI GitOps Cards */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="space-y-2.5">
            <div className="flex flex-wrap items-center gap-2 text-[10px] font-bold tracking-wide">
              <span className="rounded-full bg-sky-100 px-2.5 py-0.5 text-sky-900">
                OFFICIAL-MEDIA CASE STUDY · 2026-12-24
              </span>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-slate-700">
                3 Verified Accounts · 18 Observed Posts
              </span>
            </div>
            <h3 className="text-base font-bold text-slate-900">
              Instagram Official-Media Case Study (Source-Attributed)
            </h3>
            <p className="text-xs leading-relaxed text-slate-600">
              Neutral, source-attributed <code>discourse_records</code> schema grounded strictly in
              observable attributes (<code>source_url</code>, <code>policy_topic</code>,{" "}
              <code>constitutional_claim_type</code>, <code>language</code>,{" "}
              <code>attribution_note</code>). Welsh Government is tracked separately from Plaid
              Cymru and Welsh Labour. No personal accounts or subjective ratings are included.
            </p>
            <div className="space-y-2 pt-1">
              {INSTAGRAM_CASE_STUDY_ACCOUNTS.map((acct) => (
                <div
                  key={acct.handle}
                  className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-slate-900">
                      {acct.handle} · {acct.entity}
                    </span>
                    <span className="font-mono text-[11px] text-slate-600">
                      {acct.followers} followers · {acct.postsObserved} posts
                    </span>
                  </div>
                  <div className="mt-0.5 text-[11px] font-medium text-indigo-700">{acct.kind}</div>
                  <div className="mt-1 text-[11px] text-slate-600">{acct.note}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="border-t border-slate-100 pt-3 text-[11px] text-slate-500">
            Schema: <code>profiles</code> · <code>posts</code> · <code>media_items</code> ·{" "}
            <code>ingestion_runs</code> · <code>discourse_records</code> (DLT merge, offline-first)
          </div>
        </div>

        <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="space-y-2.5">
            <div className="flex flex-wrap items-center gap-2 text-[10px] font-bold tracking-wide">
              <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-indigo-900">
                DAGSTER 1.13 + OCI GITOPS
              </span>
              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-emerald-900">
                AUTO-DISCOVERED · STOPPED BY DEFAULT
              </span>
            </div>
            <h3 className="text-base font-bold text-slate-900">
              Instagram Case-Study Lakehouse Pipeline
            </h3>
            <p className="text-xs leading-relaxed text-slate-600">
              Auto-discovered via <code>dg.load_from_defs_folder</code> at{" "}
              <code>orchestration/defs/1_ingestion/instagram_case_study/</code>. On{" "}
              <code>arm1-oci</code>, read-only manifests from <code>/srv/stedding:ro</code> merge
              idempotently into writable <code>/opt/dagster/storage/instagram_case_study.duckdb</code>.
            </p>
            <dl className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-2">
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">Assets</dt>
                <dd className="mt-0.5 font-mono text-[11px] text-slate-600">
                  instagram_party_allowlist · instagram_profile_manifests · instagram_case_study_duckdb
                </dd>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">Quality Check</dt>
                <dd className="mt-0.5 font-mono text-[11px] text-slate-600">
                  instagram_discourse_attribution_check (non-empty source_url &amp; attribution_note)
                </dd>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">Automation (STOPPED)</dt>
                <dd className="mt-0.5 font-mono text-[11px] text-slate-600">
                  instagram_manifest_sensor · weekly Mon 06:00 Europe/Dublin
                </dd>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">OCI Storage Contract</dt>
                <dd className="mt-0.5 font-mono text-[11px] text-slate-600">
                  OIDEACHAIS_IG_MEDIA_DIR (/srv/stedding:ro) → OIDEACHAIS_IG_DUCKDB_PATH (/opt/dagster/storage)
                </dd>
              </div>
            </dl>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
            <span className="text-[11px] text-slate-500">
              Source: <code>dlt_sources/british_isles/fixtures/allowlist_parties.yaml</code>
            </span>
            <Link
              to={"/ops" as never}
              className="text-xs font-semibold text-indigo-700 hover:underline"
            >
              Open Platform Ops →
            </Link>
          </div>
        </div>
      </section>

      {/* Public marimo WASM Notebooks Grid */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="text-lg font-bold text-slate-900">
            Public marimo WASM Notebooks ({notebooks.length} Exported)
          </h3>
          <span className="text-xs text-amber-700">
            Legacy WASM bundles currently hit <code>No module named &apos;notebooks&apos;</code> in
            browser Pyodide pending self-contained CI re-export; use the{" "}
            <a
              href="/notebooks/deep-research-ducklake.html"
              className="font-semibold underline hover:text-indigo-700"
            >
              Deep Research DuckLake HTML view
            </a>{" "}
            above for a working preview.
          </span>
        </div>
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
          {notebooks.map((nb) => (
            <a
              key={nb.name}
              href={`/notebooks/${nb.name}/wasm/`}
              className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs transition hover:border-indigo-400"
            >
              <div className="font-mono text-xs font-semibold text-slate-900 break-all">
                {nb.name}
              </div>
              <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                <span>marimo {nb.marimo_version}</span>
                <span>{(nb.bundle_size_kb / 1024).toFixed(1)} MB</span>
              </div>
            </a>
          ))}
        </div>
      </section>

      {/* Live Demo Routes Directory */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="text-lg font-bold text-slate-900">
            Live Demo Routes Directory ({LIVE_DEMO_ROUTES.length} Views)
          </h3>
          <span className="text-xs text-slate-500">
            Single-page pathway across every <code>demo.cianfhoghlaim.ie</code> workbench
          </span>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {LIVE_DEMO_ROUTES.map((route) => (
            <Link
              key={route.to}
              to={route.to as never}
              className="rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 shadow-2xs transition hover:border-indigo-400"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-slate-900">{route.label}</span>
                <span className="font-mono text-[10px] text-indigo-700">{route.to}</span>
              </div>
              <div className="mt-0.5 text-[11px] text-slate-600">{route.description}</div>
            </Link>
          ))}
        </div>
      </section>

      {/* Track 1 sample (real, sanitized) and Track 2 preview (clearly labelled, not yet run) */}
      <Track1Sample />
      <Track2Preview />

      {/* Interactive Platform Infra, Two-Node & Agentic Explorer */}
      <InteractivePlatformExplorer />
    </div>
  );
}
