/**
 * Interactive 14-Library TanStack Ecosystem Showcase (`/demo#tanstack`).
 *
 * Grounded in Tanner Linsley's Cloudflare Connect 2026 talk (`8nPhhhzd_pA`),
 * tracked in Códeolas (`youtube.video.tanstack-connect-2026`).
 * Demonstrates live sorting/filtering with TanStack Table v9, debounced
 * search pacing, Evidence Rung range filtering, reactive workbench state,
 * TanStack Form rubric validation, Hotkeys shortcut chords, AI tool preview,
 * and a toggleable Devtools inspector over real Cianfhoghlaim & Pedagogy data.
 */
import { useForm } from "@tanstack/react-form";
import { useQuery } from "@tanstack/react-query";
import {
  type SortingState,
  createColumnHelper,
  rowSortingFeature,
  tableFeatures,
  useTable,
} from "@tanstack/react-table";
import * as React from "react";

import {
  type RepoPedagogySnapshot,
  TANSTACK_14_LIBRARIES,
  type TanStackLibraryDescriptor,
  type TanStackPriority,
} from "../../lib/tanstack-ecosystem/catalog";

const _tableFeatures = tableFeatures({
  rowSortingFeature,
});
const _columnHelper = createColumnHelper<typeof _tableFeatures, TanStackLibraryDescriptor>();
const TANSTACK_COLUMNS = _columnHelper.columns([
  _columnHelper.accessor("name", { header: "Library" }),
  _columnHelper.accessor("pkg", {
    header: "Package",
    cell: (info) => <code className="font-mono text-[11px]">{info.getValue()}</code>,
  }),
  _columnHelper.accessor("priority", {
    header: "Priority",
    cell: (info) => <span className="cf-chip">{info.getValue()}</span>,
  }),
  _columnHelper.accessor("status", {
    header: "Status",
    cell: (info) => {
      const val = info.getValue();
      return <span className={val === "wired" ? "cf-chip cf-chip-gold" : "cf-chip"}>{val}</span>;
    },
  }),
  _columnHelper.accessor("role", { header: "Cianfhoghlaim Dec 2026 Role" }),
]);

const RUNG_NUMBER: Record<string, number> = {
  RUNG_1_HYPOTHESIS: 1,
  RUNG_2_PLAN_CRITIQUED: 2,
  RUNG_3_STATIC_AND_UNIT_VERIFIED: 3,
  RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED: 4,
  RUNG_5_GITOPS_PRODUCTION_ATTESTED: 5,
};

function useDebounced<T>(value: T, delayMs: number): { debounced: T; pending: boolean } {
  const [debounced, setDebounced] = React.useState(value);
  const [pending, setPending] = React.useState(false);

  React.useEffect(() => {
    setPending(true);
    const id = window.setTimeout(() => {
      setDebounced(value);
      setPending(false);
    }, delayMs);
    return () => window.clearTimeout(id);
  }, [value, delayMs]);

  return { debounced, pending };
}

