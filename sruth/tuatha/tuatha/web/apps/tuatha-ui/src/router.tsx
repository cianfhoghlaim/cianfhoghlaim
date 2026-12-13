/**
 * router — the TanStack Router / Start route registry for Tuatha UI.
 */

import {
  Outlet,
  createRootRoute,
  createRoute,
  createRouter,
  Link,
} from "@tanstack/react-router";

import { Route as AnchorRoute } from "./routes/anchor/[date]";
import { Route as CredentialRoute } from "./routes/credential/[badge_id]";
import { Route as DevWorkbenchRoute } from "./routes/dev/workbench";
import { Route as AppliedMathematicsRoute } from "./routes/realm/applied_mathematics";
import { Route as ChemistryRoute } from "./routes/realm/chemistry";
import { Route as ComputerScienceRoute } from "./routes/realm/computer_science";
import { Route as EnglishRoute } from "./routes/realm/english";
import { Route as GaeilgeRoute } from "./routes/realm/gaeilge";
import { Route as GeographyRoute } from "./routes/realm/geography";
import { Route as HistoryRoute } from "./routes/realm/history";
import { Route as MathematicsRoute } from "./routes/realm/mathematics";
import { Route as StudentMasteryRoute } from "./routes/student/[id]/mastery";

export const phase2Routes = [
  MathematicsRoute,
  AppliedMathematicsRoute,
  ChemistryRoute,
  GeographyRoute,
  HistoryRoute,
  EnglishRoute,
  GaeilgeRoute,
  ComputerScienceRoute,
  StudentMasteryRoute,
  CredentialRoute,
  DevWorkbenchRoute,
] as const;

const rootRoute = createRootRoute({
  component: () => (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <Outlet />
    </div>
  ),
});

const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: () => (
    <main className="mx-auto max-w-4xl p-8">
      <h1 className="text-3xl font-bold">Túatha — Formative Assessment MMO</h1>
      <p className="mt-2 text-slate-300">
        Select a subject realm to launch the dual 2.5D PixiJS / 3D Babylon.js + ANAM Sol Swarm assessment chamber:
      </p>
      <ul className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          "mathematics",
          "applied_mathematics",
          "chemistry",
          "geography",
          "history",
          "english",
          "gaeilge",
          "computer_science",
        ].map((slug) => (
          <li key={slug}>
            <Link
              to={`/realm/${slug}` as never}
              className="block rounded-lg border border-slate-800 bg-slate-900 p-3 text-sm capitalize hover:border-teal-500"
            >
              {slug.replace(/_/g, " ")}
            </Link>
          </li>
        ))}
      </ul>
      <div className="mt-6">
        <Link
          to={"/dev/workbench" as never}
          className="inline-block rounded-lg border border-teal-500/40 bg-teal-500/10 px-4 py-2 text-xs font-mono text-teal-300 hover:border-teal-400"
        >
          Open 4-Pane Developer Workbench (/dev/workbench)
        </Link>
      </div>
    </main>
  ),
});

function bindToRoot(
  route: { update: (opts: { getParentRoute: () => typeof rootRoute; path: string }) => unknown },
  path: string,
) {
  return route.update({
    getParentRoute: () => rootRoute,
    path,
  });
}

const routeTree = rootRoute.addChildren([
  indexRoute,
  bindToRoot(MathematicsRoute as never, "/realm/mathematics") as never,
  bindToRoot(AppliedMathematicsRoute as never, "/realm/applied_mathematics") as never,
  bindToRoot(ChemistryRoute as never, "/realm/chemistry") as never,
  bindToRoot(GeographyRoute as never, "/realm/geography") as never,
  bindToRoot(HistoryRoute as never, "/realm/history") as never,
  bindToRoot(EnglishRoute as never, "/realm/english") as never,
  bindToRoot(GaeilgeRoute as never, "/realm/gaeilge") as never,
  bindToRoot(ComputerScienceRoute as never, "/realm/computer_science") as never,
  bindToRoot(StudentMasteryRoute as never, "/student/$id/mastery") as never,
  bindToRoot(CredentialRoute as never, "/credential/$badge_id") as never,
  bindToRoot(AnchorRoute as never, "/anchor/$date") as never,
  bindToRoot(DevWorkbenchRoute as never, "/dev/workbench") as never,
]);

export function getRouter() {
  return createRouter({
    routeTree,
    scrollRestoration: true,
  });
}
