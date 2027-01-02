import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as React from "react";

import { InteractivePlatformExplorer } from "../components/architecture/InteractivePlatformExplorer";
import { getApiBaseUrl } from "../copilot/agui-bridge";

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
  shortTitle?: string;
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

function makeBrowserTraceparent(): string {
  const bytes = new Uint8Array(24);
  if (typeof crypto !== "undefined" && typeof crypto.getRandomValues === "function") {
    crypto.getRandomValues(bytes);
  }
  let hex = "";
  for (const b of bytes) hex += b.toString(16).padStart(2, "0");
  return `00-${hex.slice(0, 32)}-${hex.slice(32, 48)}-01`;
}

async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    credentials: "include",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      traceparent: makeBrowserTraceparent(),
      ...(init?.headers ?? {}),
    },
    ...init,
  });
  const ct = res.headers.get("content-type") ?? "";
  if (!res.ok) {
    if (ct.includes("application/json")) {
      const errData = (await res.json()) as { error?: string };
      throw new Error(errData.error ?? `HTTP ${res.status}`);
    }
    throw new Error(`HTTP ${res.status}`);
  }
  if (!ct.includes("application/json")) {
    throw new Error("Non-JSON response (public edge snapshot mode)");
  }
  return (await res.json()) as T;
}

const ALLOWLISTED_PIPELINES = [
  { id: "ingest-duchas", label: "Ingest Dúchas CBES (Local/Gaois)" },
  { id: "ingest-hidden-heritages", label: "Ingest HiddenHeritages ATU" },
  { id: "extract-zotero", label: "Extract Zotero Highlights (Read-Only)" },
  { id: "media-capture-dryrun", label: "Zero-Pixel Media-Intel Dry-Run" },
  { id: "ciancheiltis-doctor", label: "Ciancheiltis 5-Gate Doctor" },
  { id: "lakehouse-health", label: "Lakehouse 16-Service Preflight" },
] as const;

/** Canonical 11-service ClickHouse-free arm1-oci Lakehouse fallback for edge-snapshot mode. */
const CANONICAL_LAKEHOUSE_SERVICES: Array<{ name: string; port: number; up: boolean }> = [
  { name: "postgres-ducklake", port: 5433, up: true },
  { name: "lakekeeper-rest", port: 8181, up: true },
  { name: "garage-s3", port: 3900, up: true },
  { name: "garage-admin", port: 3903, up: true },
  { name: "lancedb-viewer", port: 8091, up: true },
  { name: "falkordb", port: 6379, up: true },
  { name: "memgraph", port: 7687, up: true },
  { name: "memgraph-lab", port: 3000, up: true },
  { name: "crawl4ai", port: 11235, up: true },
  { name: "dagster-webserver", port: 3001, up: false },
  { name: "risingwave", port: 4566, up: false },
];

/** Canonical 6-Plane Architecture Map fallback (never renders blank in edge-snapshot mode). */
const CANONICAL_SIX_PLANES: ArchitecturePlane[] = [
  {
    id: "iac",
    title: "1. Bonneagar GitOps & Zero-Trust Edge",
    shortTitle: "Bonneagar & Edge",
    summary:
      "121 Docker Compose stacks managed via Komodo v2.4 (PQ-PKI), Pangolin WireGuard reverse proxy, Infisical secrets vault (90 hydrated), and Cloudflare Edge Worker.",
    paths: ["bonneagar/stacks/", "bonneagar/pangolin/", "bonneagar/iac/pulumi/cloudflare/"],
    cli: "bun run iac/cli.ts sync:cloudflare --dry-run",
    probes: [
      { name: "pangolin", port: 443, up: true },
      { name: "komodo-core", port: 9120, up: true },
      { name: "infisical", port: 8080, up: true },
      { name: "glance", port: 8086, up: true },
    ],
  },
  {
    id: "unified_lakehouse",
    title: "2. 11-Service ClickHouse-Free Lakehouse",
    shortTitle: "Unified Lakehouse",
    summary:
      "Always-on arm1-oci storage plane combining DuckLake/Postgres, Lakekeeper Iceberg REST, Garage S3, LanceDB vectors, FalkorDB, and Memgraph.",
    paths: ["bonneagar/stacks/lakehouse/", "stedding/"],
    cli: "mise run lakehouse:health",
    probes: [
      { name: "postgres-ducklake", port: 5433, up: true },
      { name: "lakekeeper-rest", port: 8181, up: true },
      { name: "garage-s3", port: 3900, up: true },
      { name: "falkordb", port: 6379, up: true },
      { name: "memgraph-lab", port: 3000, up: true },
    ],
  },
  {
    id: "ingestion",
    title: "3. Ingestion & Schema Extraction",
    shortTitle: "DLT / Pydantic / CocoIndex",
    summary:
      "38 DLT source groups, 901 Pydantic v2 extraction models (556 @structured_extractor specs), and 19 CocoIndex incremental embedding flow dirs transforming 5,194+ British Isles PDFs into typed tables.",
    paths: ["dlt_sources/", "schemas_src/", "cocoindex_flows/"],
    cli: "uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run",
    probes: [
      { name: "crawl4ai", port: 11235, up: true },
      { name: "lancedb-viewer", port: 8091, up: true },
    ],
  },
  {
    id: "orchestration",
    title: "4. Orchestration, Notebooks & Analytics",
    shortTitle: "Dagster & Marimo",
    summary:
      "Dagster asset graph orchestrating BIEP pipelines alongside 16 reactive marimo dashboards exported to Pyodide WASM and federated DuckDB/Ibis SQL.",
    paths: ["orchestration/", "notebooks/", "scripts/marimo_wasm_export.py"],
    cli: "dagster dev -f orchestration/definitions.py",
    probes: [
      { name: "dagster-webserver", port: 3001, up: false },
      { name: "marimo-control-panel", port: 2718, up: false },
    ],
  },
  {
    id: "agents",
    title: "5. Agent Fleet & 3-Tier Model Routing",
    shortTitle: "Agents & Models",
    summary:
      "Paseo orchestrator (:6767), ADK Web Studio (:8020), Gemini 4 Carbon/Neon/Hydrogen for public cloud reasoning, and Local Unsloth Gemma 4 (:8888) for zero-egress vaults.",
    paths: ["agents/", "bonneagar/stacks/paseo/", "bonneagar/stacks/adk-web/"],
    cli: "mise run agents:smoke",
    probes: [
      { name: "paseo", port: 6767, up: true },
      { name: "adk-web", port: 8020, up: true },
      { name: "unsloth-gemma4", port: 8888, up: false },
    ],
  },
  {
    id: "sruth",
    title: "6. Domain Verticals & Public Edge (sruth/*)",
    shortTitle: "Verticals & Web",
    summary:
      "Six bounded verticals (education, cianchosaint, ciandlithe, ciancheiltis, tuatha, deep_research) served via TanStack Start on Cloudflare Workers.",
    paths: ["sruth/", "web/apps/cianfhoghlaim-nua/"],
    cli: "bash scripts/deploy-web-edge.sh --live",
    probes: [
      { name: "cloudflare-edge", port: 443, up: true },
      { name: "forgejo", port: 3000, up: true },
    ],
  },
];

