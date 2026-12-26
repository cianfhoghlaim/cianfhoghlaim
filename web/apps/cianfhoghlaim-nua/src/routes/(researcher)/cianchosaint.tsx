/**
 * Two-Zone Cianchosaint Policing & Political Research Workbench (`/cianchosaint`).
 *
 * Zone A (`ClearanceScope.PUBLIC`):
 *   - 5-Subnation Document-to-Dossier Provenance Infographic (ROI, NI, UK Westminster, Scotland, Wales)
 *   - Live `british_isles_politics.duckdb` explorer (13 official portals, 14 parties, 32 officials, 45 timeline items)
 *   - Governed by `osint_allowlist.yaml` & `analyst_review_required = true`
 *
 * Zone B (`ClearanceScope.INTERNAL` / `vault_zero_egress`):
 *   - Local-only `stedding/chosaint_vault/road_safety/cianchosaint_road_lakehouse.duckdb` (8,927 live rows)
 *   - Statutory Investigation Chain Classifier (IE / NI / EN_WL)
 *   - Hard-blocked in `PUBLIC_READONLY_MODE` (never deployed to OCI / Cloudflare)
 */
import { useMutation, useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import * as React from "react";

import { MultiSourceResearchGuide } from "../../components/cianchosaint/MultiSourceResearchGuide";
import { useWorkbenchState } from "../../copilot/CopilotKitProvider";
import { LineageStrip } from "../../components/lineage";
import { getApiBaseUrl } from "../../copilot/agui-bridge";

export const Route = createFileRoute("/cianchosaint" as never)({
  component: CianchosaintHubPage,
});

interface ProvenanceRegion {
  region_id: string;
  kind: string;
  label: string;
  verbatim_text: string;
  filter_reason?: string;
}

interface ProvenanceClaim {
  item_id: string;
  category: string;
  title: string;
  detail: string;
  citation_region_ids: string[];
  baml_field_path: string;
  verification_note: string;
}

interface CianchosaintProvenance {
  clearance_scope: string;
  osint_ceiling_enforced: boolean;
  analyst_review_required: boolean;
  subnation: string;
  subnation_name: string;
  parliament: string;
  policing_oversight: string;
  source_doc: string;
  sha256_8: string;
  live_counts: {
    parties_matched: number;
    people_matched: number;
    total_politics_rows: number;
    leabharlann_politics_files: number;
  };
  tile_1_source_page: {
    page_title: string;
    page_subtitle: string;
    regions: ProvenanceRegion[];
  };
  tile_2_indexing: {
    ocr_engine: string;
    duckdb_store: string;
    lance_table: string;
    allowlist_file: string;
  };
  tile_3_baml_schema: {
    baml_file: string;
    function: string;
    validated_json: Record<string, unknown>;
  };
  tile_4_generated_artifacts: {
    model_tier: string;
    ragas_faithfulness: number;
    items: ProvenanceClaim[];
  };
  tile_5_downstream_secondary: {
    non_auto_submitting: boolean;
    outputs: string[];
  };
}

interface PublicPoliticsResponse {
  clearance_scope: string;
  db_exists: boolean;
  leabharlann_politics_files: number;
  counts: Record<string, number>;
  parties: Array<Record<string, unknown>>;
  people: Array<Record<string, unknown>>;
}

interface VaultOverviewResponse {
  privacy_tier: string;
  db_exists: boolean;
  db_path: string;
  table_counts: Record<string, number>;
  recent_incidents: Array<Record<string, unknown>>;
  recent_plates: Array<Record<string, unknown>>;
  error?: string;
}

const SUBNATIONS = [
  { code: "ie", label: "ROI · Oireachtas & Garda" },
  { code: "ni", label: "NI · Stormont & PSNI/NIPB" },
  { code: "en", label: "UK · Westminster & Met/ISC" },
  { code: "sc", label: "Scotland · Holyrood" },
  { code: "wl", label: "Wales · Senedd" },
] as const;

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

export function CianchosaintHubPage(): React.ReactElement {
  const { updateState, setDockOpen } = useWorkbenchState();
  const [zone, setZone] = React.useState<"zone_a_public" | "zone_b_vault">("zone_a_public");
  const [subnation, setSubnation] = React.useState<string>("ie");
  const [activeClaimId, setActiveClaimId] = React.useState<string | null>(null);
  const [offenceText, setOffenceText] = React.useState("Laser shone at oncoming vehicle near border corridor");
  const [offenceJur, setOffenceJur] = React.useState("NI");

  const provQ = useQuery<CianchosaintProvenance>({
    queryKey: ["cianchosaint", "provenance", subnation],
    queryFn: () => apiJson<CianchosaintProvenance>(`/api/sruth/cianchosaint/provenance/${subnation}`),
  });

  const politicsQ = useQuery<PublicPoliticsResponse>({
    queryKey: ["cianchosaint", "public-politics"],
    queryFn: () => apiJson<PublicPoliticsResponse>("/api/sruth/cianchosaint/public-politics"),
    enabled: zone === "zone_a_public",
  });

  const hmgccQ = useQuery<{
    ok: boolean;
    title: string;
    source_pipeline: string;
    jurisdiction_focus: string;
    modalities: Array<{ id: string; name: string; signal: string; model: string }>;
    lakehouse_links: { duckdb: string; sruth_module: string; research_docs: number; citations: number; graph_edges: number };
  }>({
    queryKey: ["cianchosaint", "hmgcc-case-study"],
    queryFn: () => apiJson("/api/sruth/cianchosaint/hmgcc-case-study"),
    enabled: zone === "zone_a_public",
  });

  const vaultQ = useQuery<VaultOverviewResponse>({
    queryKey: ["cianchosaint", "vault-overview"],
    queryFn: () => apiJson<VaultOverviewResponse>("/api/sruth/cianchosaint/overview"),
    enabled: zone === "zone_b_vault",
    retry: false,
  });

  const classifyMut = useMutation({
    mutationFn: () =>
      apiJson<Record<string, unknown>>("/api/sruth/cianchosaint/classify-offence", {
        method: "POST",
        body: JSON.stringify({ description: offenceText, jurisdiction: offenceJur }),
      }),
  });

  React.useEffect(() => {
    setActiveClaimId(provQ.data?.tile_4_generated_artifacts.items[0]?.item_id ?? null);
  }, [provQ.data?.subnation]);

  const activeClaim =
    provQ.data?.tile_4_generated_artifacts.items.find((c) => c.item_id === activeClaimId) ??
    provQ.data?.tile_4_generated_artifacts.items[0] ??
    null;
  const citedSet = new Set(activeClaim?.citation_region_ids ?? []);
  const vaultRowTotal = Object.values(vaultQ.data?.table_counts ?? {}).reduce((a, b) => a + b, 0);

  return (
    <div className="space-y-6">
      {/* Two-Zone Classification Header */}
      <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={
                  "rounded-full px-3 py-0.5 text-xs font-bold " +
                  (zone === "zone_a_public"
                    ? "bg-emerald-100 text-emerald-900"
                    : "bg-rose-100 text-rose-900")
                }
              >
                {zone === "zone_a_public"
                  ? "ZONE A · ClearanceScope.PUBLIC (OSINT Allowlist Verified)"
                  : "ZONE B · INTERNAL AIR-GAPPED VAULT (Local Gemma 4 :8888 Only · Zero Cloud Egress)"}
              </span>
              <span className="rounded-full bg-slate-100 px-3 py-0.5 text-xs font-semibold text-slate-700">
                sruth/cianchosaint · Policing &amp; Political Research
              </span>
            </div>
            <h2 className="text-2xl font-bold text-slate-900">
              Cianchosaint Two-Zone Provenance &amp; Accountability Workbench
            </h2>
            <p className="text-sm text-slate-600">
              Cleanly separates <strong>Zone A (Public Open-Source Parliamentary &amp; Statutory Policing Research)</strong>{" "}
              from <strong>Zone B (Air-Gapped <code>stedding/chosaint_vault/</code>)</strong>, which is hard-blocked on
              public OCI deployments.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/cianchosaint-elections"
              className="rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-emerald-500"
            >
              2027–2029 Elections &amp; Census Atlas (NI · Liverpool · ROI · England) →
            </Link>
            <Link
              to="/cianchosaint-workbench"
              className="rounded-lg bg-cyan-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-cyan-500"
            >
              Launch Standalone Photo, Plate &amp; All-Ulster Map Workbench →
            </Link>
            <button
              type="button"
              onClick={() => {
                updateState({ activeAgent: "cianchosaint_analyst", privacyTier: "vault_zero_egress" });
                setDockOpen(true);
              }}
              className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Open Zero-Egress Analyst Dock
            </button>
            <Link
              to="/ops"
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Two-Zone Storage Ledger →
            </Link>
          </div>
        </div>

        {/* Zone Switcher */}
        <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-4">
          <button
            type="button"
            onClick={() => setZone("zone_a_public")}
            className={
              "rounded-lg border px-4 py-2 text-xs font-bold transition " +
              (zone === "zone_a_public"
                ? "border-emerald-700 bg-emerald-700 text-white"
                : "border-slate-200 bg-slate-50 text-slate-700 hover:border-emerald-400")
            }
          >
            Zone A · Public OSINT Politics &amp; Statutory Policing (5-Tile Provenance)
          </button>
          <button
            type="button"
            onClick={() => setZone("zone_b_vault")}
            className={
              "rounded-lg border px-4 py-2 text-xs font-bold transition " +
              (zone === "zone_b_vault"
                ? "border-rose-700 bg-rose-700 text-white"
                : "border-slate-200 bg-slate-50 text-slate-700 hover:border-rose-400")
            }
          >
            Zone B · Air-Gapped chosaint_vault (Local-Only Road Safety &amp; Statutes)
          </button>
        </div>
      </header>

      <LineageStrip routeId="cianchosaint" />

      {zone === "zone_a_public" ? (
        <div className="space-y-5">
          {/* Primary Featured Section: Multi-Source Self-Directed Political Research Guide */}
          <MultiSourceResearchGuide />

          {/* 5-Subnation Selector */}
          <div className="flex flex-wrap gap-2">
            {SUBNATIONS.map((s) => (
              <button
                key={s.code}
                type="button"
                onClick={() => setSubnation(s.code)}
                className={
                  "rounded-lg border px-3 py-1.5 text-xs font-semibold " +
                  (subnation === s.code
                    ? "border-indigo-700 bg-indigo-700 text-white"
                    : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300")
                }
              >
                {s.label}
              </button>
            ))}
          </div>

          {provQ.data ? (
            <>
              {/* Tile 1 <-> Tile 4 Interactive Citation View */}
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
                <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3 lg:col-span-6">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-indigo-700">
                      TILE 1 · OFFICIAL PARLIAMENTARY / STATUTORY SOURCE
                    </span>
                    <span className="font-mono text-slate-500">sha:{provQ.data.sha256_8}</span>
                  </div>
                  <h3 className="text-base font-bold text-slate-900">
                    {provQ.data.tile_1_source_page.page_title}
                  </h3>
                  <div className="text-xs text-slate-600">{provQ.data.tile_1_source_page.page_subtitle}</div>
                  <div className="space-y-2.5">
                    {provQ.data.tile_1_source_page.regions.map((r) => {
                      const isCited = citedSet.has(r.region_id);
                      const isFilt = r.kind === "irrelevant_filtered";
                      return (
                        <div
                          key={r.region_id}
                          className={
                            "rounded-xl border-2 p-3 text-xs " +
                            (isFilt
                              ? "border-dashed border-rose-300 bg-rose-50/40 opacity-75"
                              : isCited
                                ? "border-emerald-600 bg-emerald-50/70"
                                : "border-slate-200 bg-slate-50")
                          }
                        >
                          <div className="flex items-center justify-between font-bold">
                            <span>{r.label}</span>
                            <span className="font-mono text-[10px]">
                              {isCited ? "✓ CITED BY TILE 4" : r.kind}
                            </span>
                          </div>
                          <p className={"mt-1 " + (isFilt ? "line-through text-rose-800" : "text-slate-700")}>
                            {r.verbatim_text}
                          </p>
                        </div>
                      );
                    })}
                  </div>
                </section>

                <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3 lg:col-span-6">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-emerald-700">
                      TILE 4 · CLICK-TO-CITE ACCOUNTABILITY CLAIMS
                    </span>
                    <span className="rounded-full bg-emerald-100 px-2 py-0.5 font-bold text-emerald-900">
                      analyst_review_required = true
                    </span>
                  </div>
                  <div className="space-y-2.5">
                    {provQ.data.tile_4_generated_artifacts.items.map((claim) => (
                      <button
                        key={claim.item_id}
                        type="button"
                        onClick={() => setActiveClaimId(claim.item_id)}
                        className={
                          "w-full rounded-xl border-2 p-3.5 text-left text-xs transition " +
                          (activeClaim?.item_id === claim.item_id
                            ? "border-emerald-600 bg-emerald-50/60"
                            : "border-slate-200 bg-slate-50/40 hover:border-indigo-300")
                        }
                      >
                        <div className="font-bold text-indigo-700 uppercase text-[11px]">{claim.category}</div>
                        <div className="mt-0.5 text-sm font-bold text-slate-900">{claim.title}</div>
                        <p className="mt-1 text-slate-700">{claim.detail}</p>
                        <div className="mt-1.5 font-mono text-[11px] text-emerald-800">
                          ✓ {claim.verification_note}
                        </div>
                      </button>
                    ))}
                  </div>
                </section>
              </div>

              {/* Tile 3 BAML + Live british_isles_politics.duckdb Stats */}
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
                <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-2 lg:col-span-6">
                  <span className="font-mono text-xs font-bold text-indigo-700">
                    TILE 3 · TYPED BAML DOSSIER SCHEMA ({provQ.data.tile_3_baml_schema.function})
                  </span>
                  <pre className="max-h-60 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-emerald-300">
                    {JSON.stringify(provQ.data.tile_3_baml_schema.validated_json, null, 2)}
                  </pre>
                </section>

                <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3 lg:col-span-6">
                  <span className="font-mono text-xs font-bold text-emerald-700">
                    LIVE `british_isles_politics.duckdb` (ZONE A PUBLIC OSINT)
                  </span>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    {Object.entries(politicsQ.data?.counts ?? {}).map(([tbl, cnt]) => (
                      <div key={tbl} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                        <div className="font-mono text-[10px] text-slate-600 truncate">{tbl}</div>
                        <div className="text-lg font-bold text-slate-900">{cnt}</div>
                      </div>
                    ))}
                  </div>
                  <div className="text-xs text-slate-600">
                    Read-only <code>../leabharlann/gemini_deep_research/politics/</code>:{" "}
                    <strong>{politicsQ.data?.leabharlann_politics_files ?? 0}</strong> research files.
                  </div>
                </section>
              </div>
            </>
          ) : null}
        </div>
      ) : (
        <div className="space-y-5">
          {vaultQ.isError ? (
            <div className="rounded-xl border border-rose-300 bg-rose-50 p-4 text-xs font-semibold text-rose-900">
              Zone B Vault Blocked: {(vaultQ.error as Error).message} (Expected in PUBLIC_READONLY_MODE on OCI).
            </div>
          ) : (
            <>
              <div className="rounded-2xl border border-rose-200 bg-white p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-base font-bold text-slate-900">
                    Local Air-Gapped Vault (`cianchosaint_road_lakehouse.duckdb` · {vaultRowTotal.toLocaleString()} live rows)
                  </h3>
                  <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-bold text-rose-900">
                    DO NOT SYNC TO S3 / OCI / MOTHERDUCK
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 text-xs">
                  {Object.entries(vaultQ.data?.table_counts ?? {}).map(([tbl, cnt]) => (
                    <div key={tbl} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                      <div className="font-mono text-[10px] text-slate-600 truncate">{tbl.replace("road_safety.", "")}</div>
                      <div className="text-lg font-bold text-slate-900">{cnt.toLocaleString()}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
                <h3 className="text-sm font-bold text-slate-900">
                  Statutory Investigation Chain Classifier (IE / NI / EN_WL)
                </h3>
                <div className="flex flex-wrap gap-2">
                  <select
                    value={offenceJur}
                    onChange={(e) => setOffenceJur(e.target.value)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                  >
                    <option value="IE">Republic of Ireland (IE)</option>
                    <option value="NI">Northern Ireland (NI)</option>
                    <option value="EN_WL">England &amp; Wales (EN_WL)</option>
                  </select>
                  <input
                    value={offenceText}
                    onChange={(e) => setOffenceText(e.target.value)}
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => classifyMut.mutate()}
                    className="rounded-lg bg-rose-700 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-800"
                  >
                    Classify Statute
                  </button>
                </div>
                {classifyMut.data ? (
                  <pre className="overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-emerald-300">
                    {JSON.stringify(classifyMut.data, null, 2)}
                  </pre>
                ) : null}
              </div>
            </>
          )}
        </div>
      )}

      {/* Zone A Geospatial Road-Risk Readiness Card (Sprints 1–3) */}
      <section className="rounded-2xl border border-cyan-200 bg-white p-5 shadow-xs space-y-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <span className="rounded-full bg-cyan-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-cyan-900">
              Zone A · Geospatial Road-Risk Readiness · H3_HEXAGON Only
            </span>
            <h3 className="text-lg font-bold text-slate-900">
              Open-Data Licence Quarantine &amp; Local Reasoner Status
            </h3>
            <p className="text-xs text-slate-600">
              Native metre-CRS derivatives (<code>EPSG:2157</code> / <code>29903</code> / <code>27700</code>) → H3 Res 6–10 ·
              5-factor zero-PII scoring · Air-gapped offline map canvas verified (0 CartoCDN fetches).
            </p>
          </div>
          <a
            href="/cianchosaint-workbench?tab=ulster_map"
            className="rounded-lg bg-cyan-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-cyan-800"
          >
            Open H3 Road-Risk Map &amp; HITL →
          </a>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 space-y-1">
            <div className="font-bold text-emerald-900">25 Approved Open Feeds</div>
            <p className="text-[11px] text-emerald-800">
              GSI, Tailte Éireann, TII, Met Éireann (CC BY 4.0) · OSNI, PSNI/NISRA, OS, EA, DfT (OGL v3.0) · Copernicus GLO-30.
            </p>
          </div>
          <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-3 space-y-1">
            <div className="font-bold text-rose-900">5 Quarantined / Blocked NC Feeds</div>
            <p className="text-[11px] text-rose-800 font-mono">
              FABDEM · OSNI 2010 LiDAR · OPW floodinfo.ie · Tailte MapGenie · EPA DTM contours (verify_pending)
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-1">
            <div className="font-bold text-slate-900">Local VLM / Reasoner Registry</div>
            <p className="text-[11px] text-slate-700">
              Active Zone B: <code>gemma-4-26b-a4b</code> / <code>e4b</code> (:8888) ·
              Opt-in local: <code>qwen3.6-35b-a3b</code> (:8889, <code>available=false</code>)
            </p>
          </div>
        </div>
      </section>

      {/* HMGCC Co-Creation Counterfeit Phone Hardware Anomaly Deep Research Case Study (Zone A ENG/UK + Cross-Border) */}
      {zone === "zone_a_public" && hmgccQ.data ? (
        <section className="rounded-2xl border border-amber-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="space-y-1">
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-amber-900">
                Zone A · England / UK HMGCC Co-Creation Case Study · Google Docs Deep Research → DuckLake
              </span>
              <h3 className="text-lg font-bold text-slate-900">{hmgccQ.data.title}</h3>
              <p className="text-xs text-slate-600">{hmgccQ.data.source_pipeline}</p>
            </div>
            <div className="rounded-lg bg-slate-50 border border-slate-200 px-3 py-2 text-[11px] font-mono text-slate-700">
              {hmgccQ.data.lakehouse_links.research_docs} docs · {hmgccQ.data.lakehouse_links.citations} citations · {hmgccQ.data.lakehouse_links.graph_edges} graph edges
            </div>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            {hmgccQ.data.modalities.map((m) => (
              <div key={m.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 space-y-1.5">
                <div className="font-bold text-slate-900">{m.name}</div>
                <p className="text-[11px] text-slate-600">{m.signal}</p>
                <div className="pt-1 font-mono text-[10px] font-semibold text-indigo-700">{m.model}</div>
              </div>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
