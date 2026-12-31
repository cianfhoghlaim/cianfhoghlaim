import { createMiddleware } from "hono/factory";
import { HTTPException } from "hono/http-exception";
import { auth } from "./auth";

export type AuthVariables = {
  user: { id: string; email: string; name: string };
  session: { id: string; userId: string; expiresAt: Date };
  org: { id: string; slug: string; role: string };
};

export const requireAuth = createMiddleware<{ Variables: AuthVariables }>(async (c, next) => {
  const session = await auth.api.getSession({ headers: c.req.raw.headers });
  if (!session) {
    throw new HTTPException(401, { message: "Authentication required" });
  }
  c.set("user", {
    id: session.user.id,
    email: session.user.email,
    name: session.user.name,
  });
  c.set("session", {
    id: session.session.id,
    userId: session.session.userId,
    expiresAt: session.session.expiresAt,
  });
  await next();
});

export const requireOrg = (allowedSlug: "admin" | "aleyum" | "cianfhoghlaim" | "collab") =>
  createMiddleware<{ Variables: AuthVariables }>(async (c, next) => {
    const user = c.get("user");
    if (!user) {
      throw new HTTPException(401, { message: "Authentication required" });
    }
    const orgs = await auth.api.listOrganizations({ headers: c.req.raw.headers });
    const org = orgs?.find((o: { slug: string }) => {
      if (allowedSlug === "admin") return o.slug === "croilar-admin";
      if (allowedSlug === "collab") return o.slug === "croilar-collab";
      return o.slug === allowedSlug;
    });
    if (!org) {
      throw new HTTPException(403, { message: `Membership in ${allowedSlug} required` });
    }
    c.set("org", { id: org.id, slug: org.slug, role: "member" });
    await next();
  });

export function isPublicReadonlyMode(): boolean {
  return process.env.PUBLIC_READONLY_MODE === "true";
}

export function isProductionAuthEnforced(): boolean {
  return (
    process.env.NODE_ENV === "production" ||
    process.env.ENFORCE_ADMIN_AUTH === "true"
  );
}

/**
 * Hard-blocks operational, subprocess, HITL-mutation, and local-vault routes
 * whenever the API runs in public read-only OCI/Cloudflare mode.
 */
export const blockInPublicReadonlyMode = createMiddleware(async (c, next) => {
  if (isPublicReadonlyMode()) {
    return c.json(
      {
        ok: false,
        error: "forbidden_in_public_readonly_mode",
        message: "This endpoint is disabled on public read-only OCI deployments.",
      },
      403,
    );
  }
  await next();
});

/**
 * Enforces BetterAuth session + admin org membership in production or when
 * ENFORCE_ADMIN_AUTH=true, while remaining frictionless on localhost dev.
 */
export const requireAdminInProduction = createMiddleware<{
  Variables: AuthVariables;
}>(async (c, next) => {
  if (!isProductionAuthEnforced()) {
    await next();
    return;
  }
  const session = await auth.api.getSession({ headers: c.req.raw.headers });
  if (!session) {
    throw new HTTPException(401, { message: "Admin authentication required" });
  }
  const orgs = await auth.api.listOrganizations({ headers: c.req.raw.headers });
  const isAdmin = orgs?.some((o: { slug: string }) => o.slug === "croilar-admin");
  if (!isAdmin) {
    throw new HTTPException(403, { message: "croilar-admin membership required" });
  }
  c.set("user", {
    id: session.user.id,
    email: session.user.email,
    name: session.user.name,
  });
  c.set("session", {
    id: session.session.id,
    userId: session.session.userId,
    expiresAt: session.session.expiresAt,
  });
  await next();
});

/**
 * Lightweight in-memory sliding-window rate limiter for auth & LLM routes.
 */
export function createSlidingWindowRateLimiter(
  maxRequests: number,
  windowMs: number,
) {
  const hits = new Map<string, number[]>();
  const maxBuckets = 5000;
  return createMiddleware(async (c, next) => {
    const trustProxy = process.env.TRUST_PROXY === "true";
    const ip =
      c.req.header("cf-connecting-ip") ??
      (trustProxy ? c.req.header("x-forwarded-for")?.split(",")[0]?.trim() : undefined) ??
      "local";
    const now = Date.now();
    const cutoff = now - windowMs;
    const recent = (hits.get(ip) ?? []).filter((ts) => ts > cutoff);
    if (recent.length >= maxRequests) {
      return c.json(
        { ok: false, error: "rate_limit_exceeded", retry_after_ms: windowMs },
        429,
      );
    }
    recent.push(now);
    // Refresh insertion order for bounded LRU eviction (never wipe all buckets)
    hits.delete(ip);
    hits.set(ip, recent);
    if (hits.size > maxBuckets) {
      const oldestKey = hits.keys().next().value;
      if (oldestKey !== undefined) {
        hits.delete(oldestKey);
      }
    }
    }
    await next();
  });
}