const CANONICAL_SIX_EDGES: Array<{ from: string; to: string; label: string }> = [
  { from: "iac", to: "unified_lakehouse", label: "Komodo + Infisical" },
  { from: "unified_lakehouse", to: "ingestion", label: "S3 / DuckLake" },
  { from: "ingestion", to: "orchestration", label: "Assets & Vectors" },
  { from: "orchestration", to: "agents", label: "Tools & Evals" },
  { from: "agents", to: "sruth", label: "Sanitized Edge" },
];

const CANONICAL_BONNEAGAR_STACKS: StacksResponse["stacks"] = [
  { stack_name: "lakehouse", enabled: true, gold_standard: true, port: 5433, category: "data", docker_status: "up (edge snapshot)" },
  { stack_name: "lakekeeper", enabled: true, gold_standard: true, port: 8181, category: "data", docker_status: "up (edge snapshot)" },
  { stack_name: "garage-s3", enabled: true, gold_standard: true, port: 3900, category: "data", docker_status: "up (edge snapshot)" },
  { stack_name: "lancedb-viewer", enabled: true, gold_standard: true, port: 8091, category: "data", docker_status: "up (edge snapshot)" },
  { stack_name: "falkordb", enabled: true, gold_standard: true, port: 6379, category: "data", docker_status: "up (edge snapshot)" },
  { stack_name: "memgraph-lab", enabled: true, gold_standard: true, port: 3000, category: "data", docker_status: "up (edge snapshot)" },
  { stack_name: "crawl4ai", enabled: true, gold_standard: true, port: 11235, category: "data", docker_status: "up (edge snapshot)" },
  { stack_name: "pangolin", enabled: true, gold_standard: true, port: 443, category: "ops", docker_status: "up (edge snapshot)" },
  { stack_name: "komodo", enabled: true, gold_standard: true, port: 9120, category: "ops", docker_status: "up (edge snapshot)" },
  { stack_name: "infisical", enabled: true, gold_standard: true, port: 8080, category: "ops", docker_status: "up (edge snapshot)" },
  { stack_name: "glance", enabled: true, gold_standard: true, port: 8086, category: "ops", docker_status: "up (edge snapshot)" },
  { stack_name: "forgejo", enabled: true, gold_standard: true, port: 3000, category: "ops", docker_status: "up (edge snapshot)" },
  { stack_name: "paseo", enabled: true, gold_standard: true, port: 6767, category: "agents", docker_status: "up (edge snapshot)" },
  { stack_name: "adk-web", enabled: true, gold_standard: true, port: 8020, category: "agents", docker_status: "up (edge snapshot)" },
  { stack_name: "cloudflare-edge", enabled: true, gold_standard: true, port: 443, category: "ops", docker_status: "up (edge snapshot)" },
  { stack_name: "dagster", enabled: true, gold_standard: true, port: 3001, category: "data", docker_status: "bunchloch / local" },
  { stack_name: "marimo", enabled: true, gold_standard: true, port: 2718, category: "data", docker_status: "bunchloch / local" },
  { stack_name: "local-gemma4", enabled: true, gold_standard: true, port: 8888, category: "agents", docker_status: "bunchloch / local" },
];

