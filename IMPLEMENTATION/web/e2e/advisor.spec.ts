import { test, expect } from "@playwright/test";
import { enter } from "../enter";

test("联调 · 人工复核闭环：申请 → 顾问接单 → 回填 → 租客采纳", async ({ page, context }) => {
  await page.goto("http://127.0.0.1:5170");
  await enter(page);
  await page.getByRole("button", { name: "押金冲突" }).click();
  await page.getByRole("button", { name: "审查合同", exact: true }).click();
  await page.getByRole("button", { name: "申请人工复核" }).click();
  await expect(page.getByText(/排队中.*未对外分享/)).toBeVisible();
  const caseUrl = page.url();
  const caseId = new URL(caseUrl).searchParams.get("case")!;
  const short = caseId.slice(0, 8);

  const advisor = await context.newPage();
  await advisor.goto("http://127.0.0.1:5170/?advisor=1");
  const card = advisor.locator('[data-slot="card"]').filter({ hasText: "#" + short });
  await expect(card).toBeVisible();
  await card.getByRole("button", { name: "接单" }).click();
  await expect(card.getByText("已接单", { exact: true })).toBeVisible();
  await card.getByLabel("回填复核意见").fill("建议先核对押金原句（合成意见）。");
  await card.getByRole("button", { name: "回填意见" }).click();
  await expect(card.getByText("已回填", { exact: true })).toBeVisible();
  await expect(card.getByText("已回填，等待租客采纳。")).toBeVisible();
  await expect(card.getByText("建议先核对押金原句（合成意见）。")).toBeVisible();

  await page.goto(caseUrl);
  await expect(page.getByText(/已回填/)).toBeVisible();
  await expect(page.getByText("建议先核对押金原句（合成意见）。")).toBeVisible();
  await page.getByRole("button", { name: "采纳复核意见" }).click();
  await expect(page.getByText("已采纳复核意见", { exact: true })).toBeVisible();

  await advisor.getByRole("button", { name: "刷新队列" }).click();
  await expect(card.getByText("租客已采纳")).toBeVisible();
});
