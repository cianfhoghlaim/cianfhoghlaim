/**
 * Explicit TanStack Router tree for cianfhoghlaim-nua (:3087)
 * Connects all 6 audience tabs (Student, Educator, Researcher, Author, MMO, Admin)
 * to live NI (CCEA KS3, GCSE, GCE A-Level + DENI) & ROI (NCCA/SEC JC, TY, LC + DoE)
 * English-Medium Secondary School Lakehouse endpoints (`/api/curriculum/ni-roi/*`).
 */
import {
  CurriculumCompare,
  ExamPaperCardGrid,
  KCWeightsBar,
  StudyPlanCard,
  SubjectCardGrid,
  WeekTimeline,
  type SubjectCardData,
} from "@cianfhoghlaim/a2ui";
import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import {
  Link,
  Navigate,
  Outlet,
  createRootRoute,
  createRoute,
  createRouter,
  useNavigate,
  useParams,
} from "@tanstack/react-router";
import * as React from "react";

import { AuthorLandingPage } from "./routes/(author)/index";
import { CianchosaintHubPage } from "./routes/(researcher)/cianchosaint";
import { CiandlitheHubPage } from "./routes/(researcher)/ciandlithe/index";
import { ResearcherLandingPage } from "./routes/(researcher)/index";
import { CianfhoghlaimOS, IS_PUBLIC_DEMO_MODE } from "./components/CianfhoghlaimOS";
import { CopilotKitProvider } from "./copilot/CopilotKitProvider";
import { useStudyPlan } from "./hooks/useStudyPlan";

const lazyPage = (loader: () => Promise<{ default: React.ComponentType<Record<string, never>> }>) => {
  const LazyComp = React.lazy(loader);
  return function LazyRouteWrapper(): React.ReactElement {
    return (
      <React.Suspense
        fallback={
          <div className="rounded-xl border border-slate-200 bg-white p-6 text-xs text-slate-500">
            Loading workbench module…
          </div>
        }
      >
        <LazyComp />
      </React.Suspense>
    );
  };
};

const AdminLandingPage = lazyPage(() =>
  import("./routes/(admin)/index").then((m) => ({ default: m.AdminLandingPage })),
);
const CrypteolasHubPage = lazyPage(() =>
  import("./routes/(researcher)/crypteolas").then((m) => ({ default: m.CrypteolasHubPage })),
);
const CroilarPortfolioHubPage = lazyPage(() =>
  import("./routes/portfolio/index").then((m) => ({ default: m.CroilarPortfolioHubPage })),
);
const MediaTaggingStudioPage = lazyPage(() =>
  import("./routes/media").then((m) => ({ default: m.MediaTaggingStudioPage })),
);
const BritishIslesEducationPage = lazyPage(() =>
  import("./routes/education").then((m) => ({ default: m.BritishIslesEducationPage })),
);
const CiancheiltisWorkbenchPage = lazyPage(() =>
  import("./routes/ciancheiltis").then((m) => ({ default: m.CiancheiltisWorkbenchPage })),
);
const CianchosaintElectionsPage = lazyPage(() =>
  import("./routes/cianchosaint-elections").then((m) => ({ default: m.CianchosaintElectionsPage })),
);
const CianchosaintWorkbenchPage = lazyPage(() =>
  import("./routes/cianchosaint-workbench").then((m) => ({ default: m.CianchosaintWorkbenchPage })),
);
const CiandlitheWorkbenchPage = lazyPage(() =>
  import("./routes/ciandlithe-workbench").then((m) => ({ default: m.CiandlitheWorkbenchPage })),
);
const CiandlitheWorkbenchStudioPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/workbench").then((m) => ({
    default: m.CiandlitheWorkbenchStudioPage,
  })),
);
const CiandlitheSelfRepPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/self-rep").then((m) => ({
    default: m.CiandlitheSelfRepPage,
  })),
);
const CiandlitheWrcPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/wrc").then((m) => ({ default: m.CiandlitheWrcPage })),
);
const CiandlitheHealthComplainPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/health-complain").then((m) => ({
    default: m.CiandlitheHealthComplainPage,
  })),
);
const CiandlithePiabPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/piab").then((m) => ({ default: m.CiandlithePiabPage })),
);
const CiandlitheCoronerPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/coroner").then((m) => ({
    default: m.CiandlitheCoronerPage,
  })),
);
const CiandlitheInquestPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/inquest").then((m) => ({
    default: m.CiandlitheInquestPage,
  })),
);
const CiandlitheLegalAidPage = lazyPage(() =>
  import("./routes/(researcher)/ciandlithe/legal-aid").then((m) => ({
    default: m.CiandlitheLegalAidPage,
  })),
);
const HitlStudioPage = lazyPage(() =>
  import("./routes/hitl").then((m) => ({ default: m.HitlStudioPage })),
);
const IpadExamsStudioPage = lazyPage(() =>
  import("./routes/ipad-exams").then((m) => ({ default: m.IpadExamsStudioPage })),
);
const PlatformOpsPage = lazyPage(() =>
  import("./routes/ops").then((m) => ({ default: m.PlatformOpsPage })),
);
const SyllabusProvenancePage = lazyPage(() =>
  import("./routes/provenance").then((m) => ({ default: m.SyllabusProvenancePage })),
);
const TuathaAtlasPage = lazyPage(() =>
  import("./routes/tuatha-atlas").then((m) => ({ default: m.TuathaAtlasPage })),
);

