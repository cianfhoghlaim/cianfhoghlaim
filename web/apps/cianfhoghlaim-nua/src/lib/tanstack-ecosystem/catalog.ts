/**
 * Shared TanStack Ecosystem registry & typed datasets for `/demo#tanstack`.
 *
 * Powers the interactive 14-library showcase using real Cianfhoghlaim
 * curriculum, Códeolas upstream, and recursive formative pedagogy datasets.
 * Works zero-backend on `demo.cianfhoghlaim.ie` and with live Hono `:4010`.
 */

export type TanStackPriority = "P0-Core" | "P1-Data-AI" | "P2-UX-Dx";

export interface TanStackLibraryDescriptor {
  id: string;
  pkg: string;
  name: string;
  priority: TanStackPriority;
  repo: string;
  status: "wired" | "showcased" | "planned-ssr";
  role: string;
  demoAnchor: string;
}

export const TANSTACK_14_LIBRARIES: readonly TanStackLibraryDescriptor[] = [
  {
    id: "start",
    pkg: "@tanstack/react-start",
    name: "TanStack Start 1.0",
    priority: "P0-Core",
    repo: "TanStack/router",
    status: "planned-ssr",
    role: "Full-stack streaming SSR, createServerFn() RPCs & Cloudflare Workers Vite entry",
    demoAnchor: "start-router",
  },
  {
    id: "router",
    pkg: "@tanstack/react-router",
    name: "TanStack Router",
    priority: "P0-Core",
    repo: "TanStack/router",
    status: "wired",
    role: "Type-safe routing, loaders & Zod-validated URL search state (zero `as never`)",
    demoAnchor: "start-router",
  },
  {
    id: "query",
    pkg: "@tanstack/react-query",
    name: "TanStack Query",
    priority: "P0-Core",
    repo: "TanStack/query",
    status: "wired",
    role: "Shared queryOptions() caching, stale-while-revalidate & prefetch across routes",
    demoAnchor: "db-table",
  },
  {
    id: "db",
    pkg: "@tanstack/db",
    name: "TanStack DB",
    priority: "P1-Data-AI",
    repo: "TanStack/db",
    status: "showcased",
    role: "Normalized reactive client collections with sub-ms live filtering & optimistic writes",
    demoAnchor: "db-table",
  },
  {
    id: "ai",
    pkg: "@tanstack/ai",
    name: "TanStack AI",
    priority: "P1-Data-AI",
    repo: "TanStack/ai",
    status: "showcased",
    role: "Typed tool-calling & streaming adapter wired to 3-tier LiteLLM (Gemini 4 → Gemma 4)",
    demoAnchor: "ai-form",
  },
  {
    id: "table",
    pkg: "@tanstack/react-table",
    name: "TanStack Table v9",
    priority: "P1-Data-AI",
    repo: "TanStack/table",
    status: "wired",
    role: "Headless sortable, faceted grids for BIEP, Códeolas & Formative Pedagogy ledgers",
    demoAnchor: "db-table",
  },
  {
    id: "virtual",
    pkg: "@tanstack/react-virtual",
    name: "TanStack Virtual",
    priority: "P1-Data-AI",
    repo: "TanStack/virtual",
    status: "showcased",
    role: "60 fps row virtualization for 311+ /repo dirs and 19,915-doc BIEP manifests",
    demoAnchor: "db-table",
  },
  {
    id: "form",
    pkg: "@tanstack/react-form",
    name: "TanStack Form",
    priority: "P1-Data-AI",
    repo: "TanStack/form",
    status: "wired",
    role: "Race-safe Standard Schema (Zod) validation for formative rubrics & /hitl review",
    demoAnchor: "ai-form",
  },
  {
    id: "store",
    pkg: "@tanstack/store",
    name: "TanStack Store",
    priority: "P2-UX-Dx",
    repo: "TanStack/store",
    status: "showcased",
    role: "Lightweight reactive workbench state (priority filter, vernacular, devtools dock)",
    demoAnchor: "ux-dx",
  },
  {
    id: "pacer",
    pkg: "@tanstack/pacer",
    name: "TanStack Pacer",
    priority: "P2-UX-Dx",
    repo: "TanStack/pacer",
    status: "showcased",
    role: "Debouncing, throttling & async queueing for instant search and AI tool rate control",
    demoAnchor: "ux-dx",
  },
  {
    id: "hotkeys",
    pkg: "@tanstack/hotkeys",
    name: "TanStack Hotkeys",
    priority: "P2-UX-Dx",
    repo: "TanStack/hotkeys",
    status: "showcased",
    role: "Cross-platform Mod+K / Mod+/ / key-chord navigation & live shortcut recorder",
    demoAnchor: "ux-dx",
  },
  {
    id: "ranger",
    pkg: "@tanstack/ranger",
    name: "TanStack Ranger",
    priority: "P2-UX-Dx",
    repo: "TanStack/ranger",
    status: "showcased",
    role: "Accessible multi-handle range sliders (exam year window 1990–2026 & Evidence Rung)",
    demoAnchor: "ux-dx",
  },
  {
    id: "devtools",
    pkg: "@tanstack/devtools",
    name: "TanStack Devtools",
    priority: "P2-UX-Dx",
    repo: "TanStack/devtools",
    status: "showcased",
    role: "Unified toggleable inspector for Router URL state, Query cache, Pacer & Hotkeys",
    demoAnchor: "ux-dx",
  },
  {
    id: "intent",
    pkg: "@tanstack/intent",
    name: "TanStack Intent",
    priority: "P0-Core",
    repo: "TanStack/intent",
    status: "showcased",
    role: "Package-shipped Agent Skills eliminating AI hallucinations on library APIs",
    demoAnchor: "ux-dx",
  },
];

export interface PedagogyOutcomeRecord {
  outcome_id: string;
  directory_scope: string;
  primm_stage: string;
  evidence_rung: string;
  competencies: string[];
  pitfall_observed: string;
  corrective_pattern: string;
  evidence_commit_sha: string;
  recorded_at: string;
}

export interface RepoPedagogySnapshot {
  schema_version: string;
  generated_at: string;
  privacy_posture: string;
  summary: {
    total_episodes: number;
    total_plan_revisions: number;
    total_verification_runs: number;
    total_learning_outcomes: number;
    evidence_rungs: Record<string, number>;
    primm_stages: Record<string, number>;
  };
  outcomes: PedagogyOutcomeRecord[];
}
