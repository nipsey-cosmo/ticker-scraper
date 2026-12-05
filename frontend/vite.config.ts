import react from "@vitejs/plugin-react-swc";
import path from "path";
import { defineConfig } from "vite";

// WORKAROUND: see ADR-0002
export default defineConfig({
  server: {
    host: "127.0.0.1",
    port: 3000,
    hmr: { overlay: false },
  },
  plugins: [react()],
  resolve: {
    alias: { "@": path.resolve(__dirname, "./src") },
  },
  // WORKAROUND: see ADR-0023
  define: { global: "globalThis" },
  optimizeDeps: {
    esbuildOptions: { define: { global: "globalThis" } },
    // WORKAROUND: see ADR-0023
    include: [
      "plotly.js/lib/core",
      "plotly.js/lib/bar",
      "plotly.js/lib/box",
      "plotly.js/lib/candlestick",
      "plotly.js/lib/heatmap",
    ],
  },
  build: {
    target: "es2020",
    cssMinify: true,
    reportCompressedSize: true,
  },
});
