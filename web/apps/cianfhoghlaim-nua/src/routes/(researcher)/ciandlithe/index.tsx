// routes/(researcher)/ciandlithe/index.tsx — Two-Zone BLIG v1 Legal & Deep Research Hub.
// Zone A (PUBLIC): Unified Public Gemini Deep Research Context Shelf + British Isles Statutory Matrix.
// Zone B (PRIVATE_VAULT): Local Air-Gapped Legal, Email-Chronology & Disability Case-Study Workbench.

import { DataTable, StatusCard } from "@cianfhoghlaim/a2ui";
import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

import { getApiBaseUrl } from "../../../copilot/agui-bridge";

export const Route = createFileRoute("/ciandlithe/" as never)({
  component: CiandlitheHubPage,
});

const IS_PUBLIC_DEMO =
  (import.meta as unknown as { env?: Record<string, string | undefined> }).env
    ?.VITE_PUBLIC_DEMO_MODE === "true";

interface PublicDeepResearchItem {
  document_id: string;
  title: string;
  file_name: string;
  source_origin: string;
  folder_topic: string;
  primary_domain: string;
  domains: string[];
  page_count: number;
  public_excerpt: string;
}

interface PublicDeepResearchResponse {
  ok: boolean;
  public_count: number;
  total_public_count?: number;
  public_by_domain?: Record<string, number>;
  items: PublicDeepResearchItem[];
}

interface PrivateCaseSummary {
  case_id: string;
  title: string;
  jurisdiction: string;
  institution: string;
  artifact_count: number;
  email_turn_count: number;
  deep_research_link_count: number;
}

const BLIG_PRACTICE_DOMAINS: Array<Record<string, unknown>> = [
  {
    domain: "Higher Education, Procedural Fairness & Disability Rights",
    jurisdictions: "IE (Universities Act 1997 · Equal Status Acts · QA611 · Ombudsman), NI (DDA 1995 · NIPSO), EN (Equality Act 2010)",
    corpus_source: "Public statutory codes + leabharlann/ read-only research",
    baml_contract: "baml_src/sruth/ciandlithe/private_case_and_email_chronology.baml",
    clearance: "Zone A (Statutes) + Zone B (Private Vault)",
  },
  {
    domain: "Medical Malpractice, Neurological Injury & Disability Welfare",
    jurisdictions: "IE (HSE · DSP Disability Allowance · UNCRPD), UK/NI (NHS · HSC · PIP · NICE)",
    corpus_source: "Statutory inquiry reports (Sodium Valproate / Ava Barry) & clinical guidance",
    baml_contract: "ExtractMedicalCaseProfile / AssessDisabilityAndProceduralFairness",
    clearance: "Zone A (Policy) + Zone B (Personal Dossier)",
  },
  {
    domain: "Civil Litigation, Constitutional & Dual-Citizenship Law",
    jurisdictions: "IE (High/Circuit Court), EN/WLS, NI, SCT",
    corpus_source: "BAILII, Courts Service IE, Judiciary NI, Common Travel Area jurisprudence",
    baml_contract: "ExtractTransnationalJurisprudence / BLIG v1",
    clearance: "Zone A (Public OSINT)",
  },
  {
    domain: "Housing, Tenancy & Public Body Accountability",
    jurisdictions: "IE (RTB · Ombudsman), EN (Housing Ombudsman), NI (NIPSO), SCT",
    corpus_source: "RTB determination orders & tribunal rulings",
    baml_contract: "ExtractHousingDetermination / BLIG v1",
    clearance: "Zone A (Public OSINT)",
  },
];

const DOMAIN_FILTERS = [
  { id: "all", label: "All Domains" },
  { id: "tuatha_culture", label: "Túatha Culture & Language" },
  { id: "politics_governance", label: "Politics & Governance" },
  { id: "legal_statutory", label: "Legal & Statutory" },
  { id: "medicine_disability", label: "Medicine & Disability Policy" },
  { id: "education_pedagogy", label: "Education & EdTech" },
];

const PERSONA_LINKS = [
  { to: "/ciandlithe/self-rep", label: "Self-Represented" },
  { to: "/ciandlithe/wrc", label: "WRC / OITFET" },
  { to: "/ciandlithe/health-complain", label: "Health Complaints" },
  { to: "/ciandlithe/piab", label: "PIAB / IRB" },
  { to: "/ciandlithe/coroner", label: "Coroner" },
  { to: "/ciandlithe/inquest", label: "Inquest" },
  { to: "/ciandlithe/legal-aid", label: "Legal Aid" },
];

