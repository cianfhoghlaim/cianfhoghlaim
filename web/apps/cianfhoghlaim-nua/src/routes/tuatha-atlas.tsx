/**
 * Túatha Dual-World Geospatial Atlas (`/tuatha-atlas` & embedded in `/mmo`).
 *
 * Renders the SAME coordinates of Ireland & the British Isles across:
 *   - Modern Curriculum World (ROI NCCA/SEC, NI CCEA, England DfE/AQA, Wales WJEC, Scotland SQA)
 *   - Ancient & Medieval Spiritual/Historical World (4 Eras: Sídhe Royal Seats -> Leath Cuinn &
 *     Leath Mogha along the Esker Riada -> Early Medieval Kingdoms incl. Aileach, Uí Liatháin,
 *     Déisi Muman, Dál gCais & Connachta + Dyfed/Cornwall vectors -> High Medieval Overkingdoms)
 */
import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import * as React from "react";

import { getApiBaseUrl } from "../copilot/agui-bridge";

interface TuathaAtlasBundle {
  ok: boolean;
  era_id: string;
  world_mode: string;
  eras: Array<{ era_id: string; label: string; date_span: string; summary: string }>;
  polity_count: number;
  royal_seat_count: number;
  vector_count: number;
  syllabus_realm_count: number;
  geojson: {
    historical_polities: GeoJSON.FeatureCollection;
    royal_seats: GeoJSON.FeatureCollection;
    historical_vectors: GeoJSON.FeatureCollection;
    modern_syllabi: GeoJSON.FeatureCollection;
  };
}

async function apiJson<T>(path: string): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, { credentials: "include" });
  const data = (await res.json()) as T & { error?: string };
  if (!res.ok) throw new Error(data.error ?? `HTTP ${res.status}`);
  return data;
}

