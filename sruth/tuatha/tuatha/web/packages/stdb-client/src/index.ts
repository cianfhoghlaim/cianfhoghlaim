/**
 * Dual-connection SpacetimeDB 2.x client service for TUATHA.
 *
 * Mirrors BitCraftPublic's `SpacetimeService` (`global` + active `realm`
 * concurrent WebSocket connections) with clean offline-tolerant fallback for
 * static preview / unit testing when no local SpacetimeDB daemon is running.
 */

import { DbConnection as GlobalDbConnection } from "@tuatha/stdb-bindings-global";
import { DbConnection as RealmDbConnection } from "@tuatha/stdb-bindings-realm";
import {
  GLOBAL_STATIC_AND_VIEW_QUERIES,
  REALM_EPHEMERAL_EVENT_QUERIES,
  REALM_STATIC_DESC_QUERIES,
  diffChunkWindow,
  encodeChunkIndex,
  getInnerChunkQueries,
} from "./subscriptions";

export * from "./subscriptions";

export interface TuathaConnectionConfig {
  uri: string;
  globalDbName?: string;
  realmDbName?: string;
  token?: string;
}

export interface LiveLabBenchSnapshot {
  benchId: bigint;
  recipeSlug: string;
  buretteVolumeMl: number;
  dispensedMl: number;
  flaskVolumeMl: number;
  stopcockOpen: boolean;
  currentPh: number;
  indicatorState: "alkaline_yellow" | "endpoint_peach" | "overshoot_red";
  indicatorHex: string;
  concordantTitres: number;
  completed: boolean;
  provenanceSha256: string;
}

export interface TitrationDropSnapshot {
  benchId: bigint;
  studentId: string;
  mlDispensed: number;
  newBuretteMl: number;
  newPh: number;
  indicatorState: string;
  indicatorHex: string;
}

export interface AssetManifestEntry {
  assetKey: string;
  assetKind: string;
  gltfUrl: string;
  pbrAlbedoUrl: string;
  pbrNormalUrl: string;
  pbrRoughnessUrl: string;
  spriteUrl: string;
  vlmScore: number;
  provenanceSha256: string;
}

export type ConnectionStatus = "disconnected" | "connecting" | "connected" | "offline_fallback";

/**
 * Deterministic local mirror of `tuath-realm::compute_titration_chemistry`
 * used strictly when SpacetimeDB is offline (e.g., static demo or unit tests).
 */
export function computeTitrationChemistryLocal(
  dispensedMl: number,
  equivalenceMl: number = 22.5,
  toleranceMl: number = 0.25,
): { ph: number; indicatorState: "alkaline_yellow" | "endpoint_peach" | "overshoot_red"; indicatorHex: string } {
  const eq = Math.max(equivalenceMl, 0.1);
  const diff = dispensedMl - eq;

  let ph: number;
  if (diff < -toleranceMl) {
    const ratio = Math.min(Math.max(dispensedMl / eq, 0), 0.99);
    ph = 11.2 - ratio * 5.2;
  } else if (Math.abs(diff) <= toleranceMl) {
    ph = 3.8 - (diff / Math.max(toleranceMl, 0.05)) * 0.6;
  } else {
    const excess = Math.min(Math.max(diff - toleranceMl, 0), 25.0);
    ph = Math.min(Math.max(2.8 - excess * 0.06, 1.2), 2.8);
  }

  const roundedPh = Math.round(ph * 100) / 100;
  if (roundedPh >= 4.4) {
    return { ph: roundedPh, indicatorState: "alkaline_yellow", indicatorHex: "#FACC15" };
  }
  if (roundedPh >= 3.1) {
    return { ph: roundedPh, indicatorState: "endpoint_peach", indicatorHex: "#FDBA74" };
  }
  return { ph: roundedPh, indicatorState: "overshoot_red", indicatorHex: "#EF4444" };
}

export class TuathaSpacetimeService {
  public globalConn: GlobalDbConnection | null = null;
  public realmConn: RealmDbConnection | null = null;
  public status: ConnectionStatus = "disconnected";

  private activeChunks = new Set<bigint>();
  private statusListeners = new Set<(status: ConnectionStatus) => void>();
  private benchListeners = new Set<(bench: LiveLabBenchSnapshot) => void>();
  private dropListeners = new Set<(drop: TitrationDropSnapshot) => void>();

  public onStatusChange(fn: (status: ConnectionStatus) => void): () => void {
    this.statusListeners.add(fn);
    return () => this.statusListeners.delete(fn);
  }

  public onLabBenchChange(fn: (bench: LiveLabBenchSnapshot) => void): () => void {
    this.benchListeners.add(fn);
    return () => this.benchListeners.delete(fn);
  }

  public onTitrationDrop(fn: (drop: TitrationDropSnapshot) => void): () => void {
    this.dropListeners.add(fn);
    return () => this.dropListeners.delete(fn);
  }

  private setStatus(next: ConnectionStatus): void {
    this.status = next;
    for (const fn of this.statusListeners) fn(next);
  }

