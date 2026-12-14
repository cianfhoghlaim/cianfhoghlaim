/**
 * Shared Postgres query helper for `/api/v1/biep-v3/*` routes.
 *
 * Queries `cianfhoghlaim.subject_registry` in `lakehouse-postgres`
 * (`ducklake_cianfhoghlaim`) with pagination and graceful offline degradation.
 */
import { client } from "../../db/client";

export interface BiepRegistryPage {
  rows: Record<string, unknown>[];
  total: number;
  page: number;
  per_page: number;
  has_more: boolean;
}

export async function queryBiepRegistryRows(
  jurisdictions: string[] | null,
  page = 1,
  perPage = 50,
): Promise<BiepRegistryPage> {
  const safePage = Number.isFinite(page) && page >= 1 ? Math.floor(page) : 1;
  const safePerPage =
    Number.isFinite(perPage) && perPage >= 1
      ? Math.min(Math.floor(perPage), 100)
      : 50;
  const offset = (safePage - 1) * safePerPage;

  try {
    const [countRows, rows] = jurisdictions && jurisdictions.length > 0
      ? await Promise.all([
          client`
            SELECT COUNT(*)::int AS total
            FROM cianfhoghlaim.subject_registry
            WHERE jurisdiction = ANY(${jurisdictions})
          `,
          client`
            SELECT *
            FROM cianfhoghlaim.subject_registry
            WHERE jurisdiction = ANY(${jurisdictions})
            ORDER BY jurisdiction, stage, subject_slug
            LIMIT ${safePerPage}
            OFFSET ${offset}
          `,
        ])
      : await Promise.all([
          client`
            SELECT COUNT(*)::int AS total
            FROM cianfhoghlaim.subject_registry
          `,
          client`
            SELECT *
            FROM cianfhoghlaim.subject_registry
            ORDER BY jurisdiction, stage, subject_slug
            LIMIT ${safePerPage}
            OFFSET ${offset}
          `,
        ]);

    const total = Number(countRows[0]?.total ?? 0);
    return {
      rows: Array.from(rows) as Record<string, unknown>[],
      total,
      page: safePage,
      per_page: safePerPage,
      has_more: offset + rows.length < total,
    };
  } catch {
    return {
      rows: [],
      total: 0,
      page: safePage,
      per_page: safePerPage,
      has_more: false,
    };
  }
}
