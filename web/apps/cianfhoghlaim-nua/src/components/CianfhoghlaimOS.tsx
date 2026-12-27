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
  | "repo"
  | "demo"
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

export const IS_PUBLIC_DEMO_MODE =
  (import.meta as unknown as { env?: Record<string, string | undefined> }).env
    ?.VITE_PUBLIC_DEMO_MODE === "true" ||
  (typeof window !== "undefined" &&
    (window.location.hostname.endsWith(".workers.dev") ||
      window.location.hostname.startsWith("demo.")));


const GITHUB_REPO_URL = "https://github.com/cianfhoghlaim/cianfhoghlaim";

const PRIMARY_NAV: ReadonlyArray<{ group: AudienceGroup; label: string; to: string }> = [
  { group: "showcase", label: "Home", to: "/" },
  { group: "repo", label: "Repo", to: "/repo" },
  { group: "demo", label: "Demo", to: "/demo" },
];

/** Local/Pangolin-only workbenches (hidden on the public demo). */
const LOCAL_WORKBENCHES: ReadonlyArray<{ group: AudienceGroup; label: string; to: string }> = [
  { group: "education", label: "Education", to: "/education" },
  { group: "student", label: "Student", to: "/student" },
  { group: "ipad_exams", label: "iPad Exams", to: "/ipad-exams" },
  { group: "mmo", label: "Túatha MMO", to: "/mmo" },
  { group: "ops", label: "Two-Node Ops", to: "/ops" },
  { group: "admin", label: "Self-Hosted UIs", to: "/admin" },
  { group: "researcher", label: "Lakehouse & Flows", to: "/researcher" },
  { group: "provenance", label: "Provenance", to: "/provenance" },
  { group: "hitl", label: "HITL Studio", to: "/hitl" },
  { group: "media", label: "Media Studio", to: "/media" },
  { group: "cianchosaint", label: "Cianchosaint", to: "/cianchosaint" },
  { group: "ciandlithe", label: "Ciandlithe", to: "/ciandlithe" },
  { group: "ciancheiltis", label: "Ciancheiltis", to: "/ciancheiltis" },
];

