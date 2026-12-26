import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";

import { InteractivePlatformExplorer } from "../components/architecture/InteractivePlatformExplorer";
import { getApiBaseUrl } from "../copilot/agui-bridge";
import { LineageStrip } from "../components/lineage";

type OpsTab = "two_node" | "architecture" | "storage" | "stacks" | "pipelines" | "observability";

interface StorageMapResponse {
  checked_at: string;
  downloads_root: string;
  totals: {
    pdf_count: number;
    total_files: number;
    size_mb: number;
    size_gb: number;
    garage_objects: number;
    ducklake_table_count: number;
  };
  subnations: Array<{
    code: string;
    name: string;
    tier: string;
    authorities: string;
    pdf_count: number;
    total_files: number;
    size_mb: number;
    path: string;
    qualification_dirs: Record<string, number>;
  }>;
  garage_buckets: Array<{ bucket: string; objects: number; size_human: string }>;
  ducklake_tables: string[];
  cianchosaint_two_zone?: {
    zone_a_public_osint?: {
      clearance_scope: string;
      cloud_eligible: boolean;
      politics_row_count: number;
      leabharlann_politics_files: number;
    };
    zone_b_airgapped_vault?: {
      clearance_scope: string;
      cloud_eligible: boolean;
      sync_policy: string;
      vault_row_count: number;
    };
  };
  sync_gap_note: string;
  sync_command: string;
}

interface ArchitecturePlane {
  id: string;
  title: string;
  summary: string;
  paths: string[];
  cli: string;
  probes: Array<{ name: string; port: number; up: boolean }>;
}

interface ArchitectureResponse {
  mode?: string;
  planes: ArchitecturePlane[];
  edges: Array<{ from: string; to: string; label: string }>;
  checked_at: string;
}

interface StacksResponse {
  mode?: string;
  lakehouse_services: Array<{ name: string; port: number; up: boolean }>;
  stack_count: number;
  stacks: Array<{
    stack_name: string;
    enabled: boolean;
    gold_standard: boolean;
    port?: string | number | null;
    category?: string;
    docker_status?: string;
  }>;
}

interface OpsActionPlan {
  action_kind: string;
  target_id: string;
  dry_run: boolean;
  command: string[];
  command_str: string;
  non_destructive_verified: boolean;
  executed?: boolean;
  returncode?: number;
  stdout?: string;
  stderr?: string;
}

interface ObservabilityResponse {
  hitl_counts: Record<string, number>;
  observability_runs: {
    file_processing_runs: Array<Record<string, unknown>>;
    media_capture_runs: Array<Record<string, unknown>>;
    asset_generation_runs: Array<Record<string, unknown>>;
    evaluation_runs: Array<Record<string, unknown>>;
  };
  duckdb_files: Array<{ name: string; size_kb: number }>;
  external_links: Array<{ name: string; url: string; purpose: string }>;
}

async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const data = (await res.json()) as T & { error?: string };
  if (!res.ok) throw new Error(data.error ?? `HTTP ${res.status}`);
  return data;
}

const ALLOWLISTED_PIPELINES = [
  { id: "ingest-duchas", label: "Ingest Dúchas CBES (Local/Gaois)" },
  { id: "ingest-hidden-heritages", label: "Ingest HiddenHeritages ATU" },
  { id: "extract-zotero", label: "Extract Zotero Highlights (Read-Only)" },
  { id: "media-capture-dryrun", label: "Zero-Pixel Media-Intel Dry-Run" },
  { id: "ciancheiltis-doctor", label: "Ciancheiltis 5-Gate Doctor" },
  { id: "lakehouse-health", label: "Lakehouse 16-Service Preflight" },
] as const;

