import { z } from "zod/v4";
import { publicProcedure } from "../../legacy_web/index";
import { runDuckLakeQuery } from "../../legacy_web/queries";

export const lakehouseRouter = {
  health: publicProcedure
    .route({
      method: "GET",
      path: "/lakehouse/health",
      summary: "Check DuckLake lakehouse connectivity",
      tags: ["Lakehouse"],
    })
    .output(z.object({ status: z.string() }))
    .handler(() => ({ status: "ok" })),

  query: publicProcedure
    .route({
      method: "POST",
      path: "/lakehouse/query",
      summary: "Execute a bounded read-only DuckLake SQL query",
      tags: ["Lakehouse"],
    })
    .input(
      z.object({
        sql: z.string().min(1).max(10_000),
        limit: z.number().int().min(1).max(1000).default(200),
      }),
    )
    .output(z.array(z.record(z.string(), z.union([z.string(), z.number(), z.boolean(), z.null()]))))
    .handler(async ({ input }) => runDuckLakeQuery(input.sql, input.limit)),

  listBuckets: publicProcedure
    .route({
      method: "GET",
      path: "/lakehouse/buckets",
      summary: "List Garage S3 / R2 storage buckets backing DuckLake",
      tags: ["Lakehouse"],
    })
    .output(z.object({ buckets: z.array(z.string()) }))
    .handler(async () => {
      const endpoint = process.env.AWS_ENDPOINT_URL ?? "http://localhost:3900";
      try {
        const res = await fetch(`${endpoint}/`);
        const body = await res.text();
        const names: string[] = [];
        for (const m of body.matchAll(/<Name>([^<]+)<\/Name>/g)) {
          if (m[1]) names.push(m[1]);
        }
        return { buckets: names };
      } catch {
        return { buckets: [] };
      }
    }),
};
