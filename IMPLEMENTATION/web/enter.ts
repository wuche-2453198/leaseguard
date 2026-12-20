import { expect, type Page } from "@playwright/test";

/**
 * 首次打开根路径会先看到进入界面；点击「进入案件工作台」并等待过渡结束。
 * 同一页面会话内再次打开根路径时进入界面会被跳过，此时直接返回工作区。
 */
export async function enter(page: Page) {
  const entry = page.locator('[data-testid="entry"]');
  await page.locator('[data-testid="entry"], .workspace').first().waitFor({ state: "visible" });
  if ((await entry.count()) === 0) {
    await expect(page.locator('[data-testid="entry-curtain"]')).toBeHidden();
    return;
  }
  await expect(entry).toBeVisible();
  await page.getByRole("button", { name: /进入案件工作台/ }).click();
  await expect(entry).toHaveCount(0);
  await expect(page.locator('[data-testid="entry-curtain"]')).toBeHidden();
}
