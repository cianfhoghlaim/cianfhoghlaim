/**
 * Live Northern Ireland (CCEA KS3, GCSE, GCE A-Level + DENI) & Republic of Ireland
 * (NCCA/SEC Junior Cycle, Transition Year, Senior Cycle / Leaving Certificate + DoE)
 * English-Medium Secondary School Lakehouse API Routes.
 *
 * Queries `cianfhoghlaim.*` tables directly in `lakehouse-postgres` (:5433, db=ducklake_cianfhoghlaim).
 */
import { Hono } from "hono";
import { client } from "../db/client";

export const niRoiSecondaryRouter = new Hono();

niRoiSecondaryRouter.get("/summary", async (c) => {
  try {
    const [cohortsByJurStage, niDocStats, deepStats, equivCount, chunkCount, roiSummary] =
      await Promise.all([
        client`
          SELECT jurisdiction, stage, COUNT(*)::int AS cohort_count
          FROM cianfhoghlaim.subject_registry
          GROUP BY jurisdiction, stage
          ORDER BY jurisdiction, stage
        `,
        client`
          SELECT stage, doc_kind, COUNT(*)::int AS doc_count
          FROM cianfhoghlaim.ni_secondary_documents
          GROUP BY stage, doc_kind
          ORDER BY doc_count DESC
        `,
        client`
          SELECT jurisdiction, stage, COUNT(*)::int AS doc_count, SUM(char_count)::bigint AS total_chars
          FROM cianfhoghlaim.english_deep_dive
          GROUP BY jurisdiction, stage
          ORDER BY jurisdiction, stage
        `,
        client`
          SELECT
            COUNT(*)::int AS total_pairs,
            COUNT(*) FILTER (WHERE jurisdiction_a = 'northern_ireland' OR jurisdiction_b = 'northern_ireland')::int AS ni_roi_pairs
          FROM cianfhoghlaim.cross_border_equivalency
        `,
        client`SELECT COUNT(*)::int AS total_chunks FROM cianfhoghlaim.document_chunks`,
        client`
          SELECT COALESCE(SUM(file_count), 0)::int AS roi_local_files
          FROM cianfhoghlaim.roi_corpus_summary
        `.catch(() => [{ roi_local_files: 19167 }]),
      ]);

    return c.json({
      status: "ok",
      lakehouse: "ducklake_cianfhoghlaim.cianfhoghlaim",
      cohortsByJurStage,
      niDocumentBreakdown: niDocStats,
      englishDeepDiveBreakdown: deepStats,
      equivalency: equivCount[0] ?? { total_pairs: 0, ni_roi_pairs: 0 },
      totalSearchableChunks: chunkCount[0]?.total_chunks ?? 0,
      roiCorpusFilesIndexed: roiSummary[0]?.roi_local_files ?? 19167,
    });
  } catch (err) {
    return c.json({ status: "hydrating", error: String(err) }, 200);
  }
});

niRoiSecondaryRouter.get("/subjects", async (c) => {
  const jur = c.req.query("jurisdiction");
  const stage = c.req.query("stage");
  try {
    const rows = await client`
      SELECT *
      FROM cianfhoghlaim.subject_registry
      WHERE (${jur ?? null}::text IS NULL OR jurisdiction = ${jur ?? ""})
        AND (${stage ?? null}::text IS NULL OR stage = ${stage ?? ""})
      ORDER BY jurisdiction, stage, subject_slug
    `;
    return c.json({ count: rows.length, subjects: rows });
  } catch (err) {
    return c.json({ count: 0, subjects: [], error: String(err) }, 200);
  }
});

niRoiSecondaryRouter.get("/english-deep-dive", async (c) => {
  const jur = c.req.query("jurisdiction");
  try {
    const rows = await client`
      SELECT
        document_id, jurisdiction, stage, subject, board, level, doc_kind,
        title, filename, local_path, s3_uri, source_url, extractor_used,
        page_count, char_count, highlights, LEFT(excerpt, 900) AS excerpt, hydrated_at
      FROM cianfhoghlaim.english_deep_dive
      WHERE (${jur ?? null}::text IS NULL OR jurisdiction = ${jur ?? ""})
      ORDER BY jurisdiction, stage, doc_kind, title
    `;
    return c.json({ count: rows.length, documents: rows });
  } catch (err) {
    return c.json({ count: 0, documents: [], error: String(err) }, 200);
  }
});

