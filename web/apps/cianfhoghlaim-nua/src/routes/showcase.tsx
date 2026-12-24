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

export function ShowcasePage(): React.ReactElement {
  return (
    <div className="space-y-8">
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

      {/* Track 1 sample (real, sanitized) and Track 2 preview (clearly labelled, not yet run) */}
      <Track1Sample />
      <Track2Preview />

      {/* Interactive Platform Infra, Two-Node & Agentic Explorer */}
      <InteractivePlatformExplorer />
    </div>
  );
}
