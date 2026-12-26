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

type NavSection = "learn" | "build" | "operate" | "research";

const NAV_SECTIONS: ReadonlyArray<{ id: NavSection; label: string; hint: string }> = [
  { id: "learn", label: "Learn", hint: "Education verticals & the Túatha MMO" },
  { id: "build", label: "Build", hint: "Guided tour, lakehouse & provenance" },
  { id: "operate", label: "Operate", hint: "Two-node ops, fleet & review tools" },
  { id: "research", label: "Research", hint: "Public OSINT, law & languages" },
];

const WORKBENCH_TABS: ReadonlyArray<{
  group: AudienceGroup;
  label: string;
  to: string;
  section: NavSection;
}> = [
  { group: "showcase", label: "Guided Tour", to: "/", section: "build" },
  { group: "researcher", label: "Lakehouse & Flows", to: "/researcher", section: "build" },
  { group: "provenance", label: "Provenance", to: "/provenance", section: "build" },
  { group: "education", label: "Education (8 Isles)", to: "/education", section: "learn" },
  { group: "student", label: "NI+ROI Student", to: "/student", section: "learn" },
  { group: "ipad_exams", label: "iPad Exams", to: "/ipad-exams", section: "learn" },
  { group: "mmo", label: "Túatha MMO", to: "/mmo", section: "learn" },
  { group: "ops", label: "Two-Node Ops", to: "/ops", section: "operate" },
  { group: "admin", label: "Self-Hosted UIs", to: "/admin", section: "operate" },
  { group: "hitl", label: "HITL Studio", to: "/hitl", section: "operate" },
  { group: "media", label: "Media Studio", to: "/media", section: "operate" },
  { group: "cianchosaint", label: "Cianchosaint (OSINT)", to: "/cianchosaint", section: "research" },
  { group: "ciandlithe", label: "Ciandlithe (Law)", to: "/ciandlithe", section: "research" },
  { group: "ciancheiltis", label: "Ciancheiltis (Languages)", to: "/ciancheiltis", section: "research" },
];

const GITHUB_REPO_URL = "https://github.com/cianfhoghlaim/cianfhoghlaim";

const CHAIN: ReadonlyArray<{ layer: "repo" | "data" | "infra" | "web"; label: string }> = [
  { layer: "repo", label: "Repo" },
  { layer: "data", label: "Data" },
  { layer: "infra", label: "Infra" },
  { layer: "web", label: "Web" },
];

