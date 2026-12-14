import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const HONO_TARGET = process.env.VITE_HONO_API_URL ?? "http://127.0.0.1:4010";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "0.0.0.0",
    port: 3087,
    allowedHosts: true,
    proxy: {
      "/api": {
        target: HONO_TARGET,
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: "0.0.0.0",
    port: 3087,
    allowedHosts: true,
    proxy: {
      "/api": {
        target: HONO_TARGET,
        changeOrigin: true,
      },
    },
  },
});
