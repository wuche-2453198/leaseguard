import { test, expect } from "@playwright/test";
import { enter } from "../enter";

async function reviewAndGoToLedger(page: import("@playwright/test").Page, sample: string) {
  await page.goto("/");
  await enter(page);
  await page.getByRole("button", { name: sample }).click();
  await page.getByText("审查合同", { exact: true }).click();
  await page.getByText("前往押金核算").click();
}

test("押金 6200 与 6500 分别得到 4200–5000 与 4500–5300", async ({ page }) => {
  await reviewAndGoToLedger(page, "标准合同");
  await page.getByRole("button", { name: "计算返还区间" }).click();
  await expect(page.getByText("¥4,200 – ¥5,000")).toBeVisible();
  await expect(page.getByText("上限 = ¥6,200 − ¥1,200 = ¥5,000")).toBeVisible();
  await expect(page.getByText("下限 = ¥5,000 − ¥800 = ¥4,200")).toBeVisible();

  await reviewAndGoToLedger(page, "变更押金");
  await page.getByRole("button", { name: "计算返还区间" }).click();
  await expect(page.getByText("¥4,500 – ¥5,300")).toBeVisible();
});

test("缺押金不按零处理：计算按钮停用且不出计算明细", async ({ page }) => {
  await reviewAndGoToLedger(page, "缺少押金");
  await expect(page.getByRole("button", { name: "计算返还区间" })).toBeDisabled();
  await expect(page.getByText("待补充")).toBeVisible();
  await expect(page.getByText(/^上限 = ¥/)).toHaveCount(0);
});

test("补证后旧确认失效并引导重新核算", async ({ page }) => {
  await reviewAndGoToLedger(page, "标准合同");
  await page.getByRole("button", { name: "计算返还区间" }).click();
  await page.getByRole("button", { name: "确认核算 v1" }).click();
  await expect(page.getByText("已确认核算 v1")).toBeVisible();

  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "归档入住旧照" }).click();
  await expect(page.getByText("入住旧照已归档")).toBeVisible();
  await expect(page.getByText("补证后旧确认已失效")).toBeVisible();
  await expect(page.getByText("已确认核算 v1")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "按新存证重新核算" })).toBeEnabled();

  await page.getByRole("button", { name: "按新存证重新核算" }).click();
  await expect(page.getByText("¥4,200 – ¥5,000")).toBeVisible();
  await expect(page.getByRole("button", { name: "确认核算 v2" })).toBeVisible();
});
