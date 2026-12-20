import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import * as React from "react";

export interface UlsterGeoBundle {
  ok: boolean;
  duckdb_spatial_loaded: boolean;
  active_corridor_id: string;
  active_corridor_name: string;
  buffer_m: number;
  dusk_window_only: boolean;
  corridor_match_count: number;
  corridor_matches_preview: Array<Record<string, unknown>>;
  ulster_9_counties_comparison: Array<Record<string, unknown>>;
  ni_2026_context: {
    ni_2025_fatalities: number;
    ni_2026_fatalities_ytd: number;
    conlig_case_study_log: string;
    cross_border_framework: string;
  };
  geoparquet_path: string;
  geojson: {
    admin_units: GeoJSON.FeatureCollection;
    corridors: GeoJSON.FeatureCollection;
    historic_hotspots: GeoJSON.FeatureCollection;
    corridor_sightings: GeoJSON.FeatureCollection;
    civic_defects: GeoJSON.FeatureCollection;
  };
}

export interface H3RiskCellOverlay {
  cellId: string;
  lat: number;
  lon: number;
  score: number;
  riskBand: string;
  jurisdiction: string;
}

interface UlsterGeospatialMapProps {
  bundle: UlsterGeoBundle;
  onSelectPhotoMediaId?: (mediaId: string) => void;
  /** Optional local/ZTNA raster tile URL template (e.g. Martin/PMTiles). When unset, renders offline dark canvas with zero external requests. */
  basemapTileUrl?: string;
  /** Optional H3_HEXAGON risk cells rendered as colour-coded overlays (zero PII). */
  h3RiskCells?: H3RiskCellOverlay[];
  /** Optional callback fired when a user clicks an H3 risk overlay circle. */
  onSelectH3RiskCell?: (cellId: string) => void;
}

function h3RiskToGeoJson(cells: H3RiskCellOverlay[]): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: cells.map((c) => ({
      type: "Feature",
      geometry: { type: "Point", coordinates: [c.lon, c.lat] },
      properties: {
        title: `H3 ${c.cellId}`,
        cell_id: c.cellId,
        score: c.score,
        risk_band: c.riskBand,
        jurisdiction: c.jurisdiction,
        entity_scope: "H3_HEXAGON",
      },
    })),
  };
}

const DEFAULT_BASEMAP_TILE_URL =
  typeof import.meta !== "undefined" && import.meta.env?.VITE_CIANCHOSAINT_MAP_TILE_URL
    ? String(import.meta.env.VITE_CIANCHOSAINT_MAP_TILE_URL).trim()
    : "";

function buildMapStyle(tileUrl: string): maplibregl.StyleSpecification {
  if (tileUrl) {
    return {
      version: 8,
      sources: {
        local_basemap: {
          type: "raster",
          tiles: [tileUrl],
          tileSize: 256,
          attribution: "Local/Offline Basemap",
        },
      },
      layers: [
        { id: "offline-dark-bg", type: "background", paint: { "background-color": "#020617" } },
        { id: "local-basemap-layer", type: "raster", source: "local_basemap" },
      ],
    };
  }
  return {
    version: 8,
    sources: {},
    layers: [{ id: "offline-dark-bg", type: "background", paint: { "background-color": "#020617" } }],
  };
}

const CAMERA_PRESETS = [
  { id: "ulster", label: "All Ulster (9 Counties)", center: [-6.85, 54.62] as [number, number], zoom: 7.4 },
  { id: "conlig", label: "A21 Bangor Rd · Conlig (10 Dec 2026)", center: [-5.68, 54.618] as [number, number], zoom: 12.2 },
  { id: "donegal_derry", label: "Donegal ↔ Derry (N13/N14 Border)", center: [-7.46, 54.96] as [number, number], zoom: 9.8 },
  { id: "belfast", label: "Belfast City Arterials", center: [-5.93, 54.60] as [number, number], zoom: 11.4 },
  { id: "galway", label: "Galway City · Cooke's Corner / Shantalla", center: [-9.0695, 53.2742] as [number, number], zoom: 13.4 },
] as const;

