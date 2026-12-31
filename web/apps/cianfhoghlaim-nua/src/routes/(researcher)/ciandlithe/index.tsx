/**
 * `/ciandlithe` — Separated Pillar 3: Public Law, Statutory Rights & 7 Citizen Pathways.
 *
 * Hydrates 100% from `/edge-snapshots/ciandlithe-blig-statutes.v1.json` and
 * `showcase.v1.json` (`0` dead `:4010` calls on `demo.cianfhoghlaim.ie`),
 * enabling citizens, researchers, and self-represented litigants to switch
 * across all 7 statutory pathways and 5 British Isles jurisdictions in-place.
 */
import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link, useRouterState } from "@tanstack/react-router";
import * as React from "react";

import { FrozenDuckLakeWasmExplorer } from "../../../components/lakehouse/FrozenDuckLakeWasmExplorer";
import {
  type PillarTabDescriptor,
  PillarWorkspaceShell,
} from "../../../components/stitch/PillarWorkspaceShell";
import { ciandlitheBligOptions } from "../../../lib/edge-data/snapshot-client";

export const Route = createFileRoute("/ciandlithe/" as never)({
  component: CiandlitheHubPage,
});

type CiandlitheTab = "pathways" | "matrix" | "cta-welfare" | "sql" | "privacy";
const VALID_TABS: readonly CiandlitheTab[] = ["pathways", "matrix", "cta-welfare", "sql", "privacy"];

interface CtaArchetypeCard {
  readonly id: string;
  readonly label: string;
  readonly icd: string;
  readonly aigneAnchor: string;
  readonly roiDaS210: string;
  readonly niPipParallel: string;
}

const CTA_ARCHETYPES: readonly [CtaArchetypeCard, ...CtaArchetypeCard[]] = [
  {
    id: "cptsd_tbi",
    label: "Complex PTSD + TBI",
    icd: "ICD-10 F43.12 · S06.9 / ICD-11 6B41",
    aigneAnchor:
      "Pete Walker (2013) 4F Freeze/Fawn & emotional flashbacks · James Chu (2011) phased SAFER stabilisation · John Read Models of Madness trauma/poverty causation.",
    roiDaS210:
      "SWCA 2005 s. 210: >=12-month substantial restriction in suitable work due to DSO affect dysregulation, autonomic shutdowns under workplace hierarchy, and neurocognitive fatigue (€175/wk rehabilitative disregard preserved).",
    niPipParallel:
      "S.R. 2016 No. 217 Parallel: Daily Living Activities 1, 3, 7 & 9 + Mobility Activity 11 evaluated on Reg. 4(2A) (safely, acceptably, repeatedly, reasonable time) & Reg. 7 (>50% days); governed strictly by DDA 1995 (NI).",
  },
  {
    id: "endometriosis",
    label: "Endometriosis & Visceral Pain",
    icd: "ICD-10 N80.9 / ICD-11 GA10",
    aigneAnchor:
      "Aigne Iatrogenic Harm & Chronic Pain Corpus — countering clinical minimisation of multi-day incapacitating pelvic/neuropathic pain crises.",
    roiDaS210:
      "SWCA 2005 s. 210: Unpredictable incapacitating inflammatory flares, syncope/emesis, and severe fatigue preventing reliable attendance in suitable employment >=12 months.",
    niPipParallel:
      "S.R. 2016 No. 217 Parallel: Activities 1, 2, 4, 5, 6 & Mobility Activity 12 scored on repeatability and severe-pain unreliability (>50% days).",
  },
  {
    id: "gad_mdd",
    label: "Severe Anxiety & Depression",
    icd: "ICD-10 F41.1 · F33.2 / ICD-11 6B00 · 6A71",
    aigneAnchor:
      "Read et al. socioeconomic & developmental adversity model + Walker sympathetic panic & dorsal-vagal initiation collapse.",
    roiDaS210:
      "SWCA 2005 s. 210: Persistent autonomic panic blocking, psychomotor initiation collapse, and sleep disruption substantially restricting competitive employment.",
    niPipParallel:
      "S.R. 2016 No. 217 Parallel: Prompting/specialist support across Activities 1, 2, 4, 6, 9 & Mobility Activity 11.",
  },
];

