/**
 * Track 1 sample: what the British Isles education pipeline actually extracted.
 *
 * Data comes from the sanitized edge snapshot (`/api/edge/showcase` -> `track1_education`).
 * Rules: official public excerpts only; private academic corpora appear as counts; illustrative
 * fixtures are always labelled; the pilot size is always shown.
 */
import * as React from "react";

type Coverage = { subnation: string; pdfs_available_locally: number; docs_extracted: number; fixture_docs: number; status: string };
type Sample = { subnation: string; subject: string; doc_kind: string; language: string; title: string; excerpt: string; ocr_backend: string; capability: string };
type Hit = { subnation: string; subject: string; doc_kind: string; title: string; excerpt: string; score: number | null; is_fixture: boolean };
type Search = { id: string; query: string; hits: Hit[] };
type Pt = { x: number; y: number; s: string; k: string; f: boolean };
type Track1 = {
  status?: string;
  generated_at?: string;
  pilot?: { limit_per_group: number; note: string };
  model?: { name: string; dim: number; offline_only: boolean };
  counts?: Record<string, number | string[]>;
  mix?: { ocr_backends: Record<string, number>; capabilities: Record<string, number> };
  coverage?: Coverage[];
  samples?: Sample[];
  searches?: Search[];
  map?: { method: string; points: Pt[]; private_aggregate_points: number };
};

const SUB_COLORS: Record<string, string> = {
  ie: "#059669", eng: "#2563eb", ni: "#d97706", sct: "#7c3aed",
  wls: "#dc2626", im: "#0891b2", je: "#db2777", gg: "#65a30d",
};
const NOT_SCRAPED = { label: "not yet scraped", cls: "bg-[var(--cf-surface-2)] text-[var(--cf-text)]" };
const STATUS_STYLE: Record<string, { label: string; cls: string }> = {
  real_extraction: { label: "real extraction", cls: "bg-[var(--cf-data-bg)] text-[var(--cf-data)]" },
  illustrative_fixture: { label: "illustrative fixture", cls: "bg-[var(--cf-gold-bg)] text-[var(--cf-gold)]" },
  not_yet_scraped: { label: "not yet scraped", cls: "bg-[var(--cf-surface-2)] text-[var(--cf-text)]" },
};

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] px-3 py-2">
      <div className="text-lg font-bold tabular-nums text-[var(--cf-text)]">{value}</div>
      <div className="text-[11px] uppercase tracking-wide text-[var(--cf-text-muted)]">{label}</div>
    </div>
  );
}

function EmbeddingMap({ points }: { points: Pt[] }) {
  const [hover, setHover] = React.useState<Pt | null>(null);
  return (
    <div className="space-y-2">
      <svg viewBox="-1.1 -1.1 2.2 2.2" className="h-72 w-full rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]" role="img"
        aria-label="2-D projection of public Track 1 chunk embeddings coloured by subnation">
        {points.map((p, i) => (
          <circle key={i} cx={p.x} cy={-p.y} r={p.f ? 0.03 : 0.022} fill={SUB_COLORS[p.s] ?? "#64748b"}
            fillOpacity={0.7} stroke={p.f ? "#111827" : "none"} strokeWidth={0.008}
            onMouseEnter={() => setHover(p)} onMouseLeave={() => setHover(null)} />
        ))}
      </svg>
      <div className="flex flex-wrap items-center gap-2 text-[11px] text-[var(--cf-text-muted)]">
        {Object.entries(SUB_COLORS).map(([k, c]) => (
          <span key={k} className="inline-flex items-center gap-1">
            <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: c }} />{k.toUpperCase()}
          </span>
        ))}
        <span className="ml-auto">{hover ? `${hover.s.toUpperCase()} · ${hover.k}${hover.f ? " · fixture" : ""}` : "hover a point"}</span>
      </div>
    </div>
  );
}

import { IS_PUBLIC_DEMO_MODE } from "../CianfhoghlaimOS";

