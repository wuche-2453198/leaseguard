import { test } from "@playwright/test";
import { checkAgent, checkQuestions } from "../agent-check";

test("押金待办可保留，复核可撤回，选定原文后恢复核算", async ({ page }) => {
  await checkAgent(page, "/");
});

test("材料追问可续答，回答不代替金额确认", async ({ page }) => {
  await checkQuestions(page, "/");
});