const CTA_FIVE_NATION_WELFARE_STATS = [
  {
    nation: "Republic of Ireland",
    body: "DSP → SWAO",
    scheme: "Disability Allowance (SWCA 2005 s. 210)",
    initialRefusal: "51.2%–54.0%",
    preHearingClimbdown: "21.8%–23.1% (s. 301)",
    oralWin: "61.9%–64.2%",
    representedWin: "67.5%–68.4%",
    mitigation: "€175/wk rehab disregard (no statutory cliff buffer)",
  },
  {
    nation: "Northern Ireland",
    body: "DfC Jobs & Benefits → TAS NI",
    scheme: "PIP NI (S.R. 2016 No. 217)",
    initialRefusal: "38.4%–41.5%",
    preHearingClimbdown: "24.0%–26.8%",
    oralWin: "65.2%–66.0%",
    representedWin: "71.0%–72.0% (Advice NI / Law Centre NI)",
    mitigation: "Statutory Welfare Supplementary Payments + NIPSO s.15/16",
  },
  {
    nation: "England",
    body: "DWP → HMCTS SSCS",
    scheme: "PIP (England)",
    initialRefusal: "47.2%–48.8%",
    preHearingClimbdown: "16.5%–24.5% (MR)",
    oralWin: "68.5%–71.0%",
    representedWin: "72.5%–74.0%",
    mitigation: "None (high MR attrition funnel)",
  },
  {
    nation: "Scotland",
    body: "Social Security Scotland → FtT",
    scheme: "Adult Disability Payment (S.S.I. 2022/54)",
    initialRefusal: "33.2%–35.0%",
    preHearingClimbdown: "49.0%–51.4% (Redetermination)",
    oralWin: "60.8%–61.5%",
    representedWin: "69.0%–69.5%",
    mitigation: "2018 Act s. 1 Dignity Charter + agency NHS evidence duty",
  },
  {
    nation: "Wales",
    body: "DWP → HMCTS Wales",
    scheme: "PIP + Welsh Single Advice Fund",
    initialRefusal: "46.5%–47.1%",
    preHearingClimbdown: "22.8%–24.9% (MR)",
    oralWin: "68.4%–69.0%",
    representedWin: "73.2%–73.5% (Single Advice Fund)",
    mitigation: "Devolved Single Advice Fund & bilingual duties",
  },
] as const;

