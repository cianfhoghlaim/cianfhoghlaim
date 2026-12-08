import type { RouterClient } from "@orpc/server";
import { z } from "zod/v4";
import { protectedProcedure, publicProcedure } from "../../legacy_web/index";
import { bamlRouter } from "./baml";
import { examsRouter } from "./exams";
import { lakehouseRouter } from "./lakehouse";
import { motherduckRouter } from "./motherduck";

export const appRouter = {
  health: publicProcedure
    .route({
      method: "GET",
      path: "/health",
      summary: "oRPC router health check",
      tags: ["System"],
    })
    .output(z.string())
    .handler(() => "OK"),

  lakehouse: lakehouseRouter,
  exams: examsRouter,
  motherduck: motherduckRouter,
  baml: bamlRouter,

  me: protectedProcedure
    .route({
      method: "GET",
      path: "/me",
      summary: "Return authenticated Better Auth session user",
      tags: ["Auth"],
    })
    .handler(({ context }) => ({
      user: context.session?.user ?? null,
    })),
};

export type AppRouter = typeof appRouter;
export type AppRouterClient = RouterClient<typeof appRouter>;
