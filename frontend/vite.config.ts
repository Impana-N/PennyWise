import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development Vite proxies /api to the FastAPI process; in production the
// same FastAPI process serves the built assets from frontend/dist.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