const HomePage = lazyPage(() => import("./routes/home").then((m) => ({ default: m.HomePage })));
const RepoExplorerPage = lazyPage(() =>
  import("./routes/repo").then((m) => ({ default: m.RepoExplorerPage })),
);
const InteractiveDemoPage = lazyPage(() =>
  import("./routes/demo").then((m) => ({ default: m.InteractiveDemoPage })),
);

type RedirectTarget =
  | { to: "/demo"; hash: "pipeline" | "infra" | "education" | "research" | "catalog" | "notebooks" | "atlas" | "cianchosaint" }
  | { to: "/repo"; path: string };

/**
 * Public demo: legacy workbench routes redirect to the matching /demo section or /repo directory.
 * Local / Pangolin mode keeps the full workbench.
 */
function publicRedirect(
  Component: () => React.ReactElement | null,
  target: RedirectTarget,
): () => React.ReactElement {
  return function PublicRedirectRoute(): React.ReactElement {
    if (IS_PUBLIC_DEMO_MODE) {
      return target.to === "/demo" ? (
        <Navigate to="/demo" hash={target.hash} replace />
      ) : (
        <Navigate to="/repo" search={{ path: target.path } as never} replace />
      );
    }
    return <Component />;
  };
}

function NotFoundPage(): React.ReactElement {
  return (
    <div className="cf-card mx-auto max-w-xl space-y-3 text-center">
      <p className="cf-eyebrow">404</p>
      <h1 className="text-2xl font-bold">Page not found</h1>
      <p className="cf-muted text-sm">That address doesn&apos;t exist in this demo.</p>
      <div className="flex justify-center gap-2">
        <Link to="/" className="cf-btn">Home</Link>
        <Link to="/repo" className="cf-btn cf-btn-quiet">Repo explorer</Link>
        <Link to="/demo" className="cf-btn cf-btn-quiet">Demo</Link>
      </div>
    </div>
  );
}

interface LakehouseSummary {
  status: string;
  lakehouse?: string;
  cohortsByJurStage?: Array<{ jurisdiction: string; stage: string; cohort_count: number }>;
  niDocumentBreakdown?: Array<{ stage: string; doc_kind: string; doc_count: number }>;
  englishDeepDiveBreakdown?: Array<{ jurisdiction: string; stage: string; doc_count: number; total_chars: string }>;
  equivalency?: { total_pairs: number; ni_roi_pairs: number };
  totalSearchableChunks?: number;
  roiCorpusFilesIndexed?: number;
}

interface SubjectRegistryItem {
  natural_key: string;
  jurisdiction: string;
  stage: string;
  subject_slug: string;
  board: string;
  qualification_level: string;
  display_name_en: string;
  display_name_local: string;
  spec_code: string;
  source_url: string;
}

interface EnglishDeepDiveDoc {
  document_id: string;
  jurisdiction: string;
  stage: string;
  subject: string;
  board: string;
  level: string;
  doc_kind: string;
  title: string;
  filename: string;
  s3_uri: string;
  source_url: string;
  extractor_used: string;
  page_count: number;
  char_count: number;
  highlights: string;
  excerpt: string;
}

interface EquivalencyPair {
  map_id: string;
  qualification_a: string;
  jurisdiction_a: string;
  subject_a: string;
  board_a: string;
  qualification_b: string;
  jurisdiction_b: string;
  subject_b: string;
  board_b: string;
  equivalence_strength: number;
  notes: string;
}

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 15_000, refetchOnWindowFocus: false } },
});

const rootRoute = createRootRoute({
  notFoundComponent: NotFoundPage,
  component: () => (
    <QueryClientProvider client={queryClient}>
      <CopilotKitProvider enableRuntime={!IS_PUBLIC_DEMO_MODE}>
        <CianfhoghlaimOS>
          <Outlet />
        </CianfhoghlaimOS>
      </CopilotKitProvider>
    </QueryClientProvider>
  ),
});