function inferAudienceFromPathname(pathname: string): AudienceGroup | null {
  if (pathname === "/") return "showcase";
  if (pathname.startsWith("/repo")) return "repo";
  if (pathname.startsWith("/demo")) return "demo";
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
  return null;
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
  const [themePref, setThemePref] = React.useState<"system" | "light" | "dark">(() => {
    if (typeof window === "undefined") return "system";
    const saved = window.localStorage.getItem("cf-theme");
    return saved === "light" || saved === "dark" ? saved : "system";
  });

  React.useEffect(() => {
    if (typeof document === "undefined") return;
    const root = document.documentElement;
    root.classList.remove("light", "dark");
    if (themePref === "light" || themePref === "dark") {
      root.classList.add(themePref);
    }
    try {
      if (themePref === "system") {
        window.localStorage.removeItem("cf-theme");
      } else {
        window.localStorage.setItem("cf-theme", themePref);
      }
    } catch {
      // ignore storage restrictions
    }
  }, [themePref]);

  const cycleTheme = React.useCallback(() => {
    setThemePref((prev) =>
      prev === "system" ? "light" : prev === "light" ? "dark" : "system",
    );
  }, []);
  const resolvedActive =
    activeRouteGroup ?? inferAudienceFromPathname(pathname);

  // Keep Meta-Workbench Copilot state synchronized with active route & zero-egress lock
  React.useEffect(() => {
    const isCianchosaintVault = pathname.startsWith("/cianchosaint");
    const isCiandlitheVault = pathname.startsWith("/ciandlithe");
    const isVaultRoute = isCianchosaintVault || isCiandlitheVault;
    updateState({
      route: pathname,
      activeDomain: resolvedActive ?? "unknown",
      ...(isVaultRoute
        ? {
            privacyTier: "vault_zero_egress",
            activeAgent: isCiandlitheVault
              ? "ciandlithe_analyst"
              : "cianchosaint_analyst",
          }
        : {}),
    });
  }, [pathname, resolvedActive, updateState]);

  const { data: pulse } = useQuery({
    queryKey: ["bonneagar", "pulse"],
    queryFn: fetchPulse,
    staleTime: 30_000,
    enabled: !IS_PUBLIC_DEMO_MODE,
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
    pathname.startsWith("/ciandlithe/workbench") ||
    pathname.startsWith("/tuatha-atlas")
  ) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-100">
        {children}
      </div>
    );
  }

  const linkClass = (active: boolean): string =>
    "inline-block rounded-md px-3 py-1.5 text-sm transition " +
    (active
      ? "bg-[#143536] font-semibold text-[#99f6e4] ring-1 ring-[#2dd4bf]/45"
      : "text-slate-200 hover:bg-white/10 hover:text-white");

  return (
    <div className="flex min-h-screen flex-col" style={{ background: "var(--cf-bg)", color: "var(--cf-text)" }}>
      <a href="#main-content" className="cf-skip-link">
        Skip to content
      </a>

      <header
        className="sticky top-0 z-40 border-b px-4 py-2.5 text-white shadow-sm sm:px-6"
        style={{
          background: "linear-gradient(180deg, #0b1117 0%, #0e161f 100%)",
          borderColor: "rgb(200 150 28 / 0.28)",
        }}
      >
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-6 gap-y-2">
          <Link to="/" className="group flex items-center gap-2.5">
            <svg
              width="24"
              height="24"
              viewBox="0 0 28 28"
              fill="none"
              aria-hidden="true"
              className="shrink-0"
            >
              <circle cx="14" cy="14" r="12" stroke="#f2cf66" strokeWidth="1.25" strokeOpacity="0.85" />
              <circle cx="14" cy="14" r="7.5" stroke="#5eead4" strokeWidth="1" strokeDasharray="2 2.2" strokeOpacity="0.8" />
              <path
                d="M14 3.5L16.2 11.8L24.5 14L16.2 16.2L14 24.5L11.8 16.2L3.5 14L11.8 11.8L14 3.5Z"
                fill="#5eead4"
                fillOpacity="0.2"
                stroke="#f2cf66"
                strokeWidth="1"
              />
              <circle cx="14" cy="14" r="1.8" fill="#f2cf66" />
            </svg>
            <span className="cf-display text-lg font-bold tracking-tight text-white">
              cianfhoghlaim<span style={{ color: "var(--color-gold-300)" }}>·nua</span>
            </span>
          </Link>

          <nav aria-label="Primary" className="flex flex-wrap items-center gap-1">
            {PRIMARY_NAV.map((item) => (
              <Link
                key={item.group}
                to={item.to as never}
                aria-current={item.group === resolvedActive ? "page" : undefined}
                className={linkClass(item.group === resolvedActive)}
              >
                {item.label}
              </Link>
            ))}
            <Link to={"/demo#notebooks" as never} className={linkClass(false)}>
              Notebooks
            </Link>
            <a href={GITHUB_REPO_URL} target="_blank" rel="noreferrer" className={linkClass(false)}>
              GitHub ↗
            </a>
            <button
              type="button"
              onClick={cycleTheme}
              aria-label={`Color theme: ${themePref}. Click to switch.`}
              title={`Theme: ${themePref} (click to cycle System / Light / Dark)`}
              className="ml-1 inline-flex items-center gap-1 rounded-md border border-white/20 bg-white/5 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-white/15 hover:text-white"
            >
              <span aria-hidden="true">
                {themePref === "dark" ? "☾" : themePref === "light" ? "☀" : "◐"}
              </span>
              <span className="capitalize">{themePref}</span>
            </button>
            {!IS_PUBLIC_DEMO_MODE ? (
              <>
                <details className="relative">
                  <summary className={linkClass(false) + " cursor-pointer list-none"}>Local workbenches ▾</summary>
                  <ul
                    className="absolute right-0 z-50 mt-1 grid w-64 gap-0.5 rounded-lg border p-1.5 shadow-lg"
                    style={{ background: "var(--color-ink-800)", borderColor: "var(--color-ink-700)" }}
                  >
                    {LOCAL_WORKBENCHES.map((tab) => (
                      <li key={tab.group}>
                        <Link
                          to={tab.to as never}
                          onClick={onSelectRouteGroup ? () => onSelectRouteGroup(tab.group) : undefined}
                          aria-current={tab.group === resolvedActive ? "page" : undefined}
                          className={linkClass(tab.group === resolvedActive) + " w-full text-xs"}
                        >
                          {tab.label}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </details>
                {pulse ? (
                  <Link to="/admin" className="ml-1 flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] text-slate-200 hover:bg-white/10">
                    <span
                      aria-hidden="true"
                      className={"h-2 w-2 rounded-full " + (pulse.up_count > 0 ? "bg-emerald-400" : "bg-amber-400")}
                    />
                    {pulse.up_count}/{pulse.total} up
                  </Link>
                ) : null}
                <button
                  type="button"
                  onClick={toggleDock}
                  className="ml-1 rounded-md px-2.5 py-1 text-xs font-bold"
                  style={{ background: "var(--color-gold-300)", color: "var(--color-ink-950)" }}
                >
                  Copilot (⌘K)
                </button>
              </>
            ) : null}
          </nav>
        </div>
      </header>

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
          <span>Cianfhoghlaim · sanitized, read-only public snapshots · A2UI v{catalog.version}</span>
          <span className="flex flex-wrap items-center gap-4">
            <Link to="/repo" className="cf-link">Repo explorer</Link>
            <Link to="/demo" className="cf-link">Demo</Link>
            <a href={`${GITHUB_REPO_URL}#readme`} target="_blank" rel="noreferrer" className="cf-link font-semibold">
              README on GitHub ↗
            </a>
          </span>
        </div>
      </footer>

      {!IS_PUBLIC_DEMO_MODE ? <CianfhoghlaimCopilotDock /> : null}
    </div>
  );
}

export default CianfhoghlaimOS;
