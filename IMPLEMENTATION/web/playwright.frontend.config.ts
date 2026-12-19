import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./frontend-tests",
  use: { channel: process.env.LG_BROWSER || "chrome", baseURL: "http://127.0.0.1:5174" },
  webServer: {
    command: "npm run frontend",
    url: "http://127.0.0.1:5174/api/v1/info",
    reuseExistingServer: false,
  },
});