export function CiandlitheHubPage(): React.ReactElement {
  const [domainFilter, setDomainFilter] = React.useState<string>("all");
  const [selectedStatuteIdx, setSelectedStatuteIdx] = React.useState<number>(0);

  const statutesQ = useQuery<{
    ok: boolean;
    research_graph_counts: { documents: number; sections: number; citations: number; graph_edges: number; two_zone_catalog: number };
    domains: Array<{
      id: string;
      name: string;
      roi: string;
      ni: string;
      eng: string;
      escalation: string[];
      docuseal_template: string;
    }>;
  }>({
    queryKey: ["ciandlithe-public-statutes"],
    queryFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/sruth/ciandlithe/public-statutes`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    },
  });

  const publicDrQ = useQuery<PublicDeepResearchResponse>({
    queryKey: ["deep-research-public", domainFilter],
    queryFn: async () => {
      const res = await fetch(
        `${getApiBaseUrl()}/api/sruth/deep-research/public?domain=${encodeURIComponent(domainFilter)}`,
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as PublicDeepResearchResponse;
    },
  });

  const privateCasesQ = useQuery<{ ok: boolean; cases: PrivateCaseSummary[] }>({
    queryKey: ["ciandlithe-private-cases-preview"],
    enabled: !IS_PUBLIC_DEMO,
    retry: false,
    queryFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/sruth/ciandlithe/cases`, {
        credentials: "include",
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as { ok: boolean; cases: PrivateCaseSummary[] };
    },
  });

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
            sruth/ciandlithe · Two-Zone Legal Intelligence &amp; Unified Deep Research Hub
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">
            British Isles Law Intelligence Graph (BLIG v1)
          </h2>
          <p className="mt-2 max-w-3xl text-sm text-slate-600">
            Unified modality-first ingestion across <strong>Zone A (Public)</strong> thematic
            Gemini Deep Research &amp; British Isles statutory frameworks, and{" "}
            <strong>Zone B (Air-Gapped Private Vault)</strong> email-chronology, University of
            Galway, and personal disability case studies routed exclusively to local Gemma 4 (:8888).
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <Link
            to="/researcher"
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50"
          >
            ← Researcher Lakehouse
          </Link>
          <Link
            to={"/tuatha-atlas" as never}
            className="rounded-md border border-teal-200 bg-teal-50 px-3 py-1.5 font-medium text-teal-800 hover:bg-teal-100"
          >
            Túatha Atlas ↗
          </Link>
          <Link
            to={"/cianchosaint-elections" as never}
            className="rounded-md border border-amber-200 bg-amber-50 px-3 py-1.5 font-medium text-amber-800 hover:bg-amber-100"
          >
            2027 Elections ↗
          </Link>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="blig-zone-a-research"
          title={`Zone A · Public Deep Research (${publicDrQ.data?.total_public_count ?? publicDrQ.data?.public_count ?? 0})`}
          message="Explicitly allowlisted thematic research (Celtic culture, STV governance, statutory & clinical policy) with zero PII — safe for OCI + Cloudflare."
          status="success"
        />
        <StatusCard
          componentId="blig-zone-b-vault"
          title="Zone B · Air-Gapped Private Case Vault"
          message="University of Galway Dean of Students email chronology, personal disability dossier, and sibling cases isolated in stedding/dlithe_vault/ (403 on OCI)."
          status="info"
        />
        <StatusCard
          componentId="blig-zero-egress"
          title="Zero-Egress Local Inference (:8888)"
          message="All private vault PDFs, printed email threads, and medical records run strictly on local deterministic parsers + Tier-3 Unsloth Gemma 4."
          status="success"
        />
      </div>

      {/* Persona Workspaces Navigation */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs font-bold uppercase tracking-wider text-slate-600">
            Guided Statutory Persona Routes (analyst_review_required · Zero Automated Submission)
          </div>
          <div className="flex flex-wrap gap-1.5">
            {PERSONA_LINKS.map((p) => (
              <Link
                key={p.to}
                to={p.to as never}
                className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-800"
              >
                {p.label}
              </Link>
            ))}
          </div>
        </div>
      </div>

      {/* ZONE A: Public Gemini Deep Research Explorer */}
      <div className="rounded-xl border border-emerald-200 bg-white p-5 shadow-2xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
              ZONE A · ClearanceScope.PUBLIC
            </span>
            <h3 className="mt-1 text-lg font-bold text-slate-900">
              Unified Public Gemini Deep Research Context Shelf
            </h3>
            <p className="text-xs text-slate-600">
              Cross-vertical public research informing Túatha, Cianchosaint, Ciandlithe, and Cianfhoghlaim.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {DOMAIN_FILTERS.map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setDomainFilter(f.id)}
                className={
                  "rounded-md border px-2.5 py-1 text-xs font-medium transition " +
                  (domainFilter === f.id
                    ? "border-emerald-600 bg-emerald-600 text-white"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100")
                }
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {(publicDrQ.data?.items ?? []).slice(0, 12).map((doc) => (
            <div
              key={doc.document_id}
              className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 space-y-1.5"
            >
              <div className="flex items-center justify-between gap-2 text-[11px]">
                <span className="rounded bg-indigo-100 px-1.5 py-0.5 font-semibold text-indigo-800">
                  {doc.primary_domain.replace(/_/g, " ")}
                </span>
                <span className="text-slate-500">{doc.page_count}p · {doc.folder_topic}</span>
              </div>
              <div className="text-sm font-semibold text-slate-900 line-clamp-2">
                {doc.title}
              </div>
              {doc.public_excerpt ? (
                <p className="text-xs text-slate-600 line-clamp-3">{doc.public_excerpt}</p>
              ) : null}
            </div>
          ))}
        </div>
      </div>

      {/* ZONE B: Private Legal & Disability Case-Study Workbench Launcher */}
      <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="rounded bg-indigo-900 px-2 py-0.5 text-[11px] font-semibold text-indigo-100">
              ZONE B · PRIVATE_VAULT (LOCALHOST AIR-GAPPED ONLY)
            </span>
            <h3 className="mt-1 text-lg font-bold text-slate-900">
              Private Legal, Email-Chronology &amp; Disability Case-Study Workbench
            </h3>
            <p className="text-xs text-slate-700">
              University of Galway Dean of Students email chronology (44 PDFs + 1 DOCX), MGO &amp;
              Ombudsman records, Personal Disability &amp; DA/PIP Dossier, DkIT, QUB, and UCL cases.
            </p>
          </div>
          {IS_PUBLIC_DEMO ? (
            <span className="rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-600">
              Local Workstation Only (Blocked on Public OCI Demo)
            </span>
          ) : (
            <Link
              to={"/ciandlithe/workbench" as never}
              className="rounded-md bg-indigo-700 px-4 py-2 text-xs font-semibold text-white shadow-xs hover:bg-indigo-800"
            >
              Open 5-Workspace /ciandlithe/workbench →
            </Link>
          )}
        </div>

        {!IS_PUBLIC_DEMO && privateCasesQ.data?.cases ? (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {privateCasesQ.data.cases.slice(0, 6).map((c) => (
              <div
                key={c.case_id}
                className="rounded-lg border border-indigo-200 bg-white p-3.5 shadow-2xs"
              >
                <div className="text-[11px] font-semibold text-indigo-700">{c.jurisdiction}</div>
                <div className="mt-0.5 text-sm font-bold text-slate-900 line-clamp-2">
                  {c.title}
                </div>
                <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-600">
                  <span>{c.artifact_count} exhibits</span>
                  <span>·</span>
                  <span>{c.email_turn_count} email turns</span>
                  <span>·</span>
                  <span>{c.deep_research_link_count} DR links</span>
                </div>
              </div>
            ))}
          </div>
        ) : null}
      </div>

      {/* Tri-Jurisdiction (ROI <-> NI <-> England) 6-Domain Statutory Cross-Walk & DocuSeal Stepper */}
      {statutesQ.data?.domains?.length ? (() => {
        const activeDom = statutesQ.data.domains[selectedStatuteIdx] ?? statutesQ.data.domains[0];
        if (!activeDom) return null;
        return (
          <div className="rounded-xl border border-indigo-200 bg-white p-5 shadow-2xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-[11px] font-bold uppercase tracking-wider text-indigo-700">
                  ROI · NI · England Comparative Law Cross-Walk ({statutesQ.data.research_graph_counts.citations} Citations · {statutesQ.data.research_graph_counts.graph_edges} Graph Edges)
                </div>
                <h3 className="text-lg font-bold text-slate-900">
                  Tri-Jurisdiction Statutory Diff, Procedural Escalation &amp; DocuSeal Templates
                </h3>
              </div>
              <select
                aria-label="Select statutory domain"
                value={selectedStatuteIdx}
                onChange={(e) => setSelectedStatuteIdx(Number(e.target.value))}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800"
              >
                {statutesQ.data.domains.map((d, idx) => (
                  <option key={d.id} value={idx}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3 text-xs">
              <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-3.5 space-y-1">
                <div className="font-bold text-emerald-900">Republic of Ireland (ROI)</div>
                <p className="text-slate-700">{activeDom.roi}</p>
              </div>
              <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-3.5 space-y-1">
                <div className="font-bold text-indigo-900">Northern Ireland (NI Dual-Regime)</div>
                <p className="text-slate-700">{activeDom.ni}</p>
              </div>
              <div className="rounded-lg border border-amber-200 bg-amber-50/40 p-3.5 space-y-1">
                <div className="font-bold text-amber-900">England &amp; Wales (ENG)</div>
                <p className="text-slate-700">{activeDom.eng}</p>
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
              <div className="space-y-1">
                <div className="font-semibold text-slate-900">Statutory Escalation Ladder (Non-Auto-Submitting):</div>
                <div className="font-mono text-[11px] text-indigo-900">{activeDom.escalation.join(" → ")}</div>
              </div>
              <a
                href="https://forms.cianfhoghlaim.ie"
                target="_blank"
                rel="noreferrer"
                className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                DocuSeal: {activeDom.docuseal_template} ↗
              </a>
            </div>
          </div>
        );
      })() : null}

      <DataTable
        componentId="blig-practice-domains-table"
        title="BLIG v1 Legal & Statutory Accountability Surfaces"
        columns={[
          { key: "domain", label: "Legal Domain" },
          { key: "jurisdictions", label: "British Isles Jurisdictions" },
          { key: "corpus_source", label: "Corpus & Source" },
          { key: "baml_contract", label: "BAML Contract" },
          { key: "clearance", label: "Two-Zone Clearance" },
        ]}
        rows={BLIG_PRACTICE_DOMAINS}
      />
    </section>
  );
}

export default CiandlitheHubPage;