export function PlatformOpsPage(): React.ReactElement {
  const queryClient = useQueryClient();
  const [tab, setTab] = React.useState<OpsTab>("two_node");
  const [selectedPlaneId, setSelectedPlaneId] = React.useState<string>("unified_lakehouse");
  const [stackSearch, setStackSearch] = React.useState("");
  const [pendingPlan, setPendingPlan] = React.useState<OpsActionPlan | null>(null);
  const [execResult, setExecResult] = React.useState<OpsActionPlan | null>(null);

  const archQ = useQuery<ArchitectureResponse>({
    queryKey: ["ops", "architecture"],
    queryFn: () => apiJson<ArchitectureResponse>("/api/ops/architecture"),
  });

  const stacksQ = useQuery<StacksResponse>({
    queryKey: ["ops", "stacks"],
    queryFn: () => apiJson<StacksResponse>("/api/ops/stacks"),
    enabled: tab === "stacks",
  });

  const datasetsQ = useQuery<{ datasets: Array<Record<string, unknown>> }>({
    queryKey: ["control-panel", "datasets"],
    queryFn: () => apiJson("/api/control-panel/datasets"),
    enabled: tab === "pipelines",
  });

  const obsQ = useQuery<ObservabilityResponse>({
    queryKey: ["ops", "observability"],
    queryFn: () => apiJson<ObservabilityResponse>("/api/ops/observability"),
    enabled: tab === "observability",
  });

  const storageQ = useQuery<StorageMapResponse>({
    queryKey: ["ops", "storage-map"],
    queryFn: () => apiJson<StorageMapResponse>("/api/ops/storage-map"),
    enabled: tab === "storage",
  });

  const toggleStackMutation = useMutation({
    mutationFn: ({ name, enabled }: { name: string; enabled: boolean }) =>
      apiJson("/api/control-panel/stacks", {
        method: "POST",
        body: JSON.stringify({ name, enabled }),
      }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["ops", "stacks"] }),
  });

  const previewActionMutation = useMutation({
    mutationFn: (vars: { actionKind: string; targetId: string; dryRun: boolean }) =>
      apiJson<OpsActionPlan>("/api/ops/action", {
        method: "POST",
        body: JSON.stringify(vars),
      }),
    onSuccess: (data) => {
      if (data.dry_run) {
        setPendingPlan(data);
        setExecResult(null);
      } else {
        setExecResult(data);
        setPendingPlan(null);
        void queryClient.invalidateQueries({ queryKey: ["ops"] });
      }
    },
  });

  const isEdgeSnapshot =
    archQ.data?.mode === "edge-snapshot" || stacksQ.data?.mode === "edge-snapshot";

  const planes = archQ.data?.planes ?? [];
  const activePlane = planes.find((p) => p.id === selectedPlaneId) ?? planes[0] ?? null;

  const filteredStacks = (stacksQ.data?.stacks ?? []).filter((s) =>
    s.stack_name.toLowerCase().includes(stackSearch.toLowerCase()),
  );

  return (
    <div className="space-y-6">
      {isEdgeSnapshot ? (
        <div className="rounded-xl border border-amber-300 bg-amber-50/80 px-4 py-3 text-xs text-amber-950">
          <strong>Read-Only Public Edge Snapshot:</strong> Control-plane mutations (
          <code>POST /api/control-panel/stacks</code>, <code>POST /api/ops/action</code>) are
          disabled on <code>demo.cianfhoghlaim.ie</code> and available only over Pangolin VPN /
          local dev.
        </div>
      ) : null}

      <header className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Two-Node Platform Control Pane (`arm1-oci` ↔ `bunchloch`) &amp; Bonneagar Dev-Ops
          </h2>
          <p className="mt-1 text-xs text-slate-600">
            Interactive Two-Node transfers &amp; bottlenecks, 11-service ClickHouse-free{" "}
            <code>arm1-oci</code> Lakehouse + <code>bonneagar/stacks/</code> matrix, non-destructive
            2-step Dry-Run → Confirm execution (<code>--keep-volumes</code> enforced), and DuckLake
            lineage.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={isEdgeSnapshot}
            title={isEdgeSnapshot ? "Disabled on read-only edge snapshot" : undefined}
            onClick={() =>
              previewActionMutation.mutate({
                actionKind: "stack_up",
                targetId: "lakehouse",
                dryRun: true,
              })
            }
            className="rounded-lg bg-emerald-700 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Preview Lakehouse Up
          </button>
          <button
            type="button"
            disabled={isEdgeSnapshot}
            title={isEdgeSnapshot ? "Disabled on read-only edge snapshot" : undefined}
            onClick={() =>
              previewActionMutation.mutate({
                actionKind: "stack_stop",
                targetId: "lakehouse",
                dryRun: true,
              })
            }
            className="rounded-lg border border-amber-400 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Preview Safe Stop (--keep-volumes)
          </button>
        </div>
      </header>
      <p className="cf-muted text-xs">Operate: live view of the two-node platform. Everything here is read from bonneagar/ and the edge snapshot; mutations are disabled on the public demo.</p>
      <LineageStrip routeId="ops" />

      {/* 2-Step Dry-Run Confirmation Modal/Banner */}
      {pendingPlan ? (
        <div className="rounded-xl border-2 border-indigo-500 bg-indigo-50/70 p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-indigo-950">
              Dry-Run Preview — Confirm Safe Execution
            </h3>
            <span className="rounded bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-900">
              Non-Destructive Verified: {String(pendingPlan.non_destructive_verified)}
            </span>
          </div>
          <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-indigo-200">
            {pendingPlan.command_str}
          </pre>
          <div className="flex items-center justify-end gap-2">
            <button
              type="button"
              onClick={() => setPendingPlan(null)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={previewActionMutation.isPending}
              onClick={() =>
                previewActionMutation.mutate({
                  actionKind: pendingPlan.action_kind,
                  targetId: pendingPlan.target_id,
                  dryRun: false,
                })
              }
              className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              {previewActionMutation.isPending ? "Executing…" : "Confirm & Execute"}
            </button>
          </div>
        </div>
      ) : null}

      {execResult ? (
        <div className="rounded-xl border border-slate-300 bg-slate-900 p-4 text-xs text-slate-100 space-y-2">
          <div className="flex items-center justify-between font-bold">
            <span>
              Executed: <code>{execResult.command_str}</code>
            </span>
            <span className={execResult.returncode === 0 ? "text-emerald-400" : "text-rose-400"}>
              exit {execResult.returncode}
            </span>
          </div>
          <pre className="max-h-48 overflow-auto whitespace-pre-wrap text-[11px] text-emerald-300">
            {execResult.stdout || execResult.stderr || "(no output)"}
          </pre>
        </div>
      ) : null}

      {/* Section Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["two_node", "0. Two-Node Transfers, Bottlenecks & Flow Simulator"],
            ["architecture", "1. 6-Plane Architecture Map"],
            ["storage", "2. PDF Storage & Lakehouse Map"],
            ["stacks", "3. 11-Service Lakehouse & Bonneagar Stacks"],
            ["pipelines", "4. Data Engineering Runner & DuckLake"],
            ["observability", "5. Observability & Run Lineage"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={
              "rounded-lg border px-3.5 py-2 text-xs font-semibold transition " +
              (tab === id
                ? "border-indigo-600 bg-indigo-600 text-white"
                : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
            }
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "two_node" ? <InteractivePlatformExplorer /> : null}

      {tab === "architecture" ? (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            {planes.map((plane) => {
              const upCount = plane.probes.filter((p) => p.up).length;
              const isSelected = activePlane?.id === plane.id;
              return (
                <button
                  key={plane.id}
                  type="button"
                  onClick={() => setSelectedPlaneId(plane.id)}
                  className={
                    "rounded-xl border p-4 text-left transition " +
                    (isSelected
                      ? "border-indigo-600 bg-indigo-50/50 shadow-xs"
                      : "border-slate-200 bg-white hover:border-indigo-300")
                  }
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="text-sm font-bold text-slate-900">{plane.title}</div>
                    <span
                      className={
                        "rounded-full px-2 py-0.5 text-[10px] font-bold " +
                        (upCount > 0
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-100 text-slate-600")
                      }
                    >
                      {upCount}/{plane.probes.length} UP
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-600 line-clamp-3">{plane.summary}</p>
                </button>
              );
            })}
          </div>

          {activePlane ? (
            <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
              <h3 className="text-lg font-bold text-slate-900">{activePlane.title}</h3>
              <p className="text-sm text-slate-700">{activePlane.summary}</p>
              <div className="flex flex-wrap gap-2">
                {activePlane.probes.map((pr) => (
                  <span
                    key={pr.name}
                    className={
                      "rounded-full px-2.5 py-1 text-xs font-semibold " +
                      (pr.up ? "bg-emerald-100 text-emerald-900" : "bg-rose-100 text-rose-900")
                    }
                  >
                    {pr.up ? "●" : "○"} {pr.name} (:{pr.port})
                  </span>
                ))}
              </div>
              <div className="text-xs text-slate-600">
                <strong>Key Paths:</strong>{" "}
                {activePlane.paths.map((p) => (
                  <code key={p} className="mr-2 rounded bg-slate-100 px-1.5 py-0.5">
                    {p}
                  </code>
                ))}
              </div>
              <div className="rounded-lg bg-slate-900 p-3 font-mono text-xs text-emerald-300">
                $ {activePlane.cli}
              </div>
            </div>
          ) : null}
        </div>
      ) : tab === "storage" ? (
        <div className="space-y-4">
          <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950 space-y-1.5">
            <div className="font-bold">Live Disk-to-Lakehouse Sync Status</div>
            <div>{storageQ.data?.sync_gap_note ?? "Scanning local disk, Garage S3, and DuckLake…"}</div>
            <div className="font-mono rounded bg-slate-900 px-3 py-2 text-emerald-300">
              $ {storageQ.data?.sync_command ?? "uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run"}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-slate-500">Scraped PDFs on Disk</div>
              <div className="text-2xl font-bold text-slate-900">
                {(storageQ.data?.totals.pdf_count ?? 0).toLocaleString()}
              </div>
              <div className="text-slate-500">{storageQ.data?.totals.size_gb ?? 0} GB total</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-slate-500">Total Files in stedding/</div>
              <div className="text-2xl font-bold text-slate-900">
                {(storageQ.data?.totals.total_files ?? 0).toLocaleString()}
              </div>
              <div className="font-mono text-[10px] text-slate-500 truncate">
                {storageQ.data?.downloads_root ?? "../stedding/downloads/british_isles"}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-slate-500">Garage S3 Objects (:3900)</div>
              <div className="text-2xl font-bold text-indigo-700">
                {(storageQ.data?.totals.garage_objects ?? 0).toLocaleString()}
              </div>
              <div className="text-slate-500">{storageQ.data?.garage_buckets.length ?? 0} buckets probed</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-slate-500">DuckLake Tables (:5433)</div>
              <div className="text-2xl font-bold text-emerald-700">
                {storageQ.data?.totals.ducklake_table_count ?? 0}
              </div>
              <div className="text-slate-500">ducklake_cianfhoghlaim</div>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <h3 className="mb-3 text-sm font-bold text-slate-900">
              Sub-Nation Disk Breakdown (`../stedding/downloads/british_isles/`)
            </h3>
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="p-2">Tier</th>
                  <th className="p-2">Sub-Nation</th>
                  <th className="p-2">PDFs</th>
                  <th className="p-2">Total Files</th>
                  <th className="p-2">Size (MB)</th>
                  <th className="p-2">Authorities</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(storageQ.data?.subnations ?? []).map((s) => (
                  <tr key={s.code}>
                    <td className="p-2 font-mono text-[11px]">
                      {s.tier === "tier_1_priority" ? "Tier 1" : "Tier 2"}
                    </td>
                    <td className="p-2 font-bold text-slate-900">{s.name}</td>
                    <td className="p-2 font-mono font-bold text-indigo-700">{s.pdf_count.toLocaleString()}</td>
                    <td className="p-2 font-mono">{s.total_files.toLocaleString()}</td>
                    <td className="p-2 font-mono">{s.size_mb.toLocaleString()} MB</td>
                    <td className="p-2 text-slate-600">{s.authorities}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {storageQ.data?.cianchosaint_two_zone ? (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 text-xs">
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 space-y-1">
                <div className="font-bold text-emerald-950">
                  Cianchosaint Zone A · Public OSINT (OCI / Cloud Eligible)
                </div>
                <div className="text-emerald-900">
                  <code>british_isles_politics.duckdb</code>:{" "}
                  <strong>{storageQ.data.cianchosaint_two_zone.zone_a_public_osint?.politics_row_count ?? 0}</strong> rows ·{" "}
                  <code>leabharlann/.../politics/</code>:{" "}
                  <strong>{storageQ.data.cianchosaint_two_zone.zone_a_public_osint?.leabharlann_politics_files ?? 0}</strong> files
                </div>
              </div>
              <div className="rounded-xl border border-rose-300 bg-rose-50/70 p-4 space-y-1">
                <div className="font-bold text-rose-950">
                  Cianchosaint Zone B · Air-Gapped chosaint_vault (LOCAL ONLY)
                </div>
                <div className="text-rose-900">
                  <code>cianchosaint_road_lakehouse.duckdb</code>:{" "}
                  <strong>{(storageQ.data.cianchosaint_two_zone.zone_b_airgapped_vault?.vault_row_count ?? 0).toLocaleString()}</strong> rows ·{" "}
                  <strong>{storageQ.data.cianchosaint_two_zone.zone_b_airgapped_vault?.sync_policy}</strong>
                </div>
              </div>
            </div>
          ) : null}
        </div>
      ) : tab === "stacks" ? (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-6">
            {(stacksQ.data?.lakehouse_services ?? []).map((svc) => (
              <div
                key={svc.name}
                className="rounded-lg border border-slate-200 bg-white p-3 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900">{svc.name}</span>
                  <span className={svc.up ? "text-emerald-600 font-bold" : "text-slate-400"}>
                    {svc.up ? "UP" : "DOWN"}
                  </span>
                </div>
                <div className="mt-1 font-mono text-[11px] text-slate-500">:{svc.port}</div>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900">
                Bonneagar Stacks ({filteredStacks.length} / {stacksQ.data?.stack_count ?? 0})
              </h3>
              <input
                value={stackSearch}
                onChange={(e) => setStackSearch(e.target.value)}
                placeholder="Filter stacks (e.g. lakehouse, langfuse, litellm)…"
                className="w-72 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
              />
            </div>
            <div className="max-h-[420px] overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-slate-50 text-slate-500">
                  <tr>
                    <th className="p-2">Stack</th>
                    <th className="p-2">GOLD_STANDARD</th>
                    <th className="p-2">Enabled (YAML)</th>
                    <th className="p-2">Safe Dev Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredStacks.map((st) => (
                    <tr key={st.stack_name}>
                      <td className="p-2 font-mono font-semibold text-slate-900">
                        {st.stack_name}
                      </td>
                      <td className="p-2">{st.gold_standard ? "✅" : "⚠️"}</td>
                      <td className="p-2">
                        <input
                          type="checkbox"
                          checked={st.enabled}
                          disabled={isEdgeSnapshot}
                          onChange={(e) =>
                            toggleStackMutation.mutate({
                              name: st.stack_name,
                              enabled: e.target.checked,
                            })
                          }
                        />
                      </td>
                      <td className="p-2 space-x-2">
                        <button
                          type="button"
                          disabled={isEdgeSnapshot}
                          onClick={() =>
                            previewActionMutation.mutate({
                              actionKind: "stack_up",
                              targetId: st.stack_name,
                              dryRun: true,
                            })
                          }
                          className="rounded bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-800 hover:bg-emerald-100 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          Start
                        </button>
                        <button
                          type="button"
                          disabled={isEdgeSnapshot}
                          onClick={() =>
                            previewActionMutation.mutate({
                              actionKind: "stack_stop",
                              targetId: st.stack_name,
                              dryRun: true,
                            })
                          }
                          className="rounded bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800 hover:bg-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          Safe Stop
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : tab === "pipelines" ? (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {ALLOWLISTED_PIPELINES.map((pipe) => (
              <div
                key={pipe.id}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4"
              >
                <div>
                  <div className="text-xs font-bold text-slate-900">{pipe.label}</div>
                  <div className="font-mono text-[11px] text-slate-500">{pipe.id}</div>
                </div>
                <button
                  type="button"
                  disabled={isEdgeSnapshot}
                  onClick={() =>
                    previewActionMutation.mutate({
                      actionKind: "pipeline_run",
                      targetId: pipe.id,
                      dryRun: true,
                    })
                  }
                  className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Dry-Run
                </button>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <h3 className="mb-2 text-sm font-bold text-slate-900">
              Live DuckLake / DuckDB, LanceDB &amp; BAML Catalog (
              {datasetsQ.data?.datasets?.length ?? 0} entries)
            </h3>
            <div className="max-h-80 overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead className="sticky top-0 bg-slate-50 text-slate-500">
                  <tr>
                    <th className="p-2">Source</th>
                    <th className="p-2">Schema</th>
                    <th className="p-2">Table / Class</th>
                    <th className="p-2">Cols</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(datasetsQ.data?.datasets ?? []).slice(0, 120).map((ds, i) => (
                    <tr key={`${String(ds.table_name)}-${i}`}>
                      <td className="p-2 font-mono text-[11px]">{String(ds.source ?? "")}</td>
                      <td className="p-2 font-mono text-[11px]">{String(ds.schema_name ?? "")}</td>
                      <td className="p-2 font-semibold">{String(ds.table_name ?? "")}</td>
                      <td className="p-2">{String(ds.column_count ?? 1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {(obsQ.data?.external_links ?? []).map((link) => (
              <a
                key={link.url}
                href={link.url}
                target="_blank"
                rel="noreferrer"
                className="rounded-xl border border-slate-200 bg-white p-4 hover:border-indigo-400"
              >
                <div className="text-sm font-bold text-slate-900">{link.name} ↗</div>
                <div className="mt-1 font-mono text-[11px] text-indigo-600">{link.url}</div>
                <div className="mt-0.5 text-xs text-slate-500">{link.purpose}</div>
              </a>
            ))}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-2">
            <h3 className="text-sm font-bold text-slate-900">
              DuckLake Observability Lineage (`observability.*_runs`)
            </h3>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
              <div className="rounded-lg bg-slate-50 p-3">
                <div className="text-slate-500">File Processing Runs</div>
                <div className="text-xl font-bold text-slate-900">
                  {obsQ.data?.observability_runs?.file_processing_runs?.length ?? 0}
                </div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <div className="text-slate-500">Media Capture Runs</div>
                <div className="text-xl font-bold text-slate-900">
                  {obsQ.data?.observability_runs?.media_capture_runs?.length ?? 0}
                </div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <div className="text-slate-500">Evaluation Runs</div>
                <div className="text-xl font-bold text-slate-900">
                  {obsQ.data?.observability_runs?.evaluation_runs?.length ?? 0}
                </div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <div className="text-slate-500">HITL Approved Total</div>
                <div className="text-xl font-bold text-emerald-700">
                  {Object.values(obsQ.data?.hitl_counts ?? {}).reduce((a, b) => a + b, 0)}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
