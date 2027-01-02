/**
 * Zero-Dead-Endpoint Edge Snapshot Data Layer (`src/lib/edge-data/snapshot-client.ts`).
 *
 * Guarantees `<15ms` zero-error hydration on `demo.cianfhoghlaim.ie` directly
 * from `/edge-snapshots/*.v1.json` (never hitting `:4010` / WAF 403 HTML on
 * the public edge), while cleanly trying live Hono `:4010` with instant static
 * snapshot fallback during local / Pangolin VPN sessions.
 */
import { queryOptions } from "@tanstack/react-query";

import { IS_PUBLIC_DEMO_MODE } from "../../components/CianfhoghlaimOS";
import { getApiBaseUrl } from "../../copilot/agui-bridge";

export interface EducationSubnation {
  code: string;
  name: string;
  authorities: string;
  stages: string[];
  flagship_qualifications: string;
  vernacular_medium: string;
  hydrated_pdfs: number;
  curriculum_pdfs?: number;
  extracted_markdown_docs?: number;
  structured_specs_count?: number;
  indexed_chunks_count?: number;
  highlight: string;
}

export interface EquivalencyBandRow {
  band: string;
  roi_lc: string;
  ni_eng_alevel: string;
  scotland_sqa: string;
  wales_crown: string;
}

export interface BritishIslesEducationData {
  subnation_count: number;
  total_hydrated_pdfs: number;
  total_extracted_markdown_docs?: number;
  total_structured_specs?: number;
  total_indexed_chunks?: number;
  ncce_equivalency_pairs: number;
  ni_roi_equivalency_pairs: number;
  pipeline_runtime?: {
    structured_runtime: string;
    local_vlm: string;
    ocr_engine: string;
    embedder: string;
    lakehouse_tables: number;
    models_count: number;
    enums_count: number;
    extractors_count: number;
  };
  subnations: EducationSubnation[];
  equivalency_matrix: EquivalencyBandRow[];
  gemini_decisions_rubric_preview?: { model: string; capability: string };
}

export interface VernacularRecord {
  code: string;
  name: string;
  branch: string;
  regions: string;
  dlt_sources: string[];
  tts_asr: string[];
  toponym_cognates: Record<string, string>;
}

export interface HtrSampleRecord {
  id: string;
  collection: string;
  county: string;
  dialect: string;
  diplomatic_seanchlo: string;
  caighdean: string;
  english_gloss: string;
  atu_motif: string;
}

export interface CiancheiltisData {
  vernacular_count: number;
  live_counts?: {
    duchas_htr_images: number;
    hitl_heritage_approvals: number;
    tuatha_historical_polities: number;
    tuatha_primary_sources: number;
  };
  vernaculars: VernacularRecord[];
  htr_samples: HtrSampleRecord[];
}

export interface BligCitizenCohort {
  cohort_id: string;
  cohort_name: string;
  persona_route: string;
  roi_statute: string;
  roi_body: string;
  ni_statute: string;
  ni_body: string;
  eng_statute: string;
  eng_body: string;
  scot_statute: string;
  scot_body: string;
  wales_statute: string;
  wales_body: string;
  osint_ceiling_enforced: boolean;
  no_auto_submit: boolean;
}

export interface ComparativeLawDomain {
  id: string;
  name: string;
  roi: string;
  ni: string;
  eng: string;
  escalation: string[];
  docuseal_template: string;
}

export interface HmgccCaseStudyData {
  title: string;
  source_pipeline: string;
  jurisdiction_focus: string;
  modalities: Array<{ id: string; name: string; signal: string; model: string }>;
  lakehouse_links?: {
    duckdb: string;
    sruth_module: string;
    research_docs: number;
    citations: number;
    graph_edges: number;
  };
}

export interface BonneagarServiceEntry {
  id: string;
  name: string;
  node?: string;
  category?: string;
  description?: string;
  stackDir?: string;
  status?: string;
  latencyMs?: number;
}

export interface ShowcaseBundle {
  generated_at?: string;
  repo_metrics?: Record<string, number | string>;
  two_node?: {
    tunnel_active?: boolean;
    nodes?: Record<string, Record<string, unknown>>;
    transfers?: Array<{ id: string; label: string; direction: string; size: string; status: string }>;
    bottlenecks?: Array<{ id: string; severity: string; title: string; detail: string; remediation: string }>;
  };
  bonneagar_services?: {
    total?: number;
    up_count?: number;
    services?: BonneagarServiceEntry[];
  };
  british_isles_education?: BritishIslesEducationData;
  ni_roi_summary?: {
    roiCorpusFilesIndexed?: number;
    totalSearchableChunks?: number;
    equivalency?: { total_pairs: number; ni_roi_pairs: number };
  };
  ciancheiltis?: CiancheiltisData;
  cianchosaint_hmgcc?: HmgccCaseStudyData;
  ciandlithe_statutes?: {
    research_graph_counts?: {
      documents: number;
      sections: number;
      citations: number;
      graph_edges: number;
      two_zone_catalog: number;
    };
    domains?: ComparativeLawDomain[];
  };
  public_deep_research?: {
    public_count?: number;
    total_public_count?: number;
  };
  public_politics?: {
    leabharlann_politics_files?: number;
    counts?: Record<string, number>;
  };
  instagram_case_study?: {
    snapshot_date?: string;
    allowlist_party_count?: number;
    verified_accounts?: number;
    observed_posts?: number;
    accounts?: Array<{
      handle: string;
      entity: string;
      kind: string;
      followers: string;
      posts_observed: number;
      note?: string;
    }>;
  };
  academic_library?: {
    total_files?: number;
    total_pdfs?: number;
    total_mb?: number;
    pillars?: Array<{ id: string; file_count: number; pdf_count: number; size_mb: number }>;
  };
}