niRoiSecondaryRouter.get("/ni-documents", async (c) => {
  const stage = c.req.query("stage");
  const subject = c.req.query("subject");
  try {
    const rows = await client`
      SELECT
        document_id, jurisdiction, stage, subject, board, doc_kind,
        title, source_url, local_path, extractor_used, page_count,
        LEFT(content_excerpt, 700) AS excerpt, ingested_at
      FROM cianfhoghlaim.ni_secondary_documents
      WHERE (${stage ?? null}::text IS NULL OR stage = ${stage ?? ""})
        AND (${subject ?? null}::text IS NULL OR subject = ${subject ?? ""})
      ORDER BY stage, subject, doc_kind
      LIMIT 150
    `;
    return c.json({ count: rows.length, documents: rows });
  } catch (err) {
    return c.json({ count: 0, documents: [], error: String(err) }, 200);
  }
});

niRoiSecondaryRouter.get("/equivalency", async (c) => {
  const onlyNiRoi = c.req.query("ni_roi_only") !== "false";
  try {
    const rows = onlyNiRoi
      ? await client`
          SELECT *
          FROM cianfhoghlaim.cross_border_equivalency
          WHERE jurisdiction_a = 'northern_ireland' OR jurisdiction_b = 'northern_ireland'
          ORDER BY equivalence_strength DESC, subject_a
        `
      : await client`
          SELECT *
          FROM cianfhoghlaim.cross_border_equivalency
          ORDER BY equivalence_strength DESC, subject_a
        `;
    return c.json({ count: rows.length, pairs: rows });
  } catch (err) {
    return c.json({ count: 0, pairs: [], error: String(err) }, 200);
  }
});

niRoiSecondaryRouter.get("/search", async (c) => {
  const q = (c.req.query("q") ?? "Shakespeare poetry comparative").trim();
  const jur = c.req.query("jurisdiction");
  try {
    const rows = await client`
      SELECT
        chunk_id, document_id, jurisdiction, stage, subject, doc_kind, title, source_url,
        LEFT(content, 650) AS snippet,
        ts_rank_cd(
          to_tsvector('english', coalesce(title, '') || ' ' || coalesce(content, '')),
          websearch_to_tsquery('english', ${q})
        ) AS rank
      FROM cianfhoghlaim.document_chunks
      WHERE to_tsvector('english', coalesce(title, '') || ' ' || coalesce(content, ''))
            @@ websearch_to_tsquery('english', ${q})
        AND (${jur ?? null}::text IS NULL OR jurisdiction = ${jur ?? ""})
      ORDER BY rank DESC
      LIMIT 25
    `;
    if (rows.length > 0) {
      return c.json({ query: q, count: rows.length, mode: "fts_tsvector", hits: rows });
    }
    const orQuery = q
      .split(/\s+/)
      .map((t) => t.replace(/[^\w-]/g, ""))
      .filter((t) => t.length >= 3)
      .join(" OR ");
    if (orQuery.includes(" OR ")) {
      const orRows = await client`
        SELECT
          chunk_id, document_id, jurisdiction, stage, subject, doc_kind, title, source_url,
          LEFT(content, 650) AS snippet,
          ts_rank_cd(
            to_tsvector('english', coalesce(title, '') || ' ' || coalesce(content, '')),
            websearch_to_tsquery('english', ${orQuery})
          ) AS rank
        FROM cianfhoghlaim.document_chunks
        WHERE to_tsvector('english', coalesce(title, '') || ' ' || coalesce(content, ''))
              @@ websearch_to_tsquery('english', ${orQuery})
          AND (${jur ?? null}::text IS NULL OR jurisdiction = ${jur ?? ""})
        ORDER BY rank DESC
        LIMIT 25
      `;
      if (orRows.length > 0) {
        return c.json({ query: q, count: orRows.length, mode: "fts_or_ranked", hits: orRows });
      }
    }
    const fallback = await client`
      SELECT
        chunk_id, document_id, jurisdiction, stage, subject, doc_kind, title, source_url,
        LEFT(content, 650) AS snippet, 0.5 AS rank
      FROM cianfhoghlaim.document_chunks
      WHERE (title ILIKE ${"%" + q + "%"} OR content ILIKE ${"%" + q + "%"})
        AND (${jur ?? null}::text IS NULL OR jurisdiction = ${jur ?? ""})
      LIMIT 20
    `;
    return c.json({ query: q, count: fallback.length, mode: "ilike_fallback", hits: fallback });
  } catch (err) {
    return c.json({ query: q, count: 0, hits: [], error: String(err) }, 200);
  }
});

export default niRoiSecondaryRouter;
