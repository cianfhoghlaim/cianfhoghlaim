import { useMutation, useQuery } from "@tanstack/react-query";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import * as React from "react";

import { getApiBaseUrl } from "../../copilot/agui-bridge";

interface ElectionAtlasBundle {
  ok: boolean;
  contest: {
    contest_id: string;
    title: string;
    electoral_system: string;
    seats_total: number;
    majority_threshold: number;
    secondary_note: string;
    center: [number, number];
    zoom: number;
    parties: string[];
  };
  contests: Array<{ contest_id: string; title: string; electoral_system: string; seats_total: number }>;
  party_colors: Record<string, string>;
  baseline_seat_totals: Record<string, number>;
  statistical_unit_crosswalk: Array<Record<string, string>>;
  ni_local_councils: Array<{ council_id: string; name: string; total_seats: number; deas: number; baseline_2023: Record<string, number> }>;
  geojson: { units: GeoJSON.FeatureCollection };
}

interface SimulationResult {
  ok: boolean;
  contest_id: string;
  electoral_system: string;
  seats_total: number;
  majority_threshold: number;
  baseline_seat_totals: Record<string, number>;
  projected_seat_totals: Record<string, number>;
  seat_deltas: Record<string, number>;
  largest_party: string;
  overall_majority_achieved: boolean;
  flipped_unit_count: number;
  flipped_units: Array<{ unit_id: string; name: string; projected_lead: string; seat_changes: Record<string, number> }>;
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

interface Elections2027GeospatialAtlasProps {
  /** Optional local/ZTNA raster tile URL template (e.g. Martin/PMTiles). When unset, renders offline dark canvas with zero external requests. */
  basemapTileUrl?: string;
}

const DEFAULT_ELECTION_TILE_URL =
  typeof import.meta !== "undefined" && import.meta.env?.VITE_CIANCHOSAINT_MAP_TILE_URL
    ? String(import.meta.env.VITE_CIANCHOSAINT_MAP_TILE_URL).trim()
    : "";

function buildElectionMapStyle(tileUrl: string): maplibregl.StyleSpecification {
  if (tileUrl) {
    return {
      version: 8,
      sources: {
        local_basemap: {
          type: "raster",
          tiles: [tileUrl],
          tileSize: 256,
          attribution: "Local/Offline Basemap · NISRA / ONS / CSO Public OSINT",
        },
      },
      layers: [
        { id: "offline-dark-bg", type: "background", paint: { "background-color": "#020617" } },
        { id: "base", type: "raster", source: "local_basemap" },
      ],
    };
  }
  return {
    version: 8,
    sources: {},
    layers: [{ id: "offline-dark-bg", type: "background", paint: { "background-color": "#020617" } }],
  };
}

export function Elections2027GeospatialAtlas({
  basemapTileUrl = DEFAULT_ELECTION_TILE_URL,
}: Elections2027GeospatialAtlasProps = {}): React.ReactElement {
  const [contestId, setContestId] = React.useState("ni_2027");
  const [metricLayer, setMetricLayer] = React.useState<"winner" | "deprivation" | "vulnerability">("winner");
  const [swings, setSwings] = React.useState<Record<string, number>>({});
  const [transferStrength, setTransferStrength] = React.useState(1.0);
  const [weightByDeprivation, setWeightByDeprivation] = React.useState(false);
  const [selectedUnit, setSelectedUnit] = React.useState<Record<string, unknown> | null>(null);
  const [simResult, setSimResult] = React.useState<SimulationResult | null>(null);
  const [showAttribution, setShowAttribution] = React.useState(false);

  const mapContainerRef = React.useRef<HTMLDivElement | null>(null);
  const mapRef = React.useRef<maplibregl.Map | null>(null);

  const atlasQ = useQuery<ElectionAtlasBundle>({
    queryKey: ["cianchosaint", "elections-atlas", contestId],
    queryFn: () => apiJson<ElectionAtlasBundle>(`/api/sruth/cianchosaint/elections-atlas?contest=${encodeURIComponent(contestId)}`),
  });

  const simMut = useMutation({
    mutationFn: () =>
      apiJson<SimulationResult>("/api/sruth/cianchosaint/elections-simulate", {
        method: "POST",
        body: JSON.stringify({
          contest_id: contestId,
          party_swings: swings,
          transfer_strength: transferStrength,
          weight_by_deprivation: weightByDeprivation,
        }),
      }),
    onSuccess: (data) => setSimResult(data),
  });

  React.useEffect(() => {
    setSwings({});
    setSimResult(null);
    setSelectedUnit(null);
  }, [contestId]);

  React.useEffect(() => {
    if (!mapContainerRef.current) return;
    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      style: buildElectionMapStyle(basemapTileUrl),
      center: [-6.75, 54.62],
      zoom: 7.4,
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;

    map.on("load", () => {
      const empty: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };
      map.addSource("election_units", { type: "geojson", data: empty });
      map.addLayer({
        id: "units-fill",
        type: "fill",
        source: "election_units",
        paint: { "fill-color": ["coalesce", ["get", "lead_color"], "#64748b"], "fill-opacity": 0.42 },
      });
      map.addLayer({
        id: "units-outline",
        type: "line",
        source: "election_units",
        paint: { "line-color": "#e2e8f0", "line-width": 1.6 },
      });
      map.on("click", "units-fill", (e: maplibregl.MapLayerMouseEvent) => {
        const f = e.features?.[0];
        if (f?.properties) setSelectedUnit(f.properties);
      });
      map.on("mouseenter", "units-fill", () => {
        map.getCanvas().style.cursor = "pointer";
      });
      map.on("mouseleave", "units-fill", () => {
        map.getCanvas().style.cursor = "";
      });
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  React.useEffect(() => {
    const map = mapRef.current;
    const data = atlasQ.data;
    if (!map || !data || !map.isStyleLoaded()) return;

    (map.getSource("election_units") as maplibregl.GeoJSONSource | undefined)?.setData(data.geojson.units);
    map.flyTo({ center: data.contest.center, zoom: data.contest.zoom, duration: 750 });
  }, [atlasQ.data]);

  React.useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded() || !map.getLayer("units-fill")) return;
    if (metricLayer === "deprivation") {
      map.setPaintProperty("units-fill", "fill-color", [
        "interpolate",
        ["linear"],
        ["get", "deprivation_score"],
        20,
        "#10b981",
        55,
        "#f59e0b",
        85,
        "#dc2626",
      ]);
    } else if (metricLayer === "vulnerability") {
      map.setPaintProperty("units-fill", "fill-color", [
        "interpolate",
        ["linear"],
        ["get", "vulnerability_score"],
        20,
        "#334155",
        60,
        "#eab308",
        90,
        "#f43f5e",
      ]);
    } else {
      map.setPaintProperty("units-fill", "fill-color", ["coalesce", ["get", "lead_color"], "#64748b"]);
    }
  }, [metricLayer]);

  const activeTotals = simResult?.projected_seat_totals ?? atlasQ.data?.baseline_seat_totals ?? {};
  const colors = atlasQ.data?.party_colors ?? {};
  const contest = atlasQ.data?.contest;

  return (
    <div className="space-y-4">
      {/* Contest Switcher */}
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {(atlasQ.data?.contests ?? []).map((c) => {
          const active = c.contest_id === contestId;
          return (
            <button
              key={c.contest_id}
              type="button"
              onClick={() => setContestId(c.contest_id)}
              className={
                "rounded-xl border p-3 text-left text-xs transition " +
                (active
                  ? "border-cyan-400 bg-cyan-950/50 text-white ring-1 ring-cyan-400/50"
                  : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-600")
              }
            >
              <div className="font-bold">{c.title}</div>
              <div className="mt-0.5 text-[11px] text-cyan-300">
                {c.electoral_system} · {c.seats_total} Seats
              </div>
            </button>
          );
        })}
      </div>

      {/* Map + Interactive STV / FPTP Swing Simulator */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900 px-3 py-2 text-xs">
            <span className="text-slate-300">{contest?.secondary_note}</span>
            <div className="flex items-center gap-1.5">
              {(
                [
                  ["winner", "Lead Party"],
                  ["deprivation", "Census Deprivation (NIMDM/IMD/Pobal)"],
                  ["vulnerability", "Marginal Vulnerability"],
                ] as const
              ).map(([m, label]) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMetricLayer(m)}
                  className={
                    "rounded-lg px-2.5 py-1 font-semibold " +
                    (metricLayer === m ? "bg-cyan-600 text-white" : "border border-slate-700 bg-slate-800 text-slate-300")
                  }
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="relative overflow-hidden rounded-xl border border-slate-800">
            <div ref={mapContainerRef} className="h-[460px] w-full" />
            <div className="pointer-events-none absolute top-3 left-3 flex items-center gap-1.5 rounded-full border border-emerald-500/40 bg-slate-950/90 px-2.5 py-1 text-[10px] font-semibold text-emerald-300">
              <span className={basemapTileUrl ? "h-1.5 w-1.5 rounded-full bg-cyan-400" : "h-1.5 w-1.5 rounded-full bg-emerald-400"} />
              {basemapTileUrl ? "Local PMTiles/Martin Active" : "Air-Gap Offline Canvas · Zero External Tiles"}
            </div>
            <div className="absolute bottom-3 right-3 flex flex-col items-end gap-1.5">
              {showAttribution && (
                <div className="max-w-xs rounded-lg border border-slate-700/80 bg-slate-950/95 p-2.5 text-[10px] text-slate-300 space-y-1 shadow-lg">
                  <div className="font-bold text-slate-100">Open-Data Licences &amp; Attribution</div>
                  <div><strong>ROI:</strong> CSO, Tailte Éireann &amp; Pobal (CC BY 4.0)</div>
                  <div><strong>NI / ENG:</strong> EONI, NISRA, ONS, LGBCE &amp; MHCLG IMD 2025 (OGL v3.0)</div>
                  <div><strong>Basemap:</strong> Zero external tile egress when offline</div>
                </div>
              )}
              <button
                type="button"
                onClick={() => setShowAttribution((v) => !v)}
                className="rounded-lg border border-slate-700/80 bg-slate-950/90 px-2.5 py-1 text-[10px] font-semibold text-slate-300 hover:border-cyan-500 hover:text-white"
              >
                {showAttribution ? "Hide Attribution ×" : "Data Attribution"}
              </button>
            </div>
          </div>

          {selectedUnit && (
            <div className="rounded-xl border border-cyan-800/60 bg-slate-900 p-3.5 text-xs text-slate-200 space-y-1.5">
              <div className="flex items-center justify-between">
                <strong className="text-sm text-white">{String(selectedUnit.name)}</strong>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-cyan-300">
                  {String(selectedUnit.seats)} Seats · Lead: {String(selectedUnit.lead_party)}
                </span>
              </div>
              <div className="text-slate-300">{String(selectedUnit.note)}</div>
              <div className="text-slate-400">
                Deprivation Index: <strong>{String(selectedUnit.deprivation_score)}</strong> · Turnout:{" "}
                <strong>{String(selectedUnit.turnout_pct)}%</strong> · Vulnerability:{" "}
                <strong>{String(selectedUnit.vulnerability_score)}/100</strong>
              </div>
            </div>
          )}
        </div>

        {/* Interactive STV / FPTP Seat Simulator */}
        <aside className="lg:col-span-4 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-cyan-300">
              {contest?.electoral_system === "PR_STV" ? "PR-STV Droop Quota & Transfer Simulator" : "FPTP Demographic Swing Simulator"}
            </h3>
            <span className="text-[11px] text-slate-400">Maj: {contest?.majority_threshold}</span>
          </div>

          {/* Seat Totals Bar */}
          <div className="space-y-1.5 rounded-lg border border-slate-800 bg-slate-950 p-2.5">
            {Object.entries(activeTotals)
              .sort((a, b) => b[1] - a[1])
              .map(([party, seats]) => {
                const delta = simResult?.seat_deltas?.[party] ?? 0;
                const pct = Math.min(100, (seats / Math.max(1, contest?.seats_total ?? 1)) * 100);
                return (
                  <div key={party} className="space-y-0.5">
                    <div className="flex justify-between text-[11px]">
                      <span className="font-semibold text-white">{party}</span>
                      <span>
                        <strong>{seats}</strong>
                        {delta !== 0 && (
                          <span className={delta > 0 ? "ml-1 text-emerald-400" : "ml-1 text-rose-400"}>
                            ({delta > 0 ? `+${delta}` : delta})
                          </span>
                        )}
                      </span>
                    </div>
                    <div className="h-2 w-full rounded bg-slate-800 overflow-hidden">
                      <div className="h-full" style={{ width: `${pct}%`, backgroundColor: colors[party] ?? "#64748b" }} />
                    </div>
                  </div>
                );
              })}
          </div>

          {/* Party Swing Sliders */}
          <div className="space-y-2">
            {(contest?.parties ?? []).slice(0, 6).map((p) => (
              <label key={p} className="flex items-center justify-between gap-2 text-[11px]">
                <span className="w-16 font-semibold text-slate-200">{p}</span>
                <input
                  type="range"
                  min={-15}
                  max={15}
                  step={0.5}
                  value={swings[p] ?? 0}
                  onChange={(e) => setSwings((prev) => ({ ...prev, [p]: Number(e.target.value) }))}
                  className="flex-1"
                />
                <span className="w-12 text-right font-mono text-cyan-300">
                  {(swings[p] ?? 0) >= 0 ? `+${swings[p] ?? 0}%` : `${swings[p]}%`}
                </span>
              </label>
            ))}
          </div>

          {contest?.electoral_system === "PR_STV" && (
            <label className="flex items-center justify-between gap-2 text-[11px] text-amber-300">
              <span>STV Transfer Efficiency</span>
              <input
                type="range"
                min={0.5}
                max={1.4}
                step={0.1}
                value={transferStrength}
                onChange={(e) => setTransferStrength(Number(e.target.value))}
              />
              <span className="font-mono">{transferStrength.toFixed(1)}×</span>
            </label>
          )}

          <label className="flex items-center gap-2 text-[11px] text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={weightByDeprivation}
              onChange={(e) => setWeightByDeprivation(e.target.checked)}
            />
            Weight swing by Census Deprivation (IMD / NIMDM / Pobal)
          </label>

          <div className="flex gap-2">
            <button
              type="button"
              disabled={simMut.isPending}
              onClick={() => simMut.mutate()}
              className="flex-1 rounded-lg bg-cyan-600 px-3 py-1.5 font-bold text-white hover:bg-cyan-500"
            >
              {simMut.isPending ? "Simulating..." : "Run Seat Projection"}
            </button>
            <button
              type="button"
              onClick={() => { setSwings({}); setSimResult(null); }}
              className="rounded-lg border border-slate-700 px-3 py-1.5 text-slate-300 hover:text-white"
            >
              Reset
            </button>
          </div>

          {simResult && (
            <div className="rounded-lg border border-emerald-800/50 bg-emerald-950/30 p-2.5 text-[11px] text-emerald-200">
              Largest Party: <strong>{simResult.largest_party}</strong> · Majority (≥{simResult.majority_threshold}):{" "}
              <strong>{simResult.overall_majority_achieved ? "YES" : "NO (Coalition / Hung)"}</strong> ·{" "}
              Units with seat shifts: <strong>{simResult.flipped_unit_count}</strong>
            </div>
          )}
        </aside>
      </div>

      {/* Cross-Nation Statistical & Electoral Geography Crosswalk */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs">
        <h3 className="mb-2 font-bold text-white">
          British Isles Statistical &amp; Electoral Geography Crosswalk (ROI CSO vs NI NISRA/EONI vs England ONS/LGBCE)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-1.5 pr-3">Subnation</th>
                <th className="py-1.5 pr-3">Micro Census Unit</th>
                <th className="py-1.5 pr-3">Local Electoral Unit</th>
                <th className="py-1.5 pr-3">Parliamentary Unit</th>
                <th className="py-1.5">Deprivation Index</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              {(atlasQ.data?.statistical_unit_crosswalk ?? []).map((r) => (
                <tr key={r.subnation}>
                  <td className="py-1.5 pr-3 font-semibold text-white">{r.subnation}</td>
                  <td className="py-1.5 pr-3">{r.micro_census_unit}</td>
                  <td className="py-1.5 pr-3">{r.local_electoral_unit}</td>
                  <td className="py-1.5 pr-3 text-cyan-300">{r.parliamentary_unit}</td>
                  <td className="py-1.5 text-amber-300">{r.deprivation_index}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