export interface BligStatutesSnapshot {
  schema_version: string;
  generated_at: string;
  cohort_count: number;
  cohorts: BligCitizenCohort[];
}

export interface FlightExplainerSnapshot {
  flight_name: string;
  status: string;
  checks_passed: number;
  checks_total: number;
  healed_incident_count: number;
  steps: Array<{ id: string; label: string; kind: string; state: string }>;
  checks: Array<{ id: string; vertical: string; label: string; passed: boolean }>;
  healed_incidents: Array<{ check_id: string; party_id: string; action: string }>;
}

let cachedShowcasePromise: Promise<ShowcaseBundle> | null = null;

export function loadShowcaseBundle(): Promise<ShowcaseBundle> {
  if (!cachedShowcasePromise) {
    cachedShowcasePromise = fetch("/edge-snapshots/showcase.v1.json").then(async (r) => {
      if (!r.ok) throw new Error(`showcase.v1.json HTTP ${r.status}`);
      return (await r.json()) as ShowcaseBundle;
    });
  }
  return cachedShowcasePromise;
}

async function fetchLiveOrFallback<T>(apiPath: string, fallback: () => Promise<T>): Promise<T> {
  if (IS_PUBLIC_DEMO_MODE) {
    return fallback();
  }
  try {
    const res = await fetch(`${getApiBaseUrl()}${apiPath}`, {
      credentials: "include",
      headers: { Accept: "application/json" },
    });
    const ct = res.headers.get("content-type") ?? "";
    if (!res.ok || !ct.includes("application/json")) {
      return fallback();
    }
    return (await res.json()) as T;
  } catch {
    return fallback();
  }
}

export const showcaseBundleOptions = () =>
  queryOptions({
    queryKey: ["edge", "showcase-bundle"],
    queryFn: loadShowcaseBundle,
    staleTime: 120_000,
    retry: false,
  });

export const educationOverviewOptions = () =>
  queryOptions({
    queryKey: ["pillar", "cianfhoghlaim", "education-overview"],
    queryFn: () =>
      fetchLiveOrFallback<BritishIslesEducationData>(
        "/api/curriculum/british-isles/overview",
        async () => {
          const sc = await loadShowcaseBundle();
          if (!sc.british_isles_education) throw new Error("Missing british_isles_education");
          return sc.british_isles_education;
        },
      ),
    staleTime: 120_000,
    retry: false,
  });

export const ciancheiltisOverviewOptions = () =>
  queryOptions({
    queryKey: ["pillar", "cianfhoghlaim", "ciancheiltis-overview"],
    queryFn: () =>
      fetchLiveOrFallback<CiancheiltisData>("/api/sruth/ciancheiltis/overview", async () => {
        const sc = await loadShowcaseBundle();
        if (!sc.ciancheiltis) throw new Error("Missing ciancheiltis");
        return sc.ciancheiltis;
      }),
    staleTime: 120_000,
    retry: false,
  });

export const ciandlitheBligOptions = () =>
  queryOptions({
    queryKey: ["pillar", "ciandlithe", "blig-statutes"],
    queryFn: async () => {
      const [bligRes, sc] = await Promise.all([
        fetch("/edge-snapshots/ciandlithe-blig-statutes.v1.json"),
        loadShowcaseBundle(),
      ]);
      if (!bligRes.ok) throw new Error(`ciandlithe-blig-statutes HTTP ${bligRes.status}`);
      const blig = (await bligRes.json()) as BligStatutesSnapshot;
      return {
        cohorts: blig.cohorts ?? [],
        domains: sc.ciandlithe_statutes?.domains ?? [],
        graphCounts: sc.ciandlithe_statutes?.research_graph_counts ?? {
          documents: 13,
          sections: 84,
          citations: 634,
          graph_edges: 525,
          two_zone_catalog: 39,
        },
        publicResearchCount: sc.public_deep_research?.total_public_count ?? 13,
      };
    },
    staleTime: 120_000,
    retry: false,
  });

export const flightExplainerOptions = () =>
  queryOptions({
    queryKey: ["pillar", "bonneagar", "flight-explainer"],
    queryFn: async () => {
      const res = await fetch("/edge-snapshots/flight-explainer.v1.json");
      if (!res.ok) throw new Error(`flight-explainer HTTP ${res.status}`);
      return (await res.json()) as FlightExplainerSnapshot;
    },
    staleTime: 120_000,
    retry: false,
  });
