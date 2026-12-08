/**
 * CopilotKitProvider — unified CopilotKit + A2UI catalog context provider
 * for the consolidated cianfhoghlaim-nua app.
 *
 * Provides the A2UI catalog metadata via `A2UICatalogContext` rather than
 * rendering a raw plain JS object as a React child.
 */

import { createCatalog, type A2UICatalog } from "@cianfhoghlaim/a2ui";
import { CopilotKit } from "@copilotkit/react-core";
import * as React from "react";

const DEFAULT_CATALOG: A2UICatalog = createCatalog();

export const A2UICatalogContext =
  React.createContext<A2UICatalog>(DEFAULT_CATALOG);

export function useA2UICatalog(): A2UICatalog {
  return React.useContext(A2UICatalogContext);
}

export interface CopilotKitProviderProps {
  children: React.ReactNode;
  runtimeUrl?: string;
  agent?: string;
  catalog?: A2UICatalog;
}

export function CopilotKitProvider({
  children,
  runtimeUrl = "/api/copilotkit",
  agent = "cianfhoghlaim",
  catalog,
}: CopilotKitProviderProps): React.ReactElement {
  const resolvedCatalog = React.useMemo(
    () => catalog ?? createCatalog(),
    [catalog],
  );

  return (
    <CopilotKit runtimeUrl={runtimeUrl} agent={agent}>
      <A2UICatalogContext.Provider value={resolvedCatalog}>
        {children}
      </A2UICatalogContext.Provider>
    </CopilotKit>
  );
}

export default CopilotKitProvider;
