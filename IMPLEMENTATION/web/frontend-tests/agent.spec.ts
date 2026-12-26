import { test } from "@playwright/test";
import { checkAgent } from "../agent-check";

test("押金待办可保留，复核可撤回，选定原文后恢复核算", async ({ page }) => {
  await checkAgent(page, "/");
});
