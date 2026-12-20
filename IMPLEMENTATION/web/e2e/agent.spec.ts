import { uiUrl } from "./urls";
import { expect, test } from "@playwright/test";
import { checkItems, checkAgent, checkQuestions } from "../agent-check";

test("押金待办可保留，复核可撤回，选定原文后恢复核算", async ({ page }) => {
  await checkAgent(page, uiUrl());
});

test("填写诉求可调整待办顺序，押金仍需用户确认", async ({ page }) => {
  await page.goto(uiUrl());
  await page.getByLabel("合成合同文本").fill("押金6200元。押金6500元。自然损耗责任另议。");
  await page.getByText("填写优先诉求（可选）").click();
  await page.getByLabel("这次想先核对什么？").fill("先看维修责任。");
  await page.getByRole("button", {name:"审查合同",exact:true}).click();
  const panel = page.getByRole("complementary", {name:"案件助手"});
  await expect(panel.locator(":scope > div").first()).toContainText("自然损耗责任无法确定");
  const choice=panel.getByRole("button",{name:"确认合同金额",exact:true});
  await expect(choice).toBeDisabled();
  await expect(panel).toContainText("尚未提供本案清单");
  await panel.getByRole("radio",{name:/6,500/}).check();
  await choice.click();
  await expect(choice).toHaveCount(0);
  await page.getByRole("button",{name:"前往押金核算 →"}).click();
  await expect(page.getByRole("button",{name:"等待本案清单"})).toBeDisabled();
  await expect(page.locator("table")).not.toContainText("地板");
});

test("材料追问可续答，回答不代替金额确认", async ({ page }) => {
  await checkQuestions(page, uiUrl());
});

test("按物件连续补证后重排追问并保留其他项目",async ({page})=>{
  await checkItems(page,uiUrl());
});

test("同名物件切换后另一页的旧答复不能覆盖当前选择",async ({page,context})=>{
  await page.goto(uiUrl());
  const click=(name:string)=>page.getByRole("button",{name,exact:true}).click();
  await click("同名窗户");
  await click("审查合同");
  await click("主卧 · 窗户 · 入住对照");
  const panel=page.getByRole("region",{name:"材料核对"});
  await expect(panel).toContainText("主卧");
  const old=await context.newPage();
  await old.goto(page.url());
  await expect(old.getByRole("region",{name:"材料核对"})).toContainText("主卧");
  await click("次卧 · 窗户 · 入住对照");
  await expect(panel).toContainText("次卧");
  await old.getByRole("button",{name:"能提供",exact:true}).click();
  await expect(old.getByRole("alert")).toContainText("重新读取案件");
  await old.getByRole("link",{name:"重新读取案件"}).click();
  await expect(old.getByRole("region",{name:"材料核对"})).toContainText("次卧");
});
