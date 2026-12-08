// routes/(admin)/index.tsx — Admin audience landing page:
// Bonneagar stacks, Paseo :6767 sessions & MODEL_REGISTRY status,
// fetching live `GET /api/admin/stacks` from Hono API.

import { DataTable, StatusCard } from "@cianfhoghlaim/a2ui";
import { useQuery } from "@tanstack/react-query";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

export const Route = createFileRoute("/admin/")({
  component: AdminLandingPage,
});

export interface BonneagarStackItem {
  name: string;
  hasCompose: boolean;
  category?: string;
}

interface AdminStacksResponse {
  stacks: Array<string | BonneagarStackItem>;
  count?: number;
  source?: string;
}

const FALLBACK_STACKS: BonneagarStackItem[] = [
  { name: "adk-web", hasCompose: true, category: "agents" },
  { name: "cianfhoghlaim", hasCompose: true, category: "web" },
  { name: "cognee", hasCompose: true, category: "knowledge-graph" },
  { name: "convex", hasCompose: true, category: "realtime-db" },
  { name: "croilar", hasCompose: true, category: "auth-gateway" },
  { name: "dagster", hasCompose: true, category: "orchestration" },
  { name: "docling-serve", hasCompose: true, category: "ocr-extraction" },
  { name: "falkordb", hasCompose: true, category: "graph-store" },
];

const MODEL_REGISTRY_SUMMARY: Array<Record<string, unknown>> = [
  {
    role: "frontier_reasoning",
    alias: "gemini-2.5-pro / gemini-4",
    backend: "LiteLLM Gateway (:4000)",
    languages: "EN, GA, CY, GD, GV",
    status: "active",
  },
  {
    role: "local_fast_structured",
    alias: "gemma-4-27b-it",
    backend: "Ollama / vLLM Local",
    languages: "EN, GA, CY, GD",
    status: "active",
  },
  {
    role: "multimodal_ocr",
    alias: "molmo2-8b / docling-v2",
    backend: "docling-serve",
    languages: "EN, GA, FR-JE, FR-GG",
    status: "active",
  },
  {
    role: "celtic_tts_voice",
    alias: "chatterbox / abair-mms-gle",
    backend: "Pipecat Oral Bridge",
    languages: "GA (Connacht, Munster, Ulster)",
    status: "standby",
  },
];

async function fetchAdminStacks(): Promise<{
  items: BonneagarStackItem[];
  live: boolean;
}> {
  const apiBase = (
    import.meta.env?.VITE_HONO_API_URL ?? "http://localhost:4000"
  ).replace(/\/$/, "");

  try {
    const res = await fetch(`${apiBase}/api/admin/stacks`, {
      credentials: "include",
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const payload = (await res.json()) as AdminStacksResponse;
    if (!Array.isArray(payload.stacks) || payload.stacks.length === 0) {
      return { items: FALLBACK_STACKS, live: false };
    }
    const normalized: BonneagarStackItem[] = payload.stacks.map((entry) =>
      typeof entry === "string"
        ? { name: entry, hasCompose: true, category: "bonneagar" }
        : entry,
    );
    return { items: normalized, live: true };
  } catch {
    return { items: FALLBACK_STACKS, live: false };
  }
}

function AdminLandingPage(): React.ReactElement {
  const { data, isLoading, refetch } = useQuery({
    queryKey: ["admin", "bonneagar-stacks"],
    queryFn: fetchAdminStacks,
  });

  const stacks = data?.items ?? FALLBACK_STACKS;
  const isLive = data?.live ?? false;

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Admin — Bonneagar Stacks, Paseo Sessions & MODEL_REGISTRY
          </h2>
          <p className="mt-2 max-w-3xl text-slate-600">
            Operational control plane for Bonneagar v5 Docker Compose stacks
            (via <code>GET /api/admin/stacks</code>), Paseo daemon sessions on{" "}
            <code>localhost:6767</code>, and centralized{" "}
            <code>MODEL_REGISTRY</code> routing.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            void refetch();
          }}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          {isLoading ? "Refreshing…" : "Refresh Stacks"}
        </button>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatusCard
          componentId="bonneagar-count"
          title={`${stacks.length} Bonneagar Stacks Discovered`}
          message={
            isLive
              ? "Live filesystem inventory from /api/admin/stacks"
              : "Offline snapshot (authenticate at /api/auth to query live stacks)"
          }
          status={isLive ? "success" : "info"}
        />
        <StatusCard
          componentId="paseo-daemon"
          title="Paseo Agent Orchestrator (:6767)"
          message="WebSocket & MCP session multiplexer ready on ws://127.0.0.1:6767"
          status="success"
        />
        <StatusCard
          componentId="orpc-openapi"
          title="oRPC OpenAPI & MCP Tools Mounted"
          message="Spec served at /api/openapi.json · MCP tool schemas at /api/mcp/tools"
          status="success"
        />
      </div>

      <DataTable
        componentId="model-registry-table"
        title="Centralized MODEL_REGISTRY Routing Status"
        columns={[
          { key: "role", label: "Capability Role" },
          { key: "alias", label: "Model Alias" },
          { key: "backend", label: "Inference Backend" },
          { key: "languages", label: "Language Coverage" },
          { key: "status", label: "Status" },
        ]}
        rows={MODEL_REGISTRY_SUMMARY}
      />

      <DataTable
        componentId="bonneagar-stacks-table"
        title="Bonneagar Infrastructure Stacks (/api/admin/stacks)"
        columns={[
          { key: "name", label: "Stack Directory" },
          { key: "category", label: "Category" },
          { key: "compose", label: "Compose Manifest" },
        ]}
        rows={stacks.map((s) => ({
          name: s.name,
          category: s.category ?? "bonneagar",
          compose: s.hasCompose ? "compose.yaml" : "directory",
        }))}
      />
    </section>
  );
}

export default AdminLandingPage;