export function Track1Sample() {
  const [t1, setT1] = React.useState<Track1 | null>(null);
  const [err, setErr] = React.useState<string | null>(null);
  const [active, setActive] = React.useState(0);

  React.useEffect(() => {
    const url = IS_PUBLIC_DEMO_MODE ? "/edge-snapshots/showcase.v1.json" : "/api/edge/showcase";
    fetch(url)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .then((j) => setT1((j.track1_education ?? null) as Track1 | null))
      .catch((e) => setErr(String(e)));
  }, []);

  if (err) return null;
  if (!t1 || t1.status === "not_generated" || !t1.counts) return null;

  const c = t1.counts as Record<string, number>;
  const search = t1.searches?.[active];

  return (
    <section className="space-y-4 rounded-xl border border-[var(--cf-data)]/40 bg-[var(--cf-data-bg)] p-4" aria-labelledby="track1-h">
      <header className="space-y-1">
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
          <span className="rounded-full bg-[var(--cf-accent)] px-2.5 py-0.5 text-white">TRACK 1 · PILOT SAMPLE</span>
          <span className="rounded-full bg-[var(--cf-surface)] px-2.5 py-0.5 text-[var(--cf-text)] ring-1 ring-slate-300">
            {t1.model?.name} · {t1.model?.dim}-d · local only
          </span>
        </div>
        <h2 id="track1-h" className="text-xl font-bold tracking-tight">British Isles education pipeline — what was extracted</h2>
        <p className="max-w-3xl text-xs text-[var(--cf-text)]">
          {t1.pilot?.note} Excerpts are shown only from official public documents; private academic material is
          counted but never displayed.
        </p>
      </header>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
        <Stat label="documents" value={c.documents} />
        <Stat label="768-d chunks" value={c.chunks} />
        <Stat label="marking schemes" value={c.marking_schemes} />
        <Stat label="graph nodes / edges" value={`${c.kg_nodes} / ${c.kg_edges}`} />
        <Stat label="illustrative fixtures" value={c.fixture_documents} />
        <Stat label="PDFs indexed (full corpus)" value={c.corpus_indexed_pdfs} />
      </div>

      <div>
        <h3 className="mb-1 text-sm font-semibold">Coverage by jurisdiction</h3>
        <div className="grid gap-1.5 sm:grid-cols-2 lg:grid-cols-4">
          {t1.coverage?.map((cv) => {
            const st = STATUS_STYLE[cv.status] ?? NOT_SCRAPED;
            return (
              <div key={cv.subnation} className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold" style={{ color: SUB_COLORS[cv.subnation] }}>{cv.subnation.toUpperCase()}</span>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${st.cls}`}>{st.label}</span>
                </div>
                <div className="mt-1 text-[var(--cf-text-muted)]">
                  {cv.docs_extracted} extracted · {cv.fixture_docs} fixture · {cv.pdfs_available_locally} PDFs on disk
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div>
          <h3 className="mb-1 text-sm font-semibold">Semantic search (precomputed, real results)</h3>
          <div className="mb-2 flex flex-wrap gap-1.5">
            {t1.searches?.map((s, i) => (
              <button key={s.id} type="button" onClick={() => setActive(i)}
                className={`rounded-full px-2.5 py-1 text-[11px] ring-1 ${i === active ? "bg-[var(--cf-code-bg)] text-white ring-slate-900" : "bg-[var(--cf-surface)] text-[var(--cf-text)] ring-slate-300 hover:bg-[var(--cf-surface-2)]"}`}>
                {s.query}
              </button>
            ))}
          </div>
          <ol className="space-y-1.5">
            {search?.hits.map((h, i) => (
              <li key={i} className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-2 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold">{h.subnation.toUpperCase()} · {h.subject} · {h.doc_kind}</span>
                  <span className="tabular-nums text-[var(--cf-text-muted)]">{h.score ?? "—"}{h.is_fixture ? " · fixture" : ""}</span>
                </div>
                <div className="text-[var(--cf-text-muted)]">{h.title}</div>
                <p className="mt-0.5 text-[var(--cf-text)]">{h.excerpt}</p>
              </li>
            ))}
          </ol>
          <p className="mt-1 text-[11px] text-[var(--cf-text-muted)]">Live query embedding needs the model, which runs on the MacBook, so queries here are precomputed.</p>
        </div>
        <div>
          <h3 className="mb-1 text-sm font-semibold">Embedding map (public chunks)</h3>
          {t1.map && <EmbeddingMap points={t1.map.points} />}
          <p className="mt-1 text-[11px] text-[var(--cf-text-muted)]">
            {t1.map?.method}. {t1.map?.private_aggregate_points} private-corpus chunks are indexed but not plotted.
          </p>
        </div>
      </div>

      <div>
        <h3 className="mb-1 text-sm font-semibold">Extraction samples</h3>
        <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
          {t1.samples?.slice(0, 6).map((s, i) => (
            <article key={i} className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] p-2.5 text-xs">
              <div className="mb-1 flex flex-wrap gap-1 text-[10px] font-semibold">
                <span className="rounded bg-[var(--cf-code-bg)] px-1.5 py-0.5 text-white">{s.subnation.toUpperCase()}</span>
                <span className="rounded bg-[var(--cf-surface-2)] px-1.5 py-0.5">{s.subject}</span>
                <span className="rounded bg-[var(--cf-accent-soft)] px-1.5 py-0.5 text-[var(--cf-accent-strong)]">{s.ocr_backend} · {s.capability}</span>
              </div>
              <div className="font-medium text-[var(--cf-text)]">{s.title}</div>
              <p className="mt-0.5 text-[var(--cf-text-muted)]">{s.excerpt}</p>
            </article>
          ))}
        </div>
      </div>

      <footer className="text-[11px] text-[var(--cf-text-muted)]">
        Generated {t1.generated_at?.slice(0, 16).replace("T", " ")} UTC · marking schemes are heuristic extractions
        ({(c as unknown as { marking_schemes_extraction_mode?: string[] }).marking_schemes_extraction_mode?.join(", ") ?? "see snapshot"}).
      </footer>
    </section>
  );
}
