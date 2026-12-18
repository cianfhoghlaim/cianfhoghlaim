/**
 * CianfhoghlaimOS — unified self-hosted workbench shell for `cianfhoghlaim-nua`.
 * Connects Platform & Ops (Bonneagar, Media Studio, Lakehouse, Cianchosaint, Túatha)
 * and Education surfaces (Student, Educator, Author) with live Infrastructure Pulse
 * telemetry and the persistent Meta-Workbench CopilotKit + AG-UI Dock.
 */

import {
  DEFAULT_BRITISH_ISLES_STAGES,
  StageOverview,
} from "@cianfhoghlaim/a2ui";
import { useQuery } from "@tanstack/react-query";
import { Link, useRouterState } from "@tanstack/react-router";
import * as React from "react";

import { CianfhoghlaimCopilotDock } from "../copilot/CianfhoghlaimCopilotDock";
import {
  useA2UICatalog,
  useWorkbenchState,
} from "../copilot/CopilotKitProvider";
import { getApiBaseUrl } from "../copilot/agui-bridge";

export type AudienceGroup =
  | "showcase"
  | "provenance"
  | "admin"
  | "ops"
  | "hitl"
  | "ipad_exams"
  | "media"
  | "researcher"
  | "education"
  | "cianchosaint"
  | "ciancheiltis"
  | "ciandlithe"
  | "mmo"
  | "student"
  | "educator"
  | "author";

export interface CianfhoghlaimOSProps {
  children: React.ReactNode;
  activeRouteGroup?: AudienceGroup;
  onSelectRouteGroup?: (group: AudienceGroup) => void;
}

const IS_PUBLIC_DEMO_MODE =
  (import.meta as unknown as { env?: Record<string, string | undefined> }).env
    ?.VITE_PUBLIC_DEMO_MODE === "true" ||
  (typeof window !== "undefined" &&
    window.location.hostname.endsWith(".workers.dev"));

const LOCAL_ONLY_GROUPS = new Set<AudienceGroup>(["hitl", "media"]);

const WORKBENCH_TABS: ReadonlyArray<{
  group: AudienceGroup;
  label: string;
  to: string;
  section: "platform" | "education";
}> = [
  { group: "showcase", label: "Command Center", to: "/", section: "platform" },
  { group: "ops", label: "Two-Node Ops", to: "/ops", section: "platform" },
  { group: "admin", label: "Self-Hosted UIs", to: "/admin", section: "platform" },
  { group: "researcher", label: "Lakehouse & Flows", to: "/researcher", section: "platform" },
  { group: "education", label: "Cianfhoghlaim (8 Isles)", to: "/education", section: "education" },
  { group: "cianchosaint", label: "Cianchosaint (ROI·NI·ENG)", to: "/cianchosaint", section: "education" },
  { group: "ciancheiltis", label: "Ciancheiltis (8 Langs)", to: "/ciancheiltis", section: "education" },
  { group: "ciandlithe", label: "Ciandlithe (ROI·NI·ENG)", to: "/ciandlithe", section: "education" },
  { group: "mmo", label: "Túatha MMO", to: "/mmo", section: "education" },
  { group: "student", label: "NI+ROI Student", to: "/student", section: "education" },
  { group: "provenance", label: "Provenance", to: "/provenance", section: "platform" },
  { group: "ipad_exams", label: "iPad Exams", to: "/ipad-exams", section: "platform" },
];

function inferAudienceFromPathname(pathname: string): AudienceGroup {
  if (pathname === "/") return "showcase";
  if (pathname.startsWith("/education")) return "education";
  if (pathname.startsWith("/student") || pathname.startsWith("/lc/")) return "student";
  if (pathname.startsWith("/provenance")) return "provenance";
  if (pathname.startsWith("/ipad-exams")) return "ipad_exams";
  if (pathname.startsWith("/ops") || pathname.startsWith("/control-panel")) return "ops";
  if (pathname.startsWith("/hitl")) return "hitl";
  if (pathname.startsWith("/admin")) return "admin";
  if (pathname.startsWith("/media")) return "media";
  if (pathname.startsWith("/cianchosaint")) return "cianchosaint";
  if (pathname.startsWith("/ciancheiltis")) return "ciancheiltis";
  if (pathname.startsWith("/ciandlithe")) return "ciandlithe";
  if (pathname.startsWith("/researcher")) return "researcher";
  if (pathname.startsWith("/mmo") || pathname.startsWith("/tuatha")) return "mmo";
  if (pathname.startsWith("/educator")) return "educator";
  if (pathname.startsWith("/author")) return "author";
  return "showcase";
}

interface PulseResponse {
  total: number;
  up_count: number;
  services: Array<{ id: string; name: string; status: string }>;
}

