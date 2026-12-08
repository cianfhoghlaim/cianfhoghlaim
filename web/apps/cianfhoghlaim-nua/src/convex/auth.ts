/**
 * Convex Better Auth user synchronization against the canonical
 * `@cianfhoghlaim/db/convex/schema` 14-table schema.
 */

import type schema from "@cianfhoghlaim/db/convex/schema";
import type {
  DataModelFromSchemaDefinition,
  GenericMutationCtx,
} from "convex/server";

type CianfhoghlaimDataModel = DataModelFromSchemaDefinition<typeof schema>;
export type MutationCtx = GenericMutationCtx<CianfhoghlaimDataModel>;

export async function syncBetterAuthUser(
  ctx: MutationCtx,
  args: {
    better_auth_id: string;
    email: string;
    name?: string;
    image?: string;
  },
) {
  const existing = await ctx.db
    .query("users")
    .withIndex("by_better_auth_id", (q) =>
      q.eq("better_auth_id", args.better_auth_id),
    )
    .first();
  if (existing) {
    return existing._id;
  }
  return await ctx.db.insert("users", {
    better_auth_id: args.better_auth_id,
    email: args.email,
    name: args.name,
    image: args.image,
    role: "user",
    aud: "convex_backend",
    created_at: Date.now(),
    updated_at: Date.now(),
  });
}