export function TuathaAtlasPage(): React.ReactElement {
  const [eraId, setEraId] = React.useState("era_2_early_medieval_tuatha");
  const [worldMode, setWorldMode] = React.useState<"ancient" | "syllabus" | "dual">("dual");
  const [selectedProps, setSelectedProps] = React.useState<Record<string, unknown> | null>(null);
  const mapContainerRef = React.useRef<HTMLDivElement | null>(null);
  const mapRef = React.useRef<maplibregl.Map | null>(null);

  const atlasQ = useQuery<TuathaAtlasBundle>({
    queryKey: ["tuatha", "historical-atlas", eraId, worldMode],
    queryFn: () =>
      apiJson<TuathaAtlasBundle>(
        `/api/sruth/tuatha/historical-atlas?era=${encodeURIComponent(eraId)}&world_mode=${encodeURIComponent(worldMode)}`,
      ),
  });

  React.useEffect(() => {
    if (!mapContainerRef.current) return;
    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      style: {
        version: 8,
        sources: {
          osm_base: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "&copy; OpenStreetMap contributors · CC-BY-SA-4.0 Wikipedia",
          },
        },
        layers: [
          {
            id: "base",
            type: "raster",
            source: "osm_base",
            paint: {
              "raster-brightness-max": 0.48,
              "raster-saturation": -0.75,
              "raster-contrast": 0.15,
            },
          },
        ],
      },
      center: [-7.65, 53.45],
      zoom: 6.2,
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;

    map.on("load", () => {
      const empty: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };
      map.addSource("modern_syllabi", { type: "geojson", data: empty });
      map.addSource("historical_polities", { type: "geojson", data: empty });
      map.addSource("historical_vectors", { type: "geojson", data: empty });
      map.addSource("royal_seats", { type: "geojson", data: empty });

      map.addLayer({
        id: "syllabi-fill",
        type: "fill",
        source: "modern_syllabi",
        paint: { "fill-color": ["coalesce", ["get", "color_hex"], "#6366f1"], "fill-opacity": 0.16 },
      });
      map.addLayer({
        id: "syllabi-line",
        type: "line",
        source: "modern_syllabi",
        paint: { "line-color": ["coalesce", ["get", "color_hex"], "#6366f1"], "line-width": 1.5, "line-dasharray": [3, 2] },
      });

      map.addLayer({
        id: "polities-fill",
        type: "fill",
        source: "historical_polities",
        paint: { "fill-color": ["coalesce", ["get", "color_hex"], "#2dd4bf"], "fill-opacity": 0.36 },
      });
      map.addLayer({
        id: "polities-line",
        type: "line",
        source: "historical_polities",
        paint: { "line-color": "#f8fafc", "line-width": 2 },
      });

      map.addLayer({
        id: "vectors-line",
        type: "line",
        source: "historical_vectors",
        paint: { "line-color": ["coalesce", ["get", "color_hex"], "#facc15"], "line-width": 4, "line-dasharray": [2, 1.5] },
      });

      map.addLayer({
        id: "seats-circle",
        type: "circle",
        source: "royal_seats",
        paint: {
          "circle-radius": 8,
          "circle-color": "#f59e0b",
          "circle-stroke-color": "#2dd4bf",
          "circle-stroke-width": 2.5,
        },
      });

      for (const layerId of ["seats-circle", "vectors-line", "polities-fill", "syllabi-fill"]) {
        map.on("click", layerId, (e: maplibregl.MapLayerMouseEvent) => {
          const f = e.features?.[0];
          if (f?.properties) setSelectedProps({ _layer: layerId, ...f.properties });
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

  React.useEffect(() => {
    const map = mapRef.current;
    const data = atlasQ.data;
    if (!map || !data || !map.isStyleLoaded()) return;

    (map.getSource("modern_syllabi") as maplibregl.GeoJSONSource | undefined)?.setData(data.geojson.modern_syllabi);
    (map.getSource("historical_polities") as maplibregl.GeoJSONSource | undefined)?.setData(data.geojson.historical_polities);
    (map.getSource("historical_vectors") as maplibregl.GeoJSONSource | undefined)?.setData(data.geojson.historical_vectors);
    (map.getSource("royal_seats") as maplibregl.GeoJSONSource | undefined)?.setData(data.geojson.royal_seats);

    const setVis = (id: string, vis: boolean) => {
      if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", vis ? "visible" : "none");
    };
    setVis("syllabi-fill", worldMode === "syllabus" || worldMode === "dual");
    setVis("syllabi-line", worldMode === "syllabus" || worldMode === "dual");
    setVis("polities-fill", worldMode === "ancient" || worldMode === "dual");
    setVis("polities-line", worldMode === "ancient" || worldMode === "dual");
    setVis("vectors-line", worldMode === "ancient" || worldMode === "dual");
    setVis("seats-circle", worldMode === "ancient" || worldMode === "dual");
  }, [atlasQ.data, worldMode]);

  const activeEraMeta = atlasQ.data?.eras.find((e) => e.era_id === eraId);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-800/50 bg-slate-900 p-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-teal-500/20 px-2.5 py-0.5 text-[11px] font-bold text-teal-300 ring-1 ring-teal-400/40">
              SRUTH / TÚATHA · DUAL-WORLD ATLAS
            </span>
            <span className="rounded-full bg-amber-500/20 px-2.5 py-0.5 text-[11px] font-bold text-amber-300">
              1.5× Native Celtic Vernacular ANAM Bonus · Gate G7 Provenance
            </span>
          </div>
          <h1 className="text-lg font-bold text-white">
            Éire &amp; British Isles: Modern Syllabi ↔ Historical &amp; Spiritual Kingdoms
          </h1>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {(
            [
              ["dual", "Dual Overlay"],
              ["ancient", "Ancient Éire Only"],
              ["syllabus", "Modern Syllabi Only"],
            ] as const
          ).map(([m, label]) => (
            <button
              key={m}
              type="button"
              onClick={() => setWorldMode(m)}
              className={
                "rounded-lg px-3 py-1.5 font-semibold " +
                (worldMode === m ? "bg-teal-600 text-white" : "border border-slate-700 bg-slate-800 text-slate-300")
              }
            >
              {label}
            </button>
          ))}
          <Link to="/mmo" className="rounded-lg border border-slate-700 px-3 py-1.5 text-slate-300 hover:text-white">
            ← Túatha MMO
          </Link>
        </div>
      </header>

      {/* 4-Era Historical Time-Slider */}
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {(atlasQ.data?.eras ?? []).map((era) => {
          const active = era.era_id === eraId;
          return (
            <button
              key={era.era_id}
              type="button"
              onClick={() => setEraId(era.era_id)}
              className={
                "rounded-xl border p-3 text-left text-xs transition " +
                (active
                  ? "border-amber-400 bg-amber-950/30 ring-1 ring-amber-400/50"
                  : "border-slate-800 bg-slate-900 hover:border-slate-700")
              }
            >
              <div className="font-bold text-white">{era.label}</div>
              <div className="text-[11px] text-teal-300">{era.date_span}</div>
              <div className="mt-1 line-clamp-2 text-slate-400">{era.summary}</div>
            </button>
          );
        })}
      </div>

      {/* Map + Lore/Syllabus Inspector */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-2">
          <div className="flex flex-wrap gap-1.5 text-xs">
            {[
              { label: "All Ireland", c: [-7.85, 53.45] as [number, number], z: 6.3 },
              { label: "Grianán of Aileach (Donegal/Derry)", c: [-7.4275, 55.0236] as [number, number], z: 9.2 },
              { label: "Uí Liatháin & Déisi -> Dyfed/Cornwall", c: [-6.45, 51.65] as [number, number], z: 6.7 },
              { label: "Esker Riada (Galway <-> Dublin)", c: [-7.65, 53.33] as [number, number], z: 7.4 },
            ].map((b) => (
              <button
                key={b.label}
                type="button"
                onClick={() => mapRef.current?.flyTo({ center: b.c, zoom: b.z, duration: 800 })}
                className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 font-semibold text-slate-200 hover:border-teal-400"
              >
                {b.label}
              </button>
            ))}
          </div>
          <div className="overflow-hidden rounded-xl border border-slate-800">
            <div ref={mapContainerRef} className="h-[540px] w-full" />
          </div>
        </div>

        <aside className="lg:col-span-4 rounded-xl border border-slate-800 bg-slate-900 p-4 text-xs space-y-3">
          <div className="font-bold text-teal-300">
            {activeEraMeta?.label ?? "Polity & Syllabus Inspector"}
          </div>
          {selectedProps ? (
            <div className="space-y-2.5">
              <div className="text-base font-bold text-white">{String(selectedProps.name ?? "")}</div>
              {Boolean(selectedProps.irish_name) && (
                <div className="text-amber-300 font-semibold">Gaeilge: {String(selectedProps.irish_name)}</div>
              )}
              {Boolean(selectedProps.ruling_kindred) && (
                <div><span className="text-slate-400">Ruling Kindred:</span> {String(selectedProps.ruling_kindred)}</div>
              )}
              {Boolean(selectedProps.capital_seat) && (
                <div><span className="text-slate-400">Royal Seat:</span> {String(selectedProps.capital_seat)}</div>
              )}
              {Boolean(selectedProps.lineage_connection) && (
                <div className="rounded-lg border border-teal-800/60 bg-teal-950/30 p-2.5 text-teal-200">
                  <strong>Lineage &amp; Lore Link:</strong> {String(selectedProps.lineage_connection)}
                </div>
              )}
              {Boolean(selectedProps.wiki_summary ?? selectedProps.description ?? selectedProps.role) && (
                <p className="text-slate-300 leading-relaxed">
                  {String(selectedProps.wiki_summary ?? selectedProps.description ?? selectedProps.role)}
                </p>
              )}
              {Boolean(selectedProps.anam_element ?? selectedProps.anam_formation) && (
                <div className="rounded-lg border border-amber-800/60 bg-amber-950/30 p-2.5 text-amber-200">
                  <strong>ANAM Spirit Element:</strong> {String(selectedProps.anam_element ?? selectedProps.anam_formation)} ·{" "}
                  <strong>Subject Realm:</strong> <code>{String(selectedProps.subject_realm ?? selectedProps.exam_board ?? "history")}</code>
                </div>
              )}
              {Boolean(selectedProps.provenance_sha256) && (
                <div className="text-[10px] text-slate-500">
                  Gate G7 Provenance SHA-256: <code>{String(selectedProps.provenance_sha256).slice(0, 20)}...</code>
                </div>
              )}
            </div>
          ) : (
            <p className="text-slate-400">
              Click any kingdom (e.g. <strong>Aileach</strong>, <strong>Uí Liatháin</strong>, <strong>Déisi Muman</strong>,{" "}
              <strong>Connacht</strong>, <strong>Leath Cuinn</strong>), the <strong>Esker Riada</strong> ridge, or a golden{" "}
              <strong>Sídhe Royal Seat</strong> on the map to inspect its CC-BY-SA-4.0 Wikipedia lore, lineage vectors, and syllabus quest anchor.
            </p>
          )}
        </aside>
      </div>
    </div>
  );
}
