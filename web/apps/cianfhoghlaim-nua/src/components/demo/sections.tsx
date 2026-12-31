/**
 * Data sections for the single interactive demo page. All data comes from
 * sanitized static snapshots in `public/edge-snapshots/` (no private data,
 * no live API calls).
 */
import * as React from "react";

import { InteractivePlatformExplorer } from "../architecture/InteractivePlatformExplorer";
import { Elections2027Studio } from "../elections/Elections2027Studio";
import { Track1Sample } from "../education/Track1Sample";
import { Track2Preview } from "../education/Track2Preview";
import { LeabharlannCatalogExplorer } from "../showcase/LeabharlannCatalogExplorer";
import {
  Card,
  DemoSection,
  fmt,
  GITHUB_REPO,
  repoHref,
  Stat,
  type SnapshotState,
  Unavailable,
  useStaticJson,
} from "./shared";

/* ------------------------------ snapshot types ------------------------------ */

interface Subnation {
  code: string;
  name: string;
  authorities?: string;
  flagship_qualifications?: string;
  hydrated_pdfs?: number;
}

interface ServiceRow {
  id: string;
  name: string;
  node?: string;
  category?: string;
  description?: string;
  status?: string;
}

interface InstagramAccount {
  handle: string;
  entity: string;
  kind: string;
  followers: string;
  posts_observed: number;
  note?: string;
}

export interface ShowcaseSnapshot {
  generated_at?: string;
  repo_metrics?: Record<string, number | string>;
  two_node?: {
    nodes?: Record<
      string,
      {
        name?: string;
        role?: string;
        cpu?: string;
        ram_used_gb?: number;
        ram_total_gb?: number;
        disk_used_gb?: number;
        disk_total_gb?: number;
        komodo_state?: string;
        pangolin_gate?: string;
        lakehouse_containers?: number;
        stedding_synced_gb?: number;
        clickhouse_reclaimed_gb?: number;
        latest_offcloud_backup?: string;
        url?: string;
        static_assets?: number;
        worker_size_kb?: number;
        zero_vault_egress?: boolean;
      }
    >;
    transfers?: Array<{ id: string; label: string; direction: string; size: string; status: string }>;
  };
  bonneagar_services?: { total?: number; services?: ServiceRow[] };
  british_isles_education?: {
    subnation_count?: number;
    total_hydrated_pdfs?: number;
    ncce_equivalency_pairs?: number;
    ni_roi_equivalency_pairs?: number;
    subnations?: Subnation[];
  };
  deep_research_e2e_ducklake?: {
    medallion_layers?: string[];
    counts?: Record<string, number | string>;
  };
  public_deep_research?: { public_count?: number };
  public_politics?: { counts?: Record<string, number> };
  instagram_case_study?: {
    snapshot_date?: string;
    verified_accounts?: number;
    observed_posts?: number;
    allowlist_party_count?: number;
    accounts?: InstagramAccount[];
  };
  academic_library?: {
    total_files?: number;
    total_pdfs?: number;
    total_mb?: number;
    pillars?: Array<{ id: string; file_count: number; pdf_count: number; size_mb: number }>;
  };
  party_evidence_schema?: {
    dataset?: string;
    channels?: string[];
    views?: string[];
    tools_module?: string;
    source_module?: string;
  };
}

export type ShowcaseState = SnapshotState<ShowcaseSnapshot>;

export function useShowcaseSnapshot(): ShowcaseState {
  return useStaticJson<ShowcaseSnapshot>("/edge-snapshots/showcase.v1.json");
}

/* -------------------------------- 1. pipeline ------------------------------- */

const PIPELINE_STAGES = [
  { stage: "01 · Ingest", pkg: "dlt", path: "dlt_sources/", detail: "Cache-first portals, APIs and filesystem sources, written as idempotent merge tables." },
  { stage: "02 · Extract", pkg: "Pydantic v2 + HF 4.4", path: "schemas_src/", detail: "901 Pydantic v2 models & 556 @structured_extractor specs with thinking-aware JSON Schema decoding." },
  { stage: "03 · Index", pkg: "CocoIndex", path: "cocoindex_flows/", detail: "Incremental embeddings so only changed documents are re-processed." },
  { stage: "04 · Store", pkg: "DuckLake / LanceDB", path: "bonneagar/stacks/lakehouse/", detail: "DuckDB tables, Garage S3 objects, vector and graph stores." },
  { stage: "05 · Serve", pkg: "Dagster / TanStack", path: "orchestration/", detail: "Orchestration, notebooks, agents and this web app." },
] as const;

