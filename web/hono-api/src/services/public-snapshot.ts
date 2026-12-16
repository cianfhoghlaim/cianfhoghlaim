/**
 * Native Bun/TypeScript Public Snapshot Reader for `PUBLIC_READONLY_MODE=true`.
 *
 * Reads `public_provenance_bundle.json` (exported by `scripts/export_public_oci_snapshot.py`)
 * directly in memory with ZERO Python subprocesses and ZERO `stedding/` or `leabharlann/` mounts.
 * Enables the OCI Always-Free `oven/bun:1.4-slim` ARM64 container (~100 MB RAM) to serve all
 * public `/api/provenance/*` and Zone A `/api/sruth/cianchosaint/*` endpoints in < 2 ms.
 */

import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  type SnapshotContestBundle,
  simulateElectoralScenarioFromSnapshot,
} from "./elections-simulator";

const MODULE_DIR = fileURLToPath(new URL(".", import.meta.url));
const REPO_ROOT = resolve(MODULE_DIR, "../../../..");

export interface PublicProvenanceBundle {
  exported_at?: string;
  clearance_scope?: string;
  catalog?: {
    subnations?: Array<Record<string, unknown>>;
    totals?: Record<string, unknown>;
    [key: string]: unknown;
  };
  pilot_traces?: Record<string, Record<string, unknown>>;
  public_osint_tables?: Record<string, Array<Record<string, unknown>>>;
  tuatha_historical_atlas?: Record<string, Record<string, unknown>>;
  cianchosaint_elections_atlas?: Record<string, SnapshotContestBundle>;
  cianchosaint_policing_pdfs?: Record<string, unknown>;
  public_deep_research_context?: {
    ok?: boolean;
    clearance_scope?: string;
    public_count?: number;
    public_by_domain?: Record<string, number>;
    items?: Array<Record<string, unknown>>;
  };
}

let _cachedBundle: PublicProvenanceBundle | null = null;
let _cachedPath: string | null = null;

function resolveSnapshotPath(): string | null {
  const candidates = [
    process.env.PUBLIC_OCI_SNAPSHOT_JSON,
    "/data/public_oci_export/public_provenance_bundle.json",
    resolve(REPO_ROOT, "../stedding/public_oci_export/public_provenance_bundle.json"),
  ].filter((p): p is string => Boolean(p));

  for (const p of candidates) {
    if (existsSync(p)) return p;
  }
  return null;
}

export function loadPublicSnapshot(): PublicProvenanceBundle | null {
  const target = resolveSnapshotPath();
  if (!target) return null;
  if (_cachedBundle && _cachedPath === target) {
    return _cachedBundle;
  }
  try {
    const raw = readFileSync(target, "utf-8");
    _cachedBundle = JSON.parse(raw) as PublicProvenanceBundle;
    _cachedPath = target;
    return _cachedBundle;
  } catch {
    return null;
  }
}

export function getPublicProvenanceSubjects(): { subjects: Array<Record<string, unknown>> } | null {
  const snap = loadPublicSnapshot();
  if (!snap?.pilot_traces) return null;
  const subjects = Object.entries(snap.pilot_traces).map(([slug, data]) => ({
    subject: slug,
    display_name: data.display_name ?? slug,
    display_name_ga: data.display_name_ga ?? "",
    ncca_code: data.ncca_code ?? "",
    page_number: data.page_number ?? 1,
    ragas_faithfulness:
      (data.tile_4_generated_artifacts as Record<string, unknown> | undefined)?.ragas_faithfulness ?? 0.95,
  }));
  return { subjects };
}

export function getPublicProvenanceCatalog(): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.catalog) return null;
  return {
    ...snap.catalog,
    source_mode: "public_oci_snapshot",
    exported_at: snap.exported_at,
  };
}

export function getPublicProvenanceSyllabus(subject: string): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.pilot_traces) return null;
  const key = subject.toLowerCase();
  const entry = snap.pilot_traces[key] ?? Object.values(snap.pilot_traces)[0];
  if (!entry) return null;
  const docsBase = (process.env.PUBLIC_DOCS_BASE_URL ?? "https://docs.cianfhoghlaim.ie").replace(/\/$/, "");
  const rawPdf = String(entry.source_pdf ?? "");
  const cleanRel = rawPdf.replace(/^downloads\//, "");
  return {
    ...entry,
    public_pdf_url: cleanRel ? `${docsBase}/${cleanRel}` : undefined,
    source_mode: "public_oci_snapshot",
  };
}