/** Open and scroll to the current page's LineageStrip (if the route mounted one). */
function revealLineage(): void {
  const el = document.querySelector<HTMLElement>("[data-lineage-route]");
  if (!el) return;
  const toggle = el.querySelector<HTMLButtonElement>("button[aria-expanded]");
  if (toggle && toggle.getAttribute("aria-expanded") === "false") toggle.click();
  el.scrollIntoView({ behavior: "smooth", block: "start" });
}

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

  const visibleTabs = WORKBENCH_TABS.filter(
    (t) => !(IS_PUBLIC_DEMO_MODE && LOCAL_ONLY_GROUPS.has(t.group)),
  );

  return (
    <div className="flex min-h-screen flex-col" style={{ background: "var(--cf-bg)", color: "var(--cf-text)" }}>
      <a href="#main-content" className="cf-skip-link">
        Skip to content
      </a>

      <header
        className="sticky top-0 z-40 border-b px-4 py-2.5 text-white shadow-sm sm:px-6"
        style={{ background: "var(--color-ink-900)", borderColor: "var(--color-ink-700)" }}
      >
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-4 gap-y-2">
          <div className="flex items-center gap-3">
            <Link to="/" className="cf-display text-lg font-bold tracking-tight text-white">
              cianfhoghlaim<span style={{ color: "var(--color-gold-300)" }}>·nua</span>
            </Link>
            <span
              className="hidden rounded px-2 py-0.5 text-[11px] font-semibold sm:inline"
              style={{ background: "rgb(20 184 166 / 0.18)", color: "var(--color-turquoise-300)" }}
            >
              {IS_PUBLIC_DEMO_MODE ? "Public demo · sanitized snapshots" : "Self-hosted workbench"}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            {pulse ? (
              <Link
                to="/admin"
                className="flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] text-slate-200 hover:bg-white/10"
                style={{ background: "var(--color-ink-800)" }}
              >
                <span
                  aria-hidden="true"
                  className={"h-2 w-2 rounded-full " + (pulse.up_count > 0 ? "bg-emerald-400" : "bg-amber-400")}
                />
                <span>
                  Bonneagar {pulse.up_count}/{pulse.total} up
                </span>
              </Link>
            ) : null}
            <button
              type="button"
              onClick={revealLineage}
              className="rounded-md border border-white/25 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/10"
            >
              How this page is built
            </button>
            <button
              type="button"
              onClick={toggleDock}
              className="rounded-md px-2.5 py-1 text-xs font-bold"
              style={{ background: "var(--color-gold-300)", color: "var(--color-ink-950)" }}
            >
              Copilot (⌘K)
            </button>
          </div>
        </div>

        <nav aria-label="Primary" className="mx-auto mt-2 max-w-7xl">
          <ul className="flex flex-wrap items-start gap-x-6 gap-y-2">
            {NAV_SECTIONS.map((section) => {
              const tabs = visibleTabs.filter((t) => t.section === section.id);
              if (tabs.length === 0) return null;
              return (
                <li key={section.id} className="min-w-0">
                  <div
                    className="text-[10px] font-bold uppercase tracking-widest"
                    style={{ color: "var(--color-turquoise-300)" }}
                    title={section.hint}
                  >
                    {section.label}
                  </div>
                  <ul className="mt-0.5 flex flex-wrap gap-1">
                    {tabs.map((tab) => {
                      const isActive = tab.group === resolvedActive;
                      return (
                        <li key={tab.group}>
                          <Link
                            to={tab.to as never}
                            onClick={onSelectRouteGroup ? () => onSelectRouteGroup(tab.group) : undefined}
                            aria-current={isActive ? "page" : undefined}
                            className={
                              "inline-block rounded-md px-2.5 py-1 text-xs transition " +
                              (isActive
                                ? "bg-white font-bold text-slate-900"
                                : "text-slate-200 hover:bg-white/10 hover:text-white")
                            }
                          >
                            {tab.label}
                          </Link>
                        </li>
                      );
                    })}
                  </ul>
                </li>
              );
            })}
          </ul>
        </nav>
      </header>

      <div className="border-b px-4 py-1.5 sm:px-6" style={{ background: "var(--cf-surface-2)", borderColor: "var(--cf-border)" }}>
        <ol
          aria-label="Lineage breadcrumb"
          className="mx-auto flex max-w-7xl flex-wrap items-center gap-1.5 text-[11px]"
        >
          {CHAIN.map((c, i) => (
            <li key={c.layer} className="flex items-center gap-1.5">
              {i > 0 ? (
                <span aria-hidden="true" className="cf-muted">
                  →
                </span>
              ) : null}
              <span className={`cf-layer-${c.layer}`}>{c.label}</span>
            </li>
          ))}
          <li className="flex items-center gap-1.5">
            <span aria-hidden="true" className="cf-muted">
              →
            </span>
            <span className="cf-chip" aria-current="page">
              Demo · {pathname === "/" ? "tour" : pathname.replace(/^\//, "")}
            </span>
          </li>
        </ol>
      </div>

      <main id="main-content" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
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

      <footer
        className="border-t px-4 py-4 text-xs sm:px-6"
        style={{ background: "var(--cf-surface)", borderColor: "var(--cf-border)", color: "var(--cf-text-muted)" }}
      >
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
          <span>Cianfhoghlaim v6 · A2UI v{catalog.version} · sanitized, read-only public snapshots</span>
          <span className="flex flex-wrap items-center gap-3">
            <a href={`${GITHUB_REPO_URL}#readme`} target="_blank" rel="noreferrer" className="cf-link font-semibold">
              README on GitHub ↗
            </a>
            <a href={GITHUB_REPO_URL} target="_blank" rel="noreferrer" className="cf-link">
              Source ↗
            </a>
          </span>
        </div>
      </footer>

      <CianfhoghlaimCopilotDock />
    </div>
  );
}

export default CianfhoghlaimOS;
