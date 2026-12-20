import { expect, test } from "@playwright/test";
import { checkAgent, checkQuestions } from "../agent-check";

test("押金待办可保留，复核可撤回，选定原文后恢复核算", async ({ page }) => {
  await checkAgent(page, "http://127.0.0.1:5170");
});

test("填写诉求可调整待办顺序，押金仍需用户确认", async ({ page }) => {
  await page.goto("http://127.0.0.1:5170");
  await page.getByLabel("合成合同文本").fill("押金6200元。押金6500元。自然损耗责任另议。");
  await page.getByText("填写优先诉求（可选）").click();
  await page.getByLabel("有多项待办时，你想先核对什么？").fill("先看维修责任。");
  await page.getByRole("button", {name:"审查合同",exact:true}).click();
  const panel = page.getByRole("complementary", {name:"案件助手"});
  await expect(panel.locator(":scope > div").first()).toContainText("自然损耗责任无法确定");
  await expect(panel.getByRole("button",{name:"确认金额并核算"})).toBeDisabled();
});

test("材料追问可续答，回答不代替金额确认", async ({ page }) => {
  await checkQuestions(page, "http://127.0.0.1:5170");
});
