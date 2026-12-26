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

import { LineageStrip } from "../components/lineage";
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

      <LineageStrip routeId="tuatha-atlas" />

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

      {/* Lineage Lore, Mythology & Direct Repository Archive */}
      <section className="rounded-xl border border-teal-800/40 bg-slate-900 p-5 space-y-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2 text-[10px] font-bold tracking-wide">
              <span className="rounded-full bg-teal-500/20 px-2.5 py-0.5 text-teal-300 ring-1 ring-teal-400/40">
                MAC AN DÉISIGH UÍ LIATHÁIN BLOODLINE
              </span>
              <span className="rounded-full bg-amber-500/20 px-2.5 py-0.5 text-amber-300">
                CC-BY-SA-4.0 WIKIPEDIA CLIPPINGS · TRACKED REPO ARCHIVE
              </span>
            </div>
            <h2 className="text-lg font-bold text-white">
              Mythology, Lineage Lore &amp; Direct Archive Citations
            </h2>
            <p className="text-xs text-slate-400 max-w-4xl">
              Direct snippets and verbatim quotes from the tracked repository clippings under{" "}
              <code className="text-teal-300">cian_mac_an_déisigh_uí_liatháin/identity/lineage/references/clippings/</code>{" "}
              showing how Irish mythology (<em>Tuatha Dé Danann</em>, <em>Aos Sí</em>, <em>Cían</em>) and early-medieval
              dynastic history (<em>Leath Cuinn</em>, <em>Uí Liatháin</em>, <em>Déisi</em>, <em>Delbhna Tír Dhá Locha</em>)
              directly inform both the <strong>Túatha</strong> game world and the{" "}
              <strong>Mac an Déisigh Uí Liatháin</strong> lineage.
            </p>
          </div>
          <a
            href="https://github.com/cianfhoghlaim/cianfhoghlaim/tree/main/cian_mac_an_d%C3%A9isigh_u%C3%AD_liath%C3%A1in/identity/lineage"
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-teal-600/60 bg-teal-950/40 px-3 py-1.5 text-xs font-semibold text-teal-200 hover:bg-teal-900/50"
          >
            Browse identity/lineage on GitHub ↗
          </a>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {[
            {
              title: "Tuatha Dé Danann",
              tag: "Túatha World Origin · Four Northern Cities",
              file: "tuatha_de_danann-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/Tuatha_D%C3%A9_Danann",
              quote:
                "They came to Ireland \"in dark clouds\" from four northern cities: Falias, Gorias, Finias, and Murias (sometimes understood as the four cities of the underworld or of the north of the world). From each city they brought a magical treasure.",
              link:
                "Directly gives the Túatha MMO its name, mythic cosmology, and four elemental/treasure motifs anchoring the subject realms alongside deities Dagda, Lugh, Brigid, Dian Cecht, and the Morrígan.",
            },
            {
              title: "Aos Sí (Folk of the Sídhe)",
              tag: "Era 0 · Royal Mounds & ANAM Spirits",
              file: "aos_si-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/Aos_S%C3%AD",
              quote:
                "The word síd derives from proto-Celtic *sīdos, meaning \"abode\" or \"seat\"... the mounds themselves representing the thrones or seats of the otherworld.",
              link:
                "Frames the golden Sídhe Royal Seats on this map (Tara, Grianán of Aileach, Cruachan) as concealed otherworldly thresholds — inspiring the ANAM spirit companion layer.",
            },
            {
              title: "Cían (\"Enduring One\")",
              tag: "Cianfhoghlaim Etymology · Father of Lugh",
              file: "cian-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/Cian",
              quote:
                "Cian or Cían (Irish: \"enduring one\") was the son of Dian Cecht, the physician of the Tuatha Dé Danann, and is best known as the father of Lugh Lámhfhada by the Fomorian princess Ethniu (daughter of Balor).",
              link:
                "Names the Cianfhoghlaim platform itself; Cían's union with Ethniu bridged two warring peoples into Lugh — echoing the platform's cross-border, multi-vernacular synthesis.",
            },
            {
              title: "Leath Cuinn & Leath Moga",
              tag: "Era 1 · Esker Riada Divide",
              file: "leath_cuinn_and_leath_moga-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/Leath_Cuinn_and_Leath_Moga",
              quote:
                "The boundaries of the two halves were traditionally drawn along the Esker Riada (Irish: Eiscir Riada), a system of eskers that runs roughly from Dublin Bay on the east coast to Galway Bay on the west coast.",
              link:
                "Unites the northern Conn Cétchathach line (Connachta & Northern Uí Néill / Aileach) with the southern Munster heartland (Uí Liatháin & Déisi Muman) along the Galway↔Dublin ridge.",
            },
            {
              title: "Uí Liatháin (Lyons / Uí Meic Caille)",
              tag: "Era 2 · Maternal Bloodline & Britain Vectors",
              file: "ui_liathain-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/U%C3%AD_Liath%C3%A1in",
              quote:
                "The small village of Castlelyons (Caisleán Ó Liatháin) in East County Cork preserves the name of one of their last royal seats... The Uí Liatháin are known from both Irish and British sources... to have had colonies in Wales and Cornwall.",
              link:
                "Core maternal kindred (Uí Liatháin / Uí Meic Caille → Lyons). Linked matrilineally to Northern Uí Néill/Aileach and mapped across the Irish Sea vectors to Dyfed, Ystrad Tywi, Brycheiniog, and Cornwall.",
            },
            {
              title: "Déisi (Déisi Muman · Uí Dhéisigh)",
              tag: "Era 2 · Paternal Bloodline · Triple Crown",
              file: "deisi-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/D%C3%A9isi",
              quote:
                "The Déisi Muman colonized Waterford and South Tipperary; the Déisi Tuisceart became the Dál gCais of Brian Boru; Uí Dhéisigh of Galway descend from the same proto-Déisi lineage; both Déisi and Uí Liatháin colonized Wales, Cornwall, and Devon.",
              link:
                "Core paternal lineage (Mac an Déisigh / Deacy / Uí Dhéisigh). Shares the Irish Sea migration corridor with Uí Liatháin into Wales and southwest Britain — mirrored as dashed lineage vectors on the atlas.",
            },
            {
              title: "Delbhna Tír Dhá Locha (Conroy)",
              tag: "Era 2 · Galway / Connemara Tuath",
              file: "delbhna_tir_dha_locha-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/Delbhna_T%C3%ADr_Dh%C3%A1_Locha",
              quote:
                "Delbhna Tír Dhá Locha (\"The Delbhna of the Two Lakes\") was a tuath of Gaelic Ireland, located in the west of Ireland in Connemara, County Galway... Loch nOirbsean (Lough Corrib), and Loch Lurgain (Galway Bay).",
              link:
                "Connects the Galway homeland between Lough Corrib and Galway Bay (Conroy / Mac Con Raoi) directly to the western terminus of the Esker Riada and modern NUI Galway / education realms.",
            },
            {
              title: "Eamonn Deacy Park (Galway)",
              tag: "Living Family Heritage · Modern Landmark",
              file: "eamonn_deacy_park-wikipedia.md",
              wiki: "https://en.wikipedia.org/wiki/Eamonn_Deacy_Park",
              quote:
                "Football stadium in Galway, Ireland (formerly Terryland Park); renamed in 2012 in honour of Eamonn Deacy, a former Galway United and Aston Villa player and Republic of Ireland international.",
              link:
                "Modern civic anchor of the Galway Deacy (Mac an Déisigh) family story right at Dyke Road, Galway — bridging ancient tuath geography to contemporary Irish community history.",
            },
          ].map((item) => (
            <article
              key={item.file}
              className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2.5"
            >
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-white">{item.title}</h3>
                  <span className="rounded-md bg-teal-950 px-2 py-0.5 text-[10px] font-semibold text-teal-300 border border-teal-800/50">
                    {item.tag}
                  </span>
                </div>
                <blockquote className="border-l-2 border-amber-400/70 pl-3 text-xs italic leading-relaxed text-slate-300">
                  “{item.quote}”
                </blockquote>
                <p className="text-xs leading-relaxed text-slate-400">
                  <strong className="text-slate-200">World &amp; Bloodline Link:</strong> {item.link}
                </p>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/80 pt-2 text-[11px]">
                <a
                  href={`https://github.com/cianfhoghlaim/cianfhoghlaim/blob/main/cian_mac_an_d%C3%A9isigh_u%C3%AD_liath%C3%A1in/identity/lineage/references/clippings/${item.file}`}
                  target="_blank"
                  rel="noreferrer"
                  className="font-mono text-teal-300 hover:underline"
                >
                  clippings/{item.file} ↗
                </a>
                <a
                  href={item.wiki}
                  target="_blank"
                  rel="noreferrer"
                  className="text-slate-400 hover:text-amber-300 hover:underline"
                >
                  Wikipedia source ↗
                </a>
              </div>
            </article>
          ))}
        </div>

        {/* Direct GitHub Links to Primary Lineage Archive Files */}
        <div className="space-y-2 border-t border-slate-800 pt-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h3 className="text-sm font-bold text-white">
              Primary Lineage Archive Files (<code>identity/lineage/</code>)
            </h3>
            <span className="text-[11px] text-slate-500">
              Direct links to tracked files on GitHub (not duplicated inline at the edge)
            </span>
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            {[
              { name: "christina_morris_michael_deacy.jpeg", kind: "Archival Photo" },
              { name: "cookes_corner_shantalla_2001.jpeg", kind: "Archival Photo (Shantalla)" },
              { name: "college_des_irlandais_des_paris.pdf", kind: "Historical PDF (Paris)" },
              { name: "neil_deacy_cookes_corner-galway_advertiser.pdf", kind: "Press Clipping PDF" },
              { name: "niall_mac_an_déisigh.pdf", kind: "Lineage Record PDF" },
              { name: "uncle_eamonn_memorial_combined.pdf", kind: "Memorial PDF" },
              { name: "lyons_deacy_birthcert.pdf", kind: "Vital Record PDF (GitHub)" },
              { name: "old_passports_dual_citizen_verification_roi_uk.pdf", kind: "Dual-Citizen PDF (GitHub)" },
            ].map((f) => (
              <a
                key={f.name}
                href={`https://github.com/cianfhoghlaim/cianfhoghlaim/blob/main/cian_mac_an_d%C3%A9isigh_u%C3%AD_liath%C3%A1in/identity/lineage/${encodeURIComponent(f.name)}`}
                target="_blank"
                rel="noreferrer"
                className="flex flex-col justify-between rounded-lg border border-slate-800 bg-slate-950 p-2.5 hover:border-teal-500/60 transition"
              >
                <span className="font-mono text-[11px] font-semibold text-teal-200 break-all">
                  {f.name} ↗
                </span>
                <span className="mt-1 text-[10px] text-slate-400">{f.kind}</span>
              </a>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
