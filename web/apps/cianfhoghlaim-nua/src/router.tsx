/**
 * Modular TanStack Router tree for `cianfhoghlaim-nua` (`:3087` / `demo.cianfhoghlaim.ie`).
 *
 * Inline monolith pages have been extracted into lazy route chunks under
 * `src/routes/education/*`. All safe Zone-A workbenches are unlocked directly
 * on `demo.cianfhoghlaim.ie` with `defaultPreload: "intent"`.
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Link,
  Navigate,
  Outlet,
  createRootRoute,
  createRoute,
  createRouter,
} from "@tanstack/react-router";
import * as React from "react";

import { CianfhoghlaimOS, IS_PUBLIC_DEMO_MODE } from "./components/CianfhoghlaimOS";
import { CopilotKitProvider } from "./copilot/CopilotKitProvider";

const lazyPage = (loader: () => Promise<{ default: React.ComponentType<Record<string, never>> }>) => {
  const LazyComp = React.lazy(loader);
  return function LazyRouteWrapper(): React.ReactElement {
    return (
      <React.Suspense
        fallback={
          <div className="rounded-xl border border-[var(--cf-border)] bg-[var(--cf-surface)] p-6 text-xs text-[var(--cf-text-muted)]">
            Loading workbench module…
          </div>
        }
      >
        <LazyComp />
      </React.Suspense>
    );
  };
};

// Core Overview & Four Separated Pillar Workspaces
const HomePage = lazyPage(() => import("./routes/home").then((m) => ({ default: m.HomePage })));
const CianfhoghlaimPillarPage = lazyPage(() => import("./routes/cianfhoghlaim").then((m) => ({ default: m.CianfhoghlaimPillarPage })));
const BonneagarPillarPage = lazyPage(() => import("./routes/bonneagar").then((m) => ({ default: m.BonneagarPillarPage })));
const RepoExplorerPage = lazyPage(() => import("./routes/repo").then((m) => ({ default: m.RepoExplorerPage })));
const InteractiveDemoPage = lazyPage(() => import("./routes/demo").then((m) => ({ default: m.InteractiveDemoPage })));
const TanStackStudioPage = lazyPage(() => import("./routes/tanstack").then((m) => ({ default: m.TanStackStudioPage })));
const StructuredLabPage = lazyPage(() => import("./routes/structured-lab").then((m) => ({ default: m.StructuredLabPage })));

// Unlocked Zone-A domain workbenches
const BritishIslesEducationPage = lazyPage(() => import("./routes/education").then((m) => ({ default: m.BritishIslesEducationPage })));
const StudentDashboard = lazyPage(() => import("./routes/education/student").then((m) => ({ default: m.StudentDashboard })));
const SubjectStudyPlanPage = lazyPage(() => import("./routes/education/study-plan").then((m) => ({ default: m.SubjectStudyPlanPage })));
const EducatorEquivalencyPage = lazyPage(() => import("./routes/education/educator").then((m) => ({ default: m.EducatorEquivalencyPage })));
const MmoPortalPage = lazyPage(() => import("./routes/education/mmo").then((m) => ({ default: m.MmoPortalPage })));
const CiancheiltisWorkbenchPage = lazyPage(() => import("./routes/ciancheiltis").then((m) => ({ default: m.CiancheiltisWorkbenchPage })));
const CianchosaintElectionsPage = lazyPage(() => import("./routes/cianchosaint-elections").then((m) => ({ default: m.CianchosaintElectionsPage })));
const CianchosaintHubPage = lazyPage(() => import("./routes/(researcher)/cianchosaint").then((m) => ({ default: m.CianchosaintHubPage })));
const CianchosaintWorkbenchPage = lazyPage(() => import("./routes/cianchosaint-workbench").then((m) => ({ default: m.CianchosaintWorkbenchPage })));
const CiandlitheHubPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/index").then((m) => ({ default: m.CiandlitheHubPage })));
const CiandlitheWorkbenchStudioPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/workbench").then((m) => ({ default: m.CiandlitheWorkbenchStudioPage })));
const CiandlitheSelfRepPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/self-rep").then((m) => ({ default: m.CiandlitheSelfRepPage })));
const CiandlitheWrcPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/wrc").then((m) => ({ default: m.CiandlitheWrcPage })));
const CiandlitheHealthComplainPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/health-complain").then((m) => ({ default: m.CiandlitheHealthComplainPage })));
const CiandlithePiabPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/piab").then((m) => ({ default: m.CiandlithePiabPage })));
const CiandlitheCoronerPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/coroner").then((m) => ({ default: m.CiandlitheCoronerPage })));
const CiandlitheInquestPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/inquest").then((m) => ({ default: m.CiandlitheInquestPage })));
const CiandlitheLegalAidPage = lazyPage(() => import("./routes/(researcher)/ciandlithe/legal-aid").then((m) => ({ default: m.CiandlitheLegalAidPage })));
const CrypteolasHubPage = lazyPage(() => import("./routes/(researcher)/crypteolas").then((m) => ({ default: m.CrypteolasHubPage })));
const ResearcherLandingPage = lazyPage(() => import("./routes/(researcher)/index").then((m) => ({ default: m.ResearcherLandingPage })));
const AuthorLandingPage = lazyPage(() => import("./routes/(author)/index").then((m) => ({ default: m.AuthorLandingPage })));
const AdminLandingPage = lazyPage(() => import("./routes/(admin)/index").then((m) => ({ default: m.AdminLandingPage })));
const CroilarPortfolioHubPage = lazyPage(() => import("./routes/portfolio/index").then((m) => ({ default: m.CroilarPortfolioHubPage })));
const MediaTaggingStudioPage = lazyPage(() => import("./routes/media").then((m) => ({ default: m.MediaTaggingStudioPage })));
const HitlStudioPage = lazyPage(() => import("./routes/hitl").then((m) => ({ default: m.HitlStudioPage })));
const IpadExamsStudioPage = lazyPage(() => import("./routes/ipad-exams").then((m) => ({ default: m.IpadExamsStudioPage })));
const PlatformOpsPage = lazyPage(() => import("./routes/ops").then((m) => ({ default: m.PlatformOpsPage })));
const SyllabusProvenancePage = lazyPage(() => import("./routes/provenance").then((m) => ({ default: m.SyllabusProvenancePage })));
const TuathaAtlasPage = lazyPage(() => import("./routes/tuatha-atlas").then((m) => ({ default: m.TuathaAtlasPage })));

function ZoneBGateCard({ title, scope, repoPath }: { title: string; scope: string; repoPath: string }): React.ReactElement {
  return (
    <div className="cf-card mx-auto max-w-2xl space-y-3 border-[var(--cf-gold-border)] bg-[var(--cf-gold-bg)] p-6 text-[var(--cf-warn-text)]">
      <div className="cf-eyebrow">Zone-B Zero-Egress Boundary · Pangolin VPN Required</div>
      <h1 className="cf-display text-2xl font-bold text-[var(--cf-text)]">{title}</h1>
      <p className="text-sm text-[var(--cf-text-muted)]">
        {scope} stays strictly on local <code className="font-mono">bunchloch</code> storage (Unsloth Studio{" "}
        <code className="font-mono">:8888</code>) and is never exposed on the public Cloudflare edge.
      </p>
      <div className="flex flex-wrap gap-2 pt-2">
        <Link to="/repo" search={{ path: repoPath } as never} className="cf-btn text-xs">
          Inspect Safe Schema &amp; Code →
        </Link>
        <Link to="/demo" className="cf-btn cf-btn-quiet text-xs">
          Back to /demo
        </Link>
      </div>
    </div>
  );
}

function zoneBGate(Component: React.ComponentType, title: string, scope: string, repoPath: string) {
  return function ZoneBRoute(): React.ReactElement {
    if (IS_PUBLIC_DEMO_MODE) {
      return <ZoneBGateCard title={title} scope={scope} repoPath={repoPath} />;
    }
    return <Component />;
  };
}

function NotFoundPage(): React.ReactElement {
  return (
    <div className="cf-card mx-auto max-w-xl space-y-3 p-6 text-center">
      <p className="cf-eyebrow">404</p>
      <h1 className="text-2xl font-bold text-[var(--cf-text)]">Page not found</h1>
      <p className="cf-muted text-sm">That address doesn&apos;t exist in this demo.</p>
      <div className="flex flex-wrap justify-center gap-2">
        <Link to="/" className="cf-btn">Home</Link>
        <Link to="/repo" className="cf-btn cf-btn-quiet">Repo explorer</Link>
        <Link to="/tanstack" className="cf-btn cf-btn-quiet">TanStack Studio</Link>
        <Link to="/demo" className="cf-btn cf-btn-quiet">Demo</Link>
      </div>
    </div>
  );
}

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, refetchOnWindowFocus: false } },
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

const routeTree = rootRoute.addChildren([
  createRoute({ getParentRoute: () => rootRoute, path: "/", component: HomePage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/showcase", component: () => <Navigate to="/" replace /> }),
  createRoute({ getParentRoute: () => rootRoute, path: "/cianfhoghlaim", component: CianfhoghlaimPillarPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/bonneagar", component: BonneagarPillarPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/repo", component: RepoExplorerPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/demo", component: InteractiveDemoPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/tanstack", component: TanStackStudioPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/structured-lab", component: StructuredLabPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/elections", component: CianchosaintElectionsPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/cianchosaint-elections", component: () => <Navigate to="/elections" replace /> }),
  createRoute({ getParentRoute: () => rootRoute, path: "/education", component: BritishIslesEducationPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/student", component: StudentDashboard }),
  createRoute({ getParentRoute: () => rootRoute, path: "/lc/$subject/study-plan", component: SubjectStudyPlanPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/educator", component: EducatorEquivalencyPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/educators", component: () => <Navigate to="/educator" replace /> }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciancheiltis", component: CiancheiltisWorkbenchPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/researcher", component: ResearcherLandingPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/researchers", component: () => <Navigate to="/researcher" replace /> }),
  createRoute({ getParentRoute: () => rootRoute, path: "/provenance", component: SyllabusProvenancePage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/tuatha-atlas", component: TuathaAtlasPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/mmo", component: MmoPortalPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ipad-exams", component: IpadExamsStudioPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ops", component: PlatformOpsPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/control-panel", component: () => <Navigate to="/ops" replace /> }),
  createRoute({ getParentRoute: () => rootRoute, path: "/admin", component: AdminLandingPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/author", component: AuthorLandingPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/media", component: MediaTaggingStudioPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/portfolio", component: CroilarPortfolioHubPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/crypteolas", component: CrypteolasHubPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/cianchosaint", component: CianchosaintHubPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe", component: CiandlitheHubPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe/self-rep", component: CiandlitheSelfRepPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe/wrc", component: CiandlitheWrcPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe/health-complain", component: CiandlitheHealthComplainPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe/piab", component: CiandlithePiabPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe/coroner", component: CiandlitheCoronerPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe/inquest", component: CiandlitheInquestPage }),
  createRoute({ getParentRoute: () => rootRoute, path: "/ciandlithe/legal-aid", component: CiandlitheLegalAidPage }),
  // Zone-B air-gapped private vault workbenches
  createRoute({
    getParentRoute: () => rootRoute,
    path: "/hitl",
    component: zoneBGate(HitlStudioPage, "HITL Studio", "Human-in-the-loop grading and document mutation queues", "meaisinfhoghlaim"),
  }),
  createRoute({
    getParentRoute: () => rootRoute,
    path: "/ciandlithe/workbench",
    component: zoneBGate(CiandlitheWorkbenchStudioPage, "Ciandlithe Case Vault", "Private legal case files and local Gemma 4 (:8888) drafting", "sruth/ciandlithe"),
  }),
  createRoute({
    getParentRoute: () => rootRoute,
    path: "/ciandlithe-workbench",
    component: () => <Navigate to="/ciandlithe/workbench" replace />,
  }),
  createRoute({
    getParentRoute: () => rootRoute,
    path: "/cianchosaint-workbench",
    component: zoneBGate(CianchosaintWorkbenchPage, "Cianchosaint Road-Safety & OSINT Vault", "Zero-egress media triage, plate OCR & private policing PDFs", "sruth/cianchosaint"),
  }),
]);

export function createAppRouter() {
  return createRouter({
    routeTree,
    scrollRestoration: true,
    defaultPreload: "intent",
    defaultPreloadStaleTime: 60_000,
  });
}

export const getRouter = createAppRouter;
