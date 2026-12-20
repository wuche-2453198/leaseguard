import { defineConfig } from "@playwright/test";

import { uiUrl } from "./e2e/urls";

const modes = ["all", "a", "b", "c"];
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: {
    channel: process.env.LG_BROWSER || "chrome",
    screenshot: "only-on-failure",
  },
  webServer: modes.map((mode, index) => ({
    cwd: "..",
    command: "uv run --locked python dev.py " + mode,
    env: { LG_E2E: "1", LG_PLANNER: "rules" },
    url: uiUrl(index) + "/api/v1/info",
    reuseExistingServer: false,
    timeout: 60000,
    gracefulShutdown: { signal: "SIGTERM" as const, timeout: 6000 },
  })),
});
