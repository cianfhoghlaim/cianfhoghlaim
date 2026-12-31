/**
 * `/` — 60-Second Executive Overview & Four-Pillar Interactive Portal (`home.tsx`).
 *
 * Replaces the old ~7,500px vertical card wall with:
 *   1. Crisp Human-First Hero + Sleek 5-Metric Inline Ribbon
 *   2. Above-the-Fold PostHog-Style 4-Pillar Interactive Stage (`Cianfhoghlaim`,
 *      `Cianchosaint`, `Ciandlithe`, `Bonneagar`) with live visual diagrams & deep-links
 *   3. Tabbed Architecture / Monorepo Treemap / Root README Inspector (`0` scroll fatigue)
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import {
  collectDirPaths,
  formatCount,
  formatSize,
  GITHUB_REPO,
  ReadmeViewer,
  RepoTreemap,
  useRepoSnapshot,
} from "../components/repo";
import type { PillarId } from "../components/stitch/PillarWorkspaceShell";
import { showcaseBundleOptions } from "../lib/edge-data/snapshot-client";

interface PillarPreviewSpec {
  id: PillarId;
  name: string;
  gaelicGloss: string;
  subtitle: string;
  accentHex: string;
  to: string;
  headline: string;
  plainEnglish: string;
  audiences: string[];
  highlights: Array<{ label: string; value: string; detail: string }>;
  deepLinks: Array<{ label: string; to: string; tab?: string }>;
  repoRoots: string[];
}

const PILLAR_PREVIEWS: ReadonlyArray<PillarPreviewSpec> = [
  {
    id: "cianfhoghlaim",
    name: "Cianfhoghlaim",
    gaelicGloss: "Learning & Languages",
    subtitle: "8 British Isles Curricula & 8 Vernaculars",
    accentHex: "#2dd4bf",
    to: "/cianfhoghlaim",
    headline: "Cross-walk every school qualification, exam paper, and Celtic language across 8 jurisdictions.",
    plainEnglish:
      "Unifies official syllabi and marking schemes across Ireland, Northern Ireland, England, Scotland, Wales, Isle of Man, Jersey, and Guernsey—linking verbatim PDF pages to study plans, Seanchló handwriting transcription, and the Túatha historical atlas.",
    audiences: ["Students & Parents", "Secondary Teachers", "Celtic Linguists"],
    highlights: [
      { label: "Extracted Official PDFs", value: "5,194", detail: "NCCA · SEC · CCEA · DfE · SQA · WJEC" },
      { label: "Cross-Border Equivalencies", value: "74 pairs", detail: "CAO ↔ UCAS ↔ SCQF ↔ EQF bands" },
      { label: "Insular & Celtic Languages", value: "8 langs", detail: "Gaeilge, Gàidhlig, Cymraeg, Gaelg, Kernewek…" },
    ],
    deepLinks: [
      { label: "8-Subnation Map & Grading Parity", to: "/cianfhoghlaim", tab: "curricula" },
      { label: "5-Tile Syllabus PDF Provenance", to: "/cianfhoghlaim", tab: "provenance" },
      { label: "Ciancheiltis 8 Languages & HTR", to: "/cianfhoghlaim", tab: "languages" },
      { label: "Túatha Historical & Syllabus Atlas", to: "/cianfhoghlaim", tab: "atlas" },
    ],
    repoRoots: ["dlt_sources/british_isles", "sruth/ciancheiltis", "sruth/tuatha"],
  },
  {
    id: "cianchosaint",
    name: "Cianchosaint",
    gaelicGloss: "Civic Safeguard & OSINT",
    subtitle: "May 2027 Elections & Accountable Evidence",
    accentHex: "#60a5fa",
    to: "/cianchosaint",
    headline: "Inspect May 2027 ward & constituency maps, statutory party finance, and primary PDF sources.",
    plainEnglish:
      "Combines official ONS/OSNI boundary maps, PR-STV & FPTP seat simulators for Liverpool (64 wards) and Northern Ireland (90 MLAs / 462 councillors), windowed 2024–2026 Electoral Commission & SIPO registers, and multi-source discourse comparison designed to counter single-feed radicalisation.",
    audiences: ["Voters & Journalists", "Electoral Researchers", "Civic Oversight"],
    highlights: [
      { label: "May 2027 Contests", value: "64 + 18 + 11", detail: "Liverpool wards, NI Assembly & 11 councils" },
      { label: "12-Party Evidence Ledger", value: "3 Pillars", detail: "Statutory Finance · Equal-Weight NLP · Votes" },
      { label: "NI Deep Research Provenance", value: "26 PDFs", detail: "7 dossiers · 1,520 chunks · 5-tile citations" },
    ],
    deepLinks: [
      { label: "May 2027 Electoral Maps & Simulators", to: "/cianchosaint", tab: "elections" },
      { label: "12-Party Finance, Policies & Votes", to: "/cianchosaint", tab: "parties" },
      { label: "NI 7-Dossier Verbatim PDF Provenance", to: "/cianchosaint", tab: "provenance" },
      { label: "Anti-Radicalisation Method & HMGCC", to: "/cianchosaint", tab: "methodology" },
    ],
    repoRoots: ["dlt_sources/british_isles/elections", "sruth/cianchosaint"],
  },
  {
    id: "ciandlithe",
    name: "Ciandlithe",
    gaelicGloss: "Public Law & Statutes",
    subtitle: "7 Citizen Pathways Across 5 Jurisdictions",
    accentHex: "#f08cae",
    to: "/ciandlithe",
    headline: "Navigate statutory rights, tribunals, and ombudsman steps side-by-side across ROI, NI, England, Scotland & Wales.",
    plainEnglish:
      "Translates dense primary legislation into clear, non-auto-submitting procedural maps for citizens and researchers—covering Workplace Relations (WRC/Industrial Tribunals), Health Complaints, Self-Represented Civil Courts, Personal Injury (IRB), Coroners/Inquests, and Legal Aid, while keeping private case vaults strictly offline.",
    audiences: ["Citizens & Litigants", "Legal Researchers", "Advocacy Groups"],
    highlights: [
      { label: "Guided Citizen Pathways", value: "7 cohorts", detail: "Self-Rep · WRC · Health · PIAB · Coroner · Legal Aid" },
      { label: "Jurisdictions Compared", value: "5 systems", detail: "ROI · NI · England · Scotland · Wales" },
      { label: "Statutory Citations & Edges", value: "634 / 525", detail: "Zero automated court/tribunal filing" },
    ],
    deepLinks: [
      { label: "7 Citizen Pathways & Escalation Map", to: "/ciandlithe", tab: "pathways" },
      { label: "6-Domain Comparative Law Matrix", to: "/ciandlithe", tab: "matrix" },
      { label: "Frozen DuckLake Legal SQL Explorer", to: "/ciandlithe", tab: "sql" },
      { label: "Zone-B (:8888) Private Vault Boundary", to: "/ciandlithe", tab: "privacy" },
    ],
    repoRoots: ["sruth/ciandlithe", "schemas_src/extractors"],
  },
  {
    id: "bonneagar",
    name: "Bonneagar",
    gaelicGloss: "Self-Hosted Foundation",
    subtitle: "Two-Node Infra, DuckLake Triad & TanStack 14",
    accentHex: "#fb923c",
    to: "/bonneagar",
    headline: "The $0/month zero-trust infrastructure, self-healing lakehouse, and <75 KiB edge stack powering everything above.",
    plainEnglish:
      "Pairs an always-on ARM64 cloud lakehouse (arm1-oci) with local Apple Silicon GPU inference (bunchloch :8888) over Pangolin WireGuard, running 116 Docker Compose stacks, self-healing DuckDB 2.0 + DuckLake 1.0 + MotherDuck pipelines (15/15 checks PASS), and all 14 TanStack libraries on Cloudflare Workers.",
    audiences: ["Platform & Data Engineers", "Self-Hosters", "Frontend Architects"],
    highlights: [
      { label: "Self-Hosted Docker Stacks", value: "116 stacks", detail: "Pangolin · Infisical · Komodo v2.4 GitOps" },
      { label: "Duck Triad Self-Healer", value: "15 / 15 PASS", detail: "85 data incidents auto-healed → 5 Parquets" },
      { label: "TanStack 14 Edge Bundle", value: "< 70 KiB", detail: "14/14 wired · $0 MIT vs $999/seat AG Grid" },
    ],
    deepLinks: [
      { label: "Two-Node Topology & Active Services", to: "/bonneagar", tab: "topology" },
      { label: "Duck Triad & 15/15 Self-Healer WASM", to: "/bonneagar", tab: "lakehouse" },
      { label: "TanStack 14-Library Benchmark Studio", to: "/bonneagar", tab: "tanstack" },
      { label: "Monorepo Code & Academic Corpus", to: "/bonneagar", tab: "repo" },
    ],
    repoRoots: ["bonneagar", "packages/dlt-common", "web/apps/cianfhoghlaim-nua"],
  },
];

export function HomePage(): React.ReactElement {
  const [selectedPillar, setSelectedPillar] = React.useState<PillarId>("cianfhoghlaim");
  const [bottomTab, setBottomTab] = React.useState<"architecture" | "treemap" | "readme">(
    "architecture",
  );
  const [selectedStageIdx, setSelectedStageIdx] = React.useState<number>(2);

  const showcaseQ = useQuery(showcaseBundleOptions());
  const snapQ = useRepoSnapshot();
  const root = snapQ.data?.snapshot.root ?? null;
  const knownDirs = React.useMemo(
    () => (root ? collectDirPaths(root) : new Set<string>([""])),
    [root],
  );
  const active =
    PILLAR_PREVIEWS.find((p) => p.id === selectedPillar) ?? PILLAR_PREVIEWS[0]!;

  const ARCH_STAGES = [
    {
      title: "1. Zero-Trust Self-Hosted Infra",
      tag: "bonneagar/",
      summary:
        "116 Docker Compose stacks orchestrated by Komodo v2.4 GitOps, Pangolin WireGuard tunnels, and Infisical RAM-only tmpfs secrets across arm1-oci (24/7 ARM64) and bunchloch (M4 Max :8888).",
      repoPath: "bonneagar",
      pillarLink: "/bonneagar",
    },
    {
      title: "2. Cache-First Ingest & Pydantic v2 Schemas",
      tag: "dlt_sources/ + schemas_src/",
      summary:
        "38 DLT source groups, LazyPDFFactory OCR/VLM extraction, 901 Pydantic v2 models (556 @structured_extractor specs), and CocoIndex 1.4 incremental embeddings transform raw PDFs into validated rows.",
      repoPath: "dlt_sources",
      pillarLink: "/cianfhoghlaim",
    },
    {
      title: "3. Self-Healing DuckLake Triad",
      tag: "DuckDB 2 · DuckLake · MotherDuck",
      summary:
        "Centralized DuckLake 1.0 catalog + Garage S3 + LanceDB vectors validated by 15 automated cross-vertical checks (lakehouse_self_healer.py), promoting 5 zstd Frozen Parquet tables to the edge.",
      repoPath: "packages/dlt-common",
      pillarLink: "/bonneagar",
    },
    {
      title: "4. 14-Library TanStack Edge UI",
      tag: "Cloudflare Workers (<70 KiB)",
      summary:
        "All 14 TanStack packages (Start, Router, Query, DB, Table v9, Virtual, Form, Store, Pacer, Hotkeys, Ranger, AI, Devtools, Intent) deliver instant interactive maps, SQL & provenance at $0/mo.",
      repoPath: "web/apps/cianfhoghlaim-nua",
      pillarLink: "/tanstack",
    },
  ] as const;

  const activeStage = ARCH_STAGES[selectedStageIdx] ?? ARCH_STAGES[0];

  return (
    <div className="min-w-0 max-w-full space-y-6">
      {/* 1. Compact Editorial Hero + Integrated 5-Metric Ribbon */}
      <section className="cf-hero-motif overflow-hidden rounded-2xl border border-[#233344] text-[#edf1f2] shadow-md">
        <div className="cf-hero-rings" aria-hidden="true" />
        <div className="relative z-10 grid grid-cols-1 gap-6 px-5 py-6 sm:px-8 sm:py-7 lg:grid-cols-[1.45fr_1fr] lg:items-center">
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
              <span className="rounded-full bg-[#0c5d56]/60 px-2.5 py-0.5 text-[#99f6e4] ring-1 ring-[#5eead4]/35">
                British Isles Public-Interest Suite
              </span>
              <span className="rounded-full bg-[#9a6b16]/35 px-2.5 py-0.5 text-[#f2cf66] ring-1 ring-[#f2cf66]/35">
                $0/mo Edge · Zero Private Vault Egress
              </span>
            </div>

            <h1 className="cf-display text-2xl font-bold tracking-tight text-white sm:text-4xl">
              One self-hosted lakehouse powering three public-interest platforms.
            </h1>
            <p className="max-w-2xl text-sm leading-relaxed text-[#cfd8dc]">
              Built on <strong className="text-[#fed7aa]">Bonneagar</strong> (self-hosted
              infrastructure, DuckLake 1.0 &amp; 14-library TanStack edge) to serve{" "}
              <strong className="text-[#99f6e4]">Cianfhoghlaim</strong> (8-jurisdiction education &amp;
              Celtic languages), <strong className="text-[#bfdbfe]">Cianchosaint</strong> (May 2027
              elections &amp; civic OSINT), and <strong className="text-[#fbcfe8]">Ciandlithe</strong>{" "}
              (5-jurisdiction public law).
            </p>

            <div className="flex flex-wrap items-center gap-2.5 pt-1">
              <Link
                to="/demo"
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#2dd4bf] px-4 py-2 text-xs font-bold text-[#081214] transition hover:bg-[#5eead4]"
              >
                Start 7-Stage Guided Tour →
              </Link>
              <Link
                to="/repo"
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/20 bg-white/8 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-white/15"
              >
                Browse Monorepo Code
              </Link>
              <a
                href={GITHUB_REPO}
                target="_blank"
                rel="noopener noreferrer"
                className="px-2 py-2 text-xs font-medium text-[#cbd5e1] underline underline-offset-4 hover:text-white"
              >
                GitHub ↗
              </a>
            </div>
          </div>

          {/* Right: Visual 1-Foundation -> 3-Domains Mini Topology */}
          <div className="rounded-xl border border-white/12 bg-[#080d12]/70 p-3.5 backdrop-blur-xs">
            <div className="mb-2 flex items-center justify-between text-[10px] font-bold tracking-wider uppercase text-slate-400">
              <span>Click Any Pillar to Preview Below</span>
              <span className="font-mono text-[#5eead4]">4 Separated Domains</span>
            </div>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              {PILLAR_PREVIEWS.slice(0, 3).map((p) => {
                const isSel = p.id === selectedPillar;
                return (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => setSelectedPillar(p.id)}
                    className={`cursor-pointer rounded-lg border p-2.5 text-left transition ${
                      isSel
                        ? "border-white/50 bg-white/14"
                        : "border-white/10 bg-white/5 hover:bg-white/10"
                    }`}
                  >
                    <div className="flex items-center gap-1.5">
                      <span
                        className="h-2 w-2 rounded-full"
                        style={{ background: p.accentHex }}
                      />
                      <span className="text-xs font-bold text-white">{p.name}</span>
                    </div>
                    <div className="mt-1 text-[10px] leading-snug text-slate-300">
                      {p.gaelicGloss}
                    </div>
                  </button>
                );
              })}
            </div>
            <div className="my-1.5 text-center font-mono text-[10px] text-slate-400">
              ▲ powered by shared substrate ▼
            </div>
            <button
              type="button"
              onClick={() => setSelectedPillar("bonneagar")}
              className={`flex w-full cursor-pointer items-center justify-between rounded-lg border px-3 py-2 text-left transition ${
                selectedPillar === "bonneagar"
                  ? "border-[#fb923c]/70 bg-[#331d12]/80"
                  : "border-white/12 bg-white/5 hover:bg-white/10"
              }`}
            >
              <span className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#fb923c]" />
                <span className="text-xs font-bold text-white">Bonneagar</span>
                <span className="text-[11px] text-slate-300">
                  Two-Node Infra · DuckLake 1.0 · TanStack 14
                </span>
              </span>
              <span className="font-mono text-[10px] text-[#fed7aa]">116 stacks</span>
            </button>
          </div>
        </div>

        {/* Integrated Bottom Metric Ribbon inside Hero */}
        <div className="relative z-10 grid grid-cols-2 border-t border-white/12 bg-black/25 text-xs sm:grid-cols-5">
          {[
            {
              k: "Curriculum PDFs",
              v: (
                showcaseQ.data?.british_isles_education?.total_hydrated_pdfs ?? 5194
              ).toLocaleString(),
              s: "8 subnations",
            },
            {
              k: "May 2027 Seats",
              v: "85 + 90 / 462",
              s: "Liverpool & NI",
            },
            {
              k: "Legal Pathways",
              v: "7 × 5",
              s: "cohorts × systems",
            },
            {
              k: "Lakehouse Checks",
              v: "15 / 15 PASS",
              s: "5 edge Parquets",
            },
            {
              k: "Monorepo Footprint",
              v: root ? formatCount(root.fileCount) : "4,800+",
              s: root ? formatSize(root.sizeKb) : "TanStack <70 KiB",
            },
          ].map((item, idx) => (
            <div
              key={item.k}
              className={`px-4 py-2.5 ${idx > 0 ? "border-l border-white/10" : ""}`}
            >
              <div className="text-[10px] font-semibold tracking-wider uppercase text-slate-400">
                {item.k}
              </div>
              <div className="mt-0.5 flex items-baseline gap-1.5">
                <span className="font-mono text-sm font-bold text-white tabular-nums">
                  {item.v}
                </span>
                <span className="truncate text-[11px] text-slate-400">{item.s}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 2. Above-the-Fold 4-Pillar Master-Detail Interactive Switcher (PostHog Rhythm) */}
      <section aria-labelledby="four-pillars-heading" className="cf-band space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <div className="cf-eyebrow">Separated Four-Pillar Architecture</div>
            <h2 id="four-pillars-heading" className="cf-display text-xl font-bold sm:text-2xl">
              Explore Each Platform Pillar — Zero Scroll Hunting
            </h2>
          </div>
          <span className="text-xs text-[var(--cf-text-muted)]">
            Select a pillar on the left to inspect its purpose, live figures &amp; direct views
          </span>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-[270px_minmax(0,1fr)]">
          {/* Left Pillar Rail */}
          <div role="tablist" aria-label="Four platform pillars" className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-1">
            {PILLAR_PREVIEWS.map((p) => {
              const selected = p.id === active.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  onClick={() => setSelectedPillar(p.id)}
                  className={`cursor-pointer rounded-xl border p-3 text-left transition ${
                    selected
                      ? "border-[var(--cf-text)] bg-[var(--cf-surface)] shadow-xs"
                      : "border-[var(--cf-border)] bg-[var(--cf-surface-2)]/55 hover:bg-[var(--cf-surface)]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="flex items-center gap-2 font-bold text-sm text-[var(--cf-text)]">
                      <span
                        className="h-2.5 w-2.5 shrink-0 rounded-full"
                        style={{ background: p.accentHex }}
                      />
                      {p.name}
                    </span>
                    <span className="hidden font-mono text-[10px] text-[var(--cf-text-muted)] sm:inline">
                      /{p.id}
                    </span>
                  </div>
                  <div className="mt-1 text-xs text-[var(--cf-text-muted)] line-clamp-1">
                    {p.subtitle}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Right Live Preview Stage (tinted with active pillar scope!) */}
          <div
            data-pillar={active.id}
            role="tabpanel"
            className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--cf-border)] pb-3.5">
              <div className="space-y-1 max-w-2xl">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className="rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase"
                    style={{ background: "var(--cf-accent-soft)", color: "var(--cf-accent)" }}
                  >
                    {active.name} · {active.gaelicGloss}
                  </span>
                  {active.audiences.map((a) => (
                    <span key={a} className="cf-chip text-[10px]">
                      {a}
                    </span>
                  ))}
                </div>
                <h3 className="cf-display text-xl font-bold text-[var(--cf-text)]">
                  {active.headline}
                </h3>
              </div>
              <Link to={active.to as never} className="cf-btn shrink-0 text-xs">
                Open {active.name} Workspace →
              </Link>
            </div>

            <p className="text-sm leading-relaxed text-[var(--cf-text-muted)]">
              {active.plainEnglish}
            </p>

            {/* 3 Inline Domain Proof Strips (border-left accent, not heavy nested boxes) */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              {active.highlights.map((h) => (
                <div
                  key={h.label}
                  className="border-l-2 pl-3 py-0.5"
                  style={{ borderColor: "var(--cf-accent)" }}
                >
                  <div className="text-[11px] font-semibold text-[var(--cf-text-muted)]">
                    {h.label}
                  </div>
                  <div className="font-mono text-lg font-bold text-[var(--cf-text)] tabular-nums">
                    {h.value}
                  </div>
                  <div className="text-[11px] text-[var(--cf-text-muted)]">{h.detail}</div>
                </div>
              ))}
            </div>

            {/* 1-Click Direct Jump Links into Specific Workspace Views */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--cf-border)] pt-3.5">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-semibold text-[var(--cf-text-muted)] mr-1">
                  Jump directly to view:
                </span>
                {active.deepLinks.map((dl) => (
                  <Link
                    key={dl.label}
                    to={dl.to as never}
                    search={(dl.tab ? { tab: dl.tab } : {}) as never}
                    className="cf-chip cf-chip-accent text-xs font-semibold"
                  >
                    {dl.label} →
                  </Link>
                ))}
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                {active.repoRoots.map((rp) => (
                  <Link
                    key={rp}
                    to="/repo"
                    search={{ path: rp } as never}
                    className="font-mono text-[11px] cf-link"
                  >
                    {rp}/
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Tabbed Architecture, Monorepo Treemap & Root README Band (eliminates 5,000px scroll wall) */}
      <section aria-label="Technical architecture and repository explorer" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--cf-border)] pb-2.5">
          <div className="flex flex-wrap gap-1.5" role="tablist">
            {(
              [
                { id: "architecture", label: "1. How the Stack Connects" },
                { id: "treemap", label: "2. Visual Repository Map" },
                { id: "readme", label: "3. Root README.md" },
              ] as const
            ).map((t) => (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={bottomTab === t.id}
                onClick={() => setBottomTab(t.id)}
                className={`cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  bottomTab === t.id
                    ? "bg-[var(--cf-accent)] text-[var(--cf-surface)]"
                    : "bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)] hover:text-[var(--cf-text)]"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
          <Link to="/repo" className="cf-link text-xs font-semibold">
            Full Repository Explorer →
          </Link>
        </div>

        {bottomTab === "architecture" ? (
          <div className="space-y-3">
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {ARCH_STAGES.map((st, idx) => {
                const isAct = idx === selectedStageIdx;
                return (
                  <button
                    key={st.title}
                    type="button"
                    onClick={() => setSelectedStageIdx(idx)}
                    className={`cursor-pointer rounded-xl border p-3.5 text-left transition ${
                      isAct
                        ? "border-[var(--cf-accent)] bg-[var(--cf-accent-soft)]/50"
                        : "border-[var(--cf-border)] bg-[var(--cf-surface)] hover:bg-[var(--cf-surface-2)]/60"
                    }`}
                  >
                    <div className="font-mono text-[10px] font-bold text-[var(--cf-accent)]">
                      {st.tag}
                    </div>
                    <div className="mt-1 text-xs font-bold text-[var(--cf-text)]">{st.title}</div>
                  </button>
                );
              })}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 text-xs">
              <p className="max-w-3xl leading-relaxed text-[var(--cf-text-muted)]">
                <strong className="text-[var(--cf-text)]">{activeStage.title}:</strong>{" "}
                {activeStage.summary}
              </p>
              <div className="flex shrink-0 gap-2">
                <Link
                  to="/repo"
                  search={{ path: activeStage.repoPath } as never}
                  className="cf-btn cf-btn-quiet text-xs"
                >
                  Inspect {activeStage.repoPath}/ →
                </Link>
                <Link to={activeStage.pillarLink as never} className="cf-btn text-xs">
                  Live Workspace →
                </Link>
              </div>
            </div>
          </div>
        ) : bottomTab === "treemap" ? (
          root ? (
            <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4">
              <RepoTreemap node={root} />
            </div>
          ) : (
            <div className="p-4 text-xs text-[var(--cf-text-muted)]">Loading repository treemap…</div>
          )
        ) : (
          <div className="max-h-[560px] overflow-y-auto">
            {root ? (
              <ReadmeViewer readmeUrl={root.readme} dirPath="" knownDirs={knownDirs} />
            ) : (
              <p className="p-4 text-xs text-[var(--cf-text-muted)]">Loading README.md…</p>
            )}
          </div>
        )}
      </section>
    </div>
  );
}

export default HomePage;