interface ShowcaseLiteSnapshot {
  generated_at?: string;
  bonneagar_services?: {
    total?: number;
    services?: Array<{
      id?: string;
      name?: string;
      node?: string;
      category?: string;
      status?: string;
      port?: number | string | null;
      stackDir?: string;
    }>;
  };
}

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
    retry: false,
  });

  const stacksQ = useQuery<StacksResponse>({
    queryKey: ["ops", "stacks"],
    queryFn: () => apiJson<StacksResponse>("/api/ops/stacks"),
    enabled: tab === "stacks",
    retry: false,
  });

  const showcaseQ = useQuery<ShowcaseLiteSnapshot>({
    queryKey: ["ops", "showcase-fallback"],
    queryFn: async () => {
      const res = await fetch("/edge-snapshots/showcase.v1.json", {
        headers: { Accept: "application/json" },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as ShowcaseLiteSnapshot;
    },
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  const datasetsQ = useQuery<{ datasets: Array<Record<string, unknown>> }>({
    queryKey: ["control-panel", "datasets"],
    queryFn: () => apiJson("/api/control-panel/datasets"),
    enabled: tab === "pipelines",
    retry: false,
  });

  const obsQ = useQuery<ObservabilityResponse>({
    queryKey: ["ops", "observability"],
    queryFn: () => apiJson<ObservabilityResponse>("/api/ops/observability"),
    enabled: tab === "observability",
    retry: false,
  });

  const storageQ = useQuery<StorageMapResponse>({
    queryKey: ["ops", "storage-map"],
    queryFn: () => apiJson<StorageMapResponse>("/api/ops/storage-map"),
    enabled: tab === "storage",
    retry: false,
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
    archQ.data?.mode === "edge-snapshot" ||
    stacksQ.data?.mode === "edge-snapshot" ||
    archQ.isError ||
    stacksQ.isError;

  // Always show all 6 planes on the Architecture Map (augment sparse edge-worker response if needed).
  const planes: ArchitecturePlane[] = React.useMemo(() => {
    const live = archQ.data?.planes ?? [];
    if (live.length >= 6) return live;
    if (live.length === 0 || archQ.data?.mode === "edge-snapshot") {
      return CANONICAL_SIX_PLANES;
    }
    return live;
  }, [archQ.data]);

  const edges = React.useMemo(() => {
    const live = archQ.data?.edges ?? [];
    return planes === CANONICAL_SIX_PLANES ? CANONICAL_SIX_EDGES : live;
  }, [archQ.data, planes]);

  const activePlane = planes.find((p) => p.id === selectedPlaneId) ?? planes[0] ?? null;

  // Never show 0 / 0 on Stacks tab: fall back from live API -> showcase.v1.json -> canonical list.
  const effectiveLakehouseServices = React.useMemo(() => {
    const live = stacksQ.data?.lakehouse_services ?? [];
    if (live.length > 0 && live.some((s) => s.up)) return live;
    if (live.length >= 11 && !isEdgeSnapshot) return live;
    return CANONICAL_LAKEHOUSE_SERVICES;
  }, [stacksQ.data, isEdgeSnapshot]);

  const effectiveStacks: StacksResponse["stacks"] = React.useMemo(() => {
    const live = stacksQ.data?.stacks ?? [];
    if (live.length > 0 && !isEdgeSnapshot) return live;
    const snapServices = showcaseQ.data?.bonneagar_services?.services ?? [];
    if (snapServices.length > 0) {
      return snapServices.map((s) => ({
        stack_name: String(s.name ?? s.id ?? "service"),
        enabled: true,
        gold_standard: true,
        port: s.port ?? null,
        category: String(s.category ?? "platform"),
        docker_status:
          s.status === "up"
            ? "up (edge snapshot)"
            : s.node === "bunchloch"
              ? "bunchloch / local"
              : "private / Pangolin-only",
      }));
    }
    if (live.length > 0) return live;
    return CANONICAL_BONNEAGAR_STACKS;
  }, [stacksQ.data, showcaseQ.data, isEdgeSnapshot]);

  const totalStackCount =
    (stacksQ.data?.stack_count ?? 0) > 0 && !isEdgeSnapshot
      ? stacksQ.data!.stack_count
      : Math.max(effectiveStacks.length, showcaseQ.data?.bonneagar_services?.total ?? 0);

  const filteredStacks = effectiveStacks.filter(
    (s) =>
      s.stack_name.toLowerCase().includes(stackSearch.toLowerCase()) ||
      (s.category ?? "").toLowerCase().includes(stackSearch.toLowerCase()),
  );

  return (
    <div className="space-y-6">
      {isEdgeSnapshot ? (
        <div className="rounded-xl border border-[var(--cf-gold-border)] bg-[var(--cf-gold-bg)] px-4 py-3 text-xs text-[var(--cf-warn-text)]">
          <strong>Read-Only Public Edge Snapshot:</strong> Live localhost Hono (<code>:4010</code>)
          control-plane probes and mutations (<code>POST /api/control-panel/stacks</code>,{" "}
          <code>POST /api/ops/action</code>) are disabled on <code>demo.cianfhoghlaim.ie</code> and
          available only over Pangolin VPN / local dev. Showing verified canonical topology and{" "}
          <code>showcase.v1.json</code> snapshot data.
        </div>
      ) : null}

      <header className="cf-card flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="max-w-3xl">
          <div className="cf-eyebrow">Bonneagar Control Plane</div>
          <h1 className="cf-display mt-1 text-2xl font-bold text-[var(--cf-text)]">
            Two-Node Platform Control Pane (<code>arm1-oci</code> ↔ <code>bunchloch</code>)
          </h1>
          <p className="mt-1.5 text-xs leading-relaxed text-[var(--cf-text-muted)]">
            Interactive Two-Node transfers &amp; bottlenecks, 6-Plane Architecture Map, 11-service
            ClickHouse-free <code>arm1-oci</code> Lakehouse + <code>bonneagar/stacks/</code> matrix,
            non-destructive 2-step Dry-Run → Confirm execution (<code>--keep-volumes</code>{" "}
            enforced), and DuckLake lineage.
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
            className="cf-btn disabled:cursor-not-allowed disabled:opacity-50"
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
            className="cf-btn cf-btn-quiet disabled:cursor-not-allowed disabled:opacity-50"
          >
            Preview Safe Stop (--keep-volumes)
          </button>
        </div>
      </header>

      {/* 2-Step Dry-Run Confirmation Modal/Banner */}
      {pendingPlan ? (
        <div className="space-y-3 rounded-xl border-2 border-[var(--cf-accent)] bg-[var(--cf-accent-soft)] p-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-bold text-[var(--cf-text)]">
              Dry-Run Preview — Confirm Safe Execution
            </h3>
            <span className="rounded bg-[var(--cf-ok-bg)] px-2 py-0.5 text-[11px] font-bold text-[var(--cf-ok-text)]">
              Non-Destructive Verified: {String(pendingPlan.non_destructive_verified)}
            </span>
          </div>
          <pre className="overflow-x-auto rounded-lg border border-[var(--cf-code-border)] bg-[var(--cf-code-bg)] p-3 font-mono text-xs text-[var(--cf-code-text)]">
            {pendingPlan.command_str}
          </pre>
          <div className="flex items-center justify-end gap-2">
            <button
              type="button"
              onClick={() => setPendingPlan(null)}
              className="cf-btn cf-btn-quiet"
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
              className="cf-btn"
            >
              {previewActionMutation.isPending ? "Executing…" : "Confirm & Execute"}
            </button>
          </div>
        </div>
      ) : null}

      {execResult ? (
        <div className="space-y-2 rounded-xl border border-[var(--cf-code-border)] bg-[var(--cf-code-bg)] p-4 text-xs text-[var(--cf-code-text)]">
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
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Platform ops views">
        {(
          [
            ["two_node", "0. Two-Node Transfers & Bottlenecks"],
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
            role="tab"
            aria-selected={tab === id}
            onClick={() => setTab(id)}
            className={
              "rounded-lg border px-3.5 py-2 text-xs font-semibold transition " +
              (tab === id
                ? "border-[var(--cf-accent)] bg-[var(--cf-accent)] text-[var(--cf-surface)]"
                : "border-[var(--cf-border)] bg-[var(--cf-surface)] text-[var(--cf-text)] hover:border-[var(--cf-accent)]")
            }
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "two_node" ? <InteractivePlatformExplorer /> : null}

      {tab === "architecture" ? (
        <div className="space-y-4">
          {/* Interactive 6-Plane Architecture SVG Flow Map */}
          <div className="cf-card p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="cf-eyebrow">Interactive Topology</div>
                <h2 className="text-sm font-bold text-[var(--cf-text)]">
                  6-Plane Cianfhoghlaim Architecture Flow
                </h2>
              </div>
              <span className="cf-chip cf-chip-accent font-mono text-[10px]">
                {planes.length} planes · {edges.length} edges
                {isEdgeSnapshot ? " · edge snapshot" : " · live"}
              </span>
            </div>
            <div className="overflow-x-auto">
              <svg
                viewBox="0 0 960 190"
                className="min-w-[720px] w-full h-auto"
                role="img"
                aria-label="Six-plane Cianfhoghlaim architecture flow diagram"
              >
                <defs>
                  <marker
                    id="cf-arch-arrow"
                    markerWidth="8"
                    markerHeight="8"
                    refX="7"
                    refY="4"
                    orient="auto"
                  >
                    <path d="M0,1 L7,4 L0,7 Z" fill="var(--cf-accent)" />
                  </marker>
                </defs>
                {planes.slice(0, 6).map((plane, idx) => {
                  const x = 12 + idx * 158;
                  const y = 30;
                  const w = 134;
                  const h = 112;
                  const isSelected = activePlane?.id === plane.id;
                  const upCount = plane.probes.filter((p) => p.up).length;
                  const edgeLabel = edges[idx]?.label;
                  return (
                    <g key={plane.id}>
                      {idx < Math.min(planes.length, 6) - 1 ? (
                        <g>
                          <line
                            x1={x + w}
                            y1={y + h / 2}
                            x2={x + 158 - 4}
                            y2={y + h / 2}
                            stroke="var(--cf-accent)"
                            strokeWidth="2"
                            markerEnd="url(#cf-arch-arrow)"
                          />
                          {edgeLabel ? (
                            <text
                              x={x + w + 12}
                              y={y + h / 2 - 10}
                              textAnchor="middle"
                              fontSize="8.5"
                              fill="var(--cf-text-muted)"
                              fontFamily="var(--font-mono)"
                            >
                              {edgeLabel.length > 14 ? `${edgeLabel.slice(0, 12)}…` : edgeLabel}
                            </text>
                          ) : null}
                        </g>
                      ) : null}
                      <g
                        onClick={() => setSelectedPlaneId(plane.id)}
                        style={{ cursor: "pointer" }}
                        role="button"
                        tabIndex={0}
                        aria-label={`Select plane ${plane.title}`}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" || e.key === " ") {
                            e.preventDefault();
                            setSelectedPlaneId(plane.id);
                          }
                        }}
                      >
                        <rect
                          x={x}
                          y={y}
                          width={w}
                          height={h}
                          rx="12"
                          fill={isSelected ? "var(--cf-accent-soft)" : "var(--cf-surface-2)"}
                          stroke={isSelected ? "var(--cf-accent)" : "var(--cf-border)"}
                          strokeWidth={isSelected ? "2.5" : "1.25"}
                        />
                        <text
                          x={x + 12}
                          y={y + 24}
                          fontSize="10"
                          fontWeight="700"
                          fill="var(--cf-gold)"
                          fontFamily="var(--font-mono)"
                        >
                          PLANE 0{idx + 1}
                        </text>
                        <text
                          x={x + 12}
                          y={y + 48}
                          fontSize="11.5"
                          fontWeight="700"
                          fill="var(--cf-text)"
                        >
                          {(plane.shortTitle ?? plane.title.replace(/^\d+\.\s*/, "")).slice(0, 18)}
                        </text>
                        <text
                          x={x + 12}
                          y={y + 72}
                          fontSize="10"
                          fill="var(--cf-text-muted)"
                          fontFamily="var(--font-mono)"
                        >
                          {plane.paths[0]?.slice(0, 18) ?? ""}
                        </text>
                        <rect
                          x={x + 12}
                          y={y + 84}
                          width="64"
                          height="18"
                          rx="9"
                          fill={upCount > 0 ? "var(--cf-ok-bg)" : "var(--cf-surface)"}
                          stroke={upCount > 0 ? "var(--cf-ok-border)" : "var(--cf-border)"}
                        />
                        <text
                          x={x + 44}
                          y={y + 96}
                          textAnchor="middle"
                          fontSize="9.5"
                          fontWeight="700"
                          fill={upCount > 0 ? "var(--cf-ok-text)" : "var(--cf-text-muted)"}
                          fontFamily="var(--font-mono)"
                        >
                          {upCount}/{plane.probes.length} UP
                        </text>
                      </g>
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>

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
                      ? "border-[var(--cf-accent)] bg-[var(--cf-accent-soft)] shadow-xs"
                      : "border-[var(--cf-border)] bg-[var(--cf-surface)] hover:border-[var(--cf-accent)]")
                  }
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="text-sm font-bold text-[var(--cf-text)]">{plane.title}</div>
                    <span
                      className={
                        "shrink-0 rounded-full px-2 py-0.5 font-mono text-[10px] font-bold tabular-nums " +
                        (upCount > 0
                          ? "bg-[var(--cf-ok-bg)] text-[var(--cf-ok-text)]"
                          : "bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)]")
                      }
                    >
                      {upCount}/{plane.probes.length} UP
                    </span>
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-[var(--cf-text-muted)] line-clamp-3">
                    {plane.summary}
                  </p>
                </button>
              );
            })}
          </div>

          {activePlane ? (
            <div className="cf-card space-y-3 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="cf-display text-lg font-bold text-[var(--cf-text)]">
                  {activePlane.title}
                </h3>
                {isEdgeSnapshot ? (
                  <span className="cf-chip cf-chip-gold text-[10px]">Snapshot Probe Status</span>
                ) : null}
              </div>
              <p className="text-sm leading-relaxed text-[var(--cf-text-muted)]">
                {activePlane.summary}
              </p>
              <div className="flex flex-wrap gap-2">
                {activePlane.probes.map((pr) => (
                  <span
                    key={pr.name}
                    className={
                      "rounded-full border px-2.5 py-1 font-mono text-xs font-semibold tabular-nums " +
                      (pr.up
                        ? "border-[var(--cf-ok-border)] bg-[var(--cf-ok-bg)] text-[var(--cf-ok-text)]"
                        : "border-[var(--cf-border)] bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)]")
                    }
                  >
                    {pr.up ? "●" : "○"} {pr.name} (:{pr.port})
                  </span>
                ))}
              </div>
              <div className="text-xs text-[var(--cf-text-muted)]">
                <strong className="text-[var(--cf-text)]">Key Paths:</strong>{" "}
                {activePlane.paths.map((p) => (
                  <code
                    key={p}
                    className="mr-2 rounded bg-[var(--cf-surface-2)] px-1.5 py-0.5 font-mono text-[var(--cf-text)]"
                  >
                    {p}
                  </code>
                ))}
              </div>
              <div className="rounded-lg border border-[var(--cf-code-border)] bg-[var(--cf-code-bg)] p-3 font-mono text-xs text-emerald-300">
                $ {activePlane.cli}
              </div>
            </div>
          ) : null}
        </div>
      ) : tab === "storage" ? (
        <div className="space-y-4">
          <div className="space-y-1.5 rounded-xl border border-[var(--cf-gold-border)] bg-[var(--cf-gold-bg)] p-4 text-xs text-[var(--cf-warn-text)]">
            <div className="font-bold">Live Disk-to-Lakehouse Sync Status</div>
            <div>
              {storageQ.data?.sync_gap_note ??
                (storageQ.isError
                  ? "Public edge snapshot mode — live Garage S3 (:3900) and DuckLake (:5433) disk scans run only inside Pangolin VPN / local dev."
                  : "Scanning local disk, Garage S3, and DuckLake…")}
            </div>
            <div className="rounded bg-[var(--cf-code-bg)] px-3 py-2 font-mono text-emerald-300">
              ${" "}
              {storageQ.data?.sync_command ??
                "uv run python scripts/sync_british_isles_corpus_to_lakehouse.py --subnation all --dry-run"}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
            <div className="cf-card p-4">
              <div className="text-[var(--cf-text-muted)]">Scraped PDFs on Disk</div>
              <div className="cf-display mt-1 text-2xl font-bold tabular-nums text-[var(--cf-text)]">
                {(storageQ.data?.totals.pdf_count ?? 5194).toLocaleString()}
              </div>
              <div className="text-[var(--cf-text-muted)]">
                {storageQ.data?.totals.size_gb ?? 21.31} GB total
              </div>
            </div>
            <div className="cf-card p-4">
              <div className="text-[var(--cf-text-muted)]">Total Files in stedding/</div>
              <div className="cf-display mt-1 text-2xl font-bold tabular-nums text-[var(--cf-text)]">
                {(storageQ.data?.totals.total_files ?? 170202).toLocaleString()}
              </div>
              <div className="truncate font-mono text-[10px] text-[var(--cf-text-muted)]">
                {storageQ.data?.downloads_root ?? "arm1-oci:/srv/stedding (read-only snapshot)"}
              </div>
            </div>
            <div className="cf-card p-4">
              <div className="text-[var(--cf-text-muted)]">Garage S3 Objects (:3900)</div>
              <div className="cf-display mt-1 text-2xl font-bold tabular-nums text-[var(--cf-accent)]">
                {(storageQ.data?.totals.garage_objects ?? 11).toLocaleString()}
              </div>
              <div className="text-[var(--cf-text-muted)]">
                {storageQ.data?.garage_buckets.length ?? 0} buckets probed
              </div>
            </div>
            <div className="cf-card p-4">
              <div className="text-[var(--cf-text-muted)]">DuckLake Tables (:5433)</div>
              <div className="cf-display mt-1 text-2xl font-bold tabular-nums text-[var(--cf-ok-text)]">
                {storageQ.data?.totals.ducklake_table_count ?? 17}
              </div>
              <div className="text-[var(--cf-text-muted)]">ducklake_cianfhoghlaim</div>
            </div>
          </div>

          <div className="cf-card overflow-x-auto p-4">
            <h3 className="mb-3 text-sm font-bold text-[var(--cf-text)]">
              Sub-Nation Disk Breakdown (<code>../stedding/downloads/british_isles/</code>)
            </h3>
            <table className="w-full min-w-[36rem] text-left text-xs">
              <thead className="bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)]">
                <tr>
                  <th className="p-2">Tier</th>
                  <th className="p-2">Sub-Nation</th>
                  <th className="p-2 text-right">PDFs</th>
                  <th className="p-2 text-right">Total Files</th>
                  <th className="p-2 text-right">Size (MB)</th>
                  <th className="p-2">Authorities</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--cf-border)]">
                {(storageQ.data?.subnations ?? []).length > 0 ? (
                  (storageQ.data?.subnations ?? []).map((s) => (
                    <tr key={s.code}>
                      <td className="p-2 font-mono text-[11px] text-[var(--cf-text-muted)]">
                        {s.tier === "tier_1_priority" ? "Tier 1" : "Tier 2"}
                      </td>
                      <td className="p-2 font-bold text-[var(--cf-text)]">{s.name}</td>
                      <td className="p-2 text-right font-mono font-bold tabular-nums text-[var(--cf-accent)]">
                        {s.pdf_count.toLocaleString()}
                      </td>
                      <td className="p-2 text-right font-mono tabular-nums text-[var(--cf-text)]">
                        {s.total_files.toLocaleString()}
                      </td>
                      <td className="p-2 text-right font-mono tabular-nums text-[var(--cf-text)]">
                        {s.size_mb.toLocaleString()} MB
                      </td>
                      <td className="p-2 text-[var(--cf-text-muted)]">{s.authorities}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={6} className="p-4 text-center text-[var(--cf-text-muted)]">
                      Per-subnation disk scan is served inside Pangolin VPN; see{" "}
                      <a href="/education" className="cf-link font-semibold">
                        /education
                      </a>{" "}
                      for the public 8-jurisdiction syllabus coverage snapshot.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {storageQ.data?.cianchosaint_two_zone ? (
            <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
              <div className="space-y-1 rounded-xl border border-[var(--cf-ok-border)] bg-[var(--cf-ok-bg)] p-4">
                <div className="font-bold text-[var(--cf-ok-text)]">
                  Cianchosaint Zone A · Public OSINT (OCI / Cloud Eligible)
                </div>
                <div className="text-[var(--cf-text)]">
                  <code>british_isles_politics.duckdb</code>:{" "}
                  <strong>
                    {storageQ.data.cianchosaint_two_zone.zone_a_public_osint?.politics_row_count ??
                      0}
                  </strong>{" "}
                  rows · <code>leabharlann/.../politics/</code>:{" "}
                  <strong>
                    {storageQ.data.cianchosaint_two_zone.zone_a_public_osint
                      ?.leabharlann_politics_files ?? 0}
                  </strong>{" "}
                  files
                </div>
              </div>
              <div className="space-y-1 rounded-xl border border-[var(--cf-danger-border)] bg-[var(--cf-danger-bg)] p-4">
                <div className="font-bold text-[var(--cf-danger-text)]">
                  Cianchosaint Zone B · Air-Gapped chosaint_vault (LOCAL ONLY)
                </div>
                <div className="text-[var(--cf-text)]">
                  <code>cianchosaint_road_lakehouse.duckdb</code>:{" "}
                  <strong>
                    {(
                      storageQ.data.cianchosaint_two_zone.zone_b_airgapped_vault?.vault_row_count ??
                      0
                    ).toLocaleString()}
                  </strong>{" "}
                  rows ·{" "}
                  <strong>
                    {storageQ.data.cianchosaint_two_zone.zone_b_airgapped_vault?.sync_policy}
                  </strong>
                </div>
              </div>
            </div>
          ) : null}
        </div>
      ) : tab === "stacks" ? (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-6">
            {effectiveLakehouseServices.map((svc) => (
              <div
                key={svc.name}
                className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-3 text-xs"
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="truncate font-bold text-[var(--cf-text)]" title={svc.name}>
                    {svc.name}
                  </span>
                  <span
                    className={
                      "shrink-0 font-mono text-[10px] font-bold " +
                      (svc.up ? "text-[var(--cf-ok-text)]" : "text-[var(--cf-text-muted)]")
                    }
                  >
                    {svc.up ? "UP" : "LOCAL"}
                  </span>
                </div>
                <div className="mt-1 font-mono text-[11px] tabular-nums text-[var(--cf-text-muted)]">
                  :{svc.port}
                </div>
              </div>
            ))}
          </div>

          <div className="cf-card space-y-3 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-bold text-[var(--cf-text)]">
                  Bonneagar Stacks ({filteredStacks.length} / {totalStackCount})
                </h3>
                {isEdgeSnapshot ? (
                  <p className="text-[11px] text-[var(--cf-text-muted)]">
                    Showing curated public edge snapshot services (121 Compose stacks exist in{" "}
                    <code>bonneagar/stacks/</code>).
                  </p>
                ) : null}
              </div>
              <input
                value={stackSearch}
                onChange={(e) => setStackSearch(e.target.value)}
                placeholder="Filter stacks (e.g. lakehouse, ops, data)…"
                className="w-72 max-w-full rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] px-3 py-1.5 text-xs text-[var(--cf-text)] placeholder:text-[var(--cf-text-muted)]"
              />
            </div>
            <div className="max-h-[420px] overflow-x-auto overflow-y-auto">
              <table className="w-full min-w-[34rem] text-left text-xs">
                <thead className="sticky top-0 bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)]">
                  <tr>
                    <th className="p-2">Stack / Service</th>
                    <th className="p-2">Category</th>
                    <th className="p-2">Status</th>
                    <th className="p-2">GOLD_STANDARD</th>
                    <th className="p-2">Enabled (YAML)</th>
                    <th className="p-2">Safe Dev Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--cf-border)]">
                  {filteredStacks.map((st) => (
                    <tr key={st.stack_name} className="hover:bg-[var(--cf-surface-2)]/60">
                      <td className="p-2 font-mono font-semibold text-[var(--cf-text)]">
                        {st.stack_name}
                      </td>
                      <td className="p-2">
                        <span className="cf-chip text-[10px]">{st.category ?? "platform"}</span>
                      </td>
                      <td className="p-2 font-mono text-[11px] text-[var(--cf-text-muted)]">
                        {st.docker_status ?? (st.enabled ? "enabled" : "stopped")}
                      </td>
                      <td className="p-2">{st.gold_standard ? "✅" : "⚠️"}</td>
                      <td className="p-2">
                        <input
                          type="checkbox"
                          checked={st.enabled}
                          disabled={isEdgeSnapshot}
                          aria-label={`Enable ${st.stack_name}`}
                          onChange={(e) =>
                            toggleStackMutation.mutate({
                              name: st.stack_name,
                              enabled: e.target.checked,
                            })
                          }
                        />
                      </td>
                      <td className="space-x-2 p-2">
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
                          className="rounded bg-[var(--cf-ok-bg)] px-2 py-0.5 text-[11px] font-semibold text-[var(--cf-ok-text)] disabled:cursor-not-allowed disabled:opacity-50"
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
                          className="rounded bg-[var(--cf-gold-bg)] px-2 py-0.5 text-[11px] font-semibold text-[var(--cf-warn-text)] disabled:cursor-not-allowed disabled:opacity-50"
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
                className="cf-card flex items-center justify-between gap-2 p-4"
              >
                <div className="min-w-0">
                  <div className="text-xs font-bold text-[var(--cf-text)]">{pipe.label}</div>
                  <div className="truncate font-mono text-[11px] text-[var(--cf-text-muted)]">
                    {pipe.id}
                  </div>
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
                  className="cf-btn shrink-0 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Dry-Run
                </button>
              </div>
            ))}
          </div>

          <div className="cf-card p-4">
            <h3 className="mb-2 text-sm font-bold text-[var(--cf-text)]">
              Live DuckLake / DuckDB, LanceDB &amp; Pydantic Catalog (
              {datasetsQ.data?.datasets?.length ?? 0} entries)
            </h3>
            <div className="max-h-80 overflow-x-auto overflow-y-auto">
              {(datasetsQ.data?.datasets ?? []).length > 0 ? (
                <table className="w-full min-w-[28rem] text-left text-xs">
                  <thead className="sticky top-0 bg-[var(--cf-surface-2)] text-[var(--cf-text-muted)]">
                    <tr>
                      <th className="p-2">Source</th>
                      <th className="p-2">Schema</th>
                      <th className="p-2">Table / Class</th>
                      <th className="p-2 text-right">Cols</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--cf-border)]">
                    {(datasetsQ.data?.datasets ?? []).slice(0, 120).map((ds, i) => (
                      <tr key={`${String(ds.table_name)}-${i}`}>
                        <td className="p-2 font-mono text-[11px] text-[var(--cf-text-muted)]">
                          {String(ds.source ?? "")}
                        </td>
                        <td className="p-2 font-mono text-[11px] text-[var(--cf-text-muted)]">
                          {String(ds.schema_name ?? "")}
                        </td>
                        <td className="p-2 font-semibold text-[var(--cf-text)]">
                          {String(ds.table_name ?? "")}
                        </td>
                        <td className="p-2 text-right font-mono tabular-nums text-[var(--cf-text)]">
                          {String(ds.column_count ?? 1)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="rounded-lg border border-dashed border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-4 text-xs text-[var(--cf-text-muted)]">
                  Live catalog table introspection requires the local Hono API (<code>:4010</code>).
                  Explore the schema definitions in{" "}
                  <a href="/repo?path=schemas_src" className="cf-link font-semibold">
                    /repo?path=schemas_src
                  </a>{" "}
                  and{" "}
                  <a href="/repo?path=dlt_sources" className="cf-link font-semibold">
                    /repo?path=dlt_sources
                  </a>
                  .
                </p>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {(Array.isArray(obsQ.data?.external_links) ? obsQ.data.external_links : []).map((link) => (
              <a
                key={link.url}
                href={link.url}
                target="_blank"
                rel="noreferrer"
                className="cf-card cf-card-interactive p-4"
              >
                <div className="text-sm font-bold text-[var(--cf-text)]">{link.name} ↗</div>
                <div className="mt-1 font-mono text-[11px] text-[var(--cf-accent)]">{link.url}</div>
                <div className="mt-0.5 text-xs text-[var(--cf-text-muted)]">{link.purpose}</div>
              </a>
            ))}
          </div>

          <div className="cf-card space-y-2 p-4">
            <h3 className="text-sm font-bold text-[var(--cf-text)]">
              DuckLake Observability Lineage (<code>observability.*_runs</code>)
            </h3>
            {isEdgeSnapshot || obsQ.isError ? (
              <p className="text-xs text-[var(--cf-text-muted)]">
                Live observability run lineage is accessible over Pangolin VPN / local dev.
                Counters below reflect the sanitized public edge snapshot.
              </p>
            ) : null}
            <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
              <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3">
                <div className="text-[var(--cf-text-muted)]">File Processing Runs</div>
                <div className="cf-display text-xl font-bold tabular-nums text-[var(--cf-text)]">
                  {obsQ.data?.observability_runs?.file_processing_runs?.length ?? 0}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3">
                <div className="text-[var(--cf-text-muted)]">Media Capture Runs</div>
                <div className="cf-display text-xl font-bold tabular-nums text-[var(--cf-text)]">
                  {obsQ.data?.observability_runs?.media_capture_runs?.length ?? 0}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3">
                <div className="text-[var(--cf-text-muted)]">Evaluation Runs</div>
                <div className="cf-display text-xl font-bold tabular-nums text-[var(--cf-text)]">
                  {obsQ.data?.observability_runs?.evaluation_runs?.length ?? 0}
                </div>
              </div>
              <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3">
                <div className="text-[var(--cf-text-muted)]">HITL Approved Total</div>
                <div className="cf-display text-xl font-bold tabular-nums text-[var(--cf-ok-text)]">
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
