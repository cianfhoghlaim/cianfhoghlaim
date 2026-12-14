/**
 * BitCraftPublic-aligned tiered & sliding-window spatial chunk subscriptions.
 *
 * Mirrors `Assets/_Project/Scripts/GameSystems/Initialization/SubscriptionQueries.cs`:
 * 1. Static `*_desc` tables subscribed once on connect.
 * 2. Caller-scoped `#[view]` & player tables on `tuath-global`.
 * 3. Sliding-window spatial chunk diffing (3x3 inner active benches/apparatus,
 *    5x5 outer realm landmarks) retaining overlapping chunk handles.
 * 4. Ephemeral SpacetimeDB 2.x `*_event` tables for live collaborative VFX.
 */

export const GLOBAL_STATIC_AND_VIEW_QUERIES: readonly string[] = [
  "SELECT * FROM global_config",
  "SELECT * FROM realm_connection_info",
  "SELECT * FROM my_mastery_history",
  "SELECT * FROM anam_companion_state",
  "SELECT * FROM player_progress",
];

export const REALM_STATIC_DESC_QUERIES: readonly string[] = [
  "SELECT * FROM realm_config",
  "SELECT * FROM syllabus_unit_desc",
  "SELECT * FROM formative_chamber_desc",
  "SELECT * FROM apparatus_desc",
  "SELECT * FROM experiment_recipe_desc",
  "SELECT * FROM experiment_step_desc",
  "SELECT * FROM asset_manifest_desc",
];

export const REALM_EPHEMERAL_EVENT_QUERIES: readonly string[] = [
  "SELECT * FROM titration_drop_event",
  "SELECT * FROM anam_pulse_event",
  "SELECT * FROM chamber_step_feedback_event",
];

/** Encode (chunkX, chunkZ) into a deterministic high-cardinality u64-safe key. */
export function encodeChunkIndex(chunkX: number, chunkZ: number): bigint {
  const ux = BigInt(chunkX + 32768) & 0xffffffffn;
  const uz = BigInt(chunkZ + 32768) & 0xffffffffn;
  return (ux << 32n) | uz;
}

/** Generate inner 3x3 full-entity queries for a single spatial chunk. */
export function getInnerChunkQueries(chunkIndex: bigint): string[] {
  const idx = chunkIndex.toString();
  return [
    `SELECT * FROM location_state WHERE chunk_index = ${idx}`,
    `SELECT * FROM mobile_entity_state WHERE chunk_index = ${idx}`,
    `SELECT * FROM lab_bench_state WHERE chunk_index = ${idx}`,
    `SELECT * FROM lab_apparatus_state WHERE chunk_index = ${idx}`,
  ];
}

/** Generate outer 5x5 lightweight queries for distant realm landmarks. */
export function getOuterChunkQueries(chunkIndex: bigint): string[] {
  const idx = chunkIndex.toString();
  return [`SELECT * FROM lab_bench_state WHERE chunk_index = ${idx}`];
}

export interface ChunkWindowDiff {
  toSubscribe: bigint[];
  toUnsubscribe: bigint[];
  retained: bigint[];
}

/**
 * Diff active chunk handles against a new (centerX, centerZ) radius window so
 * overlapping chunks are retained without redundant re-subscriptions.
 */
export function diffChunkWindow(
  currentChunks: ReadonlySet<bigint>,
  centerX: number,
  centerZ: number,
  radius: number = 1,
): ChunkWindowDiff {
  const desired = new Set<bigint>();
  for (let dx = -radius; dx <= radius; dx++) {
    for (let dz = -radius; dz <= radius; dz++) {
      desired.add(encodeChunkIndex(centerX + dx, centerZ + dz));
    }
  }

  const toSubscribe: bigint[] = [];
  const retained: bigint[] = [];
  const toUnsubscribe: bigint[] = [];

  for (const idx of desired) {
    if (currentChunks.has(idx)) {
      retained.push(idx);
    } else {
      toSubscribe.push(idx);
    }
  }
  for (const idx of currentChunks) {
    if (!desired.has(idx)) {
      toUnsubscribe.push(idx);
    }
  }

  return { toSubscribe, toUnsubscribe, retained };
}
