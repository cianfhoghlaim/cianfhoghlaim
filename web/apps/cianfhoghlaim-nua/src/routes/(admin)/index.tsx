// routes/(admin)/index.tsx — Live Bonneagar Ops Hub:
// Self-hosted dashboard directory (Komodo, Glance, Dagster, Paseo, ADK Web, Marimo,
// DocuSeal, WebDAV iPad, Paperless-ngx, Media Studio), 4-Plane Reconciler &
// DuckLake Drift Catalog (`infra_catalog.duckdb`), and live Deployment Control Panel
// (`/api/control-panel/{models,pipelines,stacks}`).

import { DataTable, StatusCard } from "@cianfhoghlaim/a2ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

import { useWorkbenchState } from "../../copilot/CopilotKitProvider";
import { getApiBaseUrl } from "../../copilot/agui-bridge";
import { LineageStrip } from "../../components/lineage";

export const Route = createFileRoute("/admin/" as never)({
  component: AdminLandingPage,
});

interface ServiceItem {
  id: string;
  name: string;
  category: string;
  description: string;
  localUrl: string;
  publicUrl?: string;
  accessTier: string;
  status: "up" | "down" | "unknown";
  latencyMs: number | null;
}

interface ServicesResponse {
  services: ServiceItem[];
  total: number;
  up_count: number;
}

interface InfraCatalogResponse {
  db_exists: boolean;
  stacks: Array<Record<string, unknown>>;
  pangolin_sites: Array<Record<string, unknown>>;
  reconciliation_drift: Array<Record<string, unknown>>;
  document_workflows: Array<Record<string, unknown>>;
  summary?: {
    stacks_count: number;
    sites_count: number;
    resources_count: number;
    drift_count: number;
    workflows_count: number;
  };
}

interface ControlPanelModelsResponse {
  models: Array<{
    enabled: boolean;
    key: string;
    family: string;
    role: string;
    display_name: string;
    backend: string;
    available: boolean;
    litellm_alias: string;
  }>;
}

interface ControlPanelStacksResponse {
  stacks: Array<{
    name: string;
    enabled: boolean;
    category: string;
  }>;
}

interface GlanceResponse {
  exists: boolean;
  pages: Array<{ name: string; widgets: string[] }>;
  monitored_sites: Array<{ title: string; url: string }>;
}

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: "include",
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as T;
}

