import { test, expect } from "@playwright/test";
import { enter } from "../enter";

test("普通样例也可申请人工复核，并可撤回", async ({ page }) => {
  await page.goto("/");
  await enter(page);
  await page.getByRole("button", { name: "标准合同" }).click();
  await page.getByText("审查合同", { exact: true }).click();

  await expect(page.getByText("案件助手")).toBeVisible();
  await page.getByRole("button", { name: "申请人工复核" }).click();
  await expect(page.getByText(/排队中.*未对外分享/)).toBeVisible();

  await page.getByRole("button", { name: "撤回复核" }).click();
  await expect(page.getByText(/已撤回/)).toBeVisible();
  await expect(page.getByRole("button", { name: "申请人工复核" })).toBeVisible();
});