export function getPublicCianchosaintPolitics(): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.public_osint_tables) return null;
  const tables = snap.public_osint_tables as Record<string, unknown>;
  const counts: Record<string, number> = {};
  let totalRows = 0;
  for (const [k, val] of Object.entries(tables)) {
    const n = Array.isArray(val) ? val.length : typeof val === "number" ? val : 0;
    counts[k] = n;
    totalRows += n;
  }
  return {
    clearance_scope: "PUBLIC",
    source_mode: "public_oci_snapshot",
    exported_at: snap.exported_at,
    table_counts: counts,
    total_rows: totalRows,
    tables,
  };
}

export function getPublicCianchosaintProvenance(subnation: string): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.public_osint_tables) return null;
  const code = subnation.toLowerCase();
  const tables = snap.public_osint_tables as Record<string, unknown>;
  const asArr = (v: unknown): Array<Record<string, unknown>> => (Array.isArray(v) ? v : []);
  const asCount = (v: unknown): number => (Array.isArray(v) ? v.length : typeof v === "number" ? v : 0);
  const parties = asArr(tables.political_parties_master);
  const people = asArr(tables.political_people_roles);
  const portals = asArr(tables.official_jurisdiction_portals);
  const timeline = asArr(tables.political_social_media_timeline);
  return {
    subnation: code,
    clearance_scope: "PUBLIC",
    source_mode: "public_oci_snapshot",
    exported_at: snap.exported_at,
    totals: {
      parties: asCount(tables.political_parties_master),
      people: asCount(tables.political_people_roles),
      portals: asCount(tables.official_jurisdiction_portals),
      timeline_posts: asCount(tables.political_social_media_timeline),
    },
    portals: portals.slice(0, 15),
    parties: parties.slice(0, 20),
    people: people.slice(0, 20),
    timeline: timeline.slice(0, 20),
  };
}

export function getPublicTuathaHistoricalAtlas(
  eraId: string,
  worldMode: string,
): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.tuatha_historical_atlas) return null;
  const entry =
    snap.tuatha_historical_atlas[eraId] ??
    snap.tuatha_historical_atlas.era_2_early_medieval_tuatha ??
    Object.values(snap.tuatha_historical_atlas)[0];
  if (!entry) return null;
  return {
    ...entry,
    world_mode: worldMode || "dual",
    source_mode: "public_oci_snapshot",
    exported_at: snap.exported_at,
  };
}

export function getPublicCianchosaintElectionsAtlas(
  contestId: string,
): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.cianchosaint_elections_atlas) return null;
  const entry =
    snap.cianchosaint_elections_atlas[contestId] ??
    snap.cianchosaint_elections_atlas.ni_2027 ??
    Object.values(snap.cianchosaint_elections_atlas)[0];
  if (!entry) return null;
  return {
    ...entry,
    source_mode: "public_oci_snapshot",
    exported_at: snap.exported_at,
  };
}

export function simulatePublicCianchosaintElection(
  payload: Record<string, unknown>,
): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.cianchosaint_elections_atlas) return null;
  const contestId = String(payload.contest_id ?? "ni_2027");
  const bundle =
    snap.cianchosaint_elections_atlas[contestId] ??
    snap.cianchosaint_elections_atlas.ni_2027;
  if (!bundle) return null;
  return simulateElectoralScenarioFromSnapshot(bundle, {
    party_swings: (payload.party_swings as Record<string, number> | undefined) ?? {},
    transfer_strength:
      typeof payload.transfer_strength === "number" ? payload.transfer_strength : 1.0,
    weight_by_deprivation: Boolean(payload.weight_by_deprivation),
  });
}

export function getPublicCianchosaintPolicingPdfs(): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  if (!snap?.cianchosaint_policing_pdfs) return null;
  return {
    ...snap.cianchosaint_policing_pdfs,
    source_mode: "public_oci_snapshot",
    exported_at: snap.exported_at,
  };
}

export function getPublicDeepResearchContext(domain?: string): Record<string, unknown> | null {
  const snap = loadPublicSnapshot();
  const ctx = snap?.public_deep_research_context;
  if (!ctx) return null;
  const allItems = ctx.items ?? [];
  const filtered =
    domain && domain !== "all"
      ? allItems.filter((item) => {
          const domains = Array.isArray(item.domains) ? (item.domains as string[]) : [];
          return item.primary_domain === domain || domains.includes(domain);
        })
      : allItems;
  return {
    ok: true,
    clearance_scope: "PUBLIC",
    source_mode: "public_oci_snapshot",
    exported_at: snap?.exported_at,
    public_count: filtered.length,
    total_public_count: allItems.length,
    public_by_domain: ctx.public_by_domain ?? {},
    items: filtered,
  };
}
