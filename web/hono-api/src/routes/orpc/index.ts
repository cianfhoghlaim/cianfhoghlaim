/**
 * Dynamic oRPC Standard Schema OpenAPI 3.1 (`/api/openapi.json`),
 * Automatic MCP Gateway (`/api/mcp/tools`, `/api/mcp/call`),
 * and `/api/orpc/*` router imported by `web/hono-api/src/index.ts`.
 */

import {
  ORPC_PROCEDURE_LIST,
  ORPC_PROCEDURES,
  type OrpcProcedureDefinition,
  type OrpcProcedureInput,
  type OrpcProcedureName,
  type OrpcProcedureOutput,
  getOrpcProcedure,
  isOrpcProcedureName,
} from "@cianfhoghlaim/contracts/src/orpc-registry";
import { Hono } from "hono";
import { z } from "zod";

function toJsonSchema31(schema: z.ZodType): Record<string, unknown> {
  return z.toJSONSchema(schema, { target: "draft-2020-12" }) as Record<string, unknown>;
}

export interface McpToolDefinition {
  name: string;
  description: string;
  inputSchema: Record<string, unknown>;
  annotations: {
    readOnlyHint: boolean;
    "x-402-price"?: string;
  };
}

export function buildMcpTools(): McpToolDefinition[] {
  return ORPC_PROCEDURE_LIST.filter((proc) => proc.mcpEnabled).map((proc) => ({
    name: proc.name,
    description: proc.description,
    inputSchema: toJsonSchema31(proc.inputSchema),
    annotations: {
      readOnlyHint: proc.method === "GET",
      ...(proc.x402PriceAtomic ? { "x-402-price": proc.x402PriceAtomic } : {}),
    },
  }));
}

export function buildOpenApiDocument(): Record<string, unknown> {
  const paths: Record<string, Record<string, unknown>> = {};

  for (const proc of ORPC_PROCEDURE_LIST) {
    const methodKey = proc.method.toLowerCase();
    const inputSchema = toJsonSchema31(proc.inputSchema);
    const outputSchema = toJsonSchema31(proc.outputSchema);

    const responses: Record<string, unknown> = {
      "200": {
        description: "Successful oRPC response",
        content: {
          "application/json": {
            schema: outputSchema,
          },
        },
      },
      "400": {
        description: "Standard Schema input validation failed",
      },
    };

    if (proc.x402PriceAtomic) {
      responses["402"] = {
        description: `Payment Required via x402 (${proc.x402PriceAtomic} atomic units)`,
      };
    }

    const operation: Record<string, unknown> = {
      operationId: proc.name,
      summary: proc.summary,
      description: proc.description,
      tags: [...proc.tags],
      "x-mcp-enabled": proc.mcpEnabled,
      ...(proc.x402PriceAtomic
        ? {
            "x-402-price": {
              amountAtomic: proc.x402PriceAtomic,
              asset: "USDC",
              scheme: "exact",
            },
          }
        : {}),
      ...(proc.method === "POST"
        ? {
            requestBody: {
              required: true,
              content: {
                "application/json": {
                  schema: inputSchema,
                },
              },
            },
          }
        : {}),
      responses,
    };

    paths[proc.path] = {
      ...(paths[proc.path] ?? {}),
      [methodKey]: operation,
    };
  }

  // Document the auto-derived MCP gateway routes alongside procedures
  paths["/api/mcp/tools"] = {
    get: {
      operationId: "mcp.listTools",
      summary: "List auto-derived MCP tool definitions",
      tags: ["mcp"],
      responses: {
        "200": { description: "MCP tool catalog derived from ORPC_PROCEDURES" },
      },
    },
  };

  paths["/api/mcp/call"] = {
    post: {
      operationId: "mcp.callTool",
      summary: "Execute any MCP-enabled oRPC procedure with schema validation",
      tags: ["mcp"],
      requestBody: {
        required: true,
        content: {
          "application/json": {
            schema: {
              type: "object",
              required: ["name"],
              properties: {
                name: { type: "string" },
                arguments: { type: "object", additionalProperties: true },
              },
            },
          },
        },
      },
      responses: {
        "200": { description: "MCP tool execution result" },
        "400": { description: "Invalid tool arguments" },
        "404": { description: "Unknown or non-MCP procedure" },
      },
    },
  };

  return {
    openapi: "3.1.0",
    info: {
      title: "Cianfhoghlaim Hono + oRPC Standard Schema API",
      version: "1.0.0",
      description:
        "Auto-generated OpenAPI 3.1 specification and MCP tool gateway backed by @cianfhoghlaim/contracts ORPC_PROCEDURES.",
    },
    paths,
  };
}

type ProcedureHandlerMap = {
  [K in OrpcProcedureName]: (
    input: OrpcProcedureInput<K>,
  ) => Promise<OrpcProcedureOutput<K>> | OrpcProcedureOutput<K>;
};

