// routes/(researcher)/index.tsx — Live Lakehouse & Flows Explorer:
// Fetches real DuckLake/LanceDB datasets (`/api/control-panel/datasets`) and
// DLT/CocoIndex pipelines (`/api/control-panel/pipelines`) with interactive
// enable/disable toggles, Dagster/Marimo quick links, and embedded Marimo notebooks.

import { DataTable, MarimoEmbed, StatusCard } from "@cianfhoghlaim/a2ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

import { LineageStrip } from "../../components/lineage";
import { getApiBaseUrl } from "../../copilot/agui-bridge";

export const Route = createFileRoute("/researcher/" as never)({
  component: ResearcherLandingPage,
});

interface DatasetRow {
  table_name: string;
  schema_name: string;
  column_count: number;
  source: string;
}

interface PipelineRow {
  source_name: string;
  file_path: string;
  primary_key: string;
  destinations: string[];
  enabled: boolean;
}

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as T;
}

export function ResearcherLandingPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [showNotebook, setShowNotebook] = React.useState(false);
  const [activeTab, setActiveTab] = React.useState<"datasets" | "pipelines">(
    "datasets",
  );
  const [search, setSearch] = React.useState("");

  const datasetsQuery = useQuery({
    queryKey: ["control-panel", "datasets"],
    queryFn: () =>
      fetchJson<{ datasets: DatasetRow[] }>("/api/control-panel/datasets"),
  });

  const pipelinesQuery = useQuery({
    queryKey: ["control-panel", "pipelines"],
    queryFn: () =>
      fetchJson<{ pipelines: PipelineRow[] }>("/api/control-panel/pipelines"),
  });

  const togglePipelineMutation = useMutation({
    mutationFn: async (vars: { source_name: string; enabled: boolean }) => {
      const res = await fetch(
        `${getApiBaseUrl()}/api/control-panel/pipelines/set`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(vars),
        },
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ["control-panel", "pipelines"],
      });
    },
  });

  const datasets = datasetsQuery.data?.datasets ?? [];
  const pipelines = pipelinesQuery.data?.pipelines ?? [];
  const q = search.trim().toLowerCase();

  const filteredDatasets = q
    ? datasets.filter(
        (d) =>
          d.table_name.toLowerCase().includes(q) ||
          d.schema_name.toLowerCase().includes(q) ||
          d.source.toLowerCase().includes(q),
      )
    : datasets;

  const filteredPipelines = q
    ? pipelines.filter(
        (p) =>
          p.source_name.toLowerCase().includes(q) ||
          p.file_path.toLowerCase().includes(q),
      )
    : pipelines;

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold tracking-wider text-indigo-700 uppercase">
            Cianfhoghlaim Data Platform · DuckLake, DLT &amp; CocoIndex
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">
            Lakehouse &amp; Flows Explorer
          </h2>
          <p className="mt-1.5 max-w-3xl text-sm text-slate-600">
            Live introspection of hydrated DuckLake/LanceDB tables and
            DLT/CocoIndex pipelines from <code>/api/control-panel/*</code>, with
            direct links to Dagster orchestration and Marimo notebooks.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <a
            href="http://127.0.0.1:3335"
            target="_blank"
            rel="noreferrer"
            className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-700"
          >
            Open Dagster (:3335) ↗
          </a>
          <button
            type="button"
            onClick={() => setShowNotebook((prev) => !prev)}
            className="rounded-md border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
          >
            {showNotebook ? "Hide Marimo Notebook" : "Launch Marimo Embed"}
          </button>
          <Link
            to="/cianchosaint"
            className="rounded-md border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-800 hover:bg-emerald-100"
          >
            Cianchosaint Vault →
          </Link>
        </div>
      </header>

      <LineageStrip routeId="researcher" />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="lakehouse-datasets-count"
          title={`${datasets.length} Registered Datasets`}
          message="Live DuckDB / DuckLake tables, LanceDB vector mounts & BAML extraction schemas."
          status={datasets.length > 0 ? "success" : "info"}
        />
        <StatusCard
          componentId="lakehouse-pipelines-count"
          title={`${pipelines.length} DLT & CocoIndex Flows`}
          message={`${pipelines.filter((p) => p.enabled).length} enabled in deployment-choice.yaml.`}
          status={pipelines.length > 0 ? "success" : "info"}
        />
        <StatusCard
          componentId="lakehouse-sruth-links"
          title="Cross-Sruth Lakehouse Bridges"
          message="BIEP Education, Bonneagar infra_catalog.duckdb, Meaisínfhoghlaim media_tags & Cianchosaint."
          status="info"
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setActiveTab("datasets")}
            className={
              "rounded-md px-3 py-1.5 text-xs font-medium " +
              (activeTab === "datasets"
                ? "bg-slate-900 text-white"
                : "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50")
            }
          >
            Datasets ({filteredDatasets.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("pipelines")}
            className={
              "rounded-md px-3 py-1.5 text-xs font-medium " +
              (activeTab === "pipelines"
                ? "bg-slate-900 text-white"
                : "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50")
            }
          >
            Pipelines ({filteredPipelines.length})
          </button>
        </div>

        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter tables, schemas, or DLT sources…"
          className="w-64 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs"
        />
      </div>

      {activeTab === "datasets" ? (
        <DataTable
          componentId="live-lakehouse-datasets"
          title="Hydrated Lakehouse Datasets & Schemas (/api/control-panel/datasets)"
          columns={[
            { key: "schema_name", label: "Schema" },
            { key: "table_name", label: "Table / Mount" },
            { key: "column_count", label: "Columns" },
            { key: "source", label: "Origin" },
          ]}
          rows={filteredDatasets.slice(0, 100) as unknown as Array<Record<string, unknown>>}
        />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left font-semibold text-slate-600">
              <tr>
                <th className="px-4 py-2.5">Enabled</th>
                <th className="px-4 py-2.5">Pipeline / Flow</th>
                <th className="px-4 py-2.5">Primary Key / Embedder</th>
                <th className="px-4 py-2.5">Destinations</th>
                <th className="px-4 py-2.5">File Path</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredPipelines.slice(0, 100).map((p) => (
                <tr key={p.source_name} className="hover:bg-slate-50">
                  <td className="px-4 py-2">
                    <button
                      type="button"
                      onClick={() =>
                        togglePipelineMutation.mutate({
                          source_name: p.source_name,
                          enabled: !p.enabled,
                        })
                      }
                      className={
                        "rounded-full px-2.5 py-0.5 text-[11px] font-semibold " +
                        (p.enabled
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-100 text-slate-500")
                      }
                    >
                      {p.enabled ? "ON" : "OFF"}
                    </button>
                  </td>
                  <td className="px-4 py-2 font-mono font-medium text-slate-900">
                    {p.source_name}
                  </td>
                  <td className="px-4 py-2 font-mono text-slate-600">
                    {p.primary_key}
                  </td>
                  <td className="px-4 py-2 text-slate-600">
                    {p.destinations.join(", ") || "ducklake"}
                  </td>
                  <td className="px-4 py-2 font-mono text-[11px] text-slate-500">
                    {p.file_path}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showNotebook ? (
        <MarimoEmbed
          notebookPath="notebooks/00_control_panel.py"
          title="Cianfhoghlaim Interactive Marimo Notebook"
          subject="mathematics"
          full={false}
        />
      ) : null}
    </section>
  );
}

export default ResearcherLandingPage;
