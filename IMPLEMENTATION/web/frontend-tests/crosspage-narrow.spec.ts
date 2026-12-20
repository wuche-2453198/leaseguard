import { test, expect, type Page } from "@playwright/test";
import { enter } from "../enter";

const overflow = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

test("案件链接可分享：刷新与另开同案读到同一最新状态", async ({ page, context }) => {
  await page.goto("/");
  await enter(page);
  await page.getByRole("button", { name: "标准合同" }).click();
  await page.getByText("审查合同", { exact: true }).click();
  await expect(page).toHaveURL(/step=a/);

  await page.getByText("前往押金核算").click();
  await page.getByRole("button", { name: "计算返还区间" }).click();
  await page.getByRole("button", { name: "确认核算 v1" }).click();
  await expect(page.getByText("已确认核算 v1")).toBeVisible();
  const url = page.url();
  expect(url).toContain("step=b");

  // 刷新后仍是同一案件、同一最新状态
  await page.reload();
  await expect(page.getByText("已确认核算 v1")).toBeVisible();

  // 另开同案：同一案件链接读到同一状态
  const other = await context.newPage();
  await other.goto(url);
  await expect(other.getByText("已确认核算 v1")).toBeVisible();
  await expect(other.getByText("样例 #").first()).toBeVisible();
});

test("375 窄屏走完全流程：三页均无横向溢出，主按钮不小于 44px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await enter(page);

  await page.getByRole("button", { name: "标准合同" }).click();
  await page.getByText("审查合同", { exact: true }).click();
  await expect(page.getByText("触发原句")).toBeVisible();
  expect(await overflow(page)).toBe(0);

  await page.getByText("前往押金核算").click();
  expect(await overflow(page)).toBe(0);
  await page.getByRole("button", { name: "计算返还区间" }).click();
  await expect(page.getByText("¥4,200 – ¥5,000")).toBeVisible();
  expect(await overflow(page)).toBe(0);
  await page.getByRole("button", { name: "确认核算 v1" }).click();

  await page.getByText("前往争议材料").click();
  await page.getByRole("button", { name: "组装材料 v1" }).click();
  await expect(page.getByText("材料草稿 v1")).toBeVisible();
  expect(await overflow(page)).toBe(0);

  const box = await page.getByRole("button", { name: "确认并下载 TXT" }).boundingBox();
  expect(box?.height ?? 0).toBeGreaterThanOrEqual(44);
});