  public connect(config: TuathaConnectionConfig): void {
    this.setStatus("connecting");
    const globalDb = config.globalDbName ?? "tuath-global";
    const realmDb = config.realmDbName ?? "tuath-realm-chemistry";

    try {
      this.globalConn = GlobalDbConnection.builder()
        .withUri(config.uri)
        .withDatabaseName(globalDb)
        .withToken(config.token)
        .onConnect((conn) => {
          conn.subscriptionBuilder().subscribe([...GLOBAL_STATIC_AND_VIEW_QUERIES]);
        })
        .onConnectError(() => {
          this.setStatus("offline_fallback");
        })
        .build();

      this.realmConn = RealmDbConnection.builder()
        .withUri(config.uri)
        .withDatabaseName(realmDb)
        .withToken(config.token)
        .onConnect((conn) => {
          this.setStatus("connected");
          conn.subscriptionBuilder().subscribe([
            ...REALM_STATIC_DESC_QUERIES,
            ...REALM_EPHEMERAL_EVENT_QUERIES,
          ]);
          this.updateChunkWindow(0, 0, 1);

          conn.db.lab_bench_state.onInsert((_ctx, row) => this.emitBench(row));
          conn.db.lab_bench_state.onUpdate((_ctx, _old, row) => this.emitBench(row));
          conn.db.titration_drop_event.onInsert((_ctx, evt) => {
            for (const fn of this.dropListeners) {
              fn({
                benchId: evt.benchId,
                studentId: evt.studentId,
                mlDispensed: evt.mlDispensed,
                newBuretteMl: evt.newBuretteMl,
                newPh: evt.newPh,
                indicatorState: evt.indicatorState,
                indicatorHex: evt.indicatorHex,
              });
            }
          });
        })
        .onConnectError(() => {
          this.setStatus("offline_fallback");
        })
        .build();
    } catch {
      this.setStatus("offline_fallback");
    }
  }

  public updateChunkWindow(centerX: number, centerZ: number, radius: number = 1): void {
    if (!this.realmConn) return;
    const diff = diffChunkWindow(this.activeChunks, centerX, centerZ, radius);
    const queries: string[] = [];
    for (const chunkIdx of diff.toSubscribe) {
      queries.push(...getInnerChunkQueries(chunkIdx));
      this.activeChunks.add(chunkIdx);
    }
    if (queries.length > 0) {
      this.realmConn.subscriptionBuilder().subscribe(queries);
    }
  }

  public getAssetManifestMap(): Map<string, AssetManifestEntry> {
    const map = new Map<string, AssetManifestEntry>();
    if (!this.realmConn) return map;
    for (const row of this.realmConn.db.asset_manifest_desc.iter()) {
      map.set(row.assetKey, {
        assetKey: row.assetKey,
        assetKind: row.assetKind,
        gltfUrl: row.gltfUrl,
        pbrAlbedoUrl: row.pbrAlbedoUrl,
        pbrNormalUrl: row.pbrNormalUrl,
        pbrRoughnessUrl: row.pbrRoughnessUrl,
        spriteUrl: row.spriteUrl,
        vlmScore: row.vlmScore,
        provenanceSha256: row.provenanceSha256,
      });
    }
    return map;
  }

  public createOrJoinChemistryBench(benchId: bigint = 1n): void {
    if (!this.realmConn) return;
    this.realmConn.reducers.createOrJoinLabBench({
      benchId,
      recipeSlug: "lc-chem-hcl-na2co3-titration",
      chunkIndex: encodeChunkIndex(0, 0),
    });
  }

  public dispenseReagent(benchId: bigint, studentId: string, mlDelta: number): void {
    if (!this.realmConn) return;
    this.realmConn.reducers.dispenseReagent({ benchId, studentId, mlDelta });
  }

  public submitTitrationReading(
    benchId: bigint,
    studentId: string,
    reportedTitreMl: number,
    reportedMolarity: number,
    languageCode: string,
  ): void {
    if (!this.realmConn) return;
    this.realmConn.reducers.submitTitrationReading({
      benchId,
      studentId,
      reportedTitreMl,
      reportedMolarity,
      languageCode,
    });
  }

  public resetLabBench(benchId: bigint): void {
    if (!this.realmConn) return;
    this.realmConn.reducers.resetLabBench({ benchId });
  }

  public awardAnamSpirit(
    studentId: string,
    baseAmount: bigint,
    languageCode: string,
    provenanceSha256: string,
    subjectSlug: string,
    chamberId: string,
  ): void {
    if (!this.globalConn) return;
    this.globalConn.reducers.awardAnamSpirit({
      studentId,
      baseAmount,
      languageCode,
      provenanceSha256,
      subjectSlug,
      chamberId,
    });
  }

  public disconnect(): void {
    this.globalConn?.disconnect();
    this.realmConn?.disconnect();
    this.globalConn = null;
    this.realmConn = null;
    this.activeChunks.clear();
    this.setStatus("disconnected");
  }

  private emitBench(row: {
    benchId: bigint;
    recipeSlug: string;
    buretteVolumeMl: number;
    dispensedMl: number;
    flaskVolumeMl: number;
    stopcockOpen: boolean;
    currentPh: number;
    indicatorState: string;
    indicatorHex: string;
    concordantTitres: number;
    completed: boolean;
    provenanceSha256: string;
  }): void {
    const snap: LiveLabBenchSnapshot = {
      benchId: row.benchId,
      recipeSlug: row.recipeSlug,
      buretteVolumeMl: row.buretteVolumeMl,
      dispensedMl: row.dispensedMl,
      flaskVolumeMl: row.flaskVolumeMl,
      stopcockOpen: row.stopcockOpen,
      currentPh: row.currentPh,
      indicatorState: row.indicatorState as LiveLabBenchSnapshot["indicatorState"],
      indicatorHex: row.indicatorHex,
      concordantTitres: row.concordantTitres,
      completed: row.completed,
      provenanceSha256: row.provenanceSha256,
    };
    for (const fn of this.benchListeners) fn(snap);
  }
}