function StudentDashboard(): React.ReactElement {
  const navigate = useNavigate();
  const [jurFilter, setJurFilter] = React.useState<string>("all");
  const [stageFilter, setStageFilter] = React.useState<string>("all");

  const summaryQ = useQuery<LakehouseSummary>({
    queryKey: ["ni-roi-summary"],
    queryFn: async () => (await fetch("/api/curriculum/ni-roi/summary")).json(),
  });
  const subjectsQ = useQuery<{ count: number; subjects: SubjectRegistryItem[] }>({
    queryKey: ["ni-roi-subjects", jurFilter, stageFilter],
    queryFn: async () => {
      const p = new URLSearchParams();
      if (jurFilter !== "all") p.set("jurisdiction", jurFilter);
      if (stageFilter !== "all") p.set("stage", stageFilter);
      return (await fetch(`/api/curriculum/ni-roi/subjects?${p.toString()}`)).json();
    },
  });
  const englishQ = useQuery<{ count: number; documents: EnglishDeepDiveDoc[] }>({
    queryKey: ["english-deep-dive"],
    queryFn: async () => (await fetch("/api/curriculum/ni-roi/english-deep-dive")).json(),
  });

  const cards: SubjectCardData[] = React.useMemo(() => {
    const rows = subjectsQ.data?.subjects ?? [];
    // Prioritize English Language / Literature / Junior & Leaving Cert English at top
    const sorted = [...rows].sort((a, b) => {
      const aEng = a.subject_slug.includes("english") || a.subject_slug.includes("literacy") ? 0 : 1;
      const bEng = b.subject_slug.includes("english") || b.subject_slug.includes("literacy") ? 0 : 1;
      return aEng - bEng || a.display_name_en.localeCompare(b.display_name_en);
    });
    return sorted.slice(0, 24).map((r) => ({
      slug: r.subject_slug,
      display_name: r.display_name_en,
      display_name_ga: r.display_name_local || undefined,
      jurisdiction: r.jurisdiction,
      subnation: r.jurisdiction === "northern_ireland" ? "ni" : "ie",
      stage: r.stage,
      board: r.board,
      ncca_code: r.spec_code || undefined,
      colour:
        r.subject_slug.includes("english") || r.subject_slug.includes("literacy")
          ? "#dc2626"
          : r.jurisdiction === "northern_ireland"
            ? "#4f46e5"
            : "#059669",
    }));
  }, [subjectsQ.data]);

  const totalCohorts = (summaryQ.data?.cohortsByJurStage ?? []).reduce((acc, r) => acc + Number(r.cohort_count), 0);
  const totalNiDocs = (summaryQ.data?.niDocumentBreakdown ?? []).reduce((acc, r) => acc + Number(r.doc_count), 0);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500">NI + ROI Secondary Cohorts</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{totalCohorts || 126}</div>
          <div className="text-xs text-emerald-600">KS3 · GCSE · A-Level · JC · TY · LC</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500">ROI Corpus Hydrated</div>
          <div className="mt-1 text-2xl font-bold text-emerald-700">
            {(summaryQ.data?.roiCorpusFilesIndexed ?? 19167).toLocaleString()}
          </div>
          <div className="text-xs text-slate-500">NCCA · SEC · Oide · Circulars</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500">NI CCEA &amp; DENI Live Docs</div>
          <div className="mt-1 text-2xl font-bold text-indigo-700">{totalNiDocs || "Hydrating…"}</div>
          <div className="text-xs text-slate-500">Specs · Papers · Mark Schemes</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="text-xs font-medium text-slate-500">NI ↔ ROI Equivalency Pairs</div>
          <div className="mt-1 text-2xl font-bold text-amber-600">
            {summaryQ.data?.equivalency?.ni_roi_pairs ?? 26}
          </div>
          <div className="text-xs text-slate-500">
            {summaryQ.data?.totalSearchableChunks ?? 0} FTS/Lance Chunks
          </div>
        </div>
      </div>

      <section className="rounded-xl border border-rose-200 bg-rose-50/40 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-bold text-slate-900">
              Priority Spotlight: NI &amp; ROI Secondary English Language &amp; Literature Corpus
            </h2>
            <p className="text-xs text-slate-600">
              Hydrated via LazyPDFFactory (Docling-Serve / PyMuPDF4LLM) into DuckLake Postgres (:5433) &amp; Garage S3 (:3900)
            </p>
          </div>
          <button
            type="button"
            onClick={() => void navigate({ to: "/lc/$subject/study-plan", params: { subject: "english" } })}
            className="rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700"
          >
            Launch English Study Plan →
          </button>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {(englishQ.data?.documents ?? []).slice(0, 9).map((doc) => (
            <div key={doc.document_id} className="rounded-lg border border-slate-200 bg-white p-3.5 shadow-2xs">
              <div className="flex items-center justify-between text-[11px] font-semibold">
                <span className={doc.jurisdiction === "northern_ireland" ? "text-indigo-700" : "text-emerald-700"}>
                  {doc.jurisdiction === "northern_ireland" ? "NI CCEA" : "ROI NCCA/SEC"} · {doc.stage.replace(/_/g, " ").toUpperCase()}
                </span>
                <span className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-600">{doc.doc_kind}</span>
              </div>
              <div className="mt-1.5 text-sm font-bold text-slate-900 line-clamp-1">{doc.title}</div>
              <p className="mt-1 text-xs text-slate-600 line-clamp-2">{doc.highlights}</p>
              <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400">
                <span>{doc.extractor_used} · {(doc.char_count / 1000).toFixed(1)}k chars</span>
                <a href={doc.source_url} target="_blank" rel="noreferrer" className="text-indigo-600 hover:underline">
                  Official Source ↗
                </a>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-bold text-slate-900">
            English-Medium Secondary Curriculum Explorer ({subjectsQ.data?.count ?? cards.length} cohorts)
          </h2>
          <div className="flex flex-wrap gap-2 text-xs">
            <select
              value={jurFilter}
              onChange={(e) => setJurFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium"
            >
              <option value="all">All Jurisdictions (NI + ROI)</option>
              <option value="republic_of_ireland">Republic of Ireland (NCCA / SEC)</option>
              <option value="northern_ireland">Northern Ireland (CCEA / DENI)</option>
            </select>
            <select
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium"
            >
              <option value="all">All Secondary Stages</option>
              <option value="junior_cycle">ROI Junior Cycle</option>
              <option value="transition_year">ROI Transition Year (TY)</option>
              <option value="leaving_certificate">ROI Leaving Certificate</option>
              <option value="ks3">NI Key Stage 3</option>
              <option value="gcse">NI CCEA GCSE</option>
              <option value="a_level">NI CCEA GCE A-Level</option>
            </select>
          </div>
        </div>

        <SubjectCardGrid
          subjects={cards}
          onSelect={(subj) => {
            void navigate({ to: "/lc/$subject/study-plan", params: { subject: subj.slug } });
          }}
        />
      </section>
    </div>
  );
}

function SubjectStudyPlanPage(): React.ReactElement {
  const { subject } = useParams({ strict: false }) as { subject?: string };
  const slug = subject ?? "english";
  const { data, loading, error, request } = useStudyPlan(slug);

  React.useEffect(() => {
    void request({ duration_weeks: 12, language: "en" });
  }, [slug, request]);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold capitalize text-slate-900">
            {slug.replace(/_/g, " ")} — 12-Week Secondary Study &amp; Assessment Plan
          </h2>
          <p className="text-sm text-slate-600">
            Backed by live DuckLake syllabus learning outcomes, SEC / CCEA past papers, and marking guidelines.
          </p>
        </div>
      </div>

      <StudyPlanCard
        data={data}
        loading={loading}
        error={error}
        onRequestPlan={() => void request({ duration_weeks: 12, language: "en" })}
      />

      {data ? (
        <div className="space-y-4">
          {data.kc_weights && data.kc_weights.length > 0 ? (
            <KCWeightsBar items={data.kc_weights} title="Key Competency Distribution" />
          ) : null}
          {data.recommended_past_papers && data.recommended_past_papers.length > 0 ? (
            <ExamPaperCardGrid papers={data.recommended_past_papers} />
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

function EducatorEquivalencyPage(): React.ReactElement {
  const equivQ = useQuery<{ count: number; pairs: EquivalencyPair[] }>({
    queryKey: ["ni-roi-equivalency"],
    queryFn: async () => (await fetch("/api/curriculum/ni-roi/equivalency?ni_roi_only=true")).json(),
  });
  const [selected, setSelected] = React.useState<EquivalencyPair | null>(null);
  const pairs = equivQ.data?.pairs ?? [];
  const active = selected ?? pairs[0];

  return (
    <div className="space-y-6">
      <header>
        <h2 className="text-2xl font-bold text-slate-900">
          Educator — Cross-Border NI (CCEA) ↔ ROI (NCCA / SEC) Equivalency Graph
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Compare English-medium secondary specifications, assessment weightings, and progression across Junior Cycle,
          Transition Year, Leaving Certificate, Key Stage 3, CCEA GCSE, and CCEA GCE A-Level.
        </p>
      </header>

      {active ? (
        <CurriculumCompare
          title={`Cross-Border Alignment (${Math.round(active.equivalence_strength * 100)}% parity): ${active.subject_a.replace(/_/g, " ").toUpperCase()} ↔ ${active.subject_b.replace(/_/g, " ").toUpperCase()}`}
          items={[
            {
              nation: "Republic of Ireland (NCCA / SEC)",
              level: active.qualification_a.replace(/_/g, " ").toUpperCase(),
              title: `ROI ${active.qualification_a.toUpperCase()} — ${active.subject_a.replace(/_/g, " ")}`,
              subject: active.subject_a,
              learningOutcomes: [
                "Statutory NCCA specification & key competency framework",
                "SEC written examination + Classroom-Based / Practical coursework components",
                active.notes,
              ],
            },
            {
              nation: "Northern Ireland (CCEA)",
              level: `${active.qualification_b.replace(/_/g, " ").toUpperCase()} (${active.board_b.toUpperCase()})`,
              title: `NI CCEA ${active.qualification_b.toUpperCase()} — ${active.subject_b.replace(/_/g, " ")}`,
              subject: active.subject_b,
              learningOutcomes: [
                "Statutory Northern Ireland Curriculum / CCEA unitized specification",
                "Modular AS/A2 or GCSE unit assessment + controlled assessment / coursework",
                `Equivalence confidence score: ${(active.equivalence_strength * 100).toFixed(0)}%`,
              ],
            },
          ]}
          similarities={[
            active.notes,
            "English-medium post-primary cohort progression & shared island-of-Ireland literary/historical context",
          ]}
          differences={[
            "ROI Leaving Certificate examines breadth across 6–7 subjects; NI GCE A-Level specializes deeply in 3–4 subjects",
            "ROI Junior Cycle integrates CBA1/CBA2 + Assessment Task; NI separates KS3 statutory skills from KS4 CCEA GCSE units",
          ]}
        />
      ) : null}

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
          <thead className="bg-slate-50 font-semibold uppercase text-slate-600">
            <tr>
              <th className="px-4 py-3">ROI Stage &amp; Subject</th>
              <th className="px-4 py-3">NI CCEA Stage &amp; Subject</th>
              <th className="px-4 py-3">Parity</th>
              <th className="px-4 py-3">Pedagogical &amp; Structural Notes</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {pairs.map((p) => (
              <tr
                key={p.map_id}
                onClick={() => setSelected(p)}
                className="cursor-pointer hover:bg-indigo-50/50"
              >
                <td className="px-4 py-2.5 font-medium text-emerald-800">
                  {p.qualification_a.toUpperCase()} · {p.subject_a.replace(/_/g, " ")}
                </td>
                <td className="px-4 py-2.5 font-medium text-indigo-800">
                  {p.qualification_b.toUpperCase()} · {p.subject_b.replace(/_/g, " ")} ({p.board_b.toUpperCase()})
                </td>
                <td className="px-4 py-2.5 font-bold text-slate-900">
                  {Math.round(p.equivalence_strength * 100)}%
                </td>
                <td className="px-4 py-2.5 text-slate-600">{p.notes}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function ResearcherLakehousePage(): React.ReactElement {
  const env = (import.meta as { env?: Record<string, string | undefined> }).env ?? {};
  const marimoUrl = (env.VITE_MARIMO_URL ?? "http://localhost:2718").replace(/\/$/, "");
  const lanceViewerUrl = (env.VITE_LANCE_VIEWER_URL ?? "http://localhost:8088").replace(/\/$/, "");
  const [query, setQuery] = React.useState("Shakespeare poetry comparative assessment");
  const [submitted, setSubmitted] = React.useState("Shakespeare poetry comparative assessment");
  const [jur, setJur] = React.useState("");

  const searchQ = useQuery<{
    query: string;
    count: number;
    mode: string;
    hits: Array<{
      chunk_id: string;
      jurisdiction: string;
      stage: string;
      subject: string;
      doc_kind: string;
      title: string;
      source_url: string;
      snippet: string;
    }>;
  }>({
    queryKey: ["ni-roi-search", submitted, jur],
    queryFn: async () => {
      const p = new URLSearchParams({ q: submitted });
      if (jur) p.set("jurisdiction", jur);
      return (await fetch(`/api/curriculum/ni-roi/search?${p.toString()}`)).json();
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Researcher — DuckLake &amp; LanceDB Hybrid Corpus Search
          </h2>
          <p className="text-sm text-slate-600">
            Full-text &amp; vector chunk retrieval across extracted NI CCEA/DENI and ROI NCCA/SEC secondary PDFs.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <Link
            to="/ciandlithe"
            className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            BLIG v1 Legal OSINT (/ciandlithe)
          </Link>
          <Link
            to="/cianchosaint"
            className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 font-semibold text-emerald-700 hover:bg-emerald-100"
          >
            Cianchosaint OSINT (/cianchosaint)
          </Link>
          <a
            href={marimoUrl}
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            Open Marimo Notebooks (:2718) ↗
          </a>
          <a
            href={lanceViewerUrl}
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 font-semibold text-slate-700 hover:bg-slate-50"
          >
            Open LanceDB Viewer (:8088) ↗
          </a>
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          setSubmitted(query);
        }}
        className="flex flex-wrap gap-2"
      >
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search syllabi, poetry, marking schemes, circulars…"
          className="min-w-72 flex-1 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm"
        />
        <select
          value={jur}
          onChange={(e) => setJur(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">NI + ROI Combined</option>
          <option value="northern_ireland">Northern Ireland (CCEA / DENI)</option>
          <option value="republic_of_ireland">Republic of Ireland (NCCA / SEC)</option>
        </select>
        <button
          type="submit"
          className="rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Search Lakehouse
        </button>
      </form>

      <div className="space-y-3">
        <div className="text-xs font-medium text-slate-500">
          Showing {searchQ.data?.count ?? 0} chunks ({searchQ.data?.mode ?? "fts"}) for &ldquo;{submitted}&rdquo;
        </div>
        {(searchQ.data?.hits ?? []).map((h) => (
          <article key={h.chunk_id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-2xs">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-semibold text-indigo-700">
                {h.jurisdiction === "northern_ireland" ? "NI CCEA" : "ROI NCCA/SEC"} · {h.stage.toUpperCase()} · {h.subject}
              </span>
              <a href={h.source_url} target="_blank" rel="noreferrer" className="text-slate-500 hover:underline">
                {h.doc_kind} ↗
              </a>
            </div>
            <h3 className="mt-1 text-sm font-bold text-slate-900">{h.title}</h3>
            <p className="mt-1.5 whitespace-pre-line text-xs text-slate-600">{h.snippet}</p>
          </article>
        ))}
      </div>
    </div>
  );
}

function AuthorStudioPage(): React.ReactElement {
  const env = (import.meta as { env?: Record<string, string | undefined> }).env ?? {};
  const gradioUrl = (env.VITE_GRADIO_URL ?? "http://localhost:7860").replace(/\/$/, "");
  const learningGraphUrl = (env.VITE_GRADIO_LEARNING_GRAPH_URL ?? "http://localhost:7861").replace(/\/$/, "");
  const pdfReviewUrl = (env.VITE_GRADIO_PDF_REVIEW_URL ?? "http://localhost:7862").replace(/\/$/, "");
  const graderUrl = (env.VITE_GRADER_URL ?? "http://localhost:5055").replace(/\/$/, "");
  const niDocsQ = useQuery<{ count: number; documents: Array<Record<string, string | number>> }>({
    queryKey: ["ni-docs-list"],
    queryFn: async () => (await fetch("/api/curriculum/ni-roi/ni-documents")).json(),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Author — Document Conversion Factory &amp; Gradio Studio Fleet
          </h2>
          <p className="text-sm text-slate-600">
            Inspect live Docling-Serve (:5001) + PyMuPDF4LLM extractions and launch human-in-the-loop Gradio studios.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          <a href={gradioUrl} target="_blank" rel="noreferrer" className="rounded-lg bg-indigo-600 px-3 py-2 font-semibold text-white">
            Mission Control (:7860) ↗
          </a>
          <a href={learningGraphUrl} target="_blank" rel="noreferrer" className="rounded-lg border border-slate-300 bg-white px-3 py-2 font-semibold text-slate-700">
            Learning Graph Studio (:7861) ↗
          </a>
          <a href={pdfReviewUrl} target="_blank" rel="noreferrer" className="rounded-lg border border-slate-300 bg-white px-3 py-2 font-semibold text-slate-700">
            PDF Extraction Review (:7862) ↗
          </a>
          <a href={graderUrl} target="_blank" rel="noreferrer" className="rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-2 font-semibold text-emerald-800">
            NI/ROI Adaptive Grader (:5055) ↗
          </a>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="text-sm font-bold text-slate-900">
          Recently Extracted Northern Ireland CCEA &amp; DENI Secondary Files ({niDocsQ.data?.count ?? 0})
        </h3>
        <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {(niDocsQ.data?.documents ?? []).slice(0, 12).map((d) => (
            <div key={String(d.document_id)} className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
              <div className="font-semibold text-indigo-700">
                {String(d.stage).toUpperCase()} · {String(d.subject)} ({String(d.doc_kind)})
              </div>
              <div className="mt-1 font-medium text-slate-900 line-clamp-1">{String(d.title)}</div>
              <div className="mt-1 text-slate-500">Extractor: {String(d.extractor_used)}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function MmoPortalPage(): React.ReactElement {
  const env = (import.meta as { env?: Record<string, string | undefined> }).env ?? {};
  const tuathaUrl = (env.VITE_TUATHA_URL ?? "http://localhost:3080").replace(/\/$/, "");
  const biepUrl = (env.VITE_BIEP_URL ?? "http://localhost:3005").replace(/\/$/, "");
  const isRemoteHost =
    typeof window !== "undefined" &&
    !["localhost", "127.0.0.1"].includes(window.location.hostname);
  const tuathaIsLocal = /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?(\/|$)/i.test(tuathaUrl);
  const showIframeFallback = isRemoteHost && tuathaIsLocal;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Túatha — 2.5D Formative Assessment MMO (8 NCCA &amp; CCEA Realms)
          </h2>
          <p className="text-sm text-slate-600">
            Live PixiJS v8 orthographic realms including English Literature/Language, Mathematics, History, Geography &amp; Chemistry.
          </p>
        </div>
        <div className="flex gap-2 text-xs">
          <Link to="/tuatha-atlas" className="rounded-lg bg-teal-600 px-3.5 py-2 font-bold text-white hover:bg-teal-500">
            Open Dual-World Historical Éire &amp; Syllabus Atlas →
          </Link>
          {!showIframeFallback && (
            <a href={`${tuathaUrl}/realm/english`} target="_blank" rel="noreferrer" className="rounded-lg bg-indigo-600 px-3.5 py-2 font-semibold text-white">
              Open English Realm ↗
            </a>
          )}
          <a href={`${biepUrl}/archipelago`} target="_blank" rel="noreferrer" className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 font-semibold text-slate-700">
            British Isles Archipelago Map ↗
          </a>
        </div>
      </div>
      {showIframeFallback ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-950 space-y-2">
          <div className="font-bold">Live MMO client unavailable on this public edge host</div>
          <p className="text-xs text-amber-900">
            The interactive Túatha client defaults to <code>{tuathaUrl}</code> (local dev / Pangolin VPN).
            Explore the dual-world atlas below right here, or set <code>VITE_TUATHA_URL</code> to a live public host.
          </p>
          <Link to="/tuatha-atlas" className="inline-block rounded-lg bg-teal-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-teal-500">
            Open Dual-World Historical Éire &amp; Syllabus Atlas →
          </Link>
        </div>
      ) : (
        <iframe
          title="Tuatha Formative Assessment MMO"
          src={tuathaUrl}
          className="h-[560px] w-full rounded-xl border border-slate-200 bg-slate-950"
        />
      )}
    </div>
  );
}

function AdminControlPanelPage(): React.ReactElement {
  const env = (import.meta as { env?: Record<string, string | undefined> }).env ?? {};
  const modelsQ = useQuery<{ models?: Array<Record<string, unknown>> }>({
    queryKey: ["control-panel-models"],
    queryFn: async () => (await fetch("/api/control-panel/models")).json(),
  });

  const honoUrl = (env.VITE_HONO_API_URL ?? "http://localhost:4010").replace(/\/$/, "");
  const endpoints = [
    { name: "cianfhoghlaim-nua Flagship UI", url: env.VITE_APP_URL ?? "http://localhost:3087", domain: "https://demo.cianfhoghlaim.ie" },
    { name: "Root Hono API (DuckLake Gateway)", url: `${honoUrl}/api/health`, domain: "https://api.cianfhoghlaim.ie" },
    { name: "Túatha 2.5D MMO Client", url: env.VITE_TUATHA_URL ?? "http://localhost:3080", domain: "https://tuatha.cianfhoghlaim.ie" },
    { name: "Gemini Hackathon 8-Subnation SPA", url: env.VITE_BIEP_URL ?? "http://localhost:3005", domain: "https://biep.cianfhoghlaim.ie" },
    { name: "NI/ROI 6-Jurisdiction Grader & Tutor", url: env.VITE_GRADER_URL ?? "http://localhost:5055", domain: "https://grader.cianfhoghlaim.ie" },
    { name: "Gradio Mission Control & Studios", url: env.VITE_GRADIO_URL ?? "http://localhost:7860", domain: "https://gradio.cianfhoghlaim.ie" },
    { name: "Dagster Unified Pipeline UI", url: env.VITE_DAGSTER_URL ?? "http://localhost:3335", domain: "https://dagster.cianfhoghlaim.ie" },
    { name: "Marimo Multi-Notebook Server", url: env.VITE_MARIMO_URL ?? "http://localhost:2718", domain: "https://marimo.cianfhoghlaim.ie" },
    { name: "LanceDB Vector Table Viewer", url: env.VITE_LANCE_VIEWER_URL ?? "http://localhost:8088", domain: "https://lance-viewer.cianfhoghlaim.ie" },
    { name: "Docling-Serve PDF/OCR REST", url: env.VITE_DOCLING_URL ?? "http://localhost:5001/docs", domain: "https://docling.cianfhoghlaim.ie" },
    { name: "LiteLLM 3-Tier Model Gateway", url: env.VITE_LITELLM_URL ?? "http://localhost:4000", domain: "https://litellm.cianfhoghlaim.ie" },
    { name: "Komodo v2 Local GitOps Control", url: env.VITE_KOMODO_URL ?? "http://localhost:9120", domain: "https://komodo-local.cianfhoghlaim.ie" },
  ];

  return (
    <div className="space-y-6">
      <header>
        <h2 className="text-2xl font-bold text-slate-900">
          Admin — Deployed Visual Demo Fleet &amp; Canonical MODEL_REGISTRY
        </h2>
        <p className="text-sm text-slate-600">
          3-Tier routing (Gemini AI Studio → Vertex AI → Local Unsloth Gemma 4) + collision-free localhost &amp; Pangolin Private HTTPS endpoints.
        </p>
      </header>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {endpoints.map((ep) => (
          <a
            key={ep.url}
            href={ep.url}
            target="_blank"
            rel="noreferrer"
            className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-2xs hover:border-indigo-400"
          >
            <div className="text-sm font-bold text-slate-900">{ep.name}</div>
            <div className="mt-1 text-xs font-mono text-indigo-600">{ep.url}</div>
            <div className="mt-0.5 text-[11px] font-mono text-slate-400">{ep.domain}</div>
          </a>
        ))}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="text-sm font-bold text-slate-900">
          Registered Models via <code>MODEL_REGISTRY</code> ({modelsQ.data?.models?.length ?? 0})
        </h3>
        <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
          {(modelsQ.data?.models ?? []).slice(0, 15).map((m) => (
            <div key={String(m.key)} className="rounded border border-slate-100 bg-slate-50 px-3 py-2">
              <div className="font-semibold text-slate-800">{String(m.display_name ?? m.key)}</div>
              <div className="text-slate-500">{String(m.family)} · {String(m.role)}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

const showcaseRedirectRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/showcase",
  component: () => <Navigate to="/" replace />,
});
const homeRoute = createRoute({ getParentRoute: () => rootRoute, path: "/", component: HomePage });
const repoRoute = createRoute({ getParentRoute: () => rootRoute, path: "/repo", component: RepoExplorerPage });
const demoRoute = createRoute({ getParentRoute: () => rootRoute, path: "/demo", component: InteractiveDemoPage });
const educationRoute = createRoute({ getParentRoute: () => rootRoute, path: "/education", component: publicRedirect(BritishIslesEducationPage, { to: "/demo", hash: "education" }) });
const ciancheiltisRoute = createRoute({ getParentRoute: () => rootRoute, path: "/ciancheiltis", component: publicRedirect(CiancheiltisWorkbenchPage, { to: "/demo", hash: "education" }) });
const studentRoute = createRoute({ getParentRoute: () => rootRoute, path: "/student", component: publicRedirect(StudentDashboard, { to: "/demo", hash: "education" }) });
const studyPlanRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/lc/$subject/study-plan",
  component: publicRedirect(SubjectStudyPlanPage, { to: "/demo", hash: "education" }),
});
const educatorRoute = createRoute({ getParentRoute: () => rootRoute, path: "/educator", component: publicRedirect(EducatorEquivalencyPage, { to: "/demo", hash: "education" }) });
const educatorsAliasRoute = createRoute({ getParentRoute: () => rootRoute, path: "/educators", component: publicRedirect(EducatorEquivalencyPage, { to: "/demo", hash: "education" }) });
const researcherRoute = createRoute({ getParentRoute: () => rootRoute, path: "/researcher", component: publicRedirect(ResearcherLandingPage, { to: "/demo", hash: "research" }) });
const researchersAliasRoute = createRoute({ getParentRoute: () => rootRoute, path: "/researchers", component: publicRedirect(ResearcherLandingPage, { to: "/demo", hash: "research" }) });
const ciandlitheRoute = createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe", component: publicRedirect(CiandlitheHubPage, { to: "/repo", path: "sruth/ciandlithe" }) });
const ciandlitheWorkbenchStudioRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/workbench",
  component: publicRedirect(CiandlitheWorkbenchStudioPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlitheSelfRepRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/self-rep",
  component: publicRedirect(CiandlitheSelfRepPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlitheWrcRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/wrc",
  component: publicRedirect(CiandlitheWrcPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlitheHealthComplainRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/health-complain",
  component: publicRedirect(CiandlitheHealthComplainPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlithePiabRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/piab",
  component: publicRedirect(CiandlithePiabPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlitheCoronerRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/coroner",
  component: publicRedirect(CiandlitheCoronerPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlitheInquestRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/inquest",
  component: publicRedirect(CiandlitheInquestPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlitheLegalAidRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe/legal-aid",
  component: publicRedirect(CiandlitheLegalAidPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const ciandlitheWorkbenchRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/ciandlithe-workbench",
  component: publicRedirect(CiandlitheWorkbenchPage, { to: "/repo", path: "sruth/ciandlithe" }),
});
const cianchosaintRoute = createRoute({ getParentRoute: () => rootRoute, path: "/cianchosaint", component: publicRedirect(CianchosaintHubPage, { to: "/demo", hash: "cianchosaint" }) });
const crypteolasRoute = createRoute({ getParentRoute: () => rootRoute, path: "/crypteolas", component: publicRedirect(CrypteolasHubPage, { to: "/demo", hash: "cianchosaint" }) });
const portfolioRoute = createRoute({ getParentRoute: () => rootRoute, path: "/portfolio", component: publicRedirect(CroilarPortfolioHubPage, { to: "/repo", path: "sruth" }) });
const cianchosaintWorkbenchRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/cianchosaint-workbench",
  component: publicRedirect(CianchosaintWorkbenchPage, { to: "/demo", hash: "cianchosaint" }),
});
const cianchosaintElectionsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/cianchosaint-elections",
  component: publicRedirect(CianchosaintElectionsPage, { to: "/demo", hash: "cianchosaint" }),
});
const tuathaAtlasRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/tuatha-atlas",
  component: publicRedirect(TuathaAtlasPage, { to: "/demo", hash: "atlas" }),
});
const authorRoute = createRoute({ getParentRoute: () => rootRoute, path: "/author", component: publicRedirect(AuthorLandingPage, { to: "/repo", path: "baml_src" }) });
const mmoRoute = createRoute({ getParentRoute: () => rootRoute, path: "/mmo", component: publicRedirect(MmoPortalPage, { to: "/demo", hash: "atlas" }) });
const adminRoute = createRoute({ getParentRoute: () => rootRoute, path: "/admin", component: publicRedirect(AdminLandingPage, { to: "/demo", hash: "infra" }) });
const mediaRoute = createRoute({ getParentRoute: () => rootRoute, path: "/media", component: publicRedirect(MediaTaggingStudioPage, { to: "/repo", path: "meaisinfhoghlaim" }) });
const provenanceRoute = createRoute({ getParentRoute: () => rootRoute, path: "/provenance", component: publicRedirect(SyllabusProvenancePage, { to: "/demo", hash: "research" }) });
const hitlRoute = createRoute({ getParentRoute: () => rootRoute, path: "/hitl", component: publicRedirect(HitlStudioPage, { to: "/repo", path: "meaisinfhoghlaim" }) });
const ipadExamsRoute = createRoute({ getParentRoute: () => rootRoute, path: "/ipad-exams", component: publicRedirect(IpadExamsStudioPage, { to: "/demo", hash: "education" }) });
const opsRoute = createRoute({ getParentRoute: () => rootRoute, path: "/ops", component: publicRedirect(PlatformOpsPage, { to: "/demo", hash: "infra" }) });
const controlPanelRoute = createRoute({ getParentRoute: () => rootRoute, path: "/control-panel", component: publicRedirect(PlatformOpsPage, { to: "/demo", hash: "infra" }) });

const routeTree = rootRoute.addChildren([
  homeRoute,
  showcaseRedirectRoute,
  repoRoute,
  demoRoute,
  educationRoute,
  ciancheiltisRoute,
  studentRoute,
  studyPlanRoute,
  educatorRoute,
  educatorsAliasRoute,
  researcherRoute,
  researchersAliasRoute,
  ciandlitheRoute,
  ciandlitheWorkbenchStudioRoute,
  ciandlitheSelfRepRoute,
  ciandlitheWrcRoute,
  ciandlitheHealthComplainRoute,
  ciandlithePiabRoute,
  ciandlitheCoronerRoute,
  ciandlitheInquestRoute,
  ciandlitheLegalAidRoute,
  ciandlitheWorkbenchRoute,
  cianchosaintRoute,
  crypteolasRoute,
  portfolioRoute,
  cianchosaintWorkbenchRoute,
  cianchosaintElectionsRoute,
  tuathaAtlasRoute,
  authorRoute,
  mmoRoute,
  adminRoute,
  mediaRoute,
  provenanceRoute,
  hitlRoute,
  ipadExamsRoute,
  opsRoute,
  controlPanelRoute,
]);

export function createAppRouter() {
  return createRouter({ routeTree, scrollRestoration: true });
}

export const getRouter = createAppRouter;
