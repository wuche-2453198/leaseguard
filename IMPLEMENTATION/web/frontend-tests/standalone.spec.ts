import { test, expect } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { enter } from "../enter";

test("独立前端只模拟内置文本，缺失押金时停止核算", async ({ page }) => {
  await page.goto("/");
  await enter(page);
  await expect(page.getByText("前端独立开发 · 模拟接口")).toBeVisible();
  await page.getByLabel("合成合同文本").fill("非样例");
  await page.getByText("审查合同", { exact:true }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await page.getByRole("button", {name:"缺少押金"}).click();
  await page.getByText("审查合同", { exact:true }).click();
  await page.getByText("前往押金核算").click();
  await expect(page.getByText("计算返还区间")).toBeDisabled();
});

test("模拟两页补证冲突并恢复下载", async ({ page, context }) => {
  await page.goto("/");
  await enter(page);
  await page.getByText("变更押金").click();
  await page.getByText("审查合同", { exact:true }).click();
  await page.getByText("前往押金核算").click();
  await page.getByText("计算返还区间").click();
  await expect(page.getByText("¥4,500 – ¥5,300")).toBeVisible();
  await page.getByText("确认核算 v1").click();
  await expect(page.getByText("已确认核算 v1")).toBeVisible();
  const other = await context.newPage();
  await other.goto(page.url());
  await other.getByText("前往争议材料").click();
  async function prepare(version: number) {
    await other.getByText("组装材料 v" + version).click();
    const checks = other.getByRole("checkbox");
    await expect(checks).toHaveCount(3);
    for (const check of await checks.all()) await check.check();
  }
  await prepare(1);
  await page.getByRole("checkbox").check();
  await page.getByText("归档入住旧照").click();
  await expect(page.getByText("入住旧照已归档")).toBeVisible();
  await other.getByText("确认并下载 TXT").click();
  await expect(other.getByRole("alert")).toContainText("核算依据已更新");
  await page.getByText("按新存证重新核算").click();
  await page.getByText("确认核算 v2").click();
  await expect(page.getByText("已确认核算 v2")).toBeVisible();
  await other.getByText("重新读取案件").click();
  await prepare(2);
  const pending = other.waitForEvent("download");
  await other.getByText("确认并下载 TXT").click();
  const content = await readFile(await (await pending).path(),"utf8");
  expect(content).toContain("入住旧照-01");
  expect(content).toContain("前端模拟材料 v2");
});
