/**
 * oRPC Standard Schema procedure registry (`ORPC_PROCEDURES`).
 *
 * Uses Zod v4, which natively implements Standard Schema v1 (`~standard`)
 * and `z.toJSONSchema()` for automatic OpenAPI 3.1 + MCP tool generation.
 */

import { z } from "zod";

export type OrpcHttpMethod = "GET" | "POST";

export interface OrpcProcedureDefinition<
  TInput extends z.ZodType = z.ZodType,
  TOutput extends z.ZodType = z.ZodType,
> {
  readonly name: string;
  readonly method: OrpcHttpMethod;
  readonly path: string;
  readonly summary: string;
  readonly description: string;
  readonly tags: readonly string[];
  readonly inputSchema: TInput;
  readonly outputSchema: TOutput;
  readonly mcpEnabled: boolean;
  readonly x402PriceAtomic?: string;
}

// ─── 1. health.check ─────────────────────────────────────────────────────────

export const HealthCheckInputSchema = z.object({}).describe("No parameters required.");

export const HealthCheckOutputSchema = z.object({
  status: z.literal("ok"),
  router: z.literal("orpc"),
  procedures: z.number().int().nonnegative(),
  mcpTools: z.number().int().nonnegative(),
  timestamp: z.string(),
});

// ─── 2. codeolas.whatsNew ────────────────────────────────────────────────────

export const CodeolasWhatsNewInputSchema = z.object({
  sinceDays: z.number().int().min(1).max(365).default(7).describe("Lookback window in days."),
  kind: z
    .enum(["all", "github", "docs", "wikipedia", "local", "media"])
    .default("all")
    .describe("Filter upstream source category."),
  limit: z.number().int().min(1).max(100).default(20).describe("Maximum changes to return."),
});

export const CodeolasWhatsNewOutputSchema = z.object({
  sinceDays: z.number().int(),
  kind: z.string(),
  total: z.number().int().nonnegative(),
  items: z.array(
    z.object({
      sourceId: z.string(),
      title: z.string(),
      kind: z.string(),
      changedAt: z.string(),
      summary: z.string(),
    }),
  ),
  checkedAt: z.string(),
});

// ─── 3. codeolas.clippings ───────────────────────────────────────────────────

export const CodeolasClippingsInputSchema = z.object({
  query: z.string().min(1).describe("Search phrase across Códeolas clippings."),
  lang: z
    .enum(["en", "ga", "cy", "gd"])
    .optional()
    .describe("Optional British Isles language filter."),
  limit: z.number().int().min(1).max(50).default(10).describe("Maximum clippings to return."),
});

export const CodeolasClippingsOutputSchema = z.object({
  query: z.string(),
  lang: z.string().nullable(),
  total: z.number().int().nonnegative(),
  clippings: z.array(
    z.object({
      id: z.string(),
      title: z.string(),
      url: z.string(),
      lang: z.string(),
      excerpt: z.string(),
      capturedAt: z.string(),
    }),
  ),
});

// ─── 4. leabharlann.brief ────────────────────────────────────────────────────

export const LeabharlannBriefInputSchema = z.object({
  topic: z.string().min(1).describe("Research topic or curriculum question."),
  maxSources: z.number().int().min(1).max(25).default(5).describe("Max corpus sources to cite."),
  includeCitations: z.boolean().default(true).describe("Include structured citation pointers."),
});

export const LeabharlannBriefOutputSchema = z.object({
  topic: z.string(),
  summary: z.string(),
  readOnlyCorpus: z.literal(true),
  citations: z.array(
    z.object({
      id: z.string(),
      title: z.string(),
      path: z.string(),
      relevance: z.number().min(0).max(1),
    }),
  ),
  generatedAt: z.string(),
});

// ─── 5. crypteolas.verifyCredential ──────────────────────────────────────────

export const CrypteolasVerifyCredentialInputSchema = z.object({
  credentialId: z.string().min(1).describe("Verifiable credential or attestation identifier."),
  issuerDid: z.string().min(1).describe("Decentralized Identifier (DID) of the issuer."),
  proofHash: z.string().min(8).optional().describe("Optional SHA-256 / Ed25519 proof digest."),
});

export const CrypteolasVerifyCredentialOutputSchema = z.object({
  valid: z.boolean(),
  credentialId: z.string(),
  issuerDid: z.string(),
  reason: z.string(),
  verifiedAt: z.string(),
});

// ─── 6. portfolio.summary ────────────────────────────────────────────────────

export const PortfolioSummaryInputSchema = z.object({
  currency: z.enum(["EUR", "GBP", "USD"]).default("EUR").describe("Reporting currency."),
  includeUnrealized: z.boolean().default(true).describe("Include unrealized P&L positions."),
});

export const PortfolioSummaryOutputSchema = z.object({
  currency: z.enum(["EUR", "GBP", "USD"]),
  totalValue: z.number(),
  includeUnrealized: z.boolean(),
  positions: z.array(
    z.object({
      symbol: z.string(),
      assetClass: z.string(),
      quantity: z.number(),
      marketValue: z.number(),
    }),
  ),
  asOf: z.string(),
});

// ─── 7. civic.resolve ────────────────────────────────────────────────────────

export const CivicResolveInputSchema = z.object({
  kind: z
    .enum(["webfinger", "bluesky", "wikipedia", "corporate"])
    .describe("Civic lookup backend."),
  query: z.string().min(1).describe("Handle, article query, or company name."),
  lang: z
    .enum(["en", "ga", "cy", "gd"])
    .default("en")
    .describe("Wikipedia language edition (for kind='wikipedia')."),
  jurisdiction: z
    .enum(["uk", "ie"])
    .default("ie")
    .describe("Corporate registry jurisdiction (for kind='corporate')."),
  limit: z.number().int().min(1).max(20).default(5).describe("Maximum search results."),
});

