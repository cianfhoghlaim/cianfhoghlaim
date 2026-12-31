/**
 * `/cianchosaint` — Separated Pillar 2: Elections, Political Evidence & Civic OSINT.
 *
 * Unites our flagship May 2027 Electoral Maps & PR-STV/FPTP Simulators, 12-Party
 * Windowed Finance/Policy/Vote Evidence, Northern Ireland 7-Dossier 5-Tile PDF
 * Provenance, Multi-Source Anti-Radicalisation Methodology, HMGCC Hardware
 * Case Study, and the Two-Zone Air-Gap Boundary under the Civic Sapphire theme
 * — 100% hydrated from public edge snapshots (`0` dead `:4010` calls!).
 */
import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link, useRouterState } from "@tanstack/react-router";
import * as React from "react";

import { MultiSourceResearchGuide } from "../../components/cianchosaint/MultiSourceResearchGuide";
import { Elections2027Studio } from "../../components/elections/Elections2027Studio";
import { NiPoliticalProvenanceStudio } from "../../components/elections/NiPoliticalProvenanceStudio";
import { FrozenDuckLakeWasmExplorer } from "../../components/lakehouse/FrozenDuckLakeWasmExplorer";
import {
  type PillarTabDescriptor,
  PillarWorkspaceShell,
} from "../../components/stitch/PillarWorkspaceShell";
import { showcaseBundleOptions } from "../../lib/edge-data/snapshot-client";

export const Route = createFileRoute("/cianchosaint" as never)({
  component: CianchosaintHubPage,
});

type CianchosaintTab = "elections" | "provenance" | "methodology" | "hmgcc" | "privacy";
const VALID_TABS: readonly CianchosaintTab[] = [
  "elections",
  "provenance",
  "methodology",
  "hmgcc",
  "privacy",
];

