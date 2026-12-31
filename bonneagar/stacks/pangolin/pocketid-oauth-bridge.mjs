// =============================================================================
// Pocket ID v3.0.0 <-> Infisical CE v0.167.32 OAuth2 Compatibility Bridge
// =============================================================================
// Zero-dependency HTTP server translating Infisical CE's built-in
// `passport-gitlab2` OAuth2 strategy (CLIENT_GITLAB_LOGIN_URL) directly to
// Pocket ID v3.0.0 OIDC endpoints so Infisical CE enforces 100% passkey-only
// login (`enabledLoginMethods: ["gitlab"]`, `allowSignUp: false`) without an
// Enterprise `oidcSSO` license.
//
// Exposed routes (strictly internal + Traefik PathPrefix on auth.<domain>):
//   GET  /oauth/authorize  -> 302 to Pocket ID /authorize (scope=read_user -> openid profile email)
//   POST /oauth/token      -> proxy to http://pocket-id:1411/api/oidc/token
//   GET  /api/v4/user      -> proxy to http://pocket-id:1411/api/oidc/userinfo (GitLab shape)
//   GET  /health           -> 200 {"ok":true}
// =============================================================================

import http from "node:http";

const PORT = Number(process.env.PORT || 1412);
const POCKETID_PUBLIC_URL = (process.env.POCKETID_PUBLIC_URL || "https://auth.cianfhoghlaim.ie").replace(/\/+$/, "");
const POCKETID_INTERNAL_URL = (process.env.POCKETID_INTERNAL_URL || "http://pocket-id:1411").replace(/\/+$/, "");

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on("data", (chunk) => {
      total += chunk.length;
      if (total > 1024 * 1024) {
        reject(new Error("payload too large"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

function sendJson(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(body);
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);

    if (req.method === "GET" && (url.pathname === "/health" || url.pathname === "/healthz")) {
      return sendJson(res, 200, { ok: true, service: "pocketid-oauth-bridge" });
    }

    if (req.method === "GET" && url.pathname === "/oauth/authorize") {
      const target = new URL(`${POCKETID_PUBLIC_URL}/authorize`);
      for (const [k, v] of url.searchParams.entries()) {
        if (k === "scope") {
          target.searchParams.set("scope", "openid profile email");
        } else {
          target.searchParams.set(k, v);
        }
      }
      if (!target.searchParams.has("scope")) {
        target.searchParams.set("scope", "openid profile email");
      }
      res.writeHead(302, {
        Location: target.toString(),
        "Cache-Control": "no-store",
      });
      res.end();
      return;
    }

    if (req.method === "POST" && url.pathname === "/oauth/token") {
      const body = await readBody(req);
      const headers = {
        "Content-Type": req.headers["content-type"] || "application/x-www-form-urlencoded",
        Accept: "application/json",
      };
      if (req.headers.authorization) {
        headers.Authorization = req.headers.authorization;
      }
      const upstream = await fetch(`${POCKETID_INTERNAL_URL}/api/oidc/token`, {
        method: "POST",
        headers,
        body,
      });
      const text = await upstream.text();
      res.writeHead(upstream.status, {
        "Content-Type": upstream.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
      });
      res.end(text);
      return;
    }

    if (req.method === "GET" && url.pathname === "/api/v4/user") {
      let authHeader = req.headers.authorization || "";
      if (!authHeader && url.searchParams.get("access_token")) {
        authHeader = `Bearer ${url.searchParams.get("access_token")}`;
      }
      if (!authHeader) {
        return sendJson(res, 401, { message: "401 Unauthorized" });
      }
      const upstream = await fetch(`${POCKETID_INTERNAL_URL}/api/oidc/userinfo`, {
        method: "GET",
        headers: {
          Authorization: authHeader,
          Accept: "application/json",
        },
      });
      if (!upstream.ok) {
        const errText = await upstream.text();
        res.writeHead(upstream.status, { "Content-Type": "application/json" });
        res.end(errText);
        return;
      }
      const claims = await upstream.json();
      const email = claims.email || "";
      const verified = claims.email_verified !== false && Boolean(email);
      return sendJson(res, 200, {
        id: claims.sub || email,
        username: claims.preferred_username || (email ? email.split("@")[0] : "user"),
        name: claims.name || claims.given_name || email,
        email,
        state: "active",
        confirmed_at: verified ? "2026-01-01T00:00:00.000Z" : null,
        avatar_url: claims.picture || "",
      });
    }

    sendJson(res, 404, { error: "not_found", path: url.pathname });
  } catch (err) {
    console.error("[pocketid-oauth-bridge] error:", err instanceof Error ? err.message : String(err));
    sendJson(res, 502, { error: "bridge_error" });
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`[pocketid-oauth-bridge] listening on :${PORT} -> ${POCKETID_INTERNAL_URL}`);
});