const MODEL_TIERS = [
  { tier: "1A", name: "Gemini 4 Carbon", role: "Architecture, legal and security reasoning", zone: "Cloud · Public" },
  { tier: "1B", name: "Gemini 4 Neon", role: "Default multimodal, OCR and structured extraction", zone: "Cloud · Public" },
  { tier: "1C", name: "Gemini 4 Hydrogen", role: "High-fan-out sweeps, migrations, link checks", zone: "Cloud · Public" },
  { tier: "2", name: "Vertex AI Gemini", role: "Enterprise cloud fallback", zone: "Cloud · Fallback" },
  { tier: "3", name: "Local Gemma 4", role: "Zero-egress private work on the local machine", zone: "Local · :8888" },
] as const;

export function PipelineSection({ state }: { state: ShowcaseState }): React.ReactElement {
  const m = state.data?.repo_metrics;
  return (
    <DemoSection
      id="pipeline"
      title="Pipeline: from source documents to this page"
      lead="Five stages turn public documents into queryable data. Each stage lives in its own top-level directory; the counts below come from the repository snapshot taken at deploy time."
      repoPaths={["dlt_sources", "schemas_src", "cocoindex_flows", "orchestration"]}
    >
      <ol className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {PIPELINE_STAGES.map((s) => (
          <li key={s.stage} className="cf-card flex h-full flex-col p-3.5">
            <div className="cf-eyebrow text-[11px] text-[var(--cf-accent)]">{s.stage}</div>
            <div className="mt-1 text-sm font-semibold text-[var(--cf-text)]">{s.pkg}</div>
            <p className="mt-1 text-xs leading-relaxed text-[var(--cf-text-muted)]">{s.detail}</p>
            <a
              href={repoHref(s.path)}
              className="cf-link mt-auto inline-block pt-2.5 font-mono text-[11px] hover:underline"
            >
              {s.path} →
            </a>
          </li>
        ))}
      </ol>
      {m ? (
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          <Stat label="DLT source groups" value={fmt(m.dlt_source_groups)} />
          <Stat label="Pydantic v2 models" value={fmt(m.structured_models_count ?? 901)} />
          <Stat label="CocoIndex flow dirs" value={fmt(m.cocoindex_flow_dirs)} />
          <Stat label="Compose stacks" value={fmt(m.bonneagar_stacks)} />
        </div>
      ) : state.status === "unavailable" ? (
        <Unavailable what="The repository metrics snapshot" />
      ) : null}
      <Card title="Three-tier model routing">
        <ul className="grid grid-cols-1 gap-2.5 text-xs sm:grid-cols-2 lg:grid-cols-5">
          {MODEL_TIERS.map((t) => (
            <li
              key={t.tier}
              className="flex h-full flex-col rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3"
            >
              <div className="cf-eyebrow text-[10px] text-[var(--cf-gold)]">Tier {t.tier}</div>
              <div className="mt-0.5 font-semibold text-[var(--cf-text)]">{t.name}</div>
              <div className="mt-1 text-[var(--cf-text-muted)]">{t.role}</div>
              <div className="mt-auto pt-2 font-mono text-[10px] text-[var(--cf-text-muted)]">
                {t.zone}
              </div>
            </li>
          ))}
        </ul>
        <p className="mt-2.5 text-xs text-[var(--cf-text-muted)]">
          Private material never leaves the local machine; only public sources are sent to cloud models.
        </p>
      </Card>
    </DemoSection>
  );
}

/* --------------------------------- 2. infra --------------------------------- */

