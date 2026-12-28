/**
 * Dual-projection electoral cartography canvas:
 *   1. Official OGL v3.0 Boundary Choropleth (MapLibre GL v6 + simplified ONS/OSNI GeoJSON)
 *   2. Equal-Seat Cartogram (SVG — 85 Liverpool seat tiles / 90 NI MLA tiles / 462 council blocks)
 *
 * Strictly uses `--cf-*` design tokens for seamless light/dark contrast.
 */
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import * as React from "react";

import type {
  LiverpoolWard,
  NiConstituency,
  NiCouncil,
  SimulatedUnitResult,
} from "../../../worker/elections-engine";

export type MapLayerMode = "winner" | "margin" | "turnout" | "deprivation" | "flips";
export type ProjectionMode = "choropleth" | "cartogram";

interface ElectoralCartographyCanvasProps {
  contestId: "liverpool_2027" | "ni_2027_assembly" | "ni_2027_councils";
  geoUrl: string;
  center: [number, number];
  zoom: number;
  partyColors: Record<string, string>;
  projection: ProjectionMode;
  layerMode: MapLayerMode;
  selectedUnitId: string | null;
  onSelectUnit: (unitId: string) => void;
  wards?: LiverpoolWard[];
  constituencies?: NiConstituency[];
  councils?: NiCouncil[];
  simulatedByUnit?: Map<string, SimulatedUnitResult>;
}

function interpolateHex(t: number, lo: [number, number, number], hi: [number, number, number]): string {
  const c = Math.max(0, Math.min(1, t));
  const r = Math.round(lo[0] + (hi[0] - lo[0]) * c);
  const g = Math.round(lo[1] + (hi[1] - lo[1]) * c);
  const b = Math.round(lo[2] + (hi[2] - lo[2]) * c);
  return `rgb(${r},${g},${b})`;
}

