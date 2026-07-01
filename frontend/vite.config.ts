import path from "node:path";

import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// Vite configuration. The dev server proxies `/api` and `/health` to the
// backend so the frontend can call relative URLs in development.
//
// The proxy target is read from `.env` (VITE_PROXY_TARGET) via `loadEnv` —
// `process.env` is NOT populated from `.env` files inside vite.config, so
// loadEnv is required for the setting to take effect.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const proxyTarget = env.VITE_PROXY_TARGET || "http://localhost:8000";

  return {
    plugins: [react()],
    resolve: {
      alias: {
        "@": path.resolve(__dirname, "./src"),
      },
    },
    server: {
      port: 5173,
      proxy: {
        "/api": {
          target: proxyTarget,
          changeOrigin: true,
        },
        "/health": {
          target: proxyTarget,
          changeOrigin: true,
        },
      },
    },
    build: {
      outDir: "dist",
      sourcemap: true,
      rollupOptions: {
        output: {
          // Split large, rarely-changing vendor libraries into their own chunks
          // so the main bundle stays small and caches well.
          manualChunks: {
            react: ["react", "react-dom", "react-router-dom"],
            charts: ["recharts"],
            motion: ["framer-motion"],
            query: ["@tanstack/react-query", "axios"],
          },
        },
      },
    },
  };
});