export const CivicResolveOutputSchema = z.object({
  kind: z.enum(["webfinger", "bluesky", "wikipedia", "corporate"]),
  query: z.string(),
  cached: z.boolean(),
  resolvedAt: z.string(),
  result: z.record(z.string(), z.unknown()),
});

// ─── Canonical Procedure Registry ────────────────────────────────────────────

export const ORPC_PROCEDURES = {
  "health.check": {
    name: "health.check",
    method: "GET",
    path: "/api/orpc/health",
    summary: "oRPC gateway health and registry summary",
    description: "Returns live status, registered oRPC procedure count, and MCP tool count.",
    tags: ["system"],
    inputSchema: HealthCheckInputSchema,
    outputSchema: HealthCheckOutputSchema,
    mcpEnabled: true,
  },
  "codeolas.whatsNew": {
    name: "codeolas.whatsNew",
    method: "POST",
    path: "/api/orpc/codeolas.whatsNew",
    summary: "Recent upstream source changes tracked by Códeolas",
    description:
      "Lists recent GitHub, documentation, Wikipedia, and media snapshot diffs from the Códeolas catalog.",
    tags: ["codeolas"],
    inputSchema: CodeolasWhatsNewInputSchema,
    outputSchema: CodeolasWhatsNewOutputSchema,
    mcpEnabled: true,
  },
  "codeolas.clippings": {
    name: "codeolas.clippings",
    method: "POST",
    path: "/api/orpc/codeolas.clippings",
    summary: "Search Códeolas saved web and Wikipedia clippings",
    description:
      "Queries saved British Isles lineage, curriculum, and reference clippings across en/ga/cy/gd.",
    tags: ["codeolas"],
    inputSchema: CodeolasClippingsInputSchema,
    outputSchema: CodeolasClippingsOutputSchema,
    mcpEnabled: true,
  },
  "leabharlann.brief": {
    name: "leabharlann.brief",
    method: "POST",
    path: "/api/orpc/leabharlann.brief",
    summary: "Generate a read-only research brief from Leabharlann",
    description:
      "Synthesizes a cited brief over the read-only Leabharlann research corpus without mutating corpus state.",
    tags: ["leabharlann"],
    inputSchema: LeabharlannBriefInputSchema,
    outputSchema: LeabharlannBriefOutputSchema,
    mcpEnabled: true,
    x402PriceAtomic: "2500",
  },
  "crypteolas.verifyCredential": {
    name: "crypteolas.verifyCredential",
    method: "POST",
    path: "/api/orpc/crypteolas.verifyCredential",
    summary: "Verify a Crypteolas verifiable credential",
    description:
      "Validates a credential identifier, issuer DID, and optional cryptographic proof digest.",
    tags: ["crypteolas"],
    inputSchema: CrypteolasVerifyCredentialInputSchema,
    outputSchema: CrypteolasVerifyCredentialOutputSchema,
    mcpEnabled: true,
    x402PriceAtomic: "1000",
  },
  "portfolio.summary": {
    name: "portfolio.summary",
    method: "POST",
    path: "/api/orpc/portfolio.summary",
    summary: "Retrieve aggregated portfolio summary",
    description:
      "Returns currency-denominated portfolio valuation and position breakdown across tracked asset classes.",
    tags: ["portfolio"],
    inputSchema: PortfolioSummaryInputSchema,
    outputSchema: PortfolioSummaryOutputSchema,
    mcpEnabled: true,
    x402PriceAtomic: "5000",
  },
  "civic.resolve": {
    name: "civic.resolve",
    method: "POST",
    path: "/api/orpc/civic.resolve",
    summary: "Resolve official-media-fediverse & civic registry entities",
    description:
      "Unified lookup across Mastodon WebFinger, Bluesky ATProto XRPC, Wikipedia (en/ga/cy/gd), and UK Companies House / Irish CRO.",
    tags: ["civic"],
    inputSchema: CivicResolveInputSchema,
    outputSchema: CivicResolveOutputSchema,
    mcpEnabled: true,
    x402PriceAtomic: "1000",
  },
} as const satisfies Record<string, OrpcProcedureDefinition>;

export type OrpcProcedureName = keyof typeof ORPC_PROCEDURES;

export type OrpcProcedureInput<K extends OrpcProcedureName> = z.infer<
  (typeof ORPC_PROCEDURES)[K]["inputSchema"]
>;

export type OrpcProcedureOutput<K extends OrpcProcedureName> = z.infer<
  (typeof ORPC_PROCEDURES)[K]["outputSchema"]
>;

export const ORPC_PROCEDURE_NAMES = Object.keys(ORPC_PROCEDURES) as OrpcProcedureName[];

export const ORPC_PROCEDURE_LIST: readonly OrpcProcedureDefinition[] =
  Object.values(ORPC_PROCEDURES);

export function isOrpcProcedureName(name: string): name is OrpcProcedureName {
  return Object.prototype.hasOwnProperty.call(ORPC_PROCEDURES, name);
}

export function getOrpcProcedure(name: string): OrpcProcedureDefinition | undefined {
  if (!isOrpcProcedureName(name)) {
    return undefined;
  }
  return ORPC_PROCEDURES[name];
}

export function zodSchemaToJsonSchema(schema: z.ZodType): Record<string, unknown> {
  return z.toJSONSchema(schema, { target: "openapi-3.0" }) as Record<string, unknown>;
}
