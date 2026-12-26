import { useQuery } from "@tanstack/react-query";

import { FIXTURE_READMES, FIXTURE_SNAPSHOT } from "./fixture";
import { isSnapshotShape, type RepoTreeSnapshot } from "./model";

const TREE_URL = "/repo-explorer/tree.v1.json";

function isDevBuild(): boolean {
  const env = (import.meta as unknown as { env?: Record<string, string | boolean | undefined> })
    .env;
  return env?.DEV === true;
}

export interface LoadedSnapshot {
  snapshot: RepoTreeSnapshot;
  source: "snapshot" | "fixture";
}

async function loadSnapshot(): Promise<LoadedSnapshot> {
  try {
    const res = await fetch(TREE_URL, { headers: { Accept: "application/json" } });
    if (!res.ok) throw new Error(`HTTP ${res.status} for ${TREE_URL}`);
    // SPA fallbacks answer 200 with index.html for missing files; reject non-JSON.
    const data: unknown = await res.json();
    if (!isSnapshotShape(data)) throw new Error("tree.v1.json has an unexpected shape");
    return { snapshot: data, source: "snapshot" };
  } catch (err) {
    if (isDevBuild()) return { snapshot: FIXTURE_SNAPSHOT, source: "fixture" };
    throw err instanceof Error ? err : new Error(String(err));
  }
}

/** Fetches the repo tree snapshot (graceful error state; fixture only in dev). */
export function useRepoSnapshot() {
  return useQuery<LoadedSnapshot, Error>({
    queryKey: ["repo-explorer", "tree.v1"],
    queryFn: loadSnapshot,
    staleTime: 5 * 60_000,
    retry: false,
  });
}

async function loadReadme(url: string): Promise<string> {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const text = await res.text();
    const head = text.slice(0, 200).trimStart().toLowerCase();
    if (head.startsWith("<!doctype") || head.startsWith("<html")) {
      throw new Error("README not found (received HTML)");
    }
    return text;
  } catch (err) {
    const fixture = FIXTURE_READMES[url];
    if (isDevBuild() && fixture !== undefined) return fixture;
    throw err instanceof Error ? err : new Error(String(err));
  }
}

/** Fetches a raw README copy from `/repo-explorer/readmes/*.md`. */
export function useReadme(url: string | undefined) {
  return useQuery<string, Error>({
    queryKey: ["repo-explorer", "readme", url ?? ""],
    queryFn: () => loadReadme(url ?? ""),
    enabled: typeof url === "string" && url.length > 0,
    staleTime: 5 * 60_000,
    retry: false,
  });
}