export function CianchosaintHubPage(): React.ReactElement {
  const searchStr = useRouterState({ select: (s) => s.location.searchStr });
  const initialTab = React.useMemo<CianchosaintTab>(() => {
    const t = new URLSearchParams(searchStr).get("tab") as CianchosaintTab | null;
    return t && VALID_TABS.includes(t) ? t : "elections";
  }, [searchStr]);

  const [activeTab, setActiveTab] = React.useState<CianchosaintTab>(initialTab);
  React.useEffect(() => {
    setActiveTab(initialTab);
  }, [initialTab]);

  const handleSelectTab = (id: string) => {
    const next = (VALID_TABS.includes(id as CianchosaintTab) ? id : "elections") as CianchosaintTab;
    setActiveTab(next);
    if (typeof window !== "undefined") {
      const url = new URL(window.location.href);
      url.searchParams.set("tab", next);
      window.history.replaceState(null, "", url.pathname + url.search);
    }
  };

  const showcaseQ = useQuery(showcaseBundleOptions());
  const hmgcc = showcaseQ.data?.cianchosaint_hmgcc;
  const ig = showcaseQ.data?.instagram_case_study;

  const tabs: PillarTabDescriptor[] = [
    {
      id: "elections",
      label: "May 2027 Maps & 12 Parties",
      badge: "Live",
      summary:
        "Official ONS/OSNI boundary choropleths, equal-seat cartograms, PR-STV & multi-member FPTP simulators for Liverpool (64 wards) & Northern Ireland (90 MLAs / 462 seats), plus 12-party finance, NLP & votes.",
      render: () => <Elections2027Studio />,
    },
    {
      id: "provenance",
      label: "NI 7-Dossier PDF Provenance",
      badge: "26 PDFs",
      summary:
        "Click any statistic, quote, or party position across 7 Northern Ireland socioeconomic & historical dossiers to inspect the exact verbatim PDF page region (5-Tile Provenance).",
      render: () => <NiPoliticalProvenanceStudio />,
    },
    {
      id: "methodology",
      label: "Multi-Source & DuckLake SQL",
      badge: "OSINT",
      summary:
        "How Cianchosaint pairs social-media posts with official manifestos, statutory donation registers, and parliamentary votes to counter single-feed recursive radicalisation.",
      render: () => (
        <div className="space-y-6">
          <MultiSourceResearchGuide />

          {ig?.accounts && ig.accounts.length > 0 ? (
            <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="cf-eyebrow">Executive vs Party Separation Rule</span>
                  <h3 className="cf-display text-lg font-bold text-[var(--cf-text)]">
                    Verified Official-Account Snapshot ({ig.snapshot_date})
                  </h3>
                </div>
                <span className="cf-chip font-mono text-[10px]">
                  {ig.allowlist_party_count ?? 26} allowlisted entities
                </span>
              </div>
              <p className="text-xs text-[var(--cf-text-muted)]">
                Civil-service executive channels (e.g., Welsh Government) are strictly separated
                from partisan campaign accounts (Plaid Cymru, Welsh Labour, SNP) in schema and SQL.
              </p>
              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                {ig.accounts.map((acc) => (
                  <div
                    key={acc.handle}
                    className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/60 p-3 text-xs"
                  >
                    <div className="font-mono font-bold text-[var(--cf-accent)]">{acc.handle}</div>
                    <div className="mt-0.5 font-semibold text-[var(--cf-text)]">{acc.entity}</div>
                    <div className="text-[11px] text-[var(--cf-text-muted)]">{acc.kind}</div>
                    <div className="mt-1.5 font-mono text-[10px] text-[var(--cf-text-muted)]">
                      {acc.followers} followers · {acc.posts_observed} posts indexed
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}

          <FrozenDuckLakeWasmExplorer vertical="cianchosaint" />
        </div>
      ),
    },
    {
      id: "hmgcc",
      label: "HMGCC Hardware Case Study",
      badge: "4 Signals",
      summary:
        "Public co-creation research blueprint modelling non-destructive counterfeit phone hardware anomaly detection across 4 physical telemetry modalities.",
      render: () => (
        <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-4">
          <div className="space-y-1 border-b border-[var(--cf-border)] pb-3">
            <span className="cf-eyebrow">Public Engineering Case Study · UK / ROI / NI Supply Chain</span>
            <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
              {hmgcc?.title ??
                "HMGCC Co-Creation Challenge — Counterfeit Phone Hardware Anomaly Detection"}
            </h2>
            <p className="text-xs text-[var(--cf-text-muted)]">
              Pipeline:{" "}
              <code className="font-mono">
                {hmgcc?.source_pipeline ??
                  "Deep Research → Pydantic v2 Typed Extraction → DLT → DuckLake + LanceDB → ADK"}
              </code>
            </p>
          </div>

          <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
            {(hmgcc?.modalities ?? []).map((mod) => (
              <article
                key={mod.id}
                className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/55 p-4 text-xs space-y-1.5"
              >
                <div className="font-bold text-sm text-[var(--cf-text)]">{mod.name}</div>
                <p className="leading-relaxed text-[var(--cf-text-muted)]">{mod.signal}</p>
                <div className="pt-1 font-mono text-[11px] font-semibold text-[var(--cf-accent)]">
                  Model: {mod.model}
                </div>
              </article>
            ))}
          </div>
        </div>
      ),
    },
    {
      id: "privacy",
      label: "Two-Zone Air-Gap Boundary",
      badge: "Zero-Leak",
      summary:
        "Visual proof of how public electoral/statutory OSINT (Zone A) is physically separated from private road-safety & field media vaults (Zone B on local :8888).",
      render: () => (
        <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-4">
          <div className="space-y-1">
            <span className="cf-eyebrow">Hard Infrastructure &amp; Privacy Separation</span>
            <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
              Zone-A Public Civic OSINT vs. Zone-B Local-Only Vault
            </h2>
            <p className="text-xs text-[var(--cf-text-muted)]">
              Enforced simultaneously by <code className="font-mono">.gitignore</code>,{" "}
              <code className="font-mono">lakehouse_self_healer.py</code>, and Cloudflare{" "}
              <code className="font-mono">edge-worker.ts</code> (<code className="font-mono">HTTP 403</code>{" "}
              on <code className="font-mono">/policing-pdfs</code>).
            </p>
          </div>

          <div className="overflow-x-auto">
            <svg
              viewBox="0 0 780 165"
              className="h-auto w-full min-w-[600px]"
              role="img"
              aria-label="Two-Zone Cianchosaint privacy boundary diagram"
            >
              <rect x="10" y="12" width="350" height="140" rx="12" fill="var(--cf-accent-soft)" stroke="var(--cf-accent)" strokeWidth="1.5" />
              <text x="26" y="38" fontSize="11" fontWeight="700" fill="var(--cf-accent)">
                ZONE A · PUBLIC EDGE (demo.cianfhoghlaim.ie)
              </text>
              <text x="26" y="62" fontSize="12" fontWeight="700" fill="var(--cf-text)">
                OGL v3.0 Boundaries · EC/SIPO Finance · Hansard
              </text>
              <text x="26" y="84" fontSize="11" fill="var(--cf-text-muted)">
                • 64 Liverpool wards + 18 NI constituencies + 11 councils
              </text>
              <text x="26" y="104" fontSize="11" fill="var(--cf-text-muted)">
                • 26 SHA-256-allowlisted NI Deep Research public PDFs
              </text>
              <text x="26" y="124" fontSize="11" fill="var(--cf-text-muted)">
                • Windowed 2024–2026 statutory registers (15/15 checks PASS)
              </text>

              <line x1="390" y1="12" x2="390" y2="152" stroke="var(--cf-danger-text)" strokeWidth="2.5" strokeDasharray="5 4" />
              <text x="390" y="86" textAnchor="middle" fontSize="10" fontWeight="700" fill="var(--cf-danger-text)">
                AIR-GAP
              </text>

              <rect x="420" y="12" width="350" height="140" rx="12" fill="var(--cf-surface-2)" stroke="var(--cf-border)" strokeWidth="1.5" />
              <text x="436" y="38" fontSize="11" fontWeight="700" fill="var(--cf-warn-text)">
                ZONE B · LOCAL BUNCHLOCH ONLY (127.0.0.1:8888)
              </text>
              <text x="436" y="62" fontSize="12" fontWeight="700" fill="var(--cf-text)">
                stedding/chosaint_vault/ (Never Committed / Synced)
              </text>
              <text x="436" y="84" fontSize="11" fill="var(--cf-text-muted)">
                • Road-safety dashcam/photo triage &amp; H3 collision analysis
              </text>
              <text x="436" y="104" fontSize="11" fill="var(--cf-text-muted)">
                • Processed exclusively by local Unsloth Gemma 4 (:8888)
              </text>
              <text x="436" y="124" fontSize="11" fill="var(--cf-text-muted)">
                • Zero cloud API calls · HTTP 403 blocked on Cloudflare Worker
              </text>
            </svg>
          </div>
        </div>
      ),
    },
  ];

  return (
    <PillarWorkspaceShell
      pillar="cianchosaint"
      pillarTagline="OGL v3.0 Electoral Cartography · Statutory Finance · 5-Tile PDF Provenance"
      title="May 2027 Elections, Multi-Source Political Evidence & Civic OSINT"
      audience="Voters & Journalists · Electoral Analysts · Civic Researchers"
      lead={
        <>
          Explore ward and constituency battlegrounds for the <strong>May 2027 Liverpool &amp;
          Northern Ireland elections</strong>, compare 12 parties across statutory donations,
          equal-weight policy themes, and recorded votes, and trace every Northern Ireland research
          finding back to its verbatim PDF page.
        </>
      }
      metrics={[
        { label: "Liverpool 2027", value: "64 / 85", sub: "wards / council seats" },
        { label: "NI May 2027", value: "90 / 462", sub: "MLAs / 11 councils" },
        { label: "Hydrated Parties", value: "12", sub: "2024–2026 EC & SIPO" },
        { label: "NI Dossiers", value: "7 · 26 PDFs", sub: "1,520 cited chunks" },
        { label: "Self-Healer", value: "0 leaks", sub: "Zone-B 403 enforced" },
      ]}
      tabs={tabs}
      activeTabId={activeTab}
      onSelectTab={handleSelectTab}
      headerActions={
        <Link to="/elections" className="cf-btn text-xs">
          Full-Width Map Desk ↗
        </Link>
      }
      architectureSteps={[
        {
          stage: "Official Registers & Geo",
          detail: "ONS/OSNI OGL v3.0 boundaries, UK Electoral Commission API, ROI SIPO & Assembly votes.",
          repoPath: "dlt_sources/british_isles/elections",
        },
        {
          stage: "5-Tile PDF Provenance",
          detail: "SHA-256 public allowlist (26 NI Deep Research PDFs) + Pydantic v2 region extraction.",
          repoPath: "schemas_src/extractors",
        },
        {
          stage: "Self-Healing Finance Gate",
          detail: "Separates private donations from HoC Short Money & local accounting units.",
          repoPath: "orchestration/healer/lakehouse_self_healer.py",
        },
        {
          stage: "Edge V8 Isolate Simulators",
          detail: "Sub-15ms PR-STV Droop-quota & FPTP swing engines on Cloudflare Workers.",
          repoPath: "web/apps/cianfhoghlaim-nua/worker/elections-engine.ts",
        },
      ]}
    />
  );
}

export default CianchosaintHubPage;
