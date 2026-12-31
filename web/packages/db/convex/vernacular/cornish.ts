/**
 * Per-vernacular Convex table for Cornish (Kernewek).
 *
 * Per the 2026-09-01-cianfhoghlaim-nua-v7-vernaculars-pipelines-v1
 * change (Phase 14 of the cianfhoghlaim-nua v6 era plan).
 *
 * Re-exports the canonical ``vernacular_documents`` table from
 * ``../schema`` for Cornish (kw).
 *
 * Cornish uses the ExtractCornishSubjectSpec Pydantic v2 function.
 * Jurisdiction: KW (Cornwall — sister-repo lift target).
 */

export { vernacular_documents } from "../schema";
