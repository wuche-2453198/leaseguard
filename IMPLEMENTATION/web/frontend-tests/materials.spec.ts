import { test, expect } from "@playwright/test";
import { enter } from "../enter";

async function toMaterials(page: import("@playwright/test").Page) {
  await page.goto("/");
  await enter(page);
  await page.getByRole("button", { name: "标准合同" }).click();
  await page.getByText("审查合同", { exact: true }).click();
  await page.getByText("前往押金核算").click();
  await page.getByRole("button", { name: "计算返还区间" }).click();
  await page.getByRole("button", { name: "确认核算 v1" }).click();
  await page.getByText("前往争议材料").click();
}

test("组装后显示版本、缺口与去向，逐项核对后才可下载", async ({ page }) => {
  await toMaterials(page);
  await page.getByRole("button", { name: "组装材料 v1" }).click();

  await expect(page.getByText("材料草稿 v1")).toBeVisible();
  await expect(page.getByText("证据缺口")).toBeVisible();
  await expect(page.getByText("本机下载 TXT，不代为提交")).toBeVisible();

  const download = page.getByRole("button", { name: "确认并下载 TXT" });
  await expect(download).toBeDisabled();
  const boxes = page.getByRole("checkbox");
  await expect(boxes).toHaveCount(3);
  for (const box of await boxes.all()) await box.check();
  await expect(download).toBeEnabled();
});

test("刷新后不保留旧勾选，需要重新组装", async ({ page }) => {
  await toMaterials(page);
  await page.getByRole("button", { name: "组装材料 v1" }).click();
  const boxes = page.getByRole("checkbox");
  for (const box of await boxes.all()) await box.check();
  await expect(boxes).toHaveCount(3);

  await page.reload();
  await expect(page.getByRole("checkbox")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "组装材料 v1" })).toBeVisible();
});

test("过期响应停用旧按钮，重新读取后提示下一步", async ({ page, context }) => {
  await toMaterials(page);
  await page.getByRole("button", { name: "组装材料 v1" }).click();
  const boxes = page.getByRole("checkbox");
  await expect(boxes).toHaveCount(3);
  for (const box of await boxes.all()) await box.check();
  await expect(page.getByRole("button", { name: "确认并下载 TXT" })).toBeEnabled();

  const other = await context.newPage();
  await other.goto(page.url().replace("step=c", "step=b"));
  await other.getByRole("checkbox").check();
  await other.getByRole("button", { name: "归档入住旧照" }).click();
  await expect(other.getByText("入住旧照已归档")).toBeVisible();

  await page.getByRole("button", { name: "确认并下载 TXT" }).click();
  await expect(page.getByRole("alert")).toContainText("核算依据已更新");
  await expect(page.getByRole("button", { name: "确认并下载 TXT" })).toBeDisabled();
  await expect(page.getByText("旧操作已停用")).toBeVisible();

  await page.getByRole("link", { name: "重新读取案件" }).click();
  await expect(page.getByText("存证已变化，请先重新核算。")).toBeVisible();
});
