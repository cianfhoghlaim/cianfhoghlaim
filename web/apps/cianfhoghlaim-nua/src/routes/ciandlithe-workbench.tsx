/**
 * Legacy route alias (`/ciandlithe-workbench`) redirecting cleanly to the canonical
 * 5-workspace studio route (`/ciandlithe/workbench`).
 */
import { Navigate } from "@tanstack/react-router";
import * as React from "react";

export function CiandlitheWorkbenchPage(): React.ReactElement {
  return <Navigate to={"/ciandlithe/workbench" as never} replace />;
}

export default CiandlitheWorkbenchPage;
