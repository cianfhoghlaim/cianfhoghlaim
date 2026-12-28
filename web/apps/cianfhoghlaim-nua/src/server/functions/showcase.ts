/**
 * Isomorphic TanStack Start server-function helpers for showcase & recursive pedagogy data.
 *
 * Runs cleanly against local/Pangolin Hono API (`:4010`) in workbench mode and
 * zero-vault edge snapshots on `demo.cianfhoghlaim.ie`.
 */
import { createServerFn } from "@tanstack/react-start";

import type { RepoPedagogySnapshot } from "../../lib/tanstack-ecosystem/catalog";

export const getPedagogyLedgerFn = createServerFn({ method: "GET" }).handler(
  async (): Promise<RepoPedagogySnapshot | null> => {
    const base =
      typeof process !== "undefined" && process.env?.VITE_HONO_API_URL
        ? process.env.VITE_HONO_API_URL
        : "https://demo.cianfhoghlaim.ie";
    try {
      const res = await fetch(`${base}/edge-snapshots/repo-pedagogy.v1.json`);
      if (!res.ok) return null;
      return (await res.json()) as RepoPedagogySnapshot;
    } catch {
      return null;
    }
  },
);
