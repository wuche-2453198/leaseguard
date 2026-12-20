import { test, expect } from "@playwright/test";
import { enter } from "../enter";

test("缺押金：保留风险与原句，可回到文本输入", async ({ page }) => {
  await page.goto("/");
  await enter(page);
  await page.getByRole("button", { name: "缺少押金" }).click();
  await page.getByText("审查合同", { exact: true }).click();

  await expect(page.getByText("命中赔偿风险")).toBeVisible();
  await expect(page.getByText("未找到明确的押金条款。")).toBeVisible();
  await expect(page.getByText("缺少押金，无法计算返还区间")).toBeVisible();

  await page.getByRole("button", { name: "回到文本输入修改" }).click();
  await expect(page.locator("#contract")).toBeFocused();
});

test("待复核：明确提示不等于没有风险", async ({ page }) => {
  await page.goto("/");
  await enter(page);
  await page.getByRole("button", { name: "责任待议" }).click();
  await page.getByText("审查合同", { exact: true }).click();

  await expect(page.getByText("责任需人工复核")).toBeVisible();
  await expect(page.getByText("待复核 ≠ 没有风险")).toBeVisible();
});
