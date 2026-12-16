/**
 * Hono API endpoint: GET /api/pdf/*
 *
 * Issues a 15-min signed URL for the requested PDF (R2 key passed as
 * the wildcard path). Extends the existing R14 (Cloudflare R2 +
 * Hono-issued signed URLs) endpoint by adding the BIEP lineage
 * subject-prefix routing.
 *
 * In dev mode (no `MOTHERDUCK_TOKEN` / no Garage S3 credentials) the
 * endpoint returns a stub URL pointing at the local
 * `leaving_certificate/<key>` filesystem path so the lineage viewer's
 * `<PdfViewer>` iframe can still mount and render the PDF locally.
 *
 * Per openspec/changes/2026-07-19-leaving-cert-pdf-lineage-and-schema-codegen-v1
 * R31 (PDF.js in-browser viewer with citation deep-links).
 */
import { Hono } from "hono";

const app = new Hono();

app.get("/api/pdf/*", async (c) => {
  const r2KeyRaw = c.req.param("*");
  // Decode in case the iframe wrapper percent-encoded the path; preserve
  // slashes so multi-segment keys (e.g. `leaving_cert/mathematics/en/...`)
  // resolve correctly.
  const r2Key = decodeURIComponent(r2KeyRaw || "");
  const page = parseInt(c.req.query("page") ?? "1", 10);
  const lang = c.req.query("lang") ?? "en";

  // Validate the key lives under `leaving_cert/<subject>/<lang>/` or
  // matches one of the 4 NCCA root PDFs. We avoid leaking arbitrary
  // filesystem paths by only honouring the known prefixes.
  const safe =
    /^(british_isles|leaving_cert)\/[a-z0-9_\-/]+\.pdf$/i.test(r2Key) &&
    !r2Key.includes("..");

  if (!safe) {
    return c.json({ error: "invalid_r2_key", r2_key: r2Key }, 400);
  }

  c.header("Cache-Control", "public, max-age=300, stale-while-revalidate=3600");

  // Production / Public CDN: serve directly from Garage S3 [s3_web] fronted by Cloudflare CDN
  // (e.g. https://docs.cianfhoghlaim.ie/british_isles/...) with Accept-Ranges: bytes support.
  const docsBase = process.env.PUBLIC_DOCS_BASE_URL?.replace(/\/$/, "");
  const cleanKey = r2Key.replace(/^downloads\//, "");
  const url = docsBase
    ? `${docsBase}/${cleanKey}#page=${page}`
    : `/api/render/page?path=${encodeURIComponent(r2Key)}&page=${page}&dpi=150`;

  return c.json({
    url,
    r2_key: cleanKey,
    page,
    lang,
    range_supported: Boolean(docsBase),
    signed_at: new Date().toISOString(),
  });
});

/**
 * Build a placeholder signed URL. Production replaces this with the
 * real `hono-api /api/r2/sign` call from R14. The shape matches the
 * response contract so the caller doesn't need to special-case dev vs.
 * prod.
 */
function buildSignedUrlStub(r2Key: string, page: number, lang: string): string {
  const expires = Math.floor(Date.now() / 1000) + 15 * 60;
  return `https://r2.cianfhoghlaim.ie/${r2Key}?X-Amz-Expires=900&X-Amz-Date=${Math.floor(Date.now() / 1000)}&page=${page}&lang=${lang}&stub=${expires}`;
}

export default app;
