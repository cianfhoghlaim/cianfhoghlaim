// routes/(researcher)/cianchosaint.tsx — Cianchosaint Clearance-Scoped OSINT & BIPP v2 hub surface.

import { DataTable, StatusCard } from "@cianfhoghlaim/a2ui";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

export const Route = createFileRoute("/cianchosaint")({
  component: CianchosaintHubPage,
});

const CLEARANCE_SURFACES: Array<Record<string, unknown>> = [
  {
    surface: "Public Oversight & Statutory Disclosures",
    clearance_scope: "PUBLIC (open-source)",
    agencies: "An Garda Síochána, PSNI, Metropolitan Police, Policing Authority",
    pipeline_layer: "dlt_sources/ + cocoindex_flows/ + Dagster orchestration/",
    routing_tier: "Primary (AI Studio Gemini -> Vertex AI -> Gemma 4)",
  },
  {
    surface: "Cyber Defence & HMGCC / CyberChef Telemetry",
    clearance_scope: "PUBLIC / CONTROLLED",
    agencies: "NCSC-IE, UK NCSC, HMGCC open repositories",
    pipeline_layer: "baml_src/sruth/cianchosaint/ + MODEL_REGISTRY",
    routing_tier: "Primary + local Unsloth Gemma 4 verification",
  },
  {
    surface: "British Isles Political Intelligence (BIPP v2)",
    clearance_scope: "PUBLIC (parliamentary & lobbying registers)",
    agencies: "Oireachtas, Westminster, Stormont, Holyrood, Senedd",
    pipeline_layer: "BIPP v2 shared schemas -> DuckLake / MotherDuck",
    routing_tier: "Primary (Gemini 4 Neon / Carbon -> Gemma 4)",
  },
  {
    surface: "Internal Case & Clearance Vaults",
    clearance_scope: "RESTRICTED (air-gapped local only)",
    agencies: "Internal case/clearance boundaries",
    pipeline_layer: "stedding/chosaint_vault (gitignored, zero cloud egress)",
    routing_tier: "Tier-3 Local Unsloth Studio Gemma 4 (:8888)",
  },
];

export function CianchosaintHubPage(): React.ReactElement {
  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-emerald-700">
            sruth/cianchosaint · Clearance-Scoped OSINT &amp; Cyber Defence
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">
            Cianchosaint — Clearance-Scoped OSINT, Cyber Defence &amp; BIPP v2
          </h2>
          <p className="mt-2 max-w-3xl text-sm text-slate-600">
            British Isles defence, policing, cyber-security (HMGCC / CyberChef),
            and intelligence-oversight open-source data platform with strict
            public vs internal clearance isolation and zero cross-sruth imports.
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
            to="/ciandlithe"
            className="rounded-md border border-indigo-200 bg-indigo-50 px-3 py-1.5 font-medium text-indigo-700 hover:bg-indigo-100"
          >
            BLIG v1 Legal OSINT →
          </Link>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="chosaint-clearance-guard"
          title="Strict Public vs Clearance Isolation"
          message="Garda, PSNI, and Met public oversight surfaces separated from air-gapped stedding/chosaint_vault records."
          status="success"
        />
        <StatusCard
          componentId="chosaint-baml-infra"
          title="Root BAML & Bonneagar v5 Stacks"
          message="Schemas compile through baml_src/sruth/cianchosaint/; stacks deploy via bonneagar/stacks/ (Locket, Pangolin, Paseo)."
          status="info"
        />
        <StatusCard
          componentId="chosaint-zero-egress"
          title="Zero-Egress Tier-3 Vault Inference"
          message="Restricted vault documents route exclusively to local Unsloth Studio Gemma 4 (:8888) with Infisical/Locket secret binding."
          status="success"
        />
      </div>

      <DataTable
        componentId="chosaint-clearance-table"
        title="Cianchosaint Clearance-Scoped OSINT & BIPP v2 Surfaces"
        columns={[
          { key: "surface", label: "OSINT Surface" },
          { key: "clearance_scope", label: "Clearance Scope" },
          { key: "agencies", label: "Institutional Scope" },
          { key: "pipeline_layer", label: "Pipeline & Boundary" },
          { key: "routing_tier", label: "Model Routing" },
        ]}
        rows={CLEARANCE_SURFACES}
      />
    </section>
  );
}

export default CianchosaintHubPage;
