/**
 * Reactive Convex queries & mutations for the Jupyter + Google ADK + TanStack Start workbench.
 */

import { v } from "convex/values";
import { mutation, query } from "./_generated/server";

export const listCatalog = query({
  args: {
    zone: v.optional(v.union(v.literal("A"), v.literal("B"))),
    tier: v.optional(v.string()),
  },
  handler: async (ctx, args) => {
    const rows = await ctx.db.query("notebook_catalog").collect();
    return rows.filter((r) => {
      if (args.zone && r.zone !== args.zone) return false;
      if (args.tier && r.tier !== args.tier) return false;
      return true;
    });
  },
});

export const getRun = query({
  args: { notebook_slug: v.string() },
  handler: async (ctx, args) => {
    return await ctx.db
      .query("notebook_runs")
      .withIndex("by_slug", (q) => q.eq("notebook_slug", args.notebook_slug))
      .order("desc")
      .take(10);
  },
});

export const recordRun = mutation({
  args: {
    notebook_slug: v.string(),
    status: v.union(
      v.literal("queued"),
      v.literal("running"),
      v.literal("completed"),
      v.literal("failed"),
    ),
    params: v.optional(v.any()),
    adk_run_id: v.optional(v.string()),
    cell_outputs: v.optional(v.array(v.any())),
  },
  handler: async (ctx, args) => {
    const now = Date.now();
    return await ctx.db.insert("notebook_runs", {
      notebook_slug: args.notebook_slug,
      status: args.status,
      params: args.params ?? {},
      adk_run_id: args.adk_run_id,
      cell_outputs: args.cell_outputs ?? [],
      started_at: now,
      finished_at: args.status === "completed" || args.status === "failed" ? now : undefined,
    });
  },
});
