/**
 * CianfhoghlaimOS — unified app shell for the consolidated cianfhoghlaim-nua web app.
 * Connects all 6 audience tabs (Student, Educator, Researcher, Author, MMO, Admin)
 * with TanStack Router navigation and the 8-subnation StageOverview bar.
 */

import {
  DEFAULT_BRITISH_ISLES_STAGES,
  StageOverview,
} from "@cianfhoghlaim/a2ui";
import { Link, useRouterState } from "@tanstack/react-router";
import * as React from "react";

import { useA2UICatalog } from "../copilot/CopilotKitProvider";

export type AudienceGroup =
  | "student"
  | "educator"
  | "researcher"
  | "author"
  | "mmo"
  | "admin";

export interface CianfhoghlaimOSProps {
  children: React.ReactNode;
  activeRouteGroup?: AudienceGroup;
  onSelectRouteGroup?: (group: AudienceGroup) => void;
}

const AUDIENCE_TABS: ReadonlyArray<{
  group: AudienceGroup;
  label: string;
  to: string;
}> = [
  { group: "student", label: "Student", to: "/" },
  { group: "educator", label: "Educator", to: "/educator" },
  { group: "researcher", label: "Researcher", to: "/researcher" },
  { group: "author", label: "Author", to: "/author" },
  { group: "mmo", label: "MMO", to: "/mmo" },
  { group: "admin", label: "Admin", to: "/admin" },
];

function inferAudienceFromPathname(pathname: string): AudienceGroup {
  if (pathname.startsWith("/educator")) return "educator";
  if (
    pathname.startsWith("/researcher") ||
    pathname.startsWith("/ciandlithe") ||
    pathname.startsWith("/cianchosaint")
  ) {
    return "researcher";
  }
  if (pathname.startsWith("/author")) return "author";
  if (pathname.startsWith("/mmo")) return "mmo";
  if (pathname.startsWith("/admin")) return "admin";
  return "student";
}

export function CianfhoghlaimOS({
  children,
  activeRouteGroup,
  onSelectRouteGroup,
}: CianfhoghlaimOSProps): React.ReactElement {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  });
  const catalog = useA2UICatalog();
  const [selectedStage, setSelectedStage] = React.useState<string>("ie-lc");
  const resolvedActive =
    activeRouteGroup ?? inferAudienceFromPathname(pathname);

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <header className="border-b border-slate-200 bg-white px-6 py-3 shadow-sm">
        <div className="mx-auto flex max-w-7xl items-baseline justify-between gap-4">
          <h1 className="text-xl font-bold text-slate-900">
            cianfhoghlaim-nua
          </h1>
          <span className="text-xs text-slate-500">
            TanStack Start 1.0 · AG-UI 1.0 · {catalog.components.length} A2UI
            surfaces
          </span>
        </div>
      </header>

      <nav
        className="border-b border-slate-200 bg-white px-6 py-2"
        aria-label="Audience route groups"
      >
        <ol className="mx-auto flex max-w-7xl flex-wrap gap-2">
          {AUDIENCE_TABS.map((tab) => {
            const isActive = tab.group === resolvedActive;
            return (
              <li key={tab.group}>
                <Link
                  to={tab.to}
                  onClick={
                    onSelectRouteGroup
                      ? () => onSelectRouteGroup(tab.group)
                      : undefined
                  }
                  aria-current={isActive ? "page" : undefined}
                  className={
                    "inline-block rounded-md border px-3 py-1.5 text-sm transition " +
                    (isActive
                      ? "border-indigo-500 bg-indigo-50 font-medium text-indigo-700"
                      : "border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50")
                  }
                >
                  {tab.label}
                </Link>
              </li>
            );
          })}
        </ol>
      </nav>

      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-6">
        <StageOverview
          stages={DEFAULT_BRITISH_ISLES_STAGES}
          selectedStage={selectedStage}
          onSelectStage={setSelectedStage}
        />
        <div className="mt-6">{children}</div>
      </main>

      <footer className="border-t border-slate-200 bg-white px-6 py-3 text-xs text-slate-500">
        <div className="mx-auto max-w-7xl">
          Cianfhoghlaim v6 · A2UI catalog v{catalog.version} mounted via{" "}
          <code>A2UICatalogContext</code> · 8 British Isles jurisdictions
        </div>
      </footer>
    </div>
  );
}

export default CianfhoghlaimOS;
