// routes/(researcher)/ciandlithe.tsx — BLIG v1 Legal OSINT Graph hub surface.

import { DataTable, StatusCard } from "@cianfhoghlaim/a2ui";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

export const Route = createFileRoute("/ciandlithe")({
  component: CiandlitheHubPage,
});

const BLIG_PRACTICE_DOMAINS: Array<Record<string, unknown>> = [
  {
    domain: "Civil Litigation & Tort",
    jurisdictions: "IE (High/Circuit Court), EN/WLS, NI, SCT",
    corpus_source: "BAILII, Courts Service IE, Judiciary NI (leabharlann/ read-only)",
    baml_contract: "baml_src/sruth/ciandlithe/ + _shared_sruth_types.baml",
    ragas_faithfulness: "0.95",
  },
  {
    domain: "Medical Malpractice & Clinical Negligence",
    jurisdictions: "IE, UK NHS Resolution, HIQA, Coroners",
    corpus_source: "Statutory inquiry reports & clinical guidance",
    baml_contract: "ExtractClinicalAccountability / BLIG v1",
    ragas_faithfulness: "0.94",
  },
  {
    domain: "Housing & Tenancy Accountability",
    jurisdictions: "IE (RTB), EN (Housing Ombudsman), NI, SCT",
    corpus_source: "RTB determination orders & tribunal rulings",
    baml_contract: "ExtractHousingDetermination / BLIG v1",
    ragas_faithfulness: "0.96",
  },
  {
    domain: "Disability Rights & Equality Law",
    jurisdictions: "IE (IHREC / WRC), UNCRPD, UK Equality Act",
    corpus_source: "WRC decisions & statutory equality codes",
    baml_contract: "ExtractRightsCompliance / BLIG v1",
    ragas_faithfulness: "0.95",
  },
];

export function CiandlitheHubPage(): React.ReactElement {
  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
            sruth/ciandlithe · BLIG v1 Legal OSINT Graph
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">
            British Isles Law Intelligence Graph (BLIG v1)
          </h2>
          <p className="mt-2 max-w-3xl text-sm text-slate-600">
            Civil litigation, medical malpractice, housing, and disability
            rights OSINT and statutory/case-law graph linking accountability
            entities to BIPP v2 schemas via shared BAML contracts.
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
            to="/cianchosaint"
            className="rounded-md border border-indigo-200 bg-indigo-50 px-3 py-1.5 font-medium text-indigo-700 hover:bg-indigo-100"
          >
            Cianchosaint Clearance OSINT →
          </Link>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="blig-corpus-boundary"
          title="Read-Only Corpus & Air-Gapped Vault"
          message="Curated legal/medical corpora read from leabharlann/; private litigation vaults isolated in stedding/dlithe_vault via Tier-3 Gemma 4."
          status="success"
        />
        <StatusCard
          componentId="blig-bipp-linkage"
          title="BAML + BIPP v2 Entity Linkage"
          message="Shared statutory types compiled from baml_src/sruth/ciandlithe/ and _shared_sruth_types.baml with zero cross-sruth imports."
          status="info"
        />
        <StatusCard
          componentId="blig-eval-routing"
          title="RAGAS + MLflow 3 Evaluation"
          message="Legal retrieval quality gated via RAGAS (>=0.3.0) and routed through AI Studio Gemini -> Vertex AI -> Unsloth Gemma 4."
          status="success"
        />
      </div>

      <DataTable
        componentId="blig-practice-domains-table"
        title="BLIG v1 Legal & Statutory Accountability Surfaces"
        columns={[
          { key: "domain", label: "Legal Domain" },
          { key: "jurisdictions", label: "British Isles Jurisdictions" },
          { key: "corpus_source", label: "Public OSINT Corpus" },
          { key: "baml_contract", label: "BAML Contract" },
          { key: "ragas_faithfulness", label: "RAGAS" },
        ]}
        rows={BLIG_PRACTICE_DOMAINS}
      />
    </section>
  );
}

export default CiandlitheHubPage;