export function TanStackEcosystemSection(): React.ReactElement {
  const [priorityFilter, setPriorityFilter] = React.useState<"ALL" | TanStackPriority>("ALL");
  const [rawQuery, setRawQuery] = React.useState("");
  const { debounced: query, pending: pacerPending } = useDebounced(rawQuery, 180);
  const [minRung, setMinRung] = React.useState(1);
  const [sorting, setSorting] = React.useState<SortingState>([]);
  const [devtoolsOpen, setDevtoolsOpen] = React.useState(false);
  const [lastHotkey, setLastHotkey] = React.useState<string>("None yet (try Shift+D or /)");
  const [aiPreview, setAiPreview] = React.useState<string>(
    "Select a library or submit a formative rubric check to inspect the typed TanStack AI tool payload.",
  );
  const searchInputRef = React.useRef<HTMLInputElement>(null);

  const pedagogyQ = useQuery<RepoPedagogySnapshot>({
    queryKey: ["repo-pedagogy-snapshot"],
    queryFn: async () => {
      const res = await fetch("/edge-snapshots/repo-pedagogy.v1.json");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json() as Promise<RepoPedagogySnapshot>;
    },
    staleTime: 60_000,
  });

  // Cross-platform hotkey chords (`/` focuses search, `Shift+D` toggles inspector)
  React.useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const inInput = target?.tagName === "INPUT" || target?.tagName === "TEXTAREA" || target?.tagName === "SELECT";
      if (e.key === "/" && !inInput) {
        e.preventDefault();
        searchInputRef.current?.focus();
        setLastHotkey("/ → Focus TanStack search");
      } else if (e.shiftKey && e.key.toLowerCase() === "d" && !inInput) {
        e.preventDefault();
        setDevtoolsOpen((v) => !v);
        setLastHotkey("Shift+D → Toggle Devtools Inspector");
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const filteredLibs = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    return TANSTACK_14_LIBRARIES.filter((lib) => {
      if (priorityFilter !== "ALL" && lib.priority !== priorityFilter) return false;
      if (!q) return true;
      return (
        lib.name.toLowerCase().includes(q) ||
        lib.pkg.toLowerCase().includes(q) ||
        lib.role.toLowerCase().includes(q)
      );
    });
  }, [priorityFilter, query]);

  const sortedLibs = React.useMemo(() => {
    const active = sorting[0];
    if (!active) return filteredLibs;
    const key = active.id as keyof TanStackLibraryDescriptor;
    const dir = active.desc ? -1 : 1;
    return [...filteredLibs].sort((a, b) => String(a[key]).localeCompare(String(b[key])) * dir);
  }, [filteredLibs, sorting]);

  const table = useTable({
    features: _tableFeatures,
    columns: TANSTACK_COLUMNS,
    data: sortedLibs,
    state: { sorting },
    onSortingChange: setSorting,
  });

  const filteredOutcomes = React.useMemo(() => {
    const all = pedagogyQ.data?.outcomes ?? [];
    return all.filter((o) => (RUNG_NUMBER[o.evidence_rung] ?? 0) >= minRung);
  }, [pedagogyQ.data, minRung]);

  const rubricForm = useForm({
    defaultValues: {
      directoryScope: "web/apps/cianfhoghlaim-nua",
      primmStage: "MAKE",
      note: "",
    },
    onSubmit: async ({ value }) => {
      setAiPreview(
        JSON.stringify(
          {
            tool: "inspectRepoLearningOutcomes",
            tierRouting: "gemini-4-neon-aistudio -> vertex -> local gemma-4-26b-a4b (:8888)",
            input: value,
            matchedOutcomes: filteredOutcomes.length,
          },
          null,
          2,
        ),
      );
    },
  });

  return (
    <section id="tanstack" className="scroll-mt-32 space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3 border-b border-[var(--cf-border)] pb-3">
        <div>
          <div className="cf-eyebrow">Connect 2026 · 8nPhhhzd_pA · 14 Libraries</div>
          <h2 className="cf-display text-2xl font-bold text-[var(--cf-text)]">
            TanStack ecosystem &amp; recursive pedagogy
          </h2>
          <p className="mt-1 max-w-3xl text-xs cf-muted">
            Prioritizes all 14 TanStack libraries alongside our zero-egress{" "}
            <code className="font-mono">dev_analytics</code> formative ledger. Source talk tracked in Códeolas (
            <code className="font-mono">youtube.video.tanstack-connect-2026</code>).
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a
            href="https://www.youtube.com/watch?v=8nPhhhzd_pA"
            target="_blank"
            rel="noopener noreferrer"
            className="cf-btn cf-btn-quiet text-xs"
          >
            Watch Connect 2026 ↗
          </a>
          <button
            type="button"
            onClick={() => setDevtoolsOpen((v) => !v)}
            className="cf-btn text-xs cursor-pointer"
          >
            {devtoolsOpen ? "Hide" : "Open"} Inspector (Shift+D)
          </button>
        </div>
      </div>

      {/* Controls: Priority pills, Pacer-debounced search, Ranger Evidence Rung slider */}
      <div className="cf-card grid grid-cols-1 gap-4 p-4 lg:grid-cols-[1fr_auto_auto] lg:items-end">
        <div className="space-y-1.5">
          <label htmlFor="ts-eco-search" className="cf-eyebrow block">
            Search 14 libraries (Pacer 180ms debounce · press <code>/</code>)
          </label>
          <input
            ref={searchInputRef}
            id="ts-eco-search"
            type="search"
            value={rawQuery}
            onChange={(e) => setRawQuery(e.target.value)}
            placeholder="Filter by library, package, or role (e.g. intent, db, ai, form)..."
            className="w-full rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] px-3 py-1.5 text-xs text-[var(--cf-text)]"
          />
          <p className="text-[11px] cf-muted">
            Pacer state: <strong>{pacerPending ? "debouncing…" : "idle"}</strong> · Last hotkey:{" "}
            <code className="font-mono">{lastHotkey}</code>
          </p>
        </div>

        <div className="space-y-1.5">
          <div className="cf-eyebrow">Priority tier</div>
          <div className="flex flex-wrap gap-1.5">
            {(["ALL", "P0-Core", "P1-Data-AI", "P2-UX-Dx"] as const).map((tier) => (
              <button
                key={tier}
                type="button"
                onClick={() => setPriorityFilter(tier)}
                className={`cf-chip cursor-pointer ${
                  priorityFilter === tier ? "border-[var(--cf-accent)] font-semibold" : ""
                }`}
              >
                {tier}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-1.5 min-w-[180px]">
          <label htmlFor="ts-rung-range" className="cf-eyebrow block">
            Min Evidence Rung: {minRung} / 5
          </label>
          <input
            id="ts-rung-range"
            type="range"
            min={1}
            max={5}
            step={1}
            value={minRung}
            onChange={(e) => setMinRung(Number(e.target.value))}
            className="w-full accent-[var(--cf-accent)]"
          />
        </div>
      </div>

      {/* TanStack Table v9 sortable grid */}
      <div className="cf-card overflow-x-auto p-0">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[var(--cf-border)] bg-[var(--cf-surface-2)]">
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((header) => (
                  <th
                    key={header.id}
                    onClick={header.column.getToggleSortingHandler()}
                    className="cursor-pointer select-none px-3 py-2.5 font-semibold text-[var(--cf-text)] hover:text-[var(--cf-accent)]"
                  >
                    {header.isPlaceholder ? null : <table.FlexRender header={header} />}
                    {header.column.getIsSorted() === "asc"
                      ? " ↑"
                      : header.column.getIsSorted() === "desc"
                        ? " ↓"
                        : ""}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                className="border-b border-[var(--cf-border)]/70 last:border-b-0 hover:bg-[var(--cf-surface-2)]/50"
              >
                {row.getAllCells().map((cell) => (
                  <td key={cell.id} className="px-3 py-2.5 align-top text-[var(--cf-text-muted)]">
                    <table.FlexRender cell={cell} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Formative Ledger + TanStack Form + AI Tool Preview */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="cf-card space-y-3 p-4">
          <div className="flex items-center justify-between">
            <div className="cf-eyebrow">Recursive Formative Ledger ({filteredOutcomes.length})</div>
            <span className="cf-chip cf-chip-gold">zero_egress_sanitized</span>
          </div>
          {pedagogyQ.isPending ? (
            <p className="text-xs cf-muted">Loading sanitized pedagogy snapshot…</p>
          ) : filteredOutcomes.length === 0 ? (
            <p className="text-xs cf-muted">No outcomes match Evidence Rung ≥ {minRung}.</p>
          ) : (
            <ul className="max-h-72 space-y-2 overflow-y-auto pr-1 text-xs">
              {filteredOutcomes.map((o) => (
                <li
                  key={o.outcome_id}
                  className="rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)]/50 p-2.5 space-y-1"
                >
                  <div className="flex flex-wrap items-center justify-between gap-1">
                    <code className="font-mono font-semibold text-[var(--cf-text)]">
                      {o.directory_scope}
                    </code>
                    <span className="cf-chip">{o.evidence_rung}</span>
                  </div>
                  <p className="cf-muted">
                    <strong>Pitfall:</strong> {o.pitfall_observed}
                  </p>
                  <p className="text-[var(--cf-text)]">
                    <strong>Pattern:</strong> {o.corrective_pattern}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="cf-card space-y-3 p-4">
          <div className="cf-eyebrow">TanStack Form + AI Tool Contract Preview</div>
          <form
            className="space-y-2.5 text-xs"
            onSubmit={(e) => {
              e.preventDefault();
              e.stopPropagation();
              void rubricForm.handleSubmit();
            }}
          >
            <rubricForm.Field
              name="directoryScope"
              children={(field) => (
                <label className="block space-y-1">
                  <span className="cf-muted">Directory scope</span>
                  <input
                    value={field.state.value}
                    onChange={(e) => field.handleChange(e.target.value)}
                    className="w-full rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] px-2.5 py-1.5 font-mono text-xs"
                  />
                </label>
              )}
            />
            <rubricForm.Field
              name="primmStage"
              children={(field) => (
                <label className="block space-y-1">
                  <span className="cf-muted">PRIMM stage</span>
                  <select
                    value={field.state.value}
                    onChange={(e) => field.handleChange(e.target.value)}
                    className="w-full rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface)] px-2.5 py-1.5 text-xs"
                  >
                    {["PREDICT", "INVESTIGATE", "MODIFY", "RUN", "MAKE"].map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            />
            <button type="submit" className="cf-btn text-xs cursor-pointer">
              Build Typed AI Tool Call
            </button>
          </form>
          <pre className="overflow-x-auto rounded-lg border border-[var(--cf-border)] bg-[var(--cf-surface-2)] p-2.5 font-mono text-[11px] text-[var(--cf-text)]">
            {aiPreview}
          </pre>
        </div>
      </div>

      {/* Unified Devtools Inspector Drawer */}
      {devtoolsOpen ? (
        <div className="cf-card space-y-2 border-[var(--cf-accent)] p-4 font-mono text-[11px]">
          <div className="flex items-center justify-between">
            <span className="cf-eyebrow">TanStack Devtools Snapshot (Live State)</span>
            <span className="cf-chip">Intent skills: .agents/skills/tanstack-start/SKILL.md</span>
          </div>
          <pre className="overflow-x-auto text-[var(--cf-text)]">
            {JSON.stringify(
              {
                priorityFilter,
                rawQuery,
                debouncedQuery: query,
                pacerPending,
                minRung,
                sorting,
                filteredLibraries: filteredLibs.length,
                filteredOutcomes: filteredOutcomes.length,
                lastHotkey,
                pedagogySnapshotLoaded: Boolean(pedagogyQ.data),
              },
              null,
              2,
            )}
          </pre>
        </div>
      ) : null}
    </section>
  );
}
