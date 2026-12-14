/**
 * <Realm3DMount> — Babylon.js 3D chamber + Sol-inspired ANAM companion swarm
 * + 3D syllabus apparatus/infographic pedestal mount.
 *
 * Wraps `@tuatha/realm-3d` (`TuathaBabylonScene`) and degrades gracefully
 * in headless/non-WebGL DOM test runners (`happy-dom`) while still exposing
 * live `AnamFormationState` telemetry attributes for inspection and testing.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import {
  ApparatusAssetManager,
  TuathaBabylonScene,
  resolveAnamFormationState,
  type AnamFormation,
  type ChemistryTitrationBenchHandle,
} from "@tuatha/realm-3d";
import {
  TuathaSpacetimeService,
  computeTitrationChemistryLocal,
  type ConnectionStatus,
} from "@tuatha/stdb-client";
import type { SubjectSlug } from "@tuatha/realm-canvas";

export interface Realm3DMountProps {
  readonly subject: SubjectSlug;
  readonly anamSpiritBalance: number;
  readonly nativeVernacularStreak: number;
  readonly celticBonusActive: boolean;
  readonly diagramUrl: string;
  readonly diagramCaption: string;
  readonly formationOverride?: AnamFormation;
  readonly height?: number;
}

export function Realm3DMount({
  subject,
  anamSpiritBalance,
  nativeVernacularStreak,
  celticBonusActive,
  diagramUrl,
  diagramCaption,
  formationOverride,
  height = 420,
}: Realm3DMountProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const sceneRef = useRef<TuathaBabylonScene | null>(null);
  const chemBenchRef = useRef<ChemistryTitrationBenchHandle | null>(null);
  const stdbRef = useRef<TuathaSpacetimeService | null>(null);
  const [webglStatus, setWebglStatus] = useState<"booting" | "ready" | "fallback">("booting");
  const [stdbStatus, setStdbStatus] = useState<ConnectionStatus>("offline_fallback");
  const [dispensedMl, setDispensedMl] = useState<number>(0);
  const [buretteMl, setBuretteMl] = useState<number>(50);
  const [currentPh, setCurrentPh] = useState<number>(11.2);
  const [indicatorState, setIndicatorState] = useState<string>("alkaline_yellow");
  const [indicatorHex, setIndicatorHex] = useState<string>("#FACC15");

  const formationState = useMemo(
    () =>
      resolveAnamFormationState(
        anamSpiritBalance,
        nativeVernacularStreak,
        celticBonusActive,
        formationOverride,
      ),
    [anamSpiritBalance, nativeVernacularStreak, celticBonusActive, formationOverride],
  );

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    try {
      const scene = new TuathaBabylonScene({
        canvas,
        realmId: `${subject}_3d_chamber`,
        antialias: true,
      });
      scene.mountSyllabusDiagramPedestal(diagramUrl, diagramCaption);
      if (subject === "chemistry") {
        const assetMgr = new ApparatusAssetManager(scene.scene);
        assetMgr.registerManifest([
          { assetKey: "chem.burette_50ml", gltfUrl: "/assets/apparatus/chemistry/burette_50ml.glb" },
          { assetKey: "chem.conical_flask_250ml", gltfUrl: "/assets/apparatus/chemistry/conical_flask_250ml.glb" },
        ]);
        chemBenchRef.current = assetMgr.mountChemistryTitrationBench();
      }
      scene.spawnSolCompanionSwarm({
        anamSpiritBalance,
        nativeVernacularStreak,
        celticBonusActive,
        formationOverride,
      });
      scene.start();
      sceneRef.current = scene;
      setWebglStatus("ready");
    } catch {
      // Headless DOM (e.g. happy-dom / Chromebook software fallback without WebGL)
      setWebglStatus("fallback");
    }

    return () => {
      chemBenchRef.current?.dispose();
      chemBenchRef.current = null;
      sceneRef.current?.dispose();
      sceneRef.current = null;
    };
  }, [subject]);

  useEffect(() => {
    if (subject !== "chemistry") return;
    const svc = new TuathaSpacetimeService();
    stdbRef.current = svc;
    const unsubStatus = svc.onStatusChange((s) => setStdbStatus(s));
    const unsubBench = svc.onLabBenchChange((bench) => {
      setDispensedMl(bench.dispensedMl);
      setBuretteMl(bench.buretteVolumeMl);
      setCurrentPh(bench.currentPh);
      setIndicatorState(bench.indicatorState);
      setIndicatorHex(bench.indicatorHex);
      chemBenchRef.current?.syncState({
        buretteVolumeMl: bench.buretteVolumeMl,
        flaskVolumeMl: bench.flaskVolumeMl,
        indicatorHex: bench.indicatorHex,
        stopcockOpen: bench.stopcockOpen,
      });
    });
    const unsubDrop = svc.onTitrationDrop((drop) => {
      chemBenchRef.current?.triggerDropPulse(drop.indicatorHex);
    });
    return () => {
      unsubStatus();
      unsubBench();
      unsubDrop();
      svc.disconnect();
      stdbRef.current = null;
    };
  }, [subject]);

  const handleDispense = (deltaMl: number) => {
    if (stdbRef.current && stdbStatus === "connected") {
      stdbRef.current.dispenseReagent(1n, "student-demo", deltaMl);
      return;
    }
    const nextDispensed = Math.min(50, Math.round((dispensedMl + deltaMl) * 100) / 100);
    const nextBurette = Math.max(0, Math.round((50 - nextDispensed) * 100) / 100);
    const chem = computeTitrationChemistryLocal(nextDispensed);
    setDispensedMl(nextDispensed);
    setBuretteMl(nextBurette);
    setCurrentPh(chem.ph);
    setIndicatorState(chem.indicatorState);
    setIndicatorHex(chem.indicatorHex);
    chemBenchRef.current?.syncState({
      buretteVolumeMl: nextBurette,
      flaskVolumeMl: 25 + nextDispensed,
      indicatorHex: chem.indicatorHex,
      stopcockOpen: true,
    });
    chemBenchRef.current?.triggerDropPulse(chem.indicatorHex);
  };

  const handleResetBench = () => {
    if (stdbRef.current && stdbStatus === "connected") {
      stdbRef.current.resetLabBench(1n);
      return;
    }
    setDispensedMl(0);
    setBuretteMl(50);
    setCurrentPh(11.2);
    setIndicatorState("alkaline_yellow");
    setIndicatorHex("#FACC15");
    chemBenchRef.current?.syncState({
      buretteVolumeMl: 50,
      flaskVolumeMl: 25,
      indicatorHex: "#FACC15",
      stopcockOpen: false,
    });
  };

  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene) return;
    try {
      scene.spawnSolCompanionSwarm({
        anamSpiritBalance,
        nativeVernacularStreak,
        celticBonusActive,
        formationOverride,
      });
      scene.mountSyllabusDiagramPedestal(diagramUrl, diagramCaption);
    } catch {
      // Safe no-op if engine context was lost
    }
  }, [
    anamSpiritBalance,
    nativeVernacularStreak,
    celticBonusActive,
    formationOverride,
    diagramUrl,
    diagramCaption,
  ]);

  return (
    <div
      className="tuatha-realm-3d relative overflow-hidden rounded-xl border border-teal-500/40 bg-slate-950"
      data-subject={subject}
      data-testid="realm-3d-mount"
      data-formation={formationState.formation}
      data-emit-rate={formationState.emitRate}
      data-companion-level={formationState.companionLevel}
    >
      <canvas
        ref={canvasRef}
        style={{ width: "100%", height }}
        data-testid="realm-3d-canvas"
      />
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 bg-slate-900/90 px-4 py-2 text-xs text-slate-200">
        <span>
          <strong>3D Babylon.js Chamber</strong> · Pedestal: {diagramCaption}
        </span>
        <span data-testid="sol-swarm-telemetry" className="font-mono text-teal-300">
          ANAM Sol Swarm: {formationState.formation} (Lv.{formationState.companionLevel} ·{" "}
          {formationState.emitRate} pts/s · {formationState.colorHex})
          {webglStatus === "fallback" ? " · [Headless Telemetry Preview]" : ""}
        </span>
      </div>
      {subject === "chemistry" && (
        <div
          data-testid="chemistry-3d-titration-controls"
          className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 bg-slate-950/95 px-4 py-2 text-xs text-slate-200"
        >
          <div className="flex items-center gap-2 font-mono">
            <span
              className="inline-block h-3 w-3 rounded-full border border-white/40"
              style={{ backgroundColor: indicatorHex }}
            />
            <span data-testid="titration-telemetry">
              Titration Bench · Dispensed: {dispensedMl.toFixed(1)} cm³ · Burette:{" "}
              {buretteMl.toFixed(1)} cm³ · pH {currentPh.toFixed(2)} ({indicatorState})
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              data-testid="btn-dispense-2-5"
              onClick={() => handleDispense(2.5)}
              className="rounded border border-teal-500/50 bg-teal-500/20 px-2.5 py-1 font-mono text-teal-200 hover:bg-teal-500/30"
            >
              +2.5 cm³ HCl
            </button>
            <button
              type="button"
              data-testid="btn-dispense-0-5"
              onClick={() => handleDispense(0.5)}
              className="rounded border border-amber-500/50 bg-amber-500/20 px-2.5 py-1 font-mono text-amber-200 hover:bg-amber-500/30"
            >
              +0.5 cm³ Dropwise
            </button>
            <button
              type="button"
              data-testid="btn-reset-bench"
              onClick={handleResetBench}
              className="rounded border border-slate-700 bg-slate-800 px-2.5 py-1 font-mono text-slate-300 hover:bg-slate-700"
            >
              Reset
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