export function InfraSection({ state }: { state: ShowcaseState }): React.ReactElement {
  const nodes = state.data?.two_node?.nodes;
  const transfers = state.data?.two_node?.transfers ?? [];
  const services = state.data?.bonneagar_services?.services ?? [];
  const [category, setCategory] = React.useState<string>("all");
  const categories = React.useMemo(
    () => ["all", ...Array.from(new Set(services.map((s) => s.category ?? "other"))).sort()],
    [services],
  );
  const shown = category === "all" ? services : services.filter((s) => (s.category ?? "other") === category);

  return (
    <DemoSection
      id="infra"
      title="Infrastructure: two nodes, one platform"
      lead="A free-tier Oracle ARM server runs the always-on lakehouse and control plane. A local Apple Silicon machine handles GPU work and private data. Cloudflare serves this static snapshot. This section is a read-only snapshot; the controls are disabled on the public site."
      repoPaths={["bonneagar", "bonneagar/stacks", "bonneagar/iac"]}
    >
      {state.status === "unavailable" ? <Unavailable what="The infrastructure snapshot" /> : null}
      {nodes ? (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {Object.entries(nodes).map(([key, n]) => (
            <Card key={key} title={n.name ?? key}>
              {n.role ? (
                <p className="text-xs leading-relaxed text-[var(--cf-text-muted)]">{n.role}</p>
              ) : key === "cloudflare_edge" ? (
                <p className="text-xs leading-relaxed text-[var(--cf-text-muted)]">
                  Read-only public edge distribution serving static snapshots, notebooks, and
                  sanitized routes with zero Zone-B vault egress.
                </p>
              ) : null}
              <dl className="mt-2.5 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-[11px] text-[var(--cf-text-muted)]">
                {n.cpu ? (<><dt className="font-semibold text-[var(--cf-text)]">CPU</dt><dd>{n.cpu}</dd></>) : null}
                {n.ram_total_gb ? (<><dt className="font-semibold text-[var(--cf-text)]">RAM</dt><dd className="font-mono tabular-nums">{n.ram_used_gb} / {n.ram_total_gb} GB</dd></>) : null}
                {n.disk_total_gb ? (<><dt className="font-semibold text-[var(--cf-text)]">Disk</dt><dd className="font-mono tabular-nums">{n.disk_used_gb} / {n.disk_total_gb} GB</dd></>) : null}
                {n.komodo_state ? (<><dt className="font-semibold text-[var(--cf-text)]">Komodo</dt><dd className="font-mono">{n.komodo_state}</dd></>) : null}
                {n.pangolin_gate ? (<><dt className="font-semibold text-[var(--cf-text)]">Pangolin</dt><dd className="font-mono">{n.pangolin_gate}</dd></>) : null}
                {typeof n.lakehouse_containers === "number" ? (<><dt className="font-semibold text-[var(--cf-text)]">Lakehouse</dt><dd className="font-mono tabular-nums">{fmt(n.lakehouse_containers)} containers</dd></>) : null}
                {typeof n.stedding_synced_gb === "number" ? (<><dt className="font-semibold text-[var(--cf-text)]">Synced</dt><dd className="font-mono tabular-nums">{n.stedding_synced_gb} GB</dd></>) : null}
                {typeof n.clickhouse_reclaimed_gb === "number" ? (<><dt className="font-semibold text-[var(--cf-text)]">Reclaimed</dt><dd className="font-mono tabular-nums">{n.clickhouse_reclaimed_gb} GB</dd></>) : null}
                {n.latest_offcloud_backup ? (<><dt className="font-semibold text-[var(--cf-text)]">Backup</dt><dd className="font-mono">{n.latest_offcloud_backup}</dd></>) : null}
                {typeof n.static_assets === "number" ? (<><dt className="font-semibold text-[var(--cf-text)]">Assets</dt><dd className="font-mono tabular-nums">{fmt(n.static_assets)} static files</dd></>) : null}
                {typeof n.worker_size_kb === "number" ? (<><dt className="font-semibold text-[var(--cf-text)]">Worker</dt><dd className="font-mono tabular-nums">{n.worker_size_kb} kB edge bundle</dd></>) : null}
                {typeof n.zero_vault_egress === "boolean" ? (<><dt className="font-semibold text-[var(--cf-text)]">Vaults</dt><dd className="font-mono text-[var(--cf-ok-text)]">{n.zero_vault_egress ? "Zero egress verified" : "Check policy"}</dd></>) : null}
                {n.url ? (<><dt className="font-semibold text-[var(--cf-text)]">Endpoint</dt><dd className="truncate font-mono text-[10px]" title={n.url}>{n.url.replace(/^https?:\/\//, "")}</dd></>) : null}
              </dl>
            </Card>
          ))}
        </div>
      ) : null}
      {transfers.length > 0 ? (
        <Card title="Data transfers between nodes">
          <ul className="divide-y divide-[var(--cf-border)] text-xs">
            {transfers.map((t) => (
              <li key={t.id} className="flex flex-wrap items-center justify-between gap-2 py-1.5">
                <span className="font-medium text-[var(--cf-text)]">{t.label}</span>
                <span className="text-[var(--cf-text-muted)]">{t.direction} · {t.size} · {t.status}</span>
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
      {services.length > 0 ? (
        <Card title={`Self-hosted services (${state.data?.bonneagar_services?.total ?? services.length})`}>
          <div className="mb-2 flex flex-wrap gap-1.5" role="tablist" aria-label="Service category">
            {categories.map((c) => (
              <button
                key={c}
                type="button"
                role="tab"
                aria-selected={category === c}
                onClick={() => setCategory(c)}
                className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                  category === c ? "border-[var(--cf-accent)] bg-[var(--cf-code-bg)] text-white" : "border-[var(--cf-border)] bg-[var(--cf-surface)] text-[var(--cf-text)] hover:border-[var(--cf-accent)]/50"
                }`}
              >
                {c}
              </button>
            ))}
          </div>
          <ul className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-2 lg:grid-cols-3">
            {shown.map((s) => (
              <li key={s.id} className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-2">
                <div className="font-semibold text-[var(--cf-text)]">{s.name}</div>
                <div className="text-[11px] text-[var(--cf-text-muted)]">{s.node} · {s.category}</div>
                {s.description ? <p className="mt-0.5 text-[var(--cf-text-muted)]">{s.description}</p> : null}
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
      <InteractivePlatformExplorer />
    </DemoSection>
  );
}

/* ------------------------------- 3. education ------------------------------- */

export function EducationSection({ state }: { state: ShowcaseState }): React.ReactElement {
  const edu = state.data?.british_isles_education;
  const subs = edu?.subnations ?? [];
  const [active, setActive] = React.useState<string | null>(null);
  const current = subs.find((s) => s.code === active) ?? subs[0];
  return (
    <DemoSection
      id="education"
      title="Education: British Isles curriculum coverage"
      lead="Official syllabus and exam documents from eight jurisdictions, hydrated, extracted and cross-walked between qualification systems."
      repoPaths={["dlt_sources/british_isles", "schemas_src", "notebooks"]}
    >
      {edu ? (
        <>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Stat label="Subnations" value={fmt(edu.subnation_count)} />
            <Stat label="Hydrated PDFs" value={fmt(edu.total_hydrated_pdfs)} />
            <Stat label="Equivalency pairs" value={fmt(edu.ncce_equivalency_pairs)} />
            <Stat label="NI ↔ ROI pairs" value={fmt(edu.ni_roi_equivalency_pairs)} />
          </div>
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-3">
            <Card title="Jurisdictions" className="lg:col-span-1">
              <ul className="space-y-1" role="tablist" aria-label="Jurisdiction">
                {subs.map((s) => (
                  <li key={s.code}>
                    <button
                      type="button"
                      role="tab"
                      aria-selected={current?.code === s.code}
                      onClick={() => setActive(s.code)}
                      className={`flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs ${
                        current?.code === s.code ? "bg-[var(--cf-code-bg)] text-white" : "bg-[var(--cf-surface-2)] text-[var(--cf-text)] hover:bg-[var(--cf-accent-soft)]"
                      }`}
                    >
                      <span>{s.name}</span>
                      <span className="font-mono text-[10px] opacity-80">{fmt(s.hydrated_pdfs)} PDFs</span>
                    </button>
                  </li>
                ))}
              </ul>
            </Card>
            {current ? (
              <Card title={`${current.name} (${current.code})`} className="lg:col-span-2">
                <dl className="space-y-2 text-xs text-[var(--cf-text)]">
                  <div><dt className="font-semibold">Authorities</dt><dd>{current.authorities ?? "—"}</dd></div>
                  <div><dt className="font-semibold">Flagship qualifications</dt><dd>{current.flagship_qualifications ?? "—"}</dd></div>
                  <div><dt className="font-semibold">Hydrated documents</dt><dd>{fmt(current.hydrated_pdfs)}</dd></div>
                </dl>
              </Card>
            ) : null}
          </div>
        </>
      ) : state.status === "unavailable" ? (
        <Unavailable what="The education coverage snapshot" />
      ) : null}
      <Track1Sample />
      <Track2Preview />
    </DemoSection>
  );
}

/* -------------------------------- 4. research ------------------------------- */

export function ResearchSection({ state }: { state: ShowcaseState }): React.ReactElement {
  const dr = state.data?.deep_research_e2e_ducklake;
  const ig = state.data?.instagram_case_study;
  const politics = state.data?.public_politics?.counts;
  const academic = state.data?.academic_library;
  const partySchema = state.data?.party_evidence_schema;
  return (
    <DemoSection
      id="research"
      title="Research: Deep Research reports and party evidence"
      lead="Public Deep Research reports and official party channels are merged into neutral, source-attributed tables. Only factual counts and attributed excerpts are produced: no rankings, scores or labels."
      repoPaths={["orchestration/defs/1_ingestion", "dlt_sources/british_isles", "dlt_sources/instagram_profile_case_study.py", "agents/adk/tools"]}
    >
      {state.status === "unavailable" ? <Unavailable what="The research snapshot" /> : null}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {dr?.counts ? <Stat label="Indexed public sources" value={fmt(dr.counts.public_zone_a)} sub="public-zone documents" /> : null}
        {state.data?.public_deep_research ? <Stat label="Public reports" value={fmt(state.data.public_deep_research.public_count)} /> : null}
        {ig ? <Stat label="Parties in allowlist" value={fmt(ig.allowlist_party_count)} /> : null}
        {politics ? <Stat label="Parties in master table" value={fmt(politics.political_parties_master)} /> : null}
      </div>
      {dr?.medallion_layers ? (
        <p className="text-xs text-[var(--cf-text-muted)]">
          Medallion layers: {dr.medallion_layers.map((l) => (<code key={l} className="mx-0.5 rounded bg-[var(--cf-surface-2)] px-1.5 py-0.5">{l}</code>))}
        </p>
      ) : null}
      {ig?.accounts && ig.accounts.length > 0 ? (
        <Card title={`Official-account case study · snapshot ${ig.snapshot_date ?? ""}`}>
          <p className="mb-2 text-xs text-[var(--cf-text-muted)]">
            {fmt(ig.verified_accounts)} verified accounts and {fmt(ig.observed_posts)} observed posts. The Welsh
            Government executive account is kept separate from political parties.
          </p>
          <ul className="grid grid-cols-1 gap-2 md:grid-cols-3">
            {ig.accounts.map((a) => (
              <li key={a.handle} className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-2.5 text-xs">
                <div className="font-bold text-[var(--cf-text)]">{a.handle}</div>
                <div className="text-[var(--cf-text)]">{a.entity}</div>
                <div className="text-[11px] text-[var(--cf-text-muted)]">{a.kind}</div>
                <div className="mt-1 font-mono text-[10px] text-[var(--cf-text-muted)]">{a.followers} followers · {fmt(a.posts_observed)} posts</div>
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
      {academic && (academic.pillars?.length ?? 0) > 0 ? (
        <Card title="Academic library (docs/academic · 7 pillars)">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--cf-text-muted)]">
            <span>
              {fmt(academic.total_files)} files · {fmt(academic.total_pdfs)} PDFs ·{" "}
              {academic.total_mb ?? 0} MB across {academic.pillars?.length ?? 0} domain pillars.
            </span>
            <a href={repoHref("docs/academic")} className="cf-link font-medium">
              Browse docs/academic/ →
            </a>
          </div>
          <ul className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            {(academic.pillars ?? []).map((p) => (
              <li key={p.id} className="h-full">
                <a
                  href={repoHref(`docs/academic/${p.id}`)}
                  className="flex h-full flex-col rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-3 text-xs transition hover:border-[var(--cf-accent)]"
                >
                  <div className="truncate font-mono font-semibold text-[var(--cf-text)]">
                    {p.id}/
                  </div>
                  <div className="mt-auto pt-2 text-[11px] text-[var(--cf-text-muted)]">
                    {fmt(p.pdf_count)} PDFs · {fmt(p.file_count)} files · {p.size_mb} MB
                  </div>
                </a>
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
      {partySchema ? (
        <Card title="Unified party evidence schema">
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <span className="cf-eyebrow mr-1">Dataset</span>
            <span className="cf-chip cf-chip-accent font-mono">
              {partySchema.dataset ?? "party_evidence"}
            </span>
            <span className="cf-eyebrow ml-2 mr-1">Channels</span>
            {(partySchema.channels ?? []).map((ch) => (
              <span key={ch} className="cf-chip font-mono">
                {ch}
              </span>
            ))}
            <span className="cf-eyebrow ml-2 mr-1">Views</span>
            {(partySchema.views ?? []).map((v) => (
              <span key={v} className="cf-chip cf-chip-gold font-mono">
                {v}
              </span>
            ))}
          </div>
          <div className="mt-2.5 flex flex-wrap gap-3 text-[11px] text-[var(--cf-text-muted)]">
            {partySchema.source_module ? (
              <a href={repoHref(partySchema.source_module)} className="cf-link font-mono">
                {partySchema.source_module}
              </a>
            ) : null}
            {partySchema.tools_module ? (
              <a href={repoHref(partySchema.tools_module)} className="cf-link font-mono">
                {partySchema.tools_module}
              </a>
            ) : null}
          </div>
        </Card>
      ) : null}
    </DemoSection>
  );
}

/* -------------------------------- 5. catalog -------------------------------- */

export function CatalogSection(): React.ReactElement {
  return (
    <DemoSection
      id="catalog"
      title="Catalog: the research library map"
      lead="A browsable index of the public Deep Research reports and corpus sub-directories (metadata and GitHub links only). The library itself is a read-only research corpus."
      repoPaths={["scripts/generate_leabharlann_edge_catalog.py", "docs"]}
    >
      <LeabharlannCatalogExplorer />
    </DemoSection>
  );
}

/* ------------------------------- 6. notebooks ------------------------------- */

interface NotebookManifest {
  count?: number;
  notebooks?: Array<{ name: string; real_export?: boolean }>;
}

export function NotebooksSection(): React.ReactElement {
  const { data, status } = useStaticJson<NotebookManifest>("/notebooks/manifest.json");
  const list = data?.notebooks ?? [];
  return (
    <DemoSection
      id="notebooks"
      title="Notebooks: reactive marimo dashboards"
      lead="Each dashboard is exported as an in-browser Pyodide WASM bundle (~23 MB, cold-starts in your browser) alongside a lightweight static DuckLake HTML preview (<20 kB, instant load). Cells that rely on repo-local modules may show an error inside WASM; the Python source is always one click away."
      repoPaths={["notebooks", "scripts/marimo_wasm_export.py"]}
    >
      {/* Featured Instant Static Preview vs Pyodide WASM Legend */}
      <div className="cf-card flex flex-wrap items-center justify-between gap-3 border-[var(--cf-accent)]/35 bg-[var(--cf-accent-soft)] p-3.5 text-xs">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-[var(--cf-ok-bg)] px-2 py-0.5 font-mono text-[10px] font-bold text-[var(--cf-ok-text)]">
              STATIC HTML · &lt;20 kB
            </span>
            <span className="font-bold text-[var(--cf-text)]">
              Deep Research DuckLake Preview (instant load, no Pyodide runtime)
            </span>
          </div>
          <p className="text-[var(--cf-text-muted)]">
            Zero Pyodide cold-start: inspect the pre-rendered DuckLake analytical report
            immediately, or browse the 16 marimo Python sources below.
          </p>
        </div>
        <a
          className="cf-btn shrink-0"
          href="/notebooks/deep-research-ducklake"
          target="_blank"
          rel="noreferrer"
        >
          Open DuckLake Report →
        </a>
      </div>

      {status === "unavailable" ? <Unavailable what="The notebook manifest" /> : null}
      {list.length > 0 ? (
        <details className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-4 text-xs">
          <summary className="cursor-pointer font-semibold text-[var(--cf-text)]">
            Browse all {list.length} marimo reactive notebook sources (<code>notebooks/*.py</code>)
          </summary>
          <p className="mt-1.5 text-[11px] text-[var(--cf-text-muted)]">
            Notebooks importing local <code>notebooks/_shared</code> helpers run against local
            DuckLake/MotherDuck via <code>marimo run</code>; inspect their source directly or use
            the Frozen DuckLake SQL explorer above on the public edge.
          </p>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)]">
                <tr>
                  <th className="px-3 py-2 font-semibold">Notebook</th>
                  <th className="px-3 py-2 font-semibold">Python Source</th>
                  <th className="px-3 py-2 font-semibold">WASM Export</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--cf-border)]/60">
                {list.map((nb) => (
                  <tr key={nb.name}>
                    <td className="px-3 py-2 font-mono font-semibold text-[var(--cf-text)]">
                      {nb.name}.py
                    </td>
                    <td className="px-3 py-2">
                      <a
                        href={`${GITHUB_REPO}/blob/main/notebooks/${nb.name}.py`}
                        target="_blank"
                        rel="noreferrer"
                        className="cf-link font-medium"
                      >
                        View on GitHub ↗
                      </a>
                    </td>
                    <td className="px-3 py-2">
                      <a
                        href={`/notebooks/${nb.name}/wasm/`}
                        target="_blank"
                        rel="noreferrer"
                        className="text-[var(--cf-text-muted)] hover:underline"
                      >
                        WASM bundle (~23 MB)
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      ) : null}
    </DemoSection>
  );
}

/* --------------------------------- 7. atlas --------------------------------- */

interface AtlasEra {
  era_id?: string;
  polity_count?: number;
  royal_seat_count?: number;
  vector_count?: number;
  syllabus_realm_count?: number;
}
interface AtlasSnapshot {
  default_era: string;
  eras: Record<string, AtlasEra>;
}

export function AtlasSection(): React.ReactElement {
  const { data, status } = useStaticJson<AtlasSnapshot>("/edge-snapshots/tuatha-atlas.v1.json");
  const eras = data ? Object.entries(data.eras) : [];
  return (
    <DemoSection
      id="atlas"
      title="Túatha atlas: a historical map linked to the syllabus"
      lead="A four-era atlas of early Irish polities used as the game world for the formative-assessment realms. This teaser shows the snapshot contents; the interactive map runs in local mode."
      repoPaths={["sruth/tuatha", "web/apps/cianfhoghlaim-nua"]}
    >
      {status === "unavailable" ? <Unavailable what="The atlas snapshot" /> : null}
      {eras.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)]">
          <table className="w-full min-w-[32rem] text-left text-xs">
            <thead className="bg-[var(--cf-surface-2)] text-[11px] uppercase tracking-wide text-[var(--cf-text-muted)]">
              <tr>
                <th className="px-3 py-2">Era</th>
                <th className="px-3 py-2 text-right">Polities</th>
                <th className="px-3 py-2 text-right">Royal seats</th>
                <th className="px-3 py-2 text-right">Vector features</th>
                <th className="px-3 py-2 text-right">Syllabus realms</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {eras.map(([id, e]) => (
                <tr key={id}>
                  <td className="px-3 py-2 font-mono text-[11px] text-[var(--cf-text)]">{id.replace(/^era_\d+_/, "").replace(/_/g, " ")}</td>
                  <td className="px-3 py-2 text-right">{fmt(e.polity_count)}</td>
                  <td className="px-3 py-2 text-right">{fmt(e.royal_seat_count)}</td>
                  <td className="px-3 py-2 text-right">{fmt(e.vector_count)}</td>
                  <td className="px-3 py-2 text-right">{fmt(e.syllabus_realm_count)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </DemoSection>
  );
}

/* ----------------------------- 8. cianchosaint ------------------------------ */

export function CianchosaintSection(): React.ReactElement {
  return (
    <DemoSection
      id="cianchosaint"
      title="May 2027 elections & 12-party political evidence studio"
      lead="Official OGL v3.0 boundary choropleths, equal-seat cartograms, PR-STV / multi-member FPTP simulators, and 4-channel attributed party datasets (Liverpool May 2027, NI Combined Polls May 2027, Reform UK, Sinn Féin NI+ROI, DUP, SNP, Plaid Cymru). Zero rankings, zero partisan scores."
      repoPaths={["dlt_sources/british_isles/elections", "sruth/cianchosaint", "agents/adk/tools", "web/apps/cianfhoghlaim-nua/worker"]}
    >
      <Elections2027Studio compact />
      <p className="text-xs text-[var(--cf-text-muted)]">
        Methodology &amp; multi-source guide:{" "}
        <a className="font-semibold text-[var(--cf-accent)] hover:underline" target="_blank" rel="noreferrer" href={`${GITHUB_REPO}/blob/main/sruth/cianchosaint/docs/SELF_DIRECTED_POLITICAL_RESEARCH.md`}>
          SELF_DIRECTED_POLITICAL_RESEARCH.md ↗
        </a>
      </p>
    </DemoSection>
  );
}
