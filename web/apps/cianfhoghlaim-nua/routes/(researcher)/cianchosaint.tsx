// routes/(researcher)/cianchosaint.tsx — Live Zero-Egress Cianchosaint Workbench:
// Connects to `stedding/chosaint_vault/cianchosaint_road_lakehouse.duckdb`,
// interactive UK/NI/ROI statutory investigation chain classifier, and direct
// deep-link into the Meaisínfhoghlaim photo tagging studio (`/media`).

import { DataTable, StatusCard } from "@cianfhoghlaim/a2ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

import { useWorkbenchState } from "../../src/copilot/CopilotKitProvider";
import { getApiBaseUrl } from "../../src/copilot/agui-bridge";

export const Route = createFileRoute("/cianchosaint")({
  component: CianchosaintHubPage,
});

interface CianchosaintOverview {
  privacy_tier: string;
  db_path: string;
  db_exists: boolean;
  table_counts: Record<string, number>;
  recent_incidents: Array<Record<string, unknown>>;
  recent_plates: Array<Record<string, unknown>>;
  warning?: string;
}

interface StatutoryClassificationResult {
  ok: boolean;
  jurisdiction: string;
  offences?: unknown;
  roadmap?: unknown;
  error?: string;
}

async function fetchOverview(): Promise<CianchosaintOverview> {
  const res = await fetch(`${getApiBaseUrl()}/api/sruth/cianchosaint/overview`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as CianchosaintOverview;
}

export function CianchosaintHubPage(): React.ReactElement {
  const { updateState, setDockOpen } = useWorkbenchState();
  const [jurisdiction, setJurisdiction] = React.useState<"IE" | "NI" | "EN_WL">(
    "IE",
  );
  const [description, setDescription] = React.useState("");

  const overviewQuery = useQuery({
    queryKey: ["sruth", "cianchosaint", "overview"],
    queryFn: fetchOverview,
  });

  const classifyMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(
        `${getApiBaseUrl()}/api/sruth/cianchosaint/classify-offence`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ description, jurisdiction }),
        },
      );
      return (await res.json()) as StatutoryClassificationResult;
    },
  });

  const counts = overviewQuery.data?.table_counts ?? {};
  const totalRows = Object.values(counts).reduce((acc, n) => acc + n, 0);

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full bg-emerald-100 px-3 py-0.5 text-[11px] font-semibold text-emerald-800 ring-1 ring-emerald-300">
            <span>🔒 ZERO-EGRESS AIR-GAP LOCK</span>
            <span>·</span>
            <span>Local Unsloth Gemma 4 (:8888) Only</span>
          </div>
          <h2 className="mt-2 text-2xl font-bold text-slate-900">
            Cianchosaint — Road Safety Photo Vault, Statutory Chains &amp; OSINT
          </h2>
          <p className="mt-1.5 max-w-3xl text-sm text-slate-600">
            Live local DuckDB inspection of{" "}
            <code>stedding/chosaint_vault/cianchosaint_road_lakehouse.duckdb</code>
            , UK/NI/ROI statutory investigation classification, and direct photo
            triage in Meaisínfhoghlaim.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          <Link
            to="/media"
            className="rounded-md bg-emerald-700 px-3 py-1.5 font-semibold text-white hover:bg-emerald-800"
          >
            Tag Road Safety Photos →
          </Link>
          <button
            type="button"
            onClick={() => {
              updateState({
                activeAgent: "cianchosaint_analyst",
                privacyTier: "vault_zero_egress",
              });
              setDockOpen(true);
            }}
            className="rounded-md border border-emerald-300 bg-emerald-50 px-3 py-1.5 font-medium text-emerald-900 hover:bg-emerald-100"
          >
            Ask Local Gemma 4 Analyst
          </button>
          <Link
            to="/ciandlithe"
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 hover:bg-slate-50"
          >
            BLIG v1 Legal OSINT →
          </Link>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="chosaint-vault-db"
          title={
            overviewQuery.data?.db_exists
              ? `${totalRows} Vault Rows Indexed`
              : "Vault DuckDB Not Yet Materialized"
          }
          message={
            overviewQuery.data?.db_exists
              ? `${Object.keys(counts).length} road_safety tables active in stedding/chosaint_vault/`
              : "Run sruth/cianchosaint road safety ingest to populate cianchosaint_road_lakehouse.duckdb."
          }
          status={overviewQuery.data?.db_exists ? "success" : "info"}
        />
        <StatusCard
          componentId="chosaint-zero-egress-enforced"
          title="Strict Zero-Egress Boundary"
          message="Cloud LLM routing is blocked at /api/agui/run and /api/media/auto-tag for all Cianchosaint requests."
          status="success"
        />
        <StatusCard
          componentId="chosaint-statutory-chain"
          title="IE / NI / EN+WL Statutory Chains"
          message="Backed by statutory_investigation_chain.py + UK/NI/ROI funders & electoral pipelines."
          status="info"
        />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900">
          Statutory Investigation Chain Classifier (Local)
        </h3>
        <p className="mt-1 text-xs text-slate-600">
          Classify a road-safety witness description against IE / NI / EN+WL
          statutory offences and generate the local investigation roadmap.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (description.trim()) classifyMutation.mutate();
          }}
          className="mt-3 space-y-3"
        >
          <div className="flex flex-wrap gap-2">
            {(["IE", "NI", "EN_WL"] as const).map((jur) => (
              <button
                key={jur}
                type="button"
                onClick={() => setJurisdiction(jur)}
                className={
                  "rounded-md px-3 py-1 text-xs font-semibold " +
                  (jurisdiction === jur
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200")
                }
              >
                {jur}
              </button>
            ))}
          </div>
          <textarea
            rows={2}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="e.g. Vehicle overtook cyclist closely in 30km/h school zone while driver held mobile phone…"
            className="w-full rounded-md border border-slate-300 p-2.5 text-xs"
          />
          <button
            type="submit"
            disabled={classifyMutation.isPending || !description.trim()}
            className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
          >
            {classifyMutation.isPending
              ? "Classifying…"
              : "Classify & Build Statutory Roadmap"}
          </button>
        </form>

        {classifyMutation.data ? (
          <pre className="mt-3 max-h-60 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-slate-100">
            {JSON.stringify(classifyMutation.data, null, 2)}
          </pre>
        ) : null}
      </div>

      <DataTable
        componentId="chosaint-table-counts"
        title="Road Safety Lakehouse Table Inventory (stedding/chosaint_vault/)"
        columns={[
          { key: "table", label: "DuckDB Table" },
          { key: "rows", label: "Row Count" },
        ]}
        rows={
          Object.keys(counts).length > 0
            ? Object.entries(counts).map(([table, rows]) => ({ table, rows }))
            : [{ table: "road_safety.citizen_incident_reports", rows: 0 }]
        }
      />
    </section>
  );
}

export default CianchosaintHubPage;
