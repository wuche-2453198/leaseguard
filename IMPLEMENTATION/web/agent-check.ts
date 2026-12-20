import { expect, type Page } from "@playwright/test";
import { enter } from "./enter";

export async function checkAgent(page: Page, url: string) {
  await page.setViewportSize({width:375, height:812});
  await page.goto(url);
  await enter(page);
  const click = (name:string) => page.getByRole("button",{name,exact:true}).click();
  await click("押金冲突");
  await click("审查合同");
  const submit = page.getByRole("button",{name:"确认金额并核算"});
  await expect(submit).toBeDisabled();
  await page.getByRole("radio",{name:/暂时无法确定/}).check();
  await expect(submit).toBeDisabled();
  await click("申请人工复核");
  await expect(page.getByText(/排队中.*未对外分享/)).toBeVisible();
  await page.reload();
  await click("撤回复核");
  await expect(page.getByText(/已撤回/)).toBeVisible();
  await page.getByRole("radio",{name:/6,500/}).check();
  await submit.click();
  await expect(submit).toHaveCount(0);
  await page.getByText("前往押金核算").click();
  await expect(page.getByText("¥4,500 – ¥5,300")).toBeVisible();
  await click("确认核算 v2");
  await expect(page.getByText("已确认核算 v2")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
}
