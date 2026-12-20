import { readFile } from "node:fs/promises";
import { expect, test, type Page } from "@playwright/test";
import { enter } from "../enter";

const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
async function checkPacket(page: Page, v: number) {
  await button(page, "组装材料 v" + v).click();
  const checks = page.getByRole("checkbox");
  await expect(checks).toHaveCount(3);
  await expect(button(page, "确认并下载 TXT")).toBeDisabled();
  for (const box of await checks.all()) await box.check();
}
async function save(page: Page, version: number) {
  const waiting = page.waitForEvent("download");
  await button(page, "确认并下载 TXT").click();
  const file = await waiting;
  expect(file.suggestedFilename()).toBe("LeaseGuard-v" + version + ".txt");
  const content = await readFile(await file.path(), "utf8");
  expect(content.trim()).toEqual((await page.locator("pre").innerText()).trim());
  return content;
}

test("A · 编辑合成合同后按实际文本计算", async ({ page }) => {
  await page.goto("http://127.0.0.1:5171");
  await enter(page);
  await page.getByLabel("合成合同文本").fill("押金 7350 元。乙方无需赔偿自然损耗。");
  await button(page, "审查合同").click();
  await expect(page.getByText("未命中本条规则")).toBeVisible();
  await expect(page.getByText("¥7,350")).toBeVisible();
});

test("B · 上游字段缺失时暂停，换押金后重算", async ({ page }) => {
  await page.goto("http://127.0.0.1:5172");
  await enter(page);
  await button(page, "缺少押金").click();
  await expect(button(page, "计算返还区间")).toBeDisabled();
  await button(page, "变更押金").click();
  await button(page, "计算返还区间").click();
  await expect(page.getByText("¥4,500 – ¥5,300")).toBeVisible();
  await button(page, "确认核算 v1").click();
  await page.reload();
  await expect(page.getByText("已确认核算 v1")).toBeVisible();
});

test("C · 在窄屏切换四种上游状态并核对文件", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("http://127.0.0.1:5173");
  await enter(page);
  await button(page, "首版已确认").click();
  await expect(button(page, "组装材料 v1")).toBeEnabled();
  await button(page, "已补证，待重算").click();
  await expect(page.locator("blockquote")).toContainText("请先重新核算");
  await button(page, "新版待确认").click();
  await expect(page.locator("blockquote")).toContainText("请先确认核算");
  await button(page, "新版已确认").click();
  await checkPacket(page, 2);
  expect(await save(page, 2)).toContain("入住旧照-01");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
});

test("联调 · 补证后拒绝另一页的旧草稿和旧链接，重新确认后导出新版", async ({ page }) => {
  await page.goto("http://127.0.0.1:5170");
  await enter(page);
  await button(page, "审查合同").click();
  await button(page, "前往押金核算 →").click();
  await button(page, "计算返还区间").click();
  await button(page, "确认核算 v1").click();
  await expect(page.getByText("已确认核算 v1")).toBeVisible();
  const popup = page.waitForEvent("popup");
  await page.getByRole("link", { name: "另开同案" }).click();
  const other = await popup;
  await button(other, "前往争议材料 →").click();
  await checkPacket(other, 1);
  const oldUrl = other.waitForResponse(r => r.url().includes("/downloads/"));
  expect(await save(other, 1)).toContain("未补录旧照");
  const link = (await oldUrl).url();

  await page.getByRole("checkbox").check();
  await button(page, "归档入住旧照").click();
  await expect(page.getByText("入住旧照已归档")).toBeVisible();
  const stale = other.waitForResponse(r => r.url().endsWith("/export"));
  await button(other, "确认并下载 TXT").click();
  expect((await stale).status()).toBe(409);
  await expect(other.getByRole("alert")).toContainText("核算依据已更新");
  await expect(button(other, "确认并下载 TXT")).toBeDisabled();
  expect((await other.request.get(link)).status()).toBe(409);

  await button(page, "按新存证重新核算").click();
  await button(page, "确认核算 v2").click();
  await expect(page.getByText("已确认核算 v2")).toBeVisible();
  await other.getByRole("link", { name: "重新读取案件" }).click();
  await checkPacket(other, 2);
  const current = await save(other, 2);
  expect(current).toContain("入住旧照-01");
  expect(current).toContain("4,200.00 至 5,000.00");
  expect((await other.request.get(link)).status()).toBe(409);
});
