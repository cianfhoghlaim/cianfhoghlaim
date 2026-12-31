/**
 * Workspace 6: Centralized DuckDB & DuckLake Schema Visualizer.
 *
 * Displays live table row counts, 4-swimlane interactive ER graph, column
 * inspector drawer, and 3-Plane storage / local Tier-3 port health badges.
 * Strictly zero row contents exposed (`zero_row_contents_exposed: true`).
 */
import { Database, HardDrive, Layers, Lock, Server } from "lucide-react";
import * as React from "react";

export interface SchemaColumn {
  name: string;
  type: string;
  nullable: boolean;
  is_pk: boolean;
}

export interface SchemaTable {
  schema: string;
  name: string;
  fqn: string;
  swimlane: string;
  row_count: number;
  column_count: number;
  columns: SchemaColumn[];
}

export interface SchemaEdge {
  from: string;
  from_col: string;
  to: string;
  to_col: string;
  kind: string;
}

export interface ServiceProbe {
  plane: string;
  name: string;
  port: number;
  up: boolean;
}

export interface SchemaOverviewResponse {
  ok: boolean;
  db_exists: boolean;
  schema_name: string;
  table_count: number;
  total_rows: number;
  populated_tables: number;
  empty_tables: number;
  tables: SchemaTable[];
  edges: SchemaEdge[];
  planes: {
    plane_1_local_duckdb: boolean;
    plane_2_garage_buckets: string[];
    plane_2_postgres_dbs: string[];
    plane_3_rclone_crypt_remote: string;
  };
  services: ServiceProbe[];
}

interface Props {
  data: SchemaOverviewResponse | null;
  loading: boolean;
  error: string | null;
}

const SWIMLANE_META: Array<{ id: string; label: string; desc: string }> = [
  { id: "catalog_custody", label: "1. Catalog & SHA-256 Custody", desc: "Case index, hash-chain & sightings" },
  { id: "evidence_extracted", label: "2. Evidence & Multimodal Spans", desc: "Artifacts, OCR/ASR spans, emails, DR" },
  { id: "litigation_ledgers", label: "3. Tier-3 Labeling & Ledgers", desc: "Pydantic labels, entities, claims, damages" },
  { id: "human_review", label: "4. Human Review (HITL)", desc: "Analyst sign-off annotations" },
];

