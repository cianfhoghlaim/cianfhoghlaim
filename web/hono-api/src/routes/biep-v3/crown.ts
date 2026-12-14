/**
 * Hono API endpoint: GET /api/v1/biep-v3/crown
 *
 * Returns paginated Jersey + Guernsey + Isle of Man cohorts from the
 * canonical British Isles subject registry.
 */
import { Hono } from "hono";
import { queryBiepRegistryRows } from "./_query";

const app = new Hono();

app.get("/api/v1/biep-v3/crown", async (c) => {
  const page = parseInt(c.req.query("page") ?? "1", 10);
  const perPage = Math.min(parseInt(c.req.query("per_page") ?? "50", 10), 100);
  const jurisdictions = ["jersey", "guernsey", "isle_of_man"];
  const result = await queryBiepRegistryRows(jurisdictions, page, perPage);

  c.header("Cache-Control", "private, max-age=60, stale-while-revalidate=300");

  return c.json({
    ...result,
    table_name: "cianfhoghlaim.subject_registry",
    jurisdictions,
  });
});

export default app;