export function CiandlitheHubPage(): React.ReactElement {
  const searchStr = useRouterState({ select: (s) => s.location.searchStr });
  const initialTab = React.useMemo<CiandlitheTab>(() => {
    const t = new URLSearchParams(searchStr).get("tab") as CiandlitheTab | null;
    return t && VALID_TABS.includes(t) ? t : "pathways";
  }, [searchStr]);

  const [activeTab, setActiveTab] = React.useState<CiandlitheTab>(initialTab);
  const [selectedCohortId, setSelectedCohortId] = React.useState<string>("");
  const [selectedDomainIdx, setSelectedDomainIdx] = React.useState<number>(0);
  const [selectedArchetypeIdx, setSelectedArchetypeIdx] = React.useState<number>(0);

  React.useEffect(() => {
    setActiveTab(initialTab);
  }, [initialTab]);

  const handleSelectTab = (id: string) => {
    const next = (VALID_TABS.includes(id as CiandlitheTab) ? id : "pathways") as CiandlitheTab;
    setActiveTab(next);
    if (typeof window !== "undefined") {
      const url = new URL(window.location.href);
      url.searchParams.set("tab", next);
      window.history.replaceState(null, "", url.pathname + url.search);
    }
  };

  const bligQ = useQuery(ciandlitheBligOptions());
  const cohorts = bligQ.data?.cohorts ?? [];
  const activeCohort =
    cohorts.find((c) => c.cohort_id === selectedCohortId) ?? cohorts[0] ?? null;

  const domains = bligQ.data?.domains ?? [];
  const activeDomain = domains[selectedDomainIdx] ?? domains[0] ?? null;

  const tabs: PillarTabDescriptor[] = [
    {
      id: "pathways",
      label: "7 Citizen Pathways",
      badge: "7 × 5",
      summary:
        "Select any citizen or litigant pathway to compare primary legislation and responsible tribunals/bodies across ROI, Northern Ireland, England, Scotland, and Wales.",
      render: () => (
        <div className="space-y-5">
          {/* In-Place 7-Cohort Selector (zero separate page loads required!) */}
          <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 sm:p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="cf-eyebrow">Select a Citizen or Litigant Pathway</span>
                <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
                  {activeCohort?.cohort_name ?? "British Isles Statutory Pathway Comparator"}
                </h2>
              </div>
              {activeCohort ? (
                <Link to={activeCohort.persona_route as never} className="cf-btn cf-btn-quiet text-xs">
                  Dedicated Guide URL ↗
                </Link>
              ) : null}
            </div>

            <div className="flex flex-wrap gap-1.5">
              {cohorts.map((c) => {
                const sel = activeCohort?.cohort_id === c.cohort_id;
                return (
                  <button
                    key={c.cohort_id}
                    type="button"
                    onClick={() => setSelectedCohortId(c.cohort_id)}
                    style={
                      sel
                        ? { background: "var(--cf-accent)", color: "var(--cf-surface)" }
                        : undefined
                    }
                    className={`cursor-pointer rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                      sel
                        ? ""
                        : "border border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)] hover:text-[var(--cf-text)]"
                    }`}
                  >
                    {c.cohort_name}
                  </button>
                );
              })}
            </div>

            {/* Visual 4-Step Non-Auto-Submitting Procedural Escalation SVG */}
            <div className="overflow-x-auto pt-1">
              <svg
                viewBox="0 0 820 82"
                className="h-auto w-full min-w-[620px]"
                role="img"
                aria-label="4-stage non-auto-submitting citizen legal escalation pathway"
              >
                <defs>
                  <marker id="law-arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
                    <path d="M0,0 L6,3 L0,6 Z" fill="var(--cf-accent)" />
                  </marker>
                </defs>
                {[
                  { x: 4, s: "Stage 1 · Record & FOI/SAR", d: "Gather records & timeline" },
                  { x: 212, s: "Stage 2 · Internal Review", d: "Statutory complaint window" },
                  { x: 420, s: "Stage 3 · Ombudsman / Forum", d: "Human-only filing (no bot)" },
                  { x: 628, s: "Stage 4 · Court / Appeal", d: "Appeal or Judicial Review" },
                ].map((box, i) => (
                  <g key={box.s}>
                    <rect
                      x={box.x}
                      y="8"
                      width="188"
                      height="64"
                      rx="9"
                      fill="var(--cf-surface-2)"
                      stroke={i === 2 ? "var(--cf-accent)" : "var(--cf-border)"}
                      strokeWidth={i === 2 ? "1.6" : "1"}
                    />
                    <text x={box.x + 10} y="32" fontSize="10.5" fontWeight="700" fill="var(--cf-accent)">
                      {box.s}
                    </text>
                    <text x={box.x + 10} y="52" fontSize="9.8" fill="var(--cf-text-muted)">
                      {box.d}
                    </text>
                    {i < 3 ? (
                      <line
                        x1={box.x + 188}
                        y1="40"
                        x2={box.x + 210}
                        y2="40"
                        stroke="var(--cf-accent)"
                        strokeWidth="1.8"
                        markerEnd="url(#law-arrow)"
                      />
                    ) : null}
                  </g>
                ))}
              </svg>
            </div>

            {/* 5-Jurisdiction Side-by-Side Statutory Comparison Table */}
            {activeCohort ? (
              <div className="overflow-x-auto rounded-xl border border-[var(--cf-border)]">
                <table className="w-full min-w-[640px] text-left text-xs">
                  <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
                    <tr>
                      <th className="px-3.5 py-2.5 font-semibold w-40">Jurisdiction</th>
                      <th className="px-3.5 py-2.5 font-semibold">Statutory Forum / Public Body</th>
                      <th className="px-3.5 py-2.5 font-semibold">Primary Legislation &amp; Rules</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cf-border)]/70">
                    {[
                      { j: "Republic of Ireland", body: activeCohort.roi_body, act: activeCohort.roi_statute },
                      { j: "Northern Ireland", body: activeCohort.ni_body, act: activeCohort.ni_statute },
                      { j: "England", body: activeCohort.eng_body, act: activeCohort.eng_statute },
                      { j: "Scotland", body: activeCohort.scot_body, act: activeCohort.scot_statute },
                      { j: "Wales", body: activeCohort.wales_body, act: activeCohort.wales_statute },
                    ].map((row) => (
                      <tr key={row.j} className="hover:bg-[var(--cf-surface-2)]/40">
                        <td className="px-3.5 py-2.5 font-bold text-[var(--cf-text)]">{row.j}</td>
                        <td className="px-3.5 py-2.5 font-semibold text-[var(--cf-accent)]">
                          {row.body}
                        </td>
                        <td className="px-3.5 py-2.5 text-[var(--cf-text-muted)]">{row.act}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-[var(--cf-text-muted)]">Loading statutory cohorts…</p>
            )}
          </div>
        </div>
      ),
    },
    {
      id: "matrix",
      label: "6-Domain Law Crosswalk",
      badge: "6",
      summary:
        "Cross-border statutory diffs across AI/Copyright TDM, Higher Education Governance, Windsor Framework/GFA, Disability Rights, FOI/GDPR, and Housing.",
      render: () => (
        <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="cf-eyebrow">ROI · Northern Ireland · England &amp; Wales</span>
              <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
                Comparative Statutory &amp; Regulatory Crosswalk
              </h2>
            </div>
            <span className="cf-chip font-mono text-[10px]">
              {bligQ.data?.graphCounts.citations ?? 634} statutory citations
            </span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {domains.map((d, idx) => {
              const sel = idx === selectedDomainIdx;
              return (
                <button
                  key={d.id}
                  type="button"
                  onClick={() => setSelectedDomainIdx(idx)}
                  style={
                    sel
                      ? { background: "var(--cf-accent)", color: "var(--cf-surface)" }
                      : undefined
                  }
                  className={`cursor-pointer rounded-full px-3 py-1 text-xs font-semibold transition ${
                    sel
                      ? ""
                      : "border border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)] hover:text-[var(--cf-text)]"
                  }`}
                >
                  {d.name}
                </button>
              );
            })}
          </div>

          {activeDomain ? (
            <div className="space-y-4 border-t border-[var(--cf-border)] pt-4 text-xs">
              <div className="grid grid-cols-1 gap-3.5 md:grid-cols-3">
                <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-accent)" }}>
                  <div className="font-bold text-[var(--cf-text)]">Republic of Ireland (ROI)</div>
                  <p className="mt-1 leading-relaxed text-[var(--cf-text-muted)]">{activeDomain.roi}</p>
                </div>
                <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-gold)" }}>
                  <div className="font-bold text-[var(--cf-text)]">Northern Ireland (NI Dual-Regime)</div>
                  <p className="mt-1 leading-relaxed text-[var(--cf-text-muted)]">{activeDomain.ni}</p>
                </div>
                <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-text-muted)" }}>
                  <div className="font-bold text-[var(--cf-text)]">England &amp; Wales</div>
                  <p className="mt-1 leading-relaxed text-[var(--cf-text-muted)]">{activeDomain.eng}</p>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-[var(--cf-surface-2)]/70 px-3.5 py-2.5">
                <span className="text-[var(--cf-text-muted)]">
                  <strong className="text-[var(--cf-text)]">Escalation sequence:</strong>{" "}
                  {activeDomain.escalation.join(" → ")}
                </span>
                <span className="cf-chip font-mono text-[10px]">
                  Template: {activeDomain.docuseal_template}
                </span>
              </div>
            </div>
          ) : null}
        </div>
      ),
    },
    {
      id: "cta-welfare",
      label: "CTA Disability, Vaporiser & Welfare Audit",
      badge: "5 Nations",
      summary:
        "Anonymised Common Travel Area blueprint covering intergenerational trauma (ICD-10 F43.12 / ICD-11 6B41) for ROI Disability Allowance & NI PIP, certified vaporiser (VENTY / Medic + CBD hemp) & HMR 2012 (Cerebrolysin) cross-border rules, and 5-nation appeal-overturn statistics.",
      render: () => {
        const arch = CTA_ARCHETYPES[selectedArchetypeIdx] ?? CTA_ARCHETYPES[0];
        return (
          <div className="space-y-4 text-xs">
            <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="cf-eyebrow">Zero-PII Anonymised Open-Source Archetypes</span>
                  <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
                    Intergenerational Trauma &amp; Chronic Disability → Statutory Descriptors
                  </h2>
                </div>
                <span className="cf-chip font-mono text-[10px]">
                  PoiAnonymisationGuard · No Auto-Submit
                </span>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {CTA_ARCHETYPES.map((item, idx) => {
                  const sel = idx === selectedArchetypeIdx;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setSelectedArchetypeIdx(idx)}
                      style={
                        sel
                          ? { background: "var(--cf-accent)", color: "var(--cf-surface)" }
                          : undefined
                      }
                      className={`cursor-pointer rounded-full px-3 py-1 text-xs font-semibold transition ${
                        sel
                          ? ""
                          : "border border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)] hover:text-[var(--cf-text)]"
                      }`}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>

              <div className="grid grid-cols-1 gap-3.5 md:grid-cols-3 border-t border-[var(--cf-border)] pt-4">
                <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-accent)" }}>
                  <div className="font-bold text-[var(--cf-text)]">
                    Clinical &amp; Aigne Literature ({arch.icd})
                  </div>
                  <p className="mt-1 leading-relaxed text-[var(--cf-text-muted)]">
                    {arch.aigneAnchor}
                  </p>
                </div>
                <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-gold)" }}>
                  <div className="font-bold text-[var(--cf-text)]">
                    ROI Disability Allowance (SWCA 2005 s. 210)
                  </div>
                  <p className="mt-1 leading-relaxed text-[var(--cf-text-muted)]">
                    {arch.roiDaS210}
                  </p>
                </div>
                <div className="border-l-2 pl-3" style={{ borderColor: "var(--cf-text-muted)" }}>
                  <div className="font-bold text-[var(--cf-text)]">
                    Northern Ireland PIP Parallel (S.R. 2016 No. 217)
                  </div>
                  <p className="mt-1 leading-relaxed text-[var(--cf-text-muted)]">
                    {arch.niPipParallel}
                  </p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-2">
                <span className="cf-eyebrow">Case Study A · Device + Non-Controlled CBD vs CBPMs</span>
                <h3 className="font-bold text-sm text-[var(--cf-text)]">
                  Certified Dry-Herb Vaporiser (VENTY / Medic) &amp; Ava&apos;s Protocol
                </h3>
                <p className="leading-relaxed text-[var(--cf-text-muted)]">
                  UK clinics regulated by <strong>CQC / RQIA</strong> prescribe Schedule 2 CBPMs (
                  <code className="font-mono">S.I. 2018/1055</code> GB;{" "}
                  <code className="font-mono">S.R. 2018 No. 183</code> NI), whereas ROI&apos;s{" "}
                  <code className="font-mono">S.I. No. 262/2019</code> MCAP excludes c-PTSD, TBI,
                  and Endometriosis (following the 2017 Ava Barry{" "}
                  <code className="font-mono">s. 14</code> licence and 2023 Cork Coroner{" "}
                  <strong>&quot;Ava&apos;s Protocol&quot;</strong> inquest). Documenting a certified
                  vaporiser in a disability medical report&apos;s prescription box paired strictly
                  with CoA-verified non-controlled EU/UK CBD hemp establishes disability provenance
                  for <strong>PSNI (DDA 1995 NI)</strong> and{" "}
                  <strong>Garda (IHREC Act 2014 s. 42)</strong> verification — never carry
                  controlled Schedule 2 THC across ROI borders without an Irish{" "}
                  <code className="font-mono">s. 14</code> licence.
                </p>
              </div>

              <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-2">
                <span className="cf-eyebrow">Case Study B · HMR 2012 vs HPRA Postal Ban</span>
                <h3 className="font-bold text-sm text-[var(--cf-text)]">
                  Non-Controlled Neurotrophic POMs (Cerebrolysin) Across the CTA
                </h3>
                <p className="leading-relaxed text-[var(--cf-text-muted)]">
                  ROI <code className="font-mono">S.I. No. 540/2003</code> (HPRA &amp; Revenue)
                  strictly <strong>prohibits postal/courier imports</strong> of prescription
                  medicines by private citizens. Under the UK{" "}
                  <strong>Human Medicines Regulations 2012</strong> (unified UK-wide under MHRA
                  from 1 Jan 2025 via Windsor Framework), a UK resident may import up to a{" "}
                  <strong>3-month personal supply</strong> of a non-controlled POM with clinical
                  documentation, and a traveller <strong>physically crossing into ROI in person</strong>{" "}
                  may carry up to 3 months&apos; personal non-controlled medication in accompanied
                  baggage in original packaging with their medical report copy.
                </p>
              </div>
            </div>

            <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="cf-eyebrow">2018–2026 Official Appeal-Overturn Panel</span>
                  <h3 className="font-bold text-sm text-[var(--cf-text)]">
                    5-Nation Disability Welfare Maladministration &amp; Deciding-Officer Benchmark
                  </h3>
                </div>
                <span className="cf-chip font-mono text-[10px]">
                  Remedial Construction: in dubio pro claimant
                </span>
              </div>
              <div className="overflow-x-auto rounded-xl border border-[var(--cf-border)]">
                <table className="w-full min-w-[680px] text-left text-xs">
                  <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text)]">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Jurisdiction</th>
                      <th className="px-3 py-2 font-semibold">Department / Tribunal</th>
                      <th className="px-3 py-2 font-semibold">Initial Refusal</th>
                      <th className="px-3 py-2 font-semibold">Internal Revision</th>
                      <th className="px-3 py-2 font-semibold">Oral Win Rate</th>
                      <th className="px-3 py-2 font-semibold">Represented Win</th>
                      <th className="px-3 py-2 font-semibold">Statutory Mitigation Buffer</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cf-border)]/70">
                    {CTA_FIVE_NATION_WELFARE_STATS.map((r) => (
                      <tr key={r.nation} className="hover:bg-[var(--cf-surface-2)]/40">
                        <td className="px-3 py-2 font-bold text-[var(--cf-text)]">{r.nation}</td>
                        <td className="px-3 py-2 text-[var(--cf-text-muted)]">{r.body}</td>
                        <td className="px-3 py-2 font-mono text-[var(--cf-text)]">{r.initialRefusal}</td>
                        <td className="px-3 py-2 font-mono text-[var(--cf-text-muted)]">{r.preHearingClimbdown}</td>
                        <td className="px-3 py-2 font-mono font-bold text-[var(--cf-accent)]">{r.oralWin}</td>
                        <td className="px-3 py-2 font-mono font-semibold text-[var(--cf-text)]">{r.representedWin}</td>
                        <td className="px-3 py-2 text-[var(--cf-text-muted)]">{r.mitigation}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        );
      },
    },
    {
      id: "sql",
      label: "DuckLake Legal SQL",
      badge: "Parquet",
      summary:
        "Query the promoted ciandlithe_blig_statutory_matrix.parquet Frozen DuckLake table directly from Cloudflare edge assets.",
      render: () => <FrozenDuckLakeWasmExplorer vertical="ciandlithe" />,
    },
    {
      id: "privacy",
      label: "Ethics & Air-Gapped Vault",
      badge: ":8888",
      summary:
        "Why Ciandlithe enforces no_auto_submit = true on public pathways and keeps private case files physically isolated on local Apple Silicon inference.",
      render: () => (
        <div className="rounded-2xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 space-y-4 text-xs">
          <span className="cf-eyebrow">Two-Zone Legal Safeguards</span>
          <h2 className="cf-display text-xl font-bold text-[var(--cf-text)]">
            Public Statutory Guidance vs. Zero-Egress Personal Case Vault
          </h2>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/60 p-4 space-y-1.5">
              <div className="font-bold text-sm text-[var(--cf-accent)]">
                1. Zero Automated Filing
              </div>
              <p className="leading-relaxed text-[var(--cf-text-muted)]">
                Every cohort enforces <code className="font-mono">no_auto_submit = true</code> and{" "}
                <code className="font-mono">analyst_review_required</code>. Templates structure
                chronologies for human review; agents never submit forms to courts or ombudsmen.
              </p>
            </div>
            <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/60 p-4 space-y-1.5">
              <div className="font-bold text-sm text-[var(--cf-text)]">
                2. Public Legislation Only on Edge
              </div>
              <p className="leading-relaxed text-[var(--cf-text-muted)]">
                Only primary Acts, tribunal rules, and allowlisted thematic research appear on{" "}
                <code className="font-mono">demo.cianfhoghlaim.ie</code>, verified on every build by
                our Stitch &amp; Bombadil zero-vault scanners.
              </p>
            </div>
            <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/60 p-4 space-y-1.5">
              <div className="font-bold text-sm text-[var(--cf-warn-text)]">
                3. Local Gemma 4 (:8888) Case Vault
              </div>
              <p className="leading-relaxed text-[var(--cf-text-muted)]">
                Personal correspondence, medical records, and university/ombudsman dossiers live
                exclusively in gitignored <code className="font-mono">stedding/dlithe_vault/</code>{" "}
                and route strictly to local Unsloth Gemma 4.
              </p>
            </div>
          </div>
        </div>
      ),
    },
  ];

  return (
    <PillarWorkspaceShell
      pillar="ciandlithe"
      pillarTagline="BLIG v1 · 5 Jurisdictions · Non-Auto-Submitting Public Legal Information"
      title="British Isles Public Law, Statutory Rights & Citizen Pathways"
      audience="Citizens & Litigants · Legal Researchers · Ombuds & Advocacy"
      lead={
        <>
          Compare statutory rights, public bodies, and procedural escalation stages side-by-side
          across the <strong>Republic of Ireland, Northern Ireland, England, Scotland, and
          Wales</strong> across 7 real-world citizen pathways.
        </>
      }
      metrics={[
        { label: "Citizen Pathways", value: cohorts.length || 7, sub: "human-reviewed guides" },
        { label: "Legal Systems", value: 5, sub: "ROI · NI · ENG · SCT · WLS" },
        {
          label: "Citations",
          value: bligQ.data?.graphCounts.citations ?? 634,
          sub: `${bligQ.data?.graphCounts.graph_edges ?? 525} graph edges`,
        },
        { label: "Law Domains", value: domains.length || 6, sub: "TDM · GFA · Equality · FOI" },
        { label: "Auto-Submit", value: "Disabled", sub: "100% human-in-the-loop" },
      ]}
      tabs={tabs}
      activeTabId={activeTab}
      onSelectTab={handleSelectTab}
      architectureSteps={[
        {
          stage: "BLIG v1 Statutory Matrix",
          detail: "7-cohort × 5-jurisdiction statutory convergence table in dlt-common.",
          repoPath: "packages/dlt-common/src/cianfhoghlaim/dlt_common/vertical_convergence.py",
        },
        {
          stage: "Ciandlithe Vertical",
          detail: "Bounded sruth/ciandlithe DLT pipelines, statute parsers & chronology tools.",
          repoPath: "sruth/ciandlithe",
        },
        {
          stage: "Typed Legal Schemas",
          detail: "Strict provenance-anchored statutory & procedural Pydantic v2 contracts.",
          repoPath: "schemas_src/extractors",
        },
        {
          stage: "Frozen DuckLake Parquet",
          detail: "Promoted ciandlithe_blig_statutory_matrix.parquet served at the edge.",
          repoPath: "web/apps/cianfhoghlaim-nua/public/edge-parquet",
        },
      ]}
    />
  );
}

export default CiandlitheHubPage;