const PROCEDURE_HANDLERS: ProcedureHandlerMap = {
  "health.check": () => ({
    status: "ok",
    router: "orpc",
    procedures: ORPC_PROCEDURE_LIST.length,
    mcpTools: ORPC_PROCEDURE_LIST.filter((p) => p.mcpEnabled).length,
    timestamp: new Date().toISOString(),
  }),

  "codeolas.whatsNew": (input) => ({
    sinceDays: input.sinceDays,
    kind: input.kind,
    total: 0,
    items: [],
    checkedAt: new Date().toISOString(),
  }),

  "codeolas.clippings": (input) => ({
    query: input.query,
    lang: input.lang ?? null,
    total: 0,
    clippings: [],
  }),

  "leabharlann.brief": (input) => ({
    topic: input.topic,
    summary: `Read-only Leabharlann brief queued for "${input.topic}" (max ${input.maxSources} sources).`,
    readOnlyCorpus: true,
    citations: [],
    generatedAt: new Date().toISOString(),
  }),

  "crypteolas.verifyCredential": (input) => {
    const validDid = input.issuerDid.startsWith("did:");
    const validProof = !input.proofHash || /^[a-fA-F0-9]{8,}$/.test(input.proofHash);
    const valid = validDid && validProof;
    return {
      valid,
      credentialId: input.credentialId,
      issuerDid: input.issuerDid,
      reason: valid
        ? "Issuer DID and proof format verified."
        : !validDid
          ? "Issuer DID must begin with 'did:'."
          : "Proof hash must be a hexadecimal digest of at least 8 characters.",
      verifiedAt: new Date().toISOString(),
    };
  },

  "portfolio.summary": (input) => ({
    currency: input.currency,
    totalValue: 0,
    includeUnrealized: input.includeUnrealized,
    positions: [],
    asOf: new Date().toISOString(),
  }),

  "civic.resolve": (input) => {
    const endpointByKind: Record<typeof input.kind, string> = {
      webfinger: "https://{domain}/.well-known/webfinger",
      bluesky: "https://public.api.bsky.app/xrpc/com.atproto.identity.resolveHandle",
      wikipedia: `https://${input.lang}.wikipedia.org/w/api.php`,
      corporate:
        input.jurisdiction === "uk"
          ? "https://api.company-information.service.gov.uk/search/companies"
          : "https://services.cro.ie/cws/companies",
    };

    return {
      kind: input.kind,
      query: input.query,
      cached: false,
      resolvedAt: new Date().toISOString(),
      result: {
        resolver: "cianfhoghlaim-civic-resolver",
        kind: input.kind,
        query: input.query,
        lang: input.lang,
        jurisdiction: input.jurisdiction,
        limit: input.limit,
        endpoint: endpointByKind[input.kind],
      },
    };
  },
};

export type ProcedureExecutionResult =
  | { ok: true; procedure: OrpcProcedureName; data: unknown }
  | { ok: false; status: 400 | 404; error: string; issues?: unknown };

export async function executeProcedure(
  name: string,
  rawInput: unknown,
): Promise<ProcedureExecutionResult> {
  if (!isOrpcProcedureName(name)) {
    return { ok: false, status: 404, error: `Unknown oRPC procedure: ${name}` };
  }

  const proc: OrpcProcedureDefinition = ORPC_PROCEDURES[name];
  const parsed = proc.inputSchema.safeParse(rawInput ?? {});
  if (!parsed.success) {
    return {
      ok: false,
      status: 400,
      error: `Input validation failed for ${name}`,
      issues: parsed.error.issues,
    };
  }

  const handler = PROCEDURE_HANDLERS[name] as (input: unknown) => Promise<unknown> | unknown;
  const rawOutput = await handler(parsed.data);
  const validatedOutput = proc.outputSchema.parse(rawOutput);

  return { ok: true, procedure: name, data: validatedOutput };
}

const McpCallBodySchema = z.object({
  name: z.string().min(1),
  arguments: z.record(z.string(), z.unknown()).optional(),
  input: z.record(z.string(), z.unknown()).optional(),
});

const app = new Hono();

app.get("/api/openapi.json", (c) => c.json(buildOpenApiDocument()));

app.get("/api/mcp/tools", (c) => {
  const tools = buildMcpTools();
  return c.json({
    protocolVersion: "2025-03-26",
    count: tools.length,
    tools,
  });
});

app.post("/api/mcp/call", async (c) => {
  let body: unknown;
  try {
    body = await c.req.json();
  } catch {
    return c.json({ isError: true, error: "Request body must be valid JSON" }, 400);
  }

  const parsedCall = McpCallBodySchema.safeParse(body);
  if (!parsedCall.success) {
    return c.json(
      {
        isError: true,
        error: "Invalid MCP call payload",
        issues: parsedCall.error.issues,
      },
      400,
    );
  }

  const { name } = parsedCall.data;
  const proc = getOrpcProcedure(name);
  if (!proc || !proc.mcpEnabled) {
    return c.json(
      {
        isError: true,
        error: `MCP tool not found or disabled: ${name}`,
      },
      404,
    );
  }

  const args = parsedCall.data.arguments ?? parsedCall.data.input ?? {};
  const result = await executeProcedure(name, args);
  if (!result.ok) {
    return c.json(
      {
        isError: true,
        error: result.error,
        issues: result.issues,
      },
      result.status,
    );
  }

  return c.json({
    isError: false,
    tool: name,
    structuredContent: result.data,
    content: [
      {
        type: "text",
        text: JSON.stringify(result.data),
      },
    ],
  });
});

app.get("/api/orpc/health", async (c) => {
  const result = await executeProcedure("health.check", {});
  if (!result.ok) {
    return c.json({ error: result.error }, result.status);
  }
  return c.json(result.data);
});

app.post("/api/orpc/:procedure", async (c) => {
  const procedure = c.req.param("procedure");
  let body: unknown = {};
  const rawText = await c.req.text();
  if (rawText.trim().length > 0) {
    try {
      body = JSON.parse(rawText);
    } catch {
      return c.json({ error: "Request body must be valid JSON" }, 400);
    }
  }

  const result = await executeProcedure(procedure, body);
  if (!result.ok) {
    return c.json(
      {
        error: result.error,
        ...(result.issues ? { issues: result.issues } : {}),
      },
      result.status,
    );
  }

  return c.json(result.data);
});

export default app;