export function AdminLandingPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const { updateState, setDockOpen } = useWorkbenchState();
  const [activeTab, setActiveTab] = React.useState<
    "dashboards" | "drift" | "models" | "stacks"
  >("dashboards");
  const [categoryFilter, setCategoryFilter] = React.useState<string>("all");

  const servicesQuery = useQuery({
    queryKey: ["bonneagar", "services"],
    queryFn: () => fetchJson<ServicesResponse>("/api/bonneagar/services"),
  });

  const catalogQuery = useQuery({
    queryKey: ["bonneagar", "catalog"],
    queryFn: () => fetchJson<InfraCatalogResponse>("/api/bonneagar/catalog"),
  });

  const glanceQuery = useQuery({
    queryKey: ["bonneagar", "glance"],
    queryFn: () => fetchJson<GlanceResponse>("/api/bonneagar/glance"),
  });

  const modelsQuery = useQuery({
    queryKey: ["control-panel", "models"],
    queryFn: () =>
      fetchJson<ControlPanelModelsResponse>("/api/control-panel/models"),
  });

  const cpStacksQuery = useQuery({
    queryKey: ["control-panel", "stacks"],
    queryFn: () =>
      fetchJson<ControlPanelStacksResponse>("/api/control-panel/stacks"),
  });

  const reconcileMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/bonneagar/reconcile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dry_run: true }),
      });
      return (await res.json()) as {
        ok?: boolean;
        stdout?: string;
        stderr?: string;
        error?: string;
      };
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["bonneagar", "catalog"] });
    },
  });

  const toggleModelMutation = useMutation({
    mutationFn: async (vars: { key: string; enabled: boolean }) => {
      const res = await fetch(`${getApiBaseUrl()}/api/control-panel/models/set`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(vars),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["control-panel", "models"] });
    },
  });

  const toggleStackMutation = useMutation({
    mutationFn: async (vars: { name: string; enabled: boolean }) => {
      const res = await fetch(`${getApiBaseUrl()}/api/control-panel/stacks/set`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(vars),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["control-panel", "stacks"] });
    },
  });

  const services = servicesQuery.data?.services ?? [];
  const filteredServices =
    categoryFilter === "all"
      ? services
      : services.filter((s) => s.category === categoryFilter);

  const summary = catalogQuery.data?.summary;

  React.useEffect(() => {
    updateState({
      extraContext: {
        bonneagarUpServices: servicesQuery.data?.up_count ?? 0,
        bonneagarTotalServices: servicesQuery.data?.total ?? 0,
        driftCount: summary?.drift_count ?? 0,
      },
    });
  }, [servicesQuery.data, summary, updateState]);

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-xs font-semibold tracking-wider text-indigo-700 uppercase">
            Bonneagar Self-Hosted Control Plane
          </div>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">
            Ops Hub — Komodo, Glance, 4-Plane Reconciler &amp; Control Panel
          </h2>
          <p className="mt-1.5 max-w-3xl text-sm text-slate-600">
            Unified entry point to every self-hosted dashboard, live health
            probes, DuckLake <code>infra_catalog.duckdb</code> reconciliation
            drift, and <code>deployment-choice.yaml</code> toggles.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => reconcileMutation.mutate()}
            disabled={reconcileMutation.isPending}
            className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {reconcileMutation.isPending
              ? "Running Dry-Run…"
              : "Run 4-Plane Dry-Run Reconcile"}
          </button>
          <button
            type="button"
            onClick={() => {
              void servicesQuery.refetch();
              void catalogQuery.refetch();
            }}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Refresh Telemetry
          </button>
          <button
            type="button"
            onClick={() => {
              updateState({ activeAgent: "infra_orchestrator" });
              setDockOpen(true);
            }}
            className="rounded-md border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
          >
            Ask Infra Agent
          </button>
        </div>
      </header>
      <p className="cf-muted text-xs">Operate: self-hosted control plane overview (Bonneagar stacks, Pangolin, Komodo).</p>
      <LineageStrip routeId="admin" />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
        <StatusCard
          componentId="ops-services-health"
          title={`${servicesQuery.data?.up_count ?? 0} / ${servicesQuery.data?.total ?? 0} Services Listening`}
          message="Live local probes across Komodo, Glance, Dagster, Paseo, ADK Web, Marimo, Media Studio & Gemma 4."
          status={(servicesQuery.data?.up_count ?? 0) > 0 ? "success" : "info"}
        />
        <StatusCard
          componentId="ops-stacks-count"
          title={`${summary?.stacks_count ?? catalogQuery.data?.stacks.length ?? 0} Bonneagar Stacks`}
          message={
            catalogQuery.data?.db_exists
              ? "Backed by stedding/lakehouse/infra_catalog.duckdb"
              : "Filesystem fallback (run iac:reconcile --write-lakehouse to populate DuckDB)"
          }
          status={catalogQuery.data?.db_exists ? "success" : "info"}
        />
        <StatusCard
          componentId="ops-drift-status"
          title={`${summary?.drift_count ?? 0} Drift Items`}
          message={`${summary?.sites_count ?? 0} Pangolin sites · ${summary?.resources_count ?? 0} routed resources`}
          status={(summary?.drift_count ?? 0) === 0 ? "success" : "warning"}
        />
        <StatusCard
          componentId="ops-models-count"
          title={`${modelsQuery.data?.models.length ?? 0} Registry Models`}
          message="Live MODEL_REGISTRY & deployment-choice.yaml via /api/control-panel/models"
          status="info"
        />
      </div>

      {reconcileMutation.data ? (
        <div className="rounded-xl border border-slate-200 bg-slate-900 p-4 text-xs text-slate-100">
          <div className="mb-2 flex items-center justify-between font-semibold">
            <span>
              4-Plane Reconciler Output (
              {reconcileMutation.data.ok ? "EXIT 0" : "CHECK OUTPUT"})
            </span>
          </div>
          <pre className="max-h-56 overflow-auto whitespace-pre-wrap font-mono text-[11px] text-slate-200">
            {reconcileMutation.data.stdout ||
              reconcileMutation.data.stderr ||
              reconcileMutation.data.error}
          </pre>
        </div>
      ) : null}

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {(
          [
            ["dashboards", "Self-Hosted Dashboards (Komodo / Glance / Tools)"],
            ["drift", "4-Plane Drift & Pangolin Catalog"],
            ["models", "Control Panel: MODEL_REGISTRY"],
            ["stacks", "Control Panel: Stacks"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setActiveTab(id)}
            className={
              "rounded-md px-3 py-1.5 text-xs font-medium transition " +
              (activeTab === id
                ? "bg-slate-900 text-white"
                : "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50")
            }
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === "dashboards" ? (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="font-medium text-slate-500">Filter:</span>
            {["all", "ops", "data", "agents", "documents", "media", "sruth"].map(
              (cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setCategoryFilter(cat)}
                  className={
                    "rounded-full px-2.5 py-1 capitalize transition " +
                    (categoryFilter === cat
                      ? "bg-indigo-600 text-white"
                      : "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50")
                  }
                >
                  {cat}
                </button>
              ),
            )}
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            {filteredServices.map((svc) => (
              <article
                key={svc.id}
                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold text-slate-900">
                        {svc.name}
                      </h3>
                      <div className="mt-0.5 text-[11px] text-slate-500">
                        {svc.category} · {svc.accessTier}
                      </div>
                    </div>
                    <span
                      className={
                        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase " +
                        (svc.status === "up"
                          ? "bg-emerald-100 text-emerald-800"
                          : svc.status === "down"
                            ? "bg-slate-100 text-slate-500"
                            : "bg-amber-100 text-amber-800")
                      }
                    >
                      <span
                        className={
                          "h-1.5 w-1.5 rounded-full " +
                          (svc.status === "up"
                            ? "bg-emerald-500"
                            : "bg-slate-400")
                        }
                      />
                      {svc.status}
                      {svc.latencyMs !== null ? ` · ${svc.latencyMs}ms` : ""}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-600">
                    {svc.description}
                  </p>
                </div>

                <div className="mt-3 flex flex-wrap gap-2 border-t border-slate-100 pt-2.5 text-xs">
                  <a
                    href={svc.localUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded bg-slate-900 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-slate-700"
                  >
                    Open Local ↗
                  </a>
                  {svc.publicUrl ? (
                    <a
                      href={svc.publicUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-medium text-indigo-700 hover:bg-indigo-100"
                    >
                      Pangolin URL ↗
                    </a>
                  ) : null}
                </div>
              </article>
            ))}
          </div>

          {glanceQuery.data?.monitored_sites &&
          glanceQuery.data.monitored_sites.length > 0 ? (
            <DataTable
              componentId="glance-monitored-sites"
              title="Glance Config Monitored Endpoints (bonneagar/stacks/glance/config/glance.yml)"
              columns={[
                { key: "title", label: "Service" },
                { key: "url", label: "URL" },
              ]}
              rows={glanceQuery.data.monitored_sites}
            />
          ) : null}
        </div>
      ) : null}

      {activeTab === "drift" ? (
        <div className="space-y-4">
          <DataTable
            componentId="bonneagar-drift-table"
            title="4-Plane Reconciliation Drift (infra.infra_reconciliation_drift)"
            columns={[
              { key: "stack_name", label: "Stack" },
              { key: "drift_status", label: "Drift Status" },
              { key: "komodo_status", label: "Komodo" },
              { key: "pangolin_status", label: "Pangolin" },
            ]}
            rows={
              (catalogQuery.data?.reconciliation_drift.length ?? 0) > 0
                ? catalogQuery.data!.reconciliation_drift
                : [
                    {
                      stack_name: "(no drift rows yet)",
                      drift_status: "Run dry-run reconcile or Dagster check",
                      komodo_status: "—",
                      pangolin_status: "—",
                    },
                  ]
            }
          />
          <DataTable
            componentId="bonneagar-stacks-catalog"
            title="Bonneagar Stack Catalog (infra.infra_stacks)"
            columns={[
              { key: "stack_name", label: "Stack" },
              { key: "has_compose", label: "Compose" },
              { key: "has_pangolin", label: "Pangolin" },
              { key: "has_sidecar", label: "Locket Sidecar" },
            ]}
            rows={catalogQuery.data?.stacks ?? []}
          />
        </div>
      ) : null}

      {activeTab === "models" ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left font-semibold text-slate-600">
              <tr>
                <th className="px-4 py-2.5">Enabled</th>
                <th className="px-4 py-2.5">Key</th>
                <th className="px-4 py-2.5">Family / Role</th>
                <th className="px-4 py-2.5">Backend</th>
                <th className="px-4 py-2.5">LiteLLM Alias</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(modelsQuery.data?.models ?? []).map((m) => (
                <tr key={m.key} className="hover:bg-slate-50">
                  <td className="px-4 py-2">
                    <button
                      type="button"
                      onClick={() =>
                        toggleModelMutation.mutate({
                          key: m.key,
                          enabled: !m.enabled,
                        })
                      }
                      className={
                        "rounded-full px-2.5 py-0.5 text-[11px] font-semibold " +
                        (m.enabled
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-100 text-slate-500")
                      }
                    >
                      {m.enabled ? "ON" : "OFF"}
                    </button>
                  </td>
                  <td className="px-4 py-2 font-mono text-slate-900">{m.key}</td>
                  <td className="px-4 py-2 text-slate-700">
                    {m.family} · {m.role}
                  </td>
                  <td className="px-4 py-2 text-slate-600">{m.backend}</td>
                  <td className="px-4 py-2 font-mono text-slate-500">
                    {m.litellm_alias || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {activeTab === "stacks" ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left font-semibold text-slate-600">
              <tr>
                <th className="px-4 py-2.5">Enabled</th>
                <th className="px-4 py-2.5">Stack Name</th>
                <th className="px-4 py-2.5">Category</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(cpStacksQuery.data?.stacks ?? []).map((s) => (
                <tr key={s.name} className="hover:bg-slate-50">
                  <td className="px-4 py-2">
                    <button
                      type="button"
                      onClick={() =>
                        toggleStackMutation.mutate({
                          name: s.name,
                          enabled: !s.enabled,
                        })
                      }
                      className={
                        "rounded-full px-2.5 py-0.5 text-[11px] font-semibold " +
                        (s.enabled
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-100 text-slate-500")
                      }
                    >
                      {s.enabled ? "ON" : "OFF"}
                    </button>
                  </td>
                  <td className="px-4 py-2 font-mono text-slate-900">
                    {s.name}
                  </td>
                  <td className="px-4 py-2 text-slate-600">{s.category}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}

export default AdminLandingPage;
