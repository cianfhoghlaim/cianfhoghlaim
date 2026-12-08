#!/usr/bin/env bun
/**
 * Production-grade Bun static SPA + /api reverse-proxy server for visual demo UIs.
 * Immune to Vite CLI stdin/TTY teardown when run as a background daemon.
 */
import { existsSync } from "node:fs";
import { join, normalize } from "node:path";

function arg(flag: string, fallback = ""): string {
  const idx = process.argv.indexOf(flag);
  return idx >= 0 && process.argv[idx + 1] ? process.argv[idx + 1]! : fallback;
}

const distDir = arg("--dir");
const port = Number(arg("--port", "3087"));
const proxyTarget = arg("--proxy", "");

if (!distDir || !existsSync(distDir)) {
  console.error(`FATAL: --dir ${distDir} does not exist`);
  process.exit(1);
}

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".geojson": "application/geo+json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
  ".wasm": "application/wasm",
  ".ico": "image/x-icon",
};

function mimeFor(p: string): string {
  const dot = p.lastIndexOf(".");
  return dot >= 0 ? (MIME[p.slice(dot).toLowerCase()] ?? "application/octet-stream") : "application/octet-stream";
}

Bun.serve({
  hostname: "0.0.0.0",
  port,
  async fetch(req) {
    const url = new URL(req.url);

    // Reverse proxy /api/* when --proxy is configured
    if (proxyTarget && url.pathname.startsWith("/api")) {
      const upstream = `${proxyTarget.replace(/\/$/, "")}${url.pathname}${url.search}`;
      try {
        const headers = new Headers(req.headers);
        headers.delete("host");
        const resp = await fetch(upstream, {
          method: req.method,
          headers,
          body: req.method === "GET" || req.method === "HEAD" ? undefined : req.body,
        });
        return new Response(resp.body, {
          status: resp.status,
          headers: resp.headers,
        });
      } catch (err) {
        return Response.json({ error: "upstream_unreachable", detail: String(err) }, { status: 502 });
      }
    }

    // Fallback built-in /api/themes & /api/duckdb for gemini-hackathon-web (:3005)
    if (!proxyTarget && url.pathname.startsWith("/api/themes")) {
      return Response.json({
        source: "ncca.ie",
        palette: {
          primary: "#0f766e",
          secondary: "#1e293b",
          accent: "#d97706",
          background: "#f8fafc",
          text: "#0f172a",
        },
      });
    }

    const safeRel = normalize(decodeURIComponent(url.pathname)).replace(/^(\.\.(\/|\\|$))+/, "");
    const candidate = join(distDir, safeRel === "/" ? "index.html" : safeRel);
    const file = Bun.file(candidate);
    if (await file.exists()) {
      const stat = await file.stat();
      if (!stat.isDirectory()) {
        return new Response(file, {
          headers: { "Content-Type": mimeFor(candidate) },
        });
      }
    }

    // SPA history fallback -> dist/index.html
    const indexFile = Bun.file(join(distDir, "index.html"));
    return new Response(indexFile, {
      headers: { "Content-Type": "text/html; charset=utf-8" },
    });
  },
});

console.log(`SPA proxy server listening on http://0.0.0.0:${port} (dir=${distDir}, proxy=${proxyTarget || "none"})`);