export function SchemaVisualizerPanel({ data, loading, error }: Props): React.ReactElement {
  const [selectedTableName, setSelectedTableName] = React.useState<string>("case_evidence_artifacts");

  const selectedTable = React.useMemo(
    () => data?.tables.find((t) => t.name === selectedTableName) ?? data?.tables[0] ?? null,
    [data, selectedTableName],
  );

  const selectedEdges = React.useMemo(() => {
    if (!selectedTable || !data) return { incoming: [] as SchemaEdge[], outgoing: [] as SchemaEdge[] };
    return {
      incoming: data.edges.filter((e) => e.to === selectedTable.name),
      outgoing: data.edges.filter((e) => e.from === selectedTable.name),
    };
  }, [data, selectedTable]);

  if (loading && !data) {
    return (
      <main className="flex-1 p-8 text-center text-xs text-slate-400">
        Introspecting live DuckDB schema &amp; Plane 1–3 service health…
      </main>
    );
  }
  if (error) {
    return (
      <main className="flex-1 p-6">
        <div className="rounded-lg border border-amber-500/40 bg-amber-950/30 p-4 text-xs text-amber-200">
          {error}
        </div>
      </main>
    );
  }
  if (!data) return <main className="flex-1 p-6 text-xs text-slate-400">No schema data.</main>;

  return (
    <main className="flex-1 overflow-hidden grid grid-cols-1 lg:grid-cols-12">
      {/* Left 8 cols: 3-Plane status + Swimlane ER Map */}
      <div className="lg:col-span-8 overflow-y-auto p-5 space-y-5 border-r border-slate-800">
        {/* Top Metrics */}
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <StatTile label="Schema" value={data.schema_name} sub="Zero row contents exposed" />
          <StatTile
            label="Tables"
            value={`${data.populated_tables} / ${data.table_count}`}
            sub={`${data.empty_tables} queued (0 rows)`}
          />
          <StatTile label="Total Live Rows" value={data.total_rows.toLocaleString()} sub="Local DuckDB hot vault" />
          <StatTile label="Logical FK / Chain Edges" value={String(data.edges.length)} sub="Click any node to inspect" />
        </div>

        {/* 3-Plane Architecture & Live Port Strip */}
        <section className="grid grid-cols-1 gap-3 md:grid-cols-3">
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-950/15 p-3 space-y-1 text-[11px]">
            <div className="flex items-center gap-1.5 font-bold text-emerald-300">
              <HardDrive className="h-3.5 w-3.5" /> Plane 1 · Local Hot Vault
            </div>
            <div className="text-slate-300">
              DuckDB: <strong>{data.planes.plane_1_local_duckdb ? "MOUNTED" : "MISSING"}</strong>
            </div>
            <div className="text-slate-400">Tier-3 zero-egress only</div>
          </div>
          <div className="rounded-lg border border-indigo-500/30 bg-indigo-950/15 p-3 space-y-1 text-[11px]">
            <div className="flex items-center gap-1.5 font-bold text-indigo-300">
              <Layers className="h-3.5 w-3.5" /> Plane 2 · Self-Hosted Lakehouse
            </div>
            <div className="text-slate-300">
              S3: {data.planes.plane_2_garage_buckets.join(", ")}
            </div>
            <div className="text-slate-400 truncate">
              PG: {data.planes.plane_2_postgres_dbs.join(", ")}
            </div>
          </div>
          <div className="rounded-lg border border-amber-500/30 bg-amber-950/15 p-3 space-y-1 text-[11px]">
            <div className="flex items-center gap-1.5 font-bold text-amber-300">
              <Lock className="h-3.5 w-3.5" /> Plane 3 · Encrypted DR Backup
            </div>
            <div className="text-slate-300">
              Remote: <code>{data.planes.plane_3_rclone_crypt_remote}</code>
            </div>
            <div className="text-slate-400">XSalsa20+Poly1305 + AES-EME</div>
          </div>
        </section>

        {/* Live Service Probes */}
        {data.services.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {data.services.map((s) => (
              <span
                key={s.name}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-mono ${
                  s.up
                    ? "border-emerald-500/40 bg-emerald-950/40 text-emerald-200"
                    : "border-slate-700 bg-slate-900 text-slate-400"
                }`}
              >
                <Server className="h-3 w-3" />
                {s.name} :{s.port} {s.up ? "UP" : "DOWN"}
              </span>
            ))}
          </div>
        ) : null}

        {/* 4-Swimlane Table Graph */}
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {SWIMLANE_META.map((lane) => {
            const laneTables = data.tables.filter((t) => t.swimlane === lane.id);
            return (
              <section
                key={lane.id}
                className="rounded-xl border border-slate-800 bg-slate-900/60 p-3.5 space-y-2.5"
              >
                <div>
                  <h3 className="text-xs font-bold text-white">{lane.label}</h3>
                  <p className="text-[10px] text-slate-400">{lane.desc}</p>
                </div>
                <div className="space-y-2">
                  {laneTables.map((t) => {
                    const active = selectedTable?.name === t.name;
                    const populated = t.row_count > 0;
                    return (
                      <button
                        key={t.name}
                        type="button"
                        onClick={() => setSelectedTableName(t.name)}
                        className={`w-full rounded-lg border px-3 py-2 text-left transition flex items-center justify-between gap-2 ${
                          active
                            ? "border-emerald-500 bg-emerald-950/30 ring-1 ring-emerald-500/30"
                            : "border-slate-800 bg-slate-950 hover:border-slate-600"
                        }`}
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5 text-xs font-mono font-semibold text-white truncate">
                            <Database className="h-3 w-3 shrink-0 text-slate-400" />
                            {t.name}
                          </div>
                          <div className="text-[10px] text-slate-500">
                            {t.column_count} cols
                          </div>
                        </div>
                        <span
                          className={`shrink-0 rounded px-2 py-0.5 text-[10px] font-bold font-mono ${
                            populated
                              ? "bg-emerald-500/20 text-emerald-200"
                              : "bg-amber-500/20 text-amber-200"
                          }`}
                        >
                          {t.row_count.toLocaleString()}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </section>
            );
          })}
        </div>
      </div>

      {/* Right 4 cols: Column & Relationship Inspector Drawer */}
      <aside className="lg:col-span-4 overflow-y-auto bg-slate-950 p-4 space-y-4">
        {selectedTable ? (
          <>
            <div>
              <div className="text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                Table Inspector
              </div>
              <h3 className="mt-1 font-mono text-sm font-bold text-white break-all">
                {selectedTable.fqn}
              </h3>
              <div className="mt-1 text-xs text-slate-400">
                {selectedTable.row_count.toLocaleString()} rows ·{" "}
                {selectedTable.column_count} columns · lane:{" "}
                <code>{selectedTable.swimlane}</code>
              </div>
            </div>

            {/* Edges */}
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-3 space-y-2 text-[11px]">
              <div className="font-bold text-slate-200">Relationships</div>
              {selectedEdges.outgoing.length === 0 && selectedEdges.incoming.length === 0 ? (
                <div className="text-slate-500">No declared FK edges.</div>
              ) : null}
              {selectedEdges.outgoing.map((e) => (
                <div key={`${e.from}-${e.to}-${e.from_col}`} className="text-indigo-200 font-mono">
                  → {e.to} ({e.from_col})
                </div>
              ))}
              {selectedEdges.incoming.map((e) => (
                <div key={`${e.from}-${e.to}-${e.to_col}`} className="text-emerald-200 font-mono">
                  ← {e.from} ({e.from_col})
                </div>
              ))}
            </div>

            {/* Column table */}
            <div className="rounded-lg border border-slate-800 overflow-hidden">
              <table className="w-full text-left text-[11px]">
                <thead className="bg-slate-900 text-[10px] uppercase text-slate-400">
                  <tr>
                    <th className="p-2">Column</th>
                    <th className="p-2">Type</th>
                    <th className="p-2 text-right">Key</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {selectedTable.columns.map((col) => (
                    <tr key={col.name}>
                      <td className="p-2 font-mono text-slate-100">{col.name}</td>
                      <td className="p-2 font-mono text-slate-400">{col.type}</td>
                      <td className="p-2 text-right">
                        {col.is_pk ? (
                          <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[9px] font-bold text-amber-200">
                            PK
                          </span>
                        ) : col.nullable ? (
                          <span className="text-[9px] text-slate-500">NULL</span>
                        ) : (
                          <span className="text-[9px] text-slate-400">NN</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : null}
      </aside>
    </main>
  );
}

function StatTile({ label, value, sub }: { label: string; value: string; sub: string }): React.ReactElement {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
      <div className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold">{label}</div>
      <div className="mt-1 text-lg font-bold text-white">{value}</div>
      <div className="text-[10px] text-slate-500">{sub}</div>
    </div>
  );
}
