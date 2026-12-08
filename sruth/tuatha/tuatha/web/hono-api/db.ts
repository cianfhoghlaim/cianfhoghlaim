// tuatha.web.hono-api.db — Lakehouse Postgres (:5433) + in-memory badge ledger adapter for Bun runtime.
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import postgres from "postgres";

function getPgClient() {
  const repoEnv = resolve(import.meta.dir, "../../../../../.env");
  let pw = process.env.POSTGRES_PASSWORD ?? "devpassword";
  if (existsSync(repoEnv)) {
    const m = readFileSync(repoEnv, "utf8").match(/^POSTGRES_PASSWORD=(.+)$/m);
    if (m?.[1]) pw = m[1].trim().replace(/^["']|["']$/g, "");
  }
  const url =
    process.env.DATABASE_URL ??
    `postgresql://${process.env.POSTGRES_USER ?? "lakekeeper"}:${pw}@127.0.0.1:${process.env.POSTGRES_PORT ?? "5433"}/ducklake_cianfhoghlaim`;
  return postgres(url, { prepare: false, max: 2 });
}

const sqlClient = getPgClient();
const memoryBadges: Array<Record<string, unknown>> = [
  {
    badge_id: "badge-ni-roi-eng-01",
    student_id: "demo",
    subject: "english",
    jurisdiction: "republic_of_ireland",
    title: "Comparative Literary Vision & CCEA Shakespearean Mastery",
    awarded_at: new Date().toISOString(),
  },
];

export const db = {
  query: async <T = unknown>(sql: string, params: unknown[] = []): Promise<T[]> => {
    try {
      if (sql.toLowerCase().includes("badge")) {
        return memoryBadges as unknown as T[];
      }
      const rows = await sqlClient.unsafe(sql, params as never[]);
      return rows as unknown as T[];
    } catch {
      return [] as T[];
    }
  },
  insert: async (_sql: string, params: unknown[] = []): Promise<void> => {
    memoryBadges.push({ badge_id: `badge-${Date.now()}`, params, awarded_at: new Date().toISOString() });
  },
};
