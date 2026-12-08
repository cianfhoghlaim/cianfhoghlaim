/**
 * TanStack Start 1.0 client hydration entrypoint for cianfhoghlaim-nua.
 */

import { StartClient } from "@tanstack/react-start/client";
import { StrictMode } from "react";
import { hydrateRoot } from "react-dom/client";

hydrateRoot(
  document,
  <StrictMode>
    <StartClient />
  </StrictMode>,
);
