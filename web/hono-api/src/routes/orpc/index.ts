/**
 * oRPC Standard Schema OpenAPI 3.1 + MCP Tool Derivation Router.
 *
 * Exposes:
 *   - `GET /api/openapi.json`  — OpenAPI 3.1 specification generated live from `appRouter`
 *   - `GET /api/mcp/tools`     — MCP tool JSON Schemas derived from oRPC Standard Schema procedures
 *   - `ALL /api/orpc/*`        — Live oRPC OpenAPI HTTP handler
 */

import { OpenAPIGenerator } from "@orpc/openapi";
import { OpenAPIHandler } from "@orpc/openapi/fetch";
import { isProcedure } from "@orpc/server";
import { ZodToJsonSchemaConverter } from "@orpc/zod/zod4";
import { Hono } from "hono";

import { createContext, type Context } from "../../legacy_web/context";
import { appRouter } from "../../routers/legacy_web/index";

const zodConverter = new ZodToJsonSchemaConverter();

const openApiGenerator = new OpenAPIGenerator({
  schemaConverters: [zodConverter],
});

const openApiHandler = new OpenAPIHandler<Context>(appRouter);

export interface McpToolDescriptor {
  name: string;
  description: string;
  httpMethod: string;
  httpPath: string;
  inputSchema: Record<string, unknown>;
  outputSchema?: Record<string, unknown>;
}

async function deriveMcpToolsFromRouter(
  routerNode: Record<string, unknown>,
  prefix: string[] = [],
): Promise<McpToolDescriptor[]> {
  const tools: McpToolDescriptor[] = [];

  for (const [key, value] of Object.entries(routerNode)) {
    const pathSegments = [...prefix, key];
    if (isProcedure(value)) {
      const def = (
        value as unknown as {
          "~orpc": {
            route?: {
              method?: string;
              path?: string;
              summary?: string;
              description?: string;
            };
            inputSchema?: unknown;
            outputSchema?: unknown;
          };
        }
      )["~orpc"];

      let inputSchema: Record<string, unknown> = {
        type: "object",
        properties: {},
      };
      if (def.inputSchema) {
        const [, converted] = await zodConverter.convert(
          def.inputSchema as never,
          { strategy: "input" },
        );
        if (converted && typeof converted === "object") {
          inputSchema = converted as Record<string, unknown>;
        }
      }

      let outputSchema: Record<string, unknown> | undefined;
      if (def.outputSchema) {
        const [, convertedOut] = await zodConverter.convert(
          def.outputSchema as never,
          { strategy: "output" },
        );
        if (convertedOut && typeof convertedOut === "object") {
          outputSchema = convertedOut as Record<string, unknown>;
        }
      }

      const defaultPath = `/${pathSegments.join("/")}`;
      tools.push({
        name: pathSegments.join("_"),
        description:
          def.route?.summary ??
          def.route?.description ??
          `Execute oRPC procedure ${pathSegments.join(".")}`,
        httpMethod: def.route?.method ?? "POST",
        httpPath: `/api/orpc${def.route?.path ?? defaultPath}`,
        inputSchema,
        ...(outputSchema ? { outputSchema } : {}),
      });
    } else if (value && typeof value === "object") {
      const nested = await deriveMcpToolsFromRouter(
        value as Record<string, unknown>,
        pathSegments,
      );
      tools.push(...nested);
    }
  }

  return tools;
}

export const orpcRouter = new Hono()
  .get("/api/openapi.json", async (c) => {
    const spec = await openApiGenerator.generate(appRouter, {
      info: {
        title: "Cianfhoghlaim Hono + oRPC Standard Schema API",
        version: "1.0.0",
        description:
          "Canonical British Isles AI Education Platform API — DuckLake, SEC/NCCA Exams, MotherDuck, BAML Planner, and AG-UI 1.0.",
      },
      servers: [{ url: "/api/orpc" }],
    });
    return c.json(spec);
  })

  .get("/api/mcp/tools", async (c) => {
    const tools = await deriveMcpToolsFromRouter(
      appRouter as unknown as Record<string, unknown>,
    );
    return c.json({
      protocol: "mcp",
      schema_source: "orpc-standard-schema",
      count: tools.length,
      tools,
    });
  })

  .all("/api/orpc/*", async (c) => {
    const context = await createContext({ context: c });
    const { matched, response } = await openApiHandler.handle(c.req.raw, {
      prefix: "/api/orpc",
      context,
    });
    if (matched && response) {
      return response;
    }
    return c.json({ error: "orpc_procedure_not_found" }, 404);
  });

export default orpcRouter;
