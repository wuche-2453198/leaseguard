import { defineConfig } from "vite";

const api = "http://127.0.0.1:" + (process.env.LG_API_PORT || "8010");
export default defineConfig({
  cacheDir: "node_modules/.vite-" + (process.env.LG_MODE || "all"),
  server: {
    host: "127.0.0.1",
    port: 5170,
    strictPort: true,
    proxy: { "/api": api, "/docs": api, "/openapi.json": api },
  },
});