export function ElectoralCartographyCanvas({
  contestId,
  geoUrl,
  center,
  zoom,
  partyColors,
  projection,
  layerMode,
  selectedUnitId,
  onSelectUnit,
  wards = [],
  constituencies = [],
  councils = [],
  simulatedByUnit,
}: ElectoralCartographyCanvasProps): React.ReactElement {
  const containerRef = React.useRef<HTMLDivElement | null>(null);
  const mapRef = React.useRef<maplibregl.Map | null>(null);
  const [mapReady, setMapReady] = React.useState(false);
  const [mapError, setMapError] = React.useState<string | null>(null);
  const [mapUnlocked, setMapUnlocked] = React.useState(false);
  const [isTouchDevice, setIsTouchDevice] = React.useState(false);
  const [rawGeo, setRawGeo] = React.useState<GeoJSON.FeatureCollection | null>(null);
  const latestGeoRef = React.useRef<GeoJSON.FeatureCollection>({ type: "FeatureCollection", features: [] });
  const [hoverInfo, setHoverInfo] = React.useState<{ title: string; detail: string } | null>(null);

  React.useEffect(() => {
    if (typeof window !== "undefined" && window.matchMedia) {
      setIsTouchDevice(window.matchMedia("(pointer: coarse)").matches);
    }
  }, []);

  const effectiveProjection: ProjectionMode = mapError ? "cartogram" : projection;

  React.useEffect(() => {
    let cancelled = false;
    fetch(geoUrl, { headers: { Accept: "application/geo+json, application/json" } })
      .then((r) => {
        if (!r.ok) return null;
        const ct = r.headers.get("content-type") ?? "";
        if (ct.includes("text/html")) return null;
        return r.json() as Promise<GeoJSON.FeatureCollection>;
      })
      .then((fc: GeoJSON.FeatureCollection | null) => {
        if (!cancelled && fc && Array.isArray(fc.features)) setRawGeo(fc);
      })
      .catch(() => {
        if (!cancelled) setRawGeo(null);
      });
    return () => {
      cancelled = true;
    };
  }, [geoUrl]);

  const enrichedGeo = React.useMemo<GeoJSON.FeatureCollection>(() => {
    if (!rawGeo) return { type: "FeatureCollection", features: [] };
    const wardMap = new Map(wards.map((w) => [w.ward_code, w]));
    const constMap = new Map(constituencies.map((c) => [c.constituency_code, c]));
    const councilMap = new Map(councils.map((c) => [c.lgd_code, c]));

    const features = rawGeo.features.map((f) => {
      const p = (f.properties ?? {}) as Record<string, unknown>;
      const unitId = String(p.ward_code ?? p.constituency_code ?? p.lgd_code ?? "");
      const sim = simulatedByUnit?.get(unitId);

      let winner = "Other";
      let margin = 10;
      let turnout = 30;
      let dep = 5;
      let name = String(p.ward_name ?? p.constituency_name ?? p.council_name ?? unitId);
      let seats = 1;
      let flipped = false;

      if (contestId === "liverpool_2027") {
        const w = wardMap.get(unitId);
        if (w) {
          winner = sim?.projected_winner ?? w.winner_2023_party;
          margin = sim?.margin_pct ?? w.labour_lib_dem_margin_pct;
          turnout = w.turnout_2023_pct;
          // Normalize IMD decile (1 = most deprived -> high value 10)
          dep = 11 - w.imd_decile;
          name = w.ward_name;
          seats = w.seats;
          flipped = Boolean(sim?.flipped);
        }
      } else if (contestId === "ni_2027_assembly") {
        const c = constMap.get(unitId);
        if (c) {
          winner = sim?.projected_winner ?? c.lead_party;
          margin = sim?.margin_pct ?? 6;
          turnout = c.turnout_pct_2022;
          // Normalize NIMDM quintile (1 = most deprived -> high value 10)
          dep = (6 - c.nimdm_quintile) * 2;
          name = c.constituency_name;
          seats = 5;
          flipped = Boolean(sim?.flipped);
        }
      } else {
        const lgd = councilMap.get(unitId);
        if (lgd) {
          winner = lgd.lead_party;
          const sorted = Object.values(lgd.party_seats_2023).sort((a, b) => b - a);
          const first = sorted[0] ?? 0;
          const second = sorted[1] ?? 0;
          margin = sorted.length >= 2 ? ((first - second) / lgd.total_seats) * 100 : 15;
          turnout = 55;
          dep = 5;
          name = lgd.council_name;
          seats = lgd.total_seats;
        }
      }

      const baseColor = partyColors[winner] ?? "#64748b";
      let fillColor = baseColor;
      if (layerMode === "margin") {
        fillColor = interpolateHex(Math.min(1, margin / 35), [245, 158, 11], [15, 118, 110]);
      } else if (layerMode === "turnout") {
        const lo = contestId === "liverpool_2027" ? 18 : 56;
        const hi = contestId === "liverpool_2027" ? 46 : 72;
        fillColor = interpolateHex((turnout - lo) / (hi - lo), [203, 213, 225], [14, 116, 144]);
      } else if (layerMode === "deprivation") {
        fillColor = interpolateHex((dep - 1) / 9, [16, 185, 129], [185, 28, 28]);
      } else if (layerMode === "flips") {
        fillColor = flipped ? "#d97706" : "#64748b";
      }

      return {
        ...f,
        properties: {
          ...p,
          unit_id: unitId,
          unit_name: name,
          seats,
          winner,
          margin: Math.round(margin * 10) / 10,
          turnout: Math.round(turnout * 10) / 10,
          dep,
          flipped,
          fill_color: fillColor,
          is_selected: unitId === selectedUnitId,
        },
      };
    });
    return { type: "FeatureCollection", features };
  }, [rawGeo, wards, constituencies, councils, contestId, layerMode, partyColors, selectedUnitId, simulatedByUnit]);

  React.useEffect(() => {
    latestGeoRef.current = enrichedGeo;
  }, [enrichedGeo]);

  React.useEffect(() => {
    if (effectiveProjection !== "choropleth" || !containerRef.current) return;
    const container = containerRef.current;
    const isDark = document.documentElement.classList.contains("dark");
    let map: maplibregl.Map | null = null;
    try {
      map = new maplibregl.Map({
        container,
        style: {
          version: 8,
          sources: {},
          layers: [
            {
              id: "canvas-bg",
              type: "background",
              paint: { "background-color": isDark ? "#0d1b24" : "#ece7dc" },
            },
          ],
        },
        center,
        zoom,
        pixelRatio: typeof window !== "undefined" ? Math.min(window.devicePixelRatio || 1, 2) : 1,
        cooperativeGestures: isTouchDevice && !mapUnlocked,
        attributionControl: false,
      });
      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    } catch (err) {
      setMapError(err instanceof Error ? err.message : "WebGL unavailable");
      return;
    }
    const activeMap = map;
    mapRef.current = activeMap;
    setMapReady(false);

    activeMap.on("error", (ev) => {
      const msg = ev?.error instanceof Error ? ev.error.message : String(ev?.error ?? "Map error");
      if (msg.toLowerCase().includes("webgl")) {
        setMapError(msg);
      }
    });

    const resizeObs =
      typeof ResizeObserver !== "undefined"
        ? new ResizeObserver(() => {
            activeMap.resize();
          })
        : null;
    resizeObs?.observe(container);

    activeMap.on("load", () => {
      activeMap.resize();
      activeMap.addSource("units", {
        type: "geojson",
        data: latestGeoRef.current,
      });
      activeMap.addLayer({
        id: "units-fill",
        type: "fill",
        source: "units",
        paint: {
          "fill-color": ["coalesce", ["get", "fill_color"], "#64748b"],
          "fill-opacity": ["case", ["get", "is_selected"], 0.92, ["get", "flipped"], 0.9, 0.78],
        },
      });
      activeMap.addLayer({
        id: "units-outline",
        type: "line",
        source: "units",
        paint: {
          "line-color": ["case", ["get", "is_selected"], "#f59e0b", isDark ? "#0f172a" : "#f7f4ee"],
          "line-width": ["case", ["get", "is_selected"], 2.8, 1.1],
        },
      });
      activeMap.on("click", "units-fill", (e) => {
        const uid = e.features?.[0]?.properties?.unit_id;
        if (uid) onSelectUnit(String(uid));
      });
      activeMap.on("mousemove", "units-fill", (e) => {
        const pr = e.features?.[0]?.properties;
        if (pr) {
          activeMap.getCanvas().style.cursor = "pointer";
          setHoverInfo({
            title: `${String(pr.unit_name)} (${String(pr.seats)} seat${Number(pr.seats) === 1 ? "" : "s"})`,
            detail: `${String(pr.winner)} · Margin ${String(pr.margin)}% · Turnout ${String(pr.turnout)}%${pr.flipped ? " · FLIP" : ""}`,
          });
        }
      });
      activeMap.on("mouseleave", "units-fill", () => {
        activeMap.getCanvas().style.cursor = "";
        setHoverInfo(null);
      });
      setMapReady(true);
    });

    return () => {
      resizeObs?.disconnect();
      activeMap.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, [effectiveProjection, contestId, isTouchDevice, mapUnlocked]);

  React.useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const src = map.getSource("units") as maplibregl.GeoJSONSource | undefined;
    if (src) src.setData(enrichedGeo);
  }, [enrichedGeo, mapReady]);

  React.useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady || !rawGeo || rawGeo.features.length === 0) return;
    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    const scan = (coords: unknown) => {
      if (!Array.isArray(coords)) return;
      if (typeof coords[0] === "number" && typeof coords[1] === "number") {
        if (coords[0] < minX) minX = coords[0];
        if (coords[0] > maxX) maxX = coords[0];
        if (coords[1] < minY) minY = coords[1];
        if (coords[1] > maxY) maxY = coords[1];
        return;
      }
      for (const c of coords) scan(c);
    };
    for (const f of rawGeo.features) {
      if (f.geometry && "coordinates" in f.geometry) scan(f.geometry.coordinates);
    }
    map.resize();
    if (Number.isFinite(minX) && Number.isFinite(minY) && maxX > minX && maxY > minY) {
      map.fitBounds(
        [
          [minX, minY],
          [maxX, maxY],
        ],
        { padding: 28, duration: 0 },
      );
    }
  }, [rawGeo, mapReady, contestId]);

  if (effectiveProjection === "cartogram") {
    return (
      <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4">
        {mapError ? (
          <p className="mb-2 rounded-md border border-[var(--cf-gold)]/40 bg-[var(--cf-surface-2)] px-2.5 py-1.5 text-[11px] text-[var(--cf-text-muted)]">
            Showing equal-seat SVG cartogram because WebGL boundary map could not initialize in this browser.
          </p>
        ) : null}
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--cf-text-muted)]">
          <span className="font-semibold text-[var(--cf-text)]">
            Equal-Seat Cartogram ·{" "}
            {contestId === "liverpool_2027"
              ? "85 Liverpool Council Seats (64 Wards)"
              : contestId === "ni_2027_assembly"
                ? "90 NI Assembly MLAs (18 × 5-seat Pods)"
                : "462 NI Council Seats (11 LGDs / 80 DEAs)"}
          </span>
          <span>Each tile = 1 seat (eliminates rural area distortion)</span>
        </div>

        {contestId === "liverpool_2027" ? (
          <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4 md:grid-cols-6">
            {wards.map((w) => {
              const sim = simulatedByUnit?.get(w.ward_code);
              const winner = sim?.projected_winner ?? w.winner_2023_party;
              const isSelected = selectedUnitId === w.ward_code;
              const flipped = Boolean(sim?.flipped);
              const bg = partyColors[winner] ?? "#64748b";
              return (
                <button
                  key={w.ward_code}
                  type="button"
                  onClick={() => onSelectUnit(w.ward_code)}
                  className={`rounded-lg border p-1.5 text-left transition ${
                    isSelected
                      ? "border-[var(--cf-gold)] ring-2 ring-[var(--cf-gold)]/50"
                      : "border-[var(--cf-border)] hover:border-[var(--cf-accent)]"
                  } bg-[var(--cf-surface-2)]`}
                >
                  <div className="truncate text-[10px] font-semibold text-[var(--cf-text)]" title={w.ward_name}>
                    {w.ward_name}
                  </div>
                  <div className="mt-1 flex items-center gap-1">
                    {Array.from({ length: w.seats }).map((_, i) => (
                      <span
                        key={`${w.ward_code}-${i}`}
                        className="h-3.5 w-3.5 rounded-sm border border-white/40"
                        style={{ backgroundColor: bg }}
                        title={`${winner}${flipped ? " (FLIP)" : ""}`}
                      />
                    ))}
                    {flipped ? <span className="ml-auto text-[9px] font-bold text-[var(--cf-gold)]">FLIP</span> : null}
                  </div>
                </button>
              );
            })}
          </div>
        ) : contestId === "ni_2027_assembly" ? (
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 md:grid-cols-3">
            {constituencies.map((c) => {
              const sim = simulatedByUnit?.get(c.constituency_code);
              const seatMap = sim?.projected_seats ?? c.baseline_seats_2022;
              const expanded: string[] = [];
              for (const [party, count] of Object.entries(seatMap).sort((a, b) => b[1] - a[1])) {
                for (let i = 0; i < count; i += 1) expanded.push(party);
              }
              const isSelected = selectedUnitId === c.constituency_code;
              return (
                <button
                  key={c.constituency_code}
                  type="button"
                  onClick={() => onSelectUnit(c.constituency_code)}
                  className={`rounded-lg border p-2 text-left transition ${
                    isSelected
                      ? "border-[var(--cf-gold)] ring-2 ring-[var(--cf-gold)]/50"
                      : "border-[var(--cf-border)] hover:border-[var(--cf-accent)]"
                  } bg-[var(--cf-surface-2)]`}
                >
                  <div className="flex items-center justify-between gap-2 text-[11px] font-semibold text-[var(--cf-text)]">
                    <span className="truncate">{c.constituency_name}</span>
                    {sim?.flipped ? <span className="text-[9px] font-bold text-[var(--cf-gold)]">Δ</span> : null}
                  </div>
                  <div className="mt-1.5 flex items-center gap-1">
                    {expanded.slice(0, 5).map((party, i) => (
                      <span
                        key={`${c.constituency_code}-${i}`}
                        className="flex h-6 flex-1 items-center justify-center rounded text-[9px] font-bold text-white"
                        style={{ backgroundColor: partyColors[party] ?? "#64748b" }}
                        title={`${c.constituency_name}: ${party}`}
                      >
                        {party.slice(0, 3)}
                      </span>
                    ))}
                  </div>
                </button>
              );
            })}
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {councils.map((lgd) => (
              <button
                key={lgd.lgd_code}
                type="button"
                onClick={() => onSelectUnit(lgd.lgd_code)}
                className={`rounded-lg border p-2.5 text-left transition bg-[var(--cf-surface-2)] ${
                  selectedUnitId === lgd.lgd_code ? "border-[var(--cf-gold)] ring-2 ring-[var(--cf-gold)]/50" : "border-[var(--cf-border)]"
                }`}
              >
                <div className="flex items-center justify-between text-xs font-semibold text-[var(--cf-text)]">
                  <span className="truncate">{lgd.council_name}</span>
                  <span className="text-[10px] text-[var(--cf-text-muted)]">{lgd.total_seats} seats</span>
                </div>
                <div className="mt-1.5 flex h-3 w-full overflow-hidden rounded-full border border-[var(--cf-border)]">
                  {Object.entries(lgd.party_seats_2023)
                    .sort((a, b) => b[1] - a[1])
                    .map(([party, s]) => (
                      <span
                        key={`${lgd.lgd_code}-${party}`}
                        style={{
                          width: `${(s / lgd.total_seats) * 100}%`,
                          backgroundColor: partyColors[party] ?? "#64748b",
                        }}
                        title={`${party}: ${s}`}
                      />
                    ))}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="relative overflow-hidden rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface-2)]">
      <div ref={containerRef} className="h-[300px] w-full sm:h-[430px]" />
      <div className="pointer-events-none absolute top-3 left-3 max-w-[65%] truncate rounded-full border border-[var(--cf-border)] bg-[var(--cf-surface)]/92 px-2.5 py-1 text-[10px] font-semibold text-[var(--cf-text)] shadow-sm">
        OGL v3.0 · {rawGeo ? `${rawGeo.features.length} boundaries` : "Loading…"}
      </div>
      {isTouchDevice ? (
        <button
          type="button"
          onClick={() => setMapUnlocked((v) => !v)}
          className={`absolute bottom-3 right-3 rounded-full border px-3 py-1.5 text-[11px] font-semibold shadow-sm transition ${
            mapUnlocked
              ? "border-[var(--cf-gold)] bg-[var(--cf-gold)] text-white"
              : "border-[var(--cf-border)] bg-[var(--cf-surface)]/95 text-[var(--cf-text)]"
          }`}
        >
          {mapUnlocked ? "Lock Map (Scroll Page)" : "Unlock Pan / Zoom"}
        </button>
      ) : null}
      {hoverInfo ? (
        <div className="pointer-events-none absolute bottom-3 left-3 rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)]/95 px-3 py-1.5 text-xs shadow-md">
          <div className="font-semibold text-[var(--cf-text)]">{hoverInfo.title}</div>
          <div className="text-[11px] text-[var(--cf-text-muted)]">{hoverInfo.detail}</div>
        </div>
      ) : null}
    </div>
  );
}
