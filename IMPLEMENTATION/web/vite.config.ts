import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";
import { mockApi } from "./mock";

const api = "http://127.0.0.1:" + (process.env.LG_API_PORT || "8010");
export default defineConfig(({ mode }) => ({
  cacheDir: "node_modules/.vite-" + (mode === "mock" ? "mock" : process.env.LG_MODE || "all"),
  plugins: mode === "mock" ? [tailwindcss(), mockApi()] : [tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    host: "127.0.0.1",
    port: mode === "mock" ? 5174 : 5170,
    strictPort: true,
    proxy: mode === "mock" ? undefined : { "/api": api, "/docs": api, "/openapi.json": api },
  },
}));
