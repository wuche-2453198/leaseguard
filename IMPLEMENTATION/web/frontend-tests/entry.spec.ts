import { test, expect } from "@playwright/test";

test("进入界面与过渡：侧栏三步骤、重播动画", async ({ page }) => {
  await page.goto("/");
  const entry = page.getByTestId("entry");
  await expect(entry).toBeVisible();
  await expect(page.getByRole("heading", { name: /把押金的事/ })).toBeVisible();
  await expect(page.locator('img[src="/media/entry-keys.jpg"]')).toBeVisible();
  await expect(page.locator('img[src="/media/entry-living.jpg"]')).toBeVisible();
  await expect(page.getByRole("button", { name: /进入案件工作台/ })).toBeVisible();

  // 点击后播放过渡：入口淡出、幕布升起再退场
  await page.getByRole("button", { name: /进入案件工作台/ }).click();
  await expect(page.getByTestId("entry-curtain")).toHaveClass(/on/);
  await expect(entry).toHaveCount(0);
  await expect(page.getByTestId("entry-curtain")).toBeHidden();

  // 左侧栏：三个步骤，当前为合同审查
  await expect(page.getByRole("navigation", { name: "案件流程" })).toBeVisible();
  const steps = page.locator(".sb-step");
  await expect(steps).toHaveCount(3);
  await expect(steps.nth(0)).toHaveAttribute("aria-current", "step");

  // 重播进入动画
  await page.getByRole("button", { name: "重播进入动画" }).click();
  await expect(entry).toBeVisible();
  await page.getByRole("button", { name: /进入案件工作台/ }).click();
  await expect(entry).toHaveCount(0);
  await expect(page.getByTestId("entry-curtain")).toBeHidden();
  await expect(page.getByRole("navigation", { name: "案件流程" })).toBeVisible();
});
