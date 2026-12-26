import { Link } from "@tanstack/react-router";
import * as React from "react";

import { Elections2027GeospatialAtlas } from "../components/cianchosaint/Elections2027GeospatialAtlas";
import { LineageStrip } from "../components/lineage";

export function CianchosaintElectionsPage(): React.ReactElement {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-800/50 bg-slate-900 p-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-[11px] font-bold text-emerald-300 ring-1 ring-emerald-400/40">
              CIANCHOSAINT · ZONE A PUBLIC OSINT
            </span>
            <span className="rounded-full bg-cyan-500/20 px-2.5 py-0.5 text-[11px] font-bold text-cyan-300">
              DuckDB Spatial · PR-STV &amp; FPTP Simulator
            </span>
          </div>
          <h1 className="text-lg font-bold text-white">
            2027–2029 British Isles Electoral &amp; Census Atlas (NI · Liverpool · ROI GE · England GE)
          </h1>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <Link to="/cianchosaint" className="rounded-lg border border-slate-700 px-3 py-1.5 text-slate-300 hover:text-white">
            ← Two-Zone Hub
          </Link>
          <Link to="/cianchosaint-workbench" className="rounded-lg bg-cyan-600 px-3 py-1.5 font-semibold text-white hover:bg-cyan-500">
            Photo &amp; Ulster Map Workbench
          </Link>
        </div>
      </header>

      <LineageStrip routeId="cianchosaint-elections" />

      <Elections2027GeospatialAtlas />
    </div>
  );
}