async function fetchPulse(): Promise<PulseResponse | null> {
  try {
    const res = await fetch(`${getApiBaseUrl()}/api/bonneagar/services`, {
      credentials: "include",
    });
    if (!res.ok) return null;
    return (await res.json()) as PulseResponse;
  } catch {
    return null;
  }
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
  const { updateState, toggleDock } = useWorkbenchState();
  const [selectedStage, setSelectedStage] = React.useState<string>("ie-lc");
  const resolvedActive =
    activeRouteGroup ?? inferAudienceFromPathname(pathname);

  // Keep Meta-Workbench Copilot state synchronized with active route & zero-egress lock
  React.useEffect(() => {
    const isVaultRoute = pathname.startsWith("/cianchosaint");
    updateState({
      route: pathname,
      activeDomain: resolvedActive,
      ...(isVaultRoute
        ? {
            privacyTier: "vault_zero_egress",
            activeAgent: "cianchosaint_analyst",
          }
        : {}),
    });
  }, [pathname, resolvedActive, updateState]);

  const { data: pulse } = useQuery({
    queryKey: ["bonneagar", "pulse"],
    queryFn: fetchPulse,
    staleTime: 30_000,
  });

  const showEducationStageBar =
    resolvedActive === "student" ||
    resolvedActive === "educator" ||
    resolvedActive === "researcher";

  // Standalone full-screen chrome for CIANCHOSAINT, CIANDLITHE & TUATHA workbenches
  if (
    pathname.startsWith("/cianchosaint-workbench") ||
    pathname.startsWith("/cianchosaint-elections") ||
    pathname.startsWith("/ciandlithe-workbench") ||
    pathname.startsWith("/tuatha-atlas")
  ) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        {children}
      </div>
    );
  }

  const platformTabs = WORKBENCH_TABS.filter((t) => t.section === "platform");
  const educationTabs = WORKBENCH_TABS.filter((t) => t.section === "education");

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <header className="border-b border-slate-200 bg-slate-900 px-6 py-3 text-white shadow-sm">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4">
          <div className="flex items-baseline gap-3">
            <h1 className="text-lg font-bold tracking-tight text-white">
              cianfhoghlaim-nua
            </h1>
            <span
              className={
                IS_PUBLIC_DEMO_MODE
                  ? "rounded bg-emerald-500/20 px-2 py-0.5 text-[11px] font-medium text-emerald-200 ring-1 ring-emerald-400/30"
                  : "rounded bg-indigo-500/20 px-2 py-0.5 text-[11px] font-medium text-indigo-200 ring-1 ring-indigo-400/30"
              }
            >
              {IS_PUBLIC_DEMO_MODE
                ? "Public Demo · OCI + Cloudflare"
                : "Self-Hosted Workbench"}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs">
            {pulse ? (
              <Link
                to="/admin"
                className="flex items-center gap-1.5 rounded-full bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200 hover:bg-slate-700"
              >
                <span
                  className={
                    "h-2 w-2 rounded-full " +
                    (pulse.up_count > 0 ? "bg-emerald-400" : "bg-amber-400")
                  }
                />
                <span>
                  Bonneagar: {pulse.up_count}/{pulse.total} services up
                </span>
              </Link>
            ) : null}
            <span className="hidden text-slate-400 sm:inline">
              AG-UI 1.0 · {catalog.components.length} A2UI surfaces
            </span>
            <button
              type="button"
              onClick={toggleDock}
              className="rounded-md bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-500"
            >
              Copilot Dock (⌘K)
            </button>
          </div>
        </div>
      </header>

      <nav
        className="border-b border-slate-200 bg-white px-6 py-2"
        aria-label="Workbench navigation"
      >
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <ol className="flex flex-wrap items-center gap-1.5">
            <li className="mr-1 text-[10px] font-semibold tracking-wider text-slate-600 uppercase">
              Platform
            </li>
            {platformTabs
              .filter((tab) => !(IS_PUBLIC_DEMO_MODE && LOCAL_ONLY_GROUPS.has(tab.group)))
              .map((tab) => {
              const isActive = tab.group === resolvedActive;
              return (
                <li key={tab.group}>
                  <Link
                    to={tab.to as never}
                    onClick={
                      onSelectRouteGroup
                        ? () => onSelectRouteGroup(tab.group)
                        : undefined
                    }
                    aria-current={isActive ? "page" : undefined}
                    className={
                      "inline-block rounded-md border px-3 py-1.5 text-xs font-medium transition " +
                      (isActive
                        ? "border-indigo-500 bg-indigo-50 text-indigo-700"
                        : "border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50")
                    }
                  >
                    {tab.label}
                  </Link>
                </li>
              );
            })}
            <li>
              <Link
                to={"/tuatha-atlas" as never}
                className="inline-block rounded-md border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-medium text-teal-800 transition hover:bg-teal-100"
              >
                Túatha Atlas ↗
              </Link>
            </li>
            <li>
              <Link
                to={"/cianchosaint-elections" as never}
                className="inline-block rounded-md border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 transition hover:bg-amber-100"
              >
                2027 Elections ↗
              </Link>
            </li>
          </ol>

          <ol className="flex flex-wrap items-center gap-1.5">
            <li className="mr-1 text-[10px] font-semibold tracking-wider text-slate-600 uppercase">
              Education
            </li>
            {educationTabs.map((tab) => {
              const isActive = tab.group === resolvedActive;
              return (
                <li key={tab.group}>
                  <Link
                    to={tab.to as never}
                    onClick={
                      onSelectRouteGroup
                        ? () => onSelectRouteGroup(tab.group)
                        : undefined
                    }
                    aria-current={isActive ? "page" : undefined}
                    className={
                      "inline-block rounded-md border px-2.5 py-1.5 text-xs transition " +
                      (isActive
                        ? "border-indigo-500 bg-indigo-50 font-medium text-indigo-700"
                        : "border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50")
                    }
                  >
                    {tab.label}
                  </Link>
                </li>
              );
            })}
          </ol>
        </div>
      </nav>

      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-6">
        {showEducationStageBar ? (
          <div className="mb-6">
            <StageOverview
              stages={DEFAULT_BRITISH_ISLES_STAGES}
              selectedStage={selectedStage}
              onSelectStage={setSelectedStage}
            />
          </div>
        ) : null}
        {children}
      </main>

      <footer className="border-t border-slate-200 bg-white px-6 py-3 text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
          <span>
            Cianfhoghlaim v6 · Self-Hosted Workbench · A2UI v{catalog.version}
          </span>
          <span>
            Bonneagar · Meaisínfhoghlaim · DuckLake · Cianchosaint (Zero-Egress) · Túatha
          </span>
        </div>
      </footer>

      <CianfhoghlaimCopilotDock />
    </div>
  );
}

export default CianfhoghlaimOS;