export function UlsterGeospatialMap({
  bundle,
  onSelectPhotoMediaId,
  basemapTileUrl = DEFAULT_BASEMAP_TILE_URL,
  h3RiskCells = [],
  onSelectH3RiskCell,
}: UlsterGeospatialMapProps): React.ReactElement {
  const mapContainerRef = React.useRef<HTMLDivElement | null>(null);
  const mapRef = React.useRef<maplibregl.Map | null>(null);
  const [selectedFeatureInfo, setSelectedFeatureInfo] = React.useState<Record<string, unknown> | null>(null);
  const [showAdmin, setShowAdmin] = React.useState(true);
  const [showCorridors, setShowCorridors] = React.useState(true);
  const [showHotspots, setShowHotspots] = React.useState(true);
  const [showSightings, setShowSightings] = React.useState(true);
  const [showDefects, setShowDefects] = React.useState(true);
  const [showH3Risk, setShowH3Risk] = React.useState(true);
  const [showAttribution, setShowAttribution] = React.useState(false);

  React.useEffect(() => {
    if (!mapContainerRef.current) return;

    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      style: buildMapStyle(basemapTileUrl),
      center: [-6.85, 54.62],
      zoom: 7.4,
    });

    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;

    map.on("load", () => {
      map.addSource("admin_units", { type: "geojson", data: bundle.geojson.admin_units });
      map.addSource("corridors", { type: "geojson", data: bundle.geojson.corridors });
      map.addSource("historic_hotspots", { type: "geojson", data: bundle.geojson.historic_hotspots });
      map.addSource("corridor_sightings", { type: "geojson", data: bundle.geojson.corridor_sightings });
      map.addSource("civic_defects", { type: "geojson", data: bundle.geojson.civic_defects });
      map.addSource("h3_risk_cells", { type: "geojson", data: h3RiskToGeoJson(h3RiskCells) });

      // 1. 9-County Ulster Choropleth (Fatality rate per 100k)
      map.addLayer({
        id: "admin-fill",
        type: "fill",
        source: "admin_units",
        paint: {
          "fill-color": [
            "interpolate",
            ["linear"],
            ["get", "annual_fatalities_per_100k_est"],
            2.0,
            "#0f766e",
            5.0,
            "#d97706",
            8.0,
            "#dc2626",
          ],
          "fill-opacity": 0.24,
        },
      });
      map.addLayer({
        id: "admin-outline",
        type: "line",
        source: "admin_units",
        paint: {
          "line-color": [
            "case",
            ["==", ["get", "jurisdiction"], "IE"],
            "#34d399",
            "#38bdf8",
          ],
          "line-width": 2,
          "line-dasharray": [2, 1],
        },
      });

      // 2. High-risk Corridors
      map.addLayer({
        id: "corridors-line",
        type: "line",
        source: "corridors",
        paint: {
          "line-color": [
            "case",
            ["==", ["get", "risk_tier"], "CRITICAL"],
            "#f43f5e",
            "#f59e0b",
          ],
          "line-width": 4.5,
          "line-opacity": 0.9,
        },
      });

      // 3. Archived Operator Photo Sightings
      map.addLayer({
        id: "sightings-circle",
        type: "circle",
        source: "corridor_sightings",
        paint: {
          "circle-radius": 5,
          "circle-color": [
            "case",
            ["!=", ["coalesce", ["get", "plate_text"], ""], ""],
            "#22d3ee",
            "#94a3b8",
          ],
          "circle-stroke-color": "#0f172a",
          "circle-stroke-width": 1.2,
        },
      });

      // 4. Tagged Civic Defects (Torn-Open Electricity Boxes & Damaged Railings)
      map.addLayer({
        id: "defects-circle",
        type: "circle",
        source: "civic_defects",
        paint: {
          "circle-radius": 7.5,
          "circle-color": "#eab308",
          "circle-stroke-color": "#713f12",
          "circle-stroke-width": 2,
        },
      });

      // 5. Historic Collision Hotspots (incl. 10 Dec 2026 A21 Conlig 4-Car Fatal Collision)
      map.addLayer({
        id: "hotspots-circle",
        type: "circle",
        source: "historic_hotspots",
        paint: {
          "circle-radius": [
            "case",
            ["==", ["get", "severity"], "FATAL_MULTI_VEHICLE"],
            10,
            7.5,
          ],
          "circle-color": "#ef4444",
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 2,
        },
      });

      // 6. Optional H3_HEXAGON Road-Risk Score Overlay (colour-coded by risk band)
      map.addLayer({
        id: "h3-risk-circle",
        type: "circle",
        source: "h3_risk_cells",
        paint: {
          "circle-radius": [
            "interpolate",
            ["linear"],
            ["get", "score"],
            0.0,
            6,
            0.5,
            10,
            1.0,
            15,
          ],
          "circle-color": [
            "match",
            ["get", "risk_band"],
            "CRITICAL",
            "#ef4444",
            "HIGH",
            "#f97316",
            "MODERATE",
            "#eab308",
            "#10b981",
          ],
          "circle-opacity": 0.72,
          "circle-stroke-color": "#0f172a",
          "circle-stroke-width": 1.5,
        },
      });

      for (const layerId of ["h3-risk-circle", "hotspots-circle", "defects-circle", "sightings-circle", "corridors-line", "admin-fill"]) {
        map.on("click", layerId, (e: maplibregl.MapLayerMouseEvent) => {
          const f = e.features?.[0];
          if (!f?.properties) return;
          setSelectedFeatureInfo({ layer: layerId, ...f.properties });
          if (layerId === "h3-risk-circle" && f.properties.cell_id && onSelectH3RiskCell) {
            onSelectH3RiskCell(String(f.properties.cell_id));
          }
        });
        map.on("mouseenter", layerId, () => {
          map.getCanvas().style.cursor = "pointer";
        });
        map.on("mouseleave", layerId, () => {
          map.getCanvas().style.cursor = "";
        });
      }
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Update GeoJSON sources dynamically when corridor / buffer changes
  React.useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;
    (map.getSource("admin_units") as maplibregl.GeoJSONSource | undefined)?.setData(bundle.geojson.admin_units);
    (map.getSource("corridors") as maplibregl.GeoJSONSource | undefined)?.setData(bundle.geojson.corridors);
    (map.getSource("historic_hotspots") as maplibregl.GeoJSONSource | undefined)?.setData(bundle.geojson.historic_hotspots);
    (map.getSource("corridor_sightings") as maplibregl.GeoJSONSource | undefined)?.setData(bundle.geojson.corridor_sightings);
    (map.getSource("civic_defects") as maplibregl.GeoJSONSource | undefined)?.setData(bundle.geojson.civic_defects);
  }, [bundle]);

  React.useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;
    (map.getSource("h3_risk_cells") as maplibregl.GeoJSONSource | undefined)?.setData(h3RiskToGeoJson(h3RiskCells));
  }, [h3RiskCells]);

  // Toggle layer visibility
  React.useEffect(() => {
    const map = mapRef.current;
    if (!map || !map.isStyleLoaded()) return;
    const setVis = (id: string, visible: boolean) => {
      if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
    };
    setVis("admin-fill", showAdmin);
    setVis("admin-outline", showAdmin);
    setVis("corridors-line", showCorridors);
    setVis("hotspots-circle", showHotspots);
    setVis("sightings-circle", showSightings);
    setVis("defects-circle", showDefects);
    setVis("h3-risk-circle", showH3Risk);
  }, [showAdmin, showCorridors, showHotspots, showSightings, showDefects, showH3Risk]);

  return (
    <div className="space-y-3">
      {/* Camera Bookmarks & Layer Toggles */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/90 p-3">
        <div className="flex flex-wrap items-center gap-1.5">
          {CAMERA_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              onClick={() => mapRef.current?.flyTo({ center: preset.center, zoom: preset.zoom, duration: 900 })}
              className="rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs font-semibold text-slate-200 hover:border-cyan-500 hover:text-cyan-300"
            >
              {preset.label}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300">
          <label className="flex items-center gap-1 cursor-pointer">
            <input type="checkbox" checked={showAdmin} onChange={(e) => setShowAdmin(e.target.checked)} />
            9-County Contrast
          </label>
          <label className="flex items-center gap-1 cursor-pointer">
            <input type="checkbox" checked={showCorridors} onChange={(e) => setShowCorridors(e.target.checked)} />
            Corridors
          </label>
          <label className="flex items-center gap-1 cursor-pointer">
            <input type="checkbox" checked={showHotspots} onChange={(e) => setShowHotspots(e.target.checked)} />
            Historic Collisions
          </label>
          <label className="flex items-center gap-1 cursor-pointer">
            <input type="checkbox" checked={showSightings} onChange={(e) => setShowSightings(e.target.checked)} />
            Photo Sightings ({bundle.corridor_match_count})
          </label>
          <label className="flex items-center gap-1 cursor-pointer">
            <input type="checkbox" checked={showDefects} onChange={(e) => setShowDefects(e.target.checked)} />
            Civic Defects
          </label>
          {h3RiskCells.length > 0 && (
            <label className="flex items-center gap-1 cursor-pointer">
              <input type="checkbox" checked={showH3Risk} onChange={(e) => setShowH3Risk(e.target.checked)} />
              H3 Risk ({h3RiskCells.length})
            </label>
          )}
        </div>
      </div>

      {/* MapLibre WebGL Container */}
      <div className="relative overflow-hidden rounded-xl border border-slate-800">
        <div ref={mapContainerRef} className="h-[520px] w-full" />
        {/* Air-Gap Basemap Status Badge */}
        <div className="pointer-events-none absolute top-3 left-3 flex items-center gap-1.5 rounded-full border border-emerald-500/40 bg-slate-950/90 px-2.5 py-1 text-[10px] font-semibold text-emerald-300">
          <span className={basemapTileUrl ? "h-1.5 w-1.5 rounded-full bg-cyan-400" : "h-1.5 w-1.5 rounded-full bg-emerald-400"} />
          {basemapTileUrl ? "Local PMTiles/Martin Active" : "Air-Gap Offline Canvas · Zero External Tiles"}
        </div>
        {/* Legend */}
        <div className="pointer-events-none absolute bottom-3 left-3 rounded-lg border border-slate-700/80 bg-slate-950/90 px-3 py-2 text-[11px] text-slate-200 space-y-1">
          <div className="font-bold text-slate-100">MapLibre GL JS · DuckDB Spatial</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-red-500 ring-1 ring-white" /> Fatal / Historic Collision Hotspot</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-yellow-400" /> Tagged Civic Defect (Elec Box / Railing)</div>
          <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-cyan-400" /> Archived Photo Sighting (Confirmed Plate)</div>
          <div className="flex items-center gap-2"><span className="h-1 w-4 bg-rose-500" /> Critical Corridor (A21 Conlig / N13–N14)</div>
          {h3RiskCells.length > 0 && (
            <div className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-full bg-orange-500 ring-1 ring-slate-900" /> H3_HEXAGON Road-Risk Cell ({h3RiskCells.length})</div>
          )}
        </div>
        {/* Collapsible Mandatory Open-Data Attribution Drawer */}
        <div className="absolute bottom-3 right-3 flex flex-col items-end gap-1.5">
          {showAttribution && (
            <div className="max-w-xs rounded-lg border border-slate-700/80 bg-slate-950/95 p-2.5 text-[10px] text-slate-300 space-y-1 shadow-lg">
              <div className="font-bold text-slate-100">Open-Data Licences &amp; Attribution</div>
              <div><strong>ROI:</strong> GSI, Tailte Éireann, TII, CSO/RSA (CC BY 4.0) · Met Éireann (CC BY 4.0; forecasts &amp; warnings displayed unaltered)</div>
              <div><strong>NI / ENG:</strong> OSNI, PSNI/NISRA, OS, EA, DfT, Met Office (OGL v3.0)</div>
              <div><strong>DEM Fallback:</strong> Copernicus GLO-30 (© DLR e.V. / Airbus / EU / ESA)</div>
              <div className="text-rose-300"><strong>Quarantined (blocked):</strong> FABDEM, OSNI 2010 LiDAR, OPW floodinfo.ie, Tailte MapGenie</div>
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

      {/* Selected Feature Inspector */}
      {selectedFeatureInfo && (
        <div className="rounded-xl border border-cyan-800/60 bg-slate-900 p-4 text-xs text-slate-200 space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="font-bold text-cyan-300">
              {String(selectedFeatureInfo.title ?? selectedFeatureInfo.name ?? selectedFeatureInfo.primary_filename ?? "Selected Feature")}
            </span>
            <div className="flex items-center gap-2">
              {Boolean(selectedFeatureInfo.media_id) && onSelectPhotoMediaId && (
                <button
                  type="button"
                  onClick={() => onSelectPhotoMediaId(String(selectedFeatureInfo.media_id))}
                  className="rounded-lg bg-cyan-600 px-3 py-1 font-semibold text-white hover:bg-cyan-500"
                >
                  Open Photo in Triage Studio →
                </button>
              )}
              <button
                type="button"
                onClick={() => setSelectedFeatureInfo(null)}
                className="rounded border border-slate-700 px-2 py-0.5 text-slate-400 hover:text-white"
              >
                Close
              </button>
            </div>
          </div>
          {Boolean(selectedFeatureInfo.summary) && <p className="text-slate-300">{String(selectedFeatureInfo.summary)}</p>}
          {Boolean(selectedFeatureInfo.investigator_actions) && (
            <p className="text-amber-300"><strong>Investigator Workflow:</strong> {String(selectedFeatureInfo.investigator_actions)}</p>
          )}
          {Boolean(selectedFeatureInfo.road_archetype) && (
            <p className="text-slate-300">
              <strong>{String(selectedFeatureInfo.stat_framework)}</strong> · {String(selectedFeatureInfo.road_archetype)} ·{" "}
              Fatality rate est: <strong>{String(selectedFeatureInfo.annual_fatalities_per_100k_est)} / 100k</strong> ·{" "}
              Border crossings: <strong>{String(selectedFeatureInfo.cross_border_crossings)}</strong>
            </p>
          )}
          {Boolean(selectedFeatureInfo.capture_timestamp_utc) && (
            <p className="text-slate-400">
              Timestamp: <code>{String(selectedFeatureInfo.capture_timestamp_utc)}</code> · Locality:{" "}
              <code>{String(selectedFeatureInfo.locality_hint)}</code> · Plate:{" "}
              <code>{String(selectedFeatureInfo.plate_text || "None")}</code>
            </p>
          )}
        </div>
      )}
    </div>
  );
}
