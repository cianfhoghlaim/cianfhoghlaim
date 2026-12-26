/**
 * CopilotKitProvider — unified CopilotKit v2 + A2UI catalog + Meta-Workbench
 * state provider for the consolidated cianfhoghlaim-nua app.
 */

import { createCatalog, type A2UICatalog } from "@cianfhoghlaim/a2ui";
import { CopilotKit } from "@copilotkit/react-core";
import * as React from "react";

import type { PrivacyTier } from "./agui-bridge";

const DEFAULT_CATALOG: A2UICatalog = createCatalog();

export const A2UICatalogContext =
  React.createContext<A2UICatalog>(DEFAULT_CATALOG);

export function useA2UICatalog(): A2UICatalog {
  return React.useContext(A2UICatalogContext);
}

export interface WorkbenchState {
  activeDomain: string;
  route: string;
  privacyTier: PrivacyTier;
  selectedStack?: string;
  mediaSource?: string;
  selectedAssetIds: string[];
  activeAgent: string;
  dockOpen: boolean;
  extraContext: Record<string, unknown>;
}

export interface WorkbenchContextValue {
  state: WorkbenchState;
  updateState: (patch: Partial<WorkbenchState>) => void;
  setDockOpen: (open: boolean) => void;
  toggleDock: () => void;
}

const DEFAULT_WORKBENCH_STATE: WorkbenchState = {
  activeDomain: "ops",
  route: "/",
  privacyTier: "public",
  selectedAssetIds: [],
  activeAgent: "meta_workbench",
  dockOpen: false,
  extraContext: {},
};

export const WorkbenchStateContext = React.createContext<WorkbenchContextValue>(
  {
    state: DEFAULT_WORKBENCH_STATE,
    updateState: () => {},
    setDockOpen: () => {},
    toggleDock: () => {},
  },
);

export function useWorkbenchState(): WorkbenchContextValue {
  return React.useContext(WorkbenchStateContext);
}

export interface CopilotKitProviderProps {
  children: React.ReactNode;
  runtimeUrl?: string;
  agent?: string;
  catalog?: A2UICatalog;
  /** Set false in public demo mode so CopilotKit does not fetch /api/copilotkit/info. */
  enableRuntime?: boolean;
}

export function CopilotKitProvider({
  children,
  runtimeUrl = "/api/copilotkit",
  agent = "meta_workbench",
  catalog,
  enableRuntime = true,
}: CopilotKitProviderProps): React.ReactElement {
  const resolvedCatalog = React.useMemo(
    () => catalog ?? createCatalog(),
    [catalog],
  );

  const [state, setState] = React.useState<WorkbenchState>(
    DEFAULT_WORKBENCH_STATE,
  );

  const updateState = React.useCallback((patch: Partial<WorkbenchState>) => {
    setState((prev) => ({
      ...prev,
      ...patch,
      extraContext: patch.extraContext
        ? { ...prev.extraContext, ...patch.extraContext }
        : prev.extraContext,
    }));
  }, []);

  const setDockOpen = React.useCallback((open: boolean) => {
    setState((prev) => ({ ...prev, dockOpen: open }));
  }, []);

  const toggleDock = React.useCallback(() => {
    setState((prev) => ({ ...prev, dockOpen: !prev.dockOpen }));
  }, []);

  const workbenchValue = React.useMemo<WorkbenchContextValue>(
    () => ({ state, updateState, setDockOpen, toggleDock }),
    [state, updateState, setDockOpen, toggleDock],
  );

  const inner = (
    <A2UICatalogContext.Provider value={resolvedCatalog}>
      <WorkbenchStateContext.Provider value={workbenchValue}>
        {children}
      </WorkbenchStateContext.Provider>
    </A2UICatalogContext.Provider>
  );

  if (!enableRuntime) {
    return inner;
  }

  return (
    <CopilotKit runtimeUrl={runtimeUrl} agent={agent}>
      {inner}
    </CopilotKit>
  );
}

export default CopilotKitProvider;
