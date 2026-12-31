import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { drizzle } from "drizzle-orm/postgres-js";
import postgres from "postgres";
import * as schema from "./schema";

function resolveLakehouseDatabaseUrl(): string {
  if (process.env.DATABASE_URL) return process.env.DATABASE_URL;
  const repoEnv = resolve(import.meta.dir, "../../../../.env");
  let pw = process.env.POSTGRES_PASSWORD ?? process.env.DUCKLAKE_POSTGRES_PASSWORD ?? "";
  if (existsSync(repoEnv)) {
    const m = readFileSync(repoEnv, "utf8").match(/^POSTGRES_PASSWORD=(.+)$/m);
    if (m?.[1]) pw = m[1].trim().replace(/^["']|["']$/g, "");
  }
  if (!pw) {
    if (process.env.NODE_ENV === "production") {
      throw new Error("DATABASE_URL or POSTGRES_PASSWORD must be configured in production.");
    }
    pw = "devpassword";
  }
  const user = process.env.POSTGRES_USER ?? "lakekeeper";
  const host = process.env.DUCKLAKE_POSTGRES_HOST ?? "127.0.0.1";
  const port = process.env.POSTGRES_PORT ?? "5433";
  return `postgresql://${user}:${pw}@${host}:${port}/ducklake_cianfhoghlaim`;
}

const connectionString = resolveLakehouseDatabaseUrl();

export const client = postgres(connectionString, {
  prepare: false,
  max: 4,
  ssl: connectionString.includes("psdb.cloud") ? "require" : false,
});

export const db = drizzle(client, { schema });
export type DB = typeof db;
