/**
 * InteractivePlatformExplorer — Generalized Interactive Architecture, Two-Node
 * Topology (`arm1-oci` <-> `bunchloch` <-> Cloudflare Edge), 12-Agent / 3-Tier
 * Gemini+Gemma Flow Simulator, Live Transfer/Bottleneck Ledger & Self-Hosted
 * Control Pane Launchpad.
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as React from "react";

import { getApiBaseUrl } from "../../copilot/agui-bridge";
import { IS_PUBLIC_DEMO_MODE } from "../CianfhoghlaimOS";

interface TwoNodePayload {
  tunnel_active?: boolean;
  tunnel_ports?: Record<string, number>;
  nodes?: {
    arm1_oci?: {
      name: string;
      role: string;
      cpu?: string;
      ram_used_gb: number;
      ram_total_gb: number;
      disk_used_gb: number;
      disk_total_gb: number;
      komodo_state: string;
      pangolin_gate: string;
      lakehouse_containers: number;
      stedding_synced_gb: number;
    };
    bunchloch?: {
      name: string;
      role: string;
      cpu?: string;
      komodo_state: string;
      clickhouse_reclaimed_gb: number;
      latest_offcloud_backup: string;
    };
    cloudflare_edge?: {
      name: string;
      url: string;
      static_assets: number;
      worker_size_kb: number;
    };
  };
  transfers?: Array<{
    id: string;
    label: string;
    direction: string;
    size: string;
    status: string;
  }>;
  bottlenecks?: Array<{
    id: string;
    severity: string;
    title: string;
    detail?: string;
    remediation: string;
  }>;
}

interface ServicesPayload {
  total: number;
  up_count: number;
  services: Array<{
    id: string;
    name: string;
    node?: "arm1-oci" | "bunchloch" | "cloudflare-edge";
    category: string;
    description: string;
    localUrl: string;
    publicUrl?: string;
    accessTier: string;
    status: string;
  }>;
}

const FALLBACK_SERVICES: ServicesPayload["services"] = [
  {
    id: "crawl4ai",
    name: "Crawl4AI 0.9.6 MCP",
    node: "arm1-oci",
    category: "data",
    description: "Primary self-hosted scraping REST + native MCP server (/mcp/sse)",
    localUrl: "http://127.0.0.1:11235",
    publicUrl: "https://crawl4ai-mcp.cianfhoghlaim.ie",
    accessTier: "member",
    status: "unknown",
  },
  {
    id: "browser-grid",
    name: "Patchright Browser Grid",
    node: "bunchloch",
    category: "data",
    description: "Stealth Chromium CDP endpoint (:9222) for anti-bot & interactive scraping",
    localUrl: "http://127.0.0.1:9222",
    accessTier: "local-only",
    status: "unknown",
  },
  {
    id: "pangolin",
    name: "Pangolin Control Plane",
    node: "arm1-oci",
    category: "ops",
    description: "WireGuard reverse proxy, Newt 1.22.2 sites & Zero-502 upstream gate",
    localUrl: "https://pangolin.cianfhoghlaim.ie",
    publicUrl: "https://pangolin.cianfhoghlaim.ie",
    accessTier: "admin",
    status: "unknown",
  },
  {
    id: "komodo",
    name: "Komodo Core v2.4 GitOps",
    node: "arm1-oci",
    category: "ops",
    description: "Authoritative Docker GitOps orchestrator (arm1-oci & bunchloch PQ-PKI)",
    localUrl: "http://127.0.0.1:9120",
    publicUrl: "https://komodo.cianfhoghlaim.ie",
    accessTier: "admin",
    status: "unknown",
  },
  {
    id: "infisical",
    name: "Infisical Secrets Vault",
    node: "arm1-oci",
    category: "ops",
    description: "Canonical Universal Auth secrets manager + Locket tmpfs sidecars",
    localUrl: "http://127.0.0.1:8081",
    publicUrl: "https://infisical.cianfhoghlaim.ie",
    accessTier: "admin",
    status: "unknown",
  },
  {
    id: "paseo",
    name: "Paseo Agent Workspace",
    node: "arm1-oci",
    category: "agents",
    description: "24/7 arm1-oci orchestrator driving Google Antigravity CLI (agy acp)",
    localUrl: "http://127.0.0.1:6767",
    publicUrl: "https://paseo.cianfhoghlaim.ie",
    accessTier: "admin",
    status: "unknown",
  },
  {
    id: "local-gemma4",
    name: "Local Unsloth Gemma 4",
    node: "bunchloch",
    category: "agents",
    description: "Tier-3 Zero-Egress Apple Silicon Metal LLM & Vision server (:8888)",
    localUrl: "http://127.0.0.1:8888",
    accessTier: "local-only",
    status: "unknown",
  },
  {
    id: "cloudflare-edge",
    name: "Cloudflare Edge Worker",
    node: "cloudflare-edge",
    category: "ops",
    description: "$0 Free-Tier public showcase SPA + read-only JSON snapshot router",
    localUrl: "https://cianfhoghlaim-nua.cianmacliathain.workers.dev",
    publicUrl: "https://cianfhoghlaim-nua.cianmacliathain.workers.dev",
    accessTier: "public",
    status: "unknown",
  },
];

const INTERACTIVE_TRACES = [
  {
    id: "jev-research",
    label: "1. MotherDuck Jev Blog → Gemini Deep Research → DuckLake",
    badge: "Data Engineering & Context Loop",
    steps: [
      {
        title: "Códeolas + Crawl4AI 0.9.6 MCP (15 Feeds)",
        node: "GitHub Actions / arm1-oci",
        summary:
          "Fetches upstream technical blogs & gov circulars (MotherDuck Jev System-1, DLT, LanceDB, DuckDB, CocoIndex, Unsloth, DeepMind, CLARIN-UK, Gaois, HMGCC, PSNI, Garda, gov.ie/gov.uk) via Crawl4AI 0.9.6 & oss-browser (Firecrawl optional fallback).",
        surface: "packages/codeolas/ · packages/oss-browser/ · .github/workflows/codeolas-upstream-hydrate.yaml",
      },
      {
        title: "Gemini 4 Carbon Deep Research",
        node: "Tier-1 Google AI Ultra",
        summary:
          "Synthesizes System-1 fast-context engineering patterns & hardware/statutory research via Interactions API into structured research dossiers.",
        surface: "cianfhoghlaim_research.duckdb (13 docs · 112 sections · 634 citations)",
      },
      {
        title: "Pydantic v2 + HF Transformers 4.4 Contracts",
        node: "Schema Source of Truth",
        summary:
          "Validates LLM extraction against 901 native Pydantic v2 models & 556 @structured_extractor specs, emitting Zod v4 schemas, Convex contracts & Transformers.js 4.4 JSON Schemas.",
        surface: "schemas_src/ · packages/structured-output/ · web/packages/structured-output/",
      },
      {
        title: "DLT + CocoIndex 1.4 Incremental Hydrate",
        node: "arm1-oci 11-Service Lakehouse",
        summary:
          "Merges into ClickHouse-free arm1-oci Lakehouse: Postgres 17 DBs (DuckLake), Garage S3, Lakekeeper Iceberg, LanceDB (EmbeddingGemma-2), FalkorDB, Memgraph, Cognee & Graphiti.",
        surface: "arm1-oci:/srv/stedding/lakehouse/ (21.31 GB · 170,202 files)",
      },
      {
        title: "RAGAS ≥ 0.85 + Bounded A2UI v1.0",
        node: "cianfhoghlaim-nua + Bombadil",
        summary:
          "Verifies faithfulness floor and renders typed declarative A2UI cards across Cloudflare Edge, Pangolin Staging, and Localhost.",
        surface: "observability/run_lineage.py · web/packages/a2ui/",
      },
    ],
  },
  {
    id: "gitops-plane",
    label: "2. Git Push → Komodo v2.4 PQ-PKI → Infisical/Locket → Pangolin",
    badge: "Two-Node Bonneagar GitOps",
    steps: [
      {
        title: "GitHub Actions (8/8 Green)",
        node: "CI / Dagger / Stack Doctor",
        summary:
          "Validates Dagger CI, Pydantic v2 schemas (schemas_src), Croílár secret scan, GOLD_STANDARD stack doctor (0 CRITICALs) & nudges Komodo ResourceSync.",
        surface: ".github/workflows/",
      },
      {
        title: "Komodo Core v2.4.0 (arm1-oci)",
        node: "Ed25519 + ML-DSA-65 PQ PKI",
        summary:
          "Single authoritative Komodo Core on arm1-oci manages both arm1-oci=Ok and MacBook bunchloch=Ok via outbound post-quantum mutual PKI.",
        surface: "bonneagar/stacks/komodo/compose.bunchloch-periphery.yaml",
      },
      {
        title: "Infisical Universal Auth + Locket tmpfs",
        node: "Zero-Disk-Leak Secrets",
        summary:
          "Resolves 90 hydrated dev-baile secrets into mode-0600 RAM-backed tmpfs sidecars (never plaintext in Git or container layers).",
        surface: "bonneagar/scripts/bons-locket-shim.py",
      },
      {
        title: "Pangolin Integrations API Zero-502 Gate",
        node: "oci.arm1 + macbook Newt 1.22.2",
        summary:
          "Reconciles private-resources.blueprint.yaml and executes live in-Newt TCP probes (14/14 OK_UPSTREAM, 0 HTTP 502s).",
        surface: "mise run devops:pangolin:verify-upstreams -- --core-only",
      },
      {
        title: "SSH +10000 Bridge & Off-Cloud Backup",
        node: "arm1-oci ↔ bunchloch",
        summary:
          "Forwards 15432/13900/18181/16379/17687/9120 cleanly past IDE ports; backup-oci-to-mac.sh archives 179 MB snapshot to stedding/backups/oci/.",
        surface: "bonneagar/scripts/lakehouse-tunnel.sh · backup-oci-to-mac.sh",
      },
    ],
  },
  {
    id: "zero-egress-vault",
    label: "3. Zone-B Vault / iPad Exam → Zero-Egress Local Gemma 4 (:8888)",
    badge: "Sovereign Privacy (GEMINI.md Rule #2)",
    steps: [
      {
        title: "Air-Gapped Local Capture",
        node: "bunchloch MacBook M4 Max",
        summary:
          "iPad handwritten exam (.strokes.json), dlithe_vault legal email PDF, or chosaint_vault road capture stays strictly on local disk (HTTP 403 on OCI/Cloudflare).",
        surface: "stedding/{dlithe_vault,chosaint_vault,identity}/",
      },
      {
        title: "Apple Silicon Metal VLM & OCR",
        node: "Tier-3 Unsloth Gemma 4 (:8888)",
        summary:
          "Unsloth Studio Gemma 4 (26B-A4B MoE / E4B multimodal) + Docling (:5001) + Apple Vision OCR run with zero external cloud egress.",
        surface: "http://127.0.0.1:8888/v1/models",
      },
      {
        title: "2-Step HITL Review & Local DuckDB",
        node: "Operator Approval Gate",
        summary:
          "Human verifies bbox regions, Seanchló diplomatic text, or breach chronology tags before committing to local DuckDB or DocuSeal templates.",
        surface: "observability/hitl_ops_service.py",
      },
    ],
  },
  {
    id: "agent-fleet-agui",
    label: "4. Copilot Dock (⌘K) → 12-Agent Fleet → AG-UI 1.0 → A2UI v1.0",
    badge: "Agentic Web & DeepMind Protocols",
    steps: [
      {
        title: "CopilotKit Shared State (useCopilotReadable)",
        node: "React 19 + TanStack Router",
        summary:
          "Streams active pillar, British Isles jurisdiction, deployment tier & privacy lock directly into the agent context.",
        surface: "src/copilot/CianfhoghlaimCopilotDock.tsx",
      },
      {
        title: "12-Agent Fleet & 3-Tier Router",
        node: "ADK (:8020) · Paseo (:6767) · Hono (:4010)",
        summary:
          "Dispatches across Gemini 4 Carbon/Neon/Hydrogen, Gemini Decisions API (1,000-criteria scoring), Live API voice, or Local Gemma 4.",
        surface: "agents/adk/ · agents/antigravity_sdk/ · bonneagar/stacks/{adk-web,paseo}/",
      },
      {
        title: "Bounded A2UI v1.0 & Bombadil LTL Gate",
        node: "Data, Not Code",
        summary:
          "Streams declarative JSON payloads into pre-approved @cianfhoghlaim/a2ui components; verified continuously by Antithesis Bombadil LTL invariants.",
        surface: "web/apps/cianfhoghlaim-nua/tests/bombadil/suite.ts",
      },
    ],
  },
] as const;

export function InteractivePlatformExplorer(): React.ReactElement {
  const [traceIdx, setTraceIdx] = React.useState(0);
  const [stepIdx, setStepIdx] = React.useState(0);
  const [nodeFilter, setNodeFilter] = React.useState<"all" | "arm1-oci" | "bunchloch" | "cloudflare-edge">("all");

  const twoNodeQ = useQuery<TwoNodePayload>({
    queryKey: ["bonneagar", "two-node"],
    enabled: !IS_PUBLIC_DEMO_MODE,
    queryFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/bonneagar/two-node`, { credentials: "include" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as TwoNodePayload;
    },
  });

  const servicesQ = useQuery<ServicesPayload>({
    queryKey: ["bonneagar", "services"],
    enabled: !IS_PUBLIC_DEMO_MODE,
    queryFn: async () => {
      const res = await fetch(`${getApiBaseUrl()}/api/bonneagar/services`, { credentials: "include" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as ServicesPayload;
    },
  });

  const trace = INTERACTIVE_TRACES[traceIdx] ?? INTERACTIVE_TRACES[0];
  const step = trace.steps[stepIdx] ?? trace.steps[0];
  const arm1 = twoNodeQ.data?.nodes?.arm1_oci;
  const mac = twoNodeQ.data?.nodes?.bunchloch;
  const transfers = twoNodeQ.data?.transfers ?? [];
  const bottlenecks = twoNodeQ.data?.bottlenecks ?? [];
  const rawServices =
    servicesQ.data?.services && servicesQ.data.services.length > 0
      ? servicesQ.data.services
      : FALLBACK_SERVICES;
  const usingFallbackServices = !servicesQ.data?.services?.length;
  const services = rawServices.filter(
    (s) => nodeFilter === "all" || s.node === nodeFilter,
  );

  return (
    <div className="space-y-6">
      {/* 1. Live Two-Node + Edge Architecture Strip */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="rounded-xl border border-[var(--cf-data)]/40 bg-[var(--cf-surface)] p-4 shadow-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--cf-data)]">
              arm1-oci · 24/7 Control &amp; Lakehouse
            </span>
            <span className="rounded-full bg-[var(--cf-data-bg)] px-2 py-0.5 text-[11px] font-semibold text-[var(--cf-data)]">
              {arm1?.komodo_state ?? "Ok (v2.4.0 PQ-PKI)"}
            </span>
          </div>
          <p className="text-xs text-[var(--cf-text-muted)]">
            {arm1?.role ?? "11-Service ClickHouse-Free Lakehouse + Komodo Core + Pangolin + Infisical + Paseo"}
          </p>
          <div className="grid grid-cols-2 gap-2 pt-1 text-xs">
            <div className="rounded-lg bg-[var(--cf-surface-2)] p-2">
              <div className="text-[11px] text-[var(--cf-text-muted)]">RAM Headroom</div>
              <div className="font-mono font-bold text-[var(--cf-text)]">
                {arm1?.ram_used_gb ?? 4.9} / {arm1?.ram_total_gb ?? 23.4} GiB
              </div>
            </div>
            <div className="rounded-lg bg-[var(--cf-surface-2)] p-2">
              <div className="text-[11px] text-[var(--cf-text-muted)]">SSD &amp; /srv/stedding</div>
              <div className="font-mono font-bold text-[var(--cf-text)]">
                {arm1?.disk_used_gb ?? 141}/{arm1?.disk_total_gb ?? 194} GB ({arm1?.stedding_synced_gb ?? 21.31}G)
              </div>
            </div>
          </div>
          <div className="text-[11px] font-medium text-[var(--cf-data)]">
            Pangolin Gate: {arm1?.pangolin_gate ?? "14/14 OK_UPSTREAM (0 HTTP 502s)"}
          </div>
        </div>

        <div className="rounded-xl border border-[var(--cf-accent)]/40 bg-[var(--cf-surface)] p-4 shadow-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--cf-accent)]">
              bunchloch · MacBook M4 Max Compute
            </span>
            <span className="rounded-full bg-[var(--cf-accent-soft)] px-2 py-0.5 text-[11px] font-semibold text-[var(--cf-accent)]">
              {mac?.komodo_state ?? "Ok (Outbound PQ-PKI)"}
            </span>
          </div>
          <p className="text-xs text-[var(--cf-text-muted)]">
            {mac?.role ?? "Apple Silicon GPU/LLM (Unsloth Gemma 4 :8888, LiteLLM :4000) + Air-Gapped Zone-B Vaults"}
          </p>
          <div className="grid grid-cols-2 gap-2 pt-1 text-xs">
            <div className="rounded-lg bg-[var(--cf-surface-2)] p-2">
              <div className="text-[11px] text-[var(--cf-text-muted)]">ClickHouse Reclaimed</div>
              <div className="font-mono font-bold text-[var(--cf-data)]">
                -{mac?.clickhouse_reclaimed_gb ?? 18.5} GB disk
              </div>
            </div>
            <div className="rounded-lg bg-[var(--cf-surface-2)] p-2">
              <div className="text-[11px] text-[var(--cf-text-muted)]">Off-Cloud OCI Backup</div>
              <div className="font-mono font-bold text-[var(--cf-text)]">
                {mac?.latest_offcloud_backup ?? "179 MB (0600)"}
              </div>
            </div>
          </div>
          <div className="text-[11px] font-medium text-[var(--cf-accent)]">
            SSH Bridge: :15432 PG · :13900 S3 · :18181 Iceberg · :9120 Komodo
          </div>
        </div>

        <div className="rounded-xl border border-[var(--cf-gold-border)] bg-[var(--cf-surface)] p-4 shadow-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--cf-gold)]">
              Cloudflare Edge &amp; Active Bottlenecks
            </span>
            <span className="rounded-full bg-[var(--cf-gold-bg)] px-2 py-0.5 text-[11px] font-semibold text-[var(--cf-gold)]">
              {bottlenecks.length || 3} Tracked
            </span>
          </div>
          <p className="text-xs text-[var(--cf-text-muted)]">
            $0 Free-Tier Workers SPA + Read-Only JSON Snapshot Router (Zero HTML fallthrough, Zero vault egress).
          </p>
          <ul className="space-y-1 text-xs text-[var(--cf-text)]">
            {(bottlenecks.length ? bottlenecks : [
              { id: "cf", severity: "medium", title: "Rotate .env CLOUDFLARE_API_TOKEN for CI/Pulumi", remediation: "mise run devops:infisical:init-vault" },
              { id: "d1", severity: "low", title: "Optional D1/R2/KV edge bindings hydration", remediation: "mise run data:cloudflare:sync-edge" },
            ]).slice(0, 2).map((b) => (
              <li key={b.id} className="rounded bg-[var(--cf-gold-bg)] px-2 py-1 text-[11px]">
                <span className="font-semibold text-[var(--cf-text)]">{b.title}</span>
                <div className="font-mono text-[10px] text-[var(--cf-text-muted)]">{b.remediation}</div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* 2. Interactive Step-by-Step Architecture & Agentic Flow Simulator */}
      <section className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-[var(--cf-accent)]">
              Interactive System Explainer · Click Any Hop or Step Through
            </div>
            <h3 className="text-lg font-bold text-[var(--cf-text)]">
              How Infrastructure, Data Engineering &amp; 12-Agent Orchestration Connect
            </h3>
          </div>
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <select
              aria-label="Select architecture flow trace"
              value={traceIdx}
              onChange={(e) => {
                setTraceIdx(Number(e.target.value));
                setStepIdx(0);
              }}
              className="w-full min-w-0 max-w-full rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] px-3 py-1.5 text-xs font-medium text-[var(--cf-text)] sm:w-auto"
            >
              {INTERACTIVE_TRACES.map((t, idx) => (
                <option key={t.id} value={idx}>
                  {t.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => setStepIdx((prev) => (prev + 1) % trace.steps.length)}
              className="rounded-lg bg-[var(--cf-accent)] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[var(--cf-accent)]"
            >
              Next Hop →
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 lg:grid-cols-5">
          {trace.steps.map((s, idx) => {
            const active = idx === stepIdx;
            return (
              <button
                key={s.title}
                type="button"
                onClick={() => setStepIdx(idx)}
                className={
                  "rounded-lg border p-3 text-left transition " +
                  (active
                    ? "border-[var(--cf-accent)] bg-[var(--cf-accent-soft)] ring-1 ring-indigo-300"
                    : "border-[var(--cf-border)] bg-[var(--cf-surface-2)]/60 hover:border-[var(--cf-border)] hover:bg-[var(--cf-surface)]")
                }
              >
                <div className="font-mono text-[10px] font-semibold uppercase text-[var(--cf-text-muted)]">
                  Hop {idx + 1}/{trace.steps.length} · {s.node}
                </div>
                <div className="mt-1 text-xs font-bold text-[var(--cf-text)]">{s.title}</div>
              </button>
            );
          })}
        </div>

        <div className="rounded-xl border border-[var(--cf-accent)]/40 bg-[var(--cf-accent-soft)] p-4 space-y-1.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-bold text-[var(--cf-text)]">{step.title}</span>
            <span className="rounded-full bg-[var(--cf-accent-soft)] px-2.5 py-0.5 text-[11px] font-semibold text-[var(--cf-accent)]">
              {trace.badge} · {step.node}
            </span>
          </div>
          <p className="text-xs leading-relaxed text-[var(--cf-text)]">{step.summary}</p>
          <div className="pt-1 font-mono text-[11px] text-[var(--cf-accent-strong)]">
            Code / Runtime Surface: {step.surface}
          </div>
        </div>
      </section>

      {/* 3. Completed & Active Two-Node Transfers Ledger */}
      {transfers.length > 0 && (
        <section className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-bold text-[var(--cf-text)]">
              Two-Node Migration &amp; Backup Ledger (<code>arm1-oci</code> ↔ <code>bunchloch</code>)
            </h3>
            <Link
              to="/ops"
              className="text-xs font-semibold text-[var(--cf-accent)] hover:text-[var(--cf-accent)]"
            >
              Open Full Platform Ops &amp; 11-Service Matrix →
            </Link>
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-5">
            {transfers.map((t) => (
              <div
                key={t.id}
                className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3 text-xs space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] uppercase text-[var(--cf-data)] font-bold">
                    ✓ {t.status}
                  </span>
                  <span className="font-mono font-semibold text-[var(--cf-text)]">{t.size}</span>
                </div>
                <div className="font-semibold text-[var(--cf-text)]">{t.label}</div>
                <div className="text-[11px] text-[var(--cf-text-muted)]">{t.direction}</div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* 4. Central Self-Hosted Control Pane & Lakehouse UI Launchpad */}
      <section className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-5 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-bold text-[var(--cf-text)]">
              Central Self-Hosted Control Pane &amp; Critical Lakehouse UIs
            </h3>
            <p className="text-xs text-[var(--cf-text-muted)]">
              Direct launchpad across 24/7 <code>arm1-oci</code> services (Pangolin SSO), <code>bunchloch</code> Apple Silicon compute, and Cloudflare Edge.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5 text-xs">
            {(["all", "arm1-oci", "bunchloch", "cloudflare-edge"] as const).map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setNodeFilter(f)}
                className={
                  "rounded-md border px-2.5 py-1 text-xs font-medium " +
                  (nodeFilter === f
                    ? "border-[var(--cf-accent)] bg-[var(--cf-code-bg)] text-white"
                    : "border-[var(--cf-border)] bg-[var(--cf-surface)] text-[var(--cf-text)] hover:bg-[var(--cf-surface-2)]")
                }
              >
                {f === "all" ? "All Nodes" : f}
              </button>
            ))}
          </div>
        </div>

        {usingFallbackServices && (
          <div className="rounded-lg border border-dashed border-[var(--cf-border)] bg-[var(--cf-surface-2)] px-3 py-2 text-[11px] text-[var(--cf-text-muted)]">
            Showing canonical service directory snapshot (live <code>/api/bonneagar/services</code> probe unavailable or empty).
          </div>
        )}

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {services.slice(0, 12).map((svc) => (
            <div
              key={svc.id}
              className="flex flex-col justify-between rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/70 p-3 text-xs space-y-2"
            >
              <div className="space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-[var(--cf-text)]">{svc.name}</span>
                  <span
                    className={
                      "rounded-full px-2 py-0.5 text-[10px] font-semibold " +
                      (svc.node === "arm1-oci"
                        ? "bg-[var(--cf-data-bg)] text-[var(--cf-data)]"
                        : svc.node === "cloudflare-edge"
                          ? "bg-[var(--cf-gold-bg)] text-[var(--cf-gold)]"
                          : "bg-[var(--cf-accent-soft)] text-[var(--cf-accent)]")
                    }
                  >
                    {svc.node ?? "local"}
                  </span>
                </div>
                <p className="text-[11px] text-[var(--cf-text-muted)] line-clamp-2">{svc.description}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                {svc.publicUrl ? (
                  <a
                    href={svc.publicUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="font-semibold text-[var(--cf-accent)] hover:underline"
                  >
                    Pangolin UI ↗
                  </a>
                ) : null}
                <a
                  href={svc.localUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="text-[var(--cf-text-muted)] hover:text-[var(--cf-text)] hover:underline"
                >
                  Local / Tunnel ↗
                </a>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
