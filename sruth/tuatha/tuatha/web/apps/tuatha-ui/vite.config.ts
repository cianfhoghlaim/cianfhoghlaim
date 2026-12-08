import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const TUATHA_API = process.env.VITE_TUATHA_API_URL ?? "http://127.0.0.1:4011";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 3080,
    allowedHosts: true,
    proxy: {
      "/api": {
        target: TUATHA_API,
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: "0.0.0.0",
    port: 3080,
    allowedHosts: true,
    proxy: {
      "/api": {
        target: TUATHA_API,
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: "happy-dom",
    globals: true,
  },
});
