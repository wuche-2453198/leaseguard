import { execFileSync } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import process from 'node:process'
import puppeteer from 'puppeteer-core'

const baseUrl = (() => {
  const url = new URL(process.env.LEASE_GUARD_URL ?? 'http://127.0.0.1:5173/')
  if (!url.searchParams.has('skip-entry')) url.searchParams.set('skip-entry', '1')
  return url.toString()
})()
const chromePath =
  process.env.CHROME_PATH ?? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
const suffix = String(Date.now()).slice(-8)
const phone = `138${suffix}`
const adminUsername = `smoke.admin.${suffix}`
const staffUsername = `smoke.counsel.${suffix}`
const adminPassword = 'AdminSmoke!2026'
const staffPassword = 'CounselSmoke!2026'
const tempDir = mkdtempSync(path.join(tmpdir(), 'leaseguard-smoke-'))
const contractFile = path.join(tempDir, 'contract.txt')
const evidenceFile = path.join(tempDir, 'evidence.png')
writeFileSync(
  contractFile,
  '第一条 月租金为3500元；押金为3200元。补充协议约定押金为3500元。\n第二条 租赁期限一年，押金在退租后七日内返还。\n第三条 房屋的一切维修费用均由乙方承担。\n第四条 退租时自然损耗可从押金中扣除。第五条 补充协议约定退租时自然损耗不得从押金中扣除。',
)
writeFileSync(evidenceFile, 'smoke evidence content')

const browser = await puppeteer.launch({
  executablePath: chromePath,
  headless: true,
  // macOS headless Chrome in this environment closes the page without the
  // sandbox flag; the round-8 evidence smoke uses the same launch arguments.
  args: ['--disable-gpu', '--no-sandbox'],
})

const page = await browser.newPage()
await page.setViewport({ width: 1440, height: 1000, deviceScaleFactor: 1 })
const consoleErrors = []
page.on('console', (message) => {
  if (message.type() === 'error') consoleErrors.push(message.text())
})
page.on('pageerror', (error) => consoleErrors.push(error.message))

async function clickText(text, exact = false) {
  try {
    await page.waitForFunction(
      ({ text, exact }) => {
        const elements = [...document.querySelectorAll('button')]
        return elements.some((element) => {
          const content = element.textContent?.replace(/\s+/g, ' ').trim() ?? ''
          return (exact ? content === text : content.includes(text)) && !element.disabled
        })
      },
      { timeout: 10000 },
      { text, exact },
    )
  } catch {
    throw new Error(`找不到可点击按钮: ${text}`)
  }
  await page.evaluate(
    ({ text, exact }) => {
      const elements = [...document.querySelectorAll('button')]
      const target = elements.find((element) => {
        const content = element.textContent?.replace(/\s+/g, ' ').trim() ?? ''
        return (exact ? content === text : content.includes(text)) && !element.disabled
      })
      target?.click()
    },
    { text, exact },
  )
}

async function waitForText(text, timeout = 15000) {
  await page.waitForFunction(
    (value) => document.body.innerText.includes(value),
    { timeout },
    text,
  )
}

async function clickChecks(selector) {
  for (const check of await page.$$(`${selector} input[type="checkbox"]`)) {
    await check.click()
  }
}

try {
  await page.goto(baseUrl, { waitUntil: 'domcontentloaded' })
  await waitForText('登录租安')
  const tabLabels = await page.$$eval('.auth-tabs button', (buttons) =>
    buttons.map((button) => button.textContent?.trim()),
  )
  if (tabLabels.join('|') !== '登录|注册') {
    throw new Error(`登录页主选项应为登录和注册，实际为 ${tabLabels.join('、')}`)
  }

  await clickText('注册', true)
  await page.type('input[placeholder="13800138000"]', phone)
  await page.type('input[placeholder^="例如：林小姐"]', '接口回放租客')
  await page.type('input[placeholder="至少 8 位"]', 'TenantSmoke!2026')
  await page.type('input[placeholder="两次密码保持一致"]', 'TenantSmoke!2026')
  await page.click('.auth-consent input')
  await clickText('注册并登录')
  await waitForText('还没有租赁案件')
  await clickText('新建案件', true)
  await waitForText('最近的处理结果')

  await clickText('合同审查')
  await waitForText('从合同照片或 PDF 开始')
  const contractInput = await page.$('.content input[type="file"]')
  if (!contractInput) throw new Error('合同页缺少上传入口')
  await contractInput.uploadFile(contractFile)
  await waitForText('确认当前审查结果', 60000)
  await clickText('展开押金核对')
  await waitForText('哪一笔是本次合同押金', 60000)
  await page.setViewport({ width: 375, height: 812, deviceScaleFactor: 1 })
  await page.waitForSelector('.agent-options')
  if (await page.evaluate(() => document.documentElement.scrollWidth > 375)) {
    throw new Error('候选页横向溢出')
  }
  await clickText('展开模型建议')
  await waitForText('开始语义复核')
  const modelCopy = await page.$eval('.semantic-panel', element => element.textContent ?? '')
  if (modelCopy.includes('同济') || !modelCopy.includes('模型建议')) {
    throw new Error('模型建议文案仍显示供应商名称或缺少统一称呼')
  }
  await page.evaluate(() => {
    const buttons = [...document.querySelectorAll('.risk-row')].filter(b => b.textContent.includes('R-LEASE-02'))
    if (buttons.length !== 1) throw new Error('同页自然损耗风险数量错误')
    buttons[0].click()
  })
  await page.waitForFunction(() => document.querySelector('.risk-card blockquote')?.textContent.includes('可从押金'))
  if (!await page.$eval('.semantic-panel > button', button => button.disabled)) {
    throw new Error('没有同意时模型调用应被禁用')
  }
  if (process.env.LG_SEMANTIC_LIVE === '1') {
    await page.locator('.semantic-panel .confirm-check').click()
    await clickText('开始语义复核')
    await page.waitForSelector('.semantic-ask', { timeout: 18000 })
    await clickText('否', true)
    await waitForText('回答仅记录为线索', 18000)
    if (await page.$('.semantic-ask')) await clickText('暂不确定', true)
    await waitForText('本轮追问已结束')
    if (await page.evaluate(() => document.documentElement.scrollWidth > 375)) {
      throw new Error('语义复核窄屏溢出')
    }
  }
  await clickText('展开押金核对')
  await page.waitForSelector('.agent-options')
  await clickText('选择 ¥3,500')
  await waitForText('已选押金 ¥3,500')
  await page.setViewport({ width: 1440, height: 1000, deviceScaleFactor: 1 })
  await page.reload()
  await waitForText('最近的处理结果')
  await clickText('合同审查')
  await clickText('展开押金核对')
  await waitForText('已选押金 ¥3,500')
  if (process.env.LG_SEMANTIC_LIVE === '1') {
    await clickText('展开模型建议')
    await waitForText('本轮追问已结束')
  }
  await clickText('确认当前审查结果')
  await waitForText('当前审查结果已确认')
  await clickText('导出修订函 PDF')
  await waitForText('修订函 PDF 已生成')

  await clickText('入住存证')
  await waitForText('最近归档')
  const evidenceInput = await page.$('.area-list input[type="file"]')
  if (!evidenceInput) throw new Error('存证页缺少上传入口')
  await evidenceInput.uploadFile(evidenceFile)
  await waitForText('已暂存')
  await clickText('归档', true)
  await waitForText('已归档并写入哈希链', 30000)

  await clickText('押金核算')
  await waitForText('先录入房东主张，再生成核算')
  await page.waitForFunction(() => document.querySelector('.confirm-deposit-panel input[readonly]')?.value === '3500.00')
  const claimInputs = await page.$$('.add-claim-panel input')
  await claimInputs[0].type('墙面清洁费')
  await claimInputs[1].type('800')
  const claimTextareas = await page.$$('.add-claim-panel textarea')
  await claimTextareas[0].type('房东提出整面墙清洁')
  await claimTextareas[1].type('第四条押金可以抵扣人为损坏')
  const claimSelects = await page.$$('.add-claim-panel select')
  const evidenceOptions = await claimSelects[1].$$eval('option', (options) =>
    options.map((option) => option.value).filter(Boolean),
  )
  if (evidenceOptions.length === 0) throw new Error('核算表单没有可关联的已归档证据')
  await claimSelects[1].select(evidenceOptions[0])
  await clickText('加入核算', true)
  await waitForText('主张已保存')
  for (const id of ['', evidenceOptions[0]]) {
    await page.select('.claim-reference select', id)
    const response = page.waitForResponse(r => r.url().includes('/claims/') && r.request().method() === 'PUT')
    await clickText('更新关联', true)
    const result = await response
    if (!result.ok() || (await result.json()).evidence_item_id !== (id || null)) throw new Error('主张关联未按预期更新')
    await waitForText('证据关联已更新')
    await page.waitForFunction(value => document.querySelector('.claim-reference select')?.value === value
      && [...document.querySelectorAll('.claim-reference button')].some(b => b.innerText === '更新关联' && b.disabled), {}, id)
  }
  await clickText('生成新核算版本', true)
  await waitForText('新核算版本已生成')
  await clickChecks('.confirm-deposit-panel')
  await clickText('确认核算 v1', true)
  await waitForText('当前核算版本已确认')

  await clickText('争议材料')
  await waitForText('当前文书')
  await clickText('按此通道组装材料', true)
  await waitForText('材料草稿已根据当前有效核算重新组装')
  await waitForText('核对证据来源和摘要')
  if (!(await page.$eval('.packet-refs', n => n.textContent.includes('evidence.png')))) throw new Error('材料缺少关联文件')
  await clickChecks('.material-confirm')
  await clickText('确认当前材料', true)
  await waitForText('当前材料已确认')
  await clickText('导出带水印 PDF', true)
  await waitForText('材料 PDF 已生成')

  await clickText('人工交接')
  await waitForText('当前案件没有人工复核任务')
  await clickText('请求人工复核', true)
  await waitForText('人工复核任务已创建')

  await clickText('授权与数据')
  await waitForText('数据与权限原则')
  await clickText('导出个人数据', true)
  await waitForText('个人数据 JSON 已生成')

  await page.reload({ waitUntil: 'domcontentloaded' })
  await waitForText('最近的处理结果')
  await clickText('合同审查')
  await waitForText('当前审查 · 修订号')

  await page.waitForNetworkIdle({ idleTime: 300 })
  await clickText('退出', true)
  await waitForText('登录租安')
  await page.type('input[placeholder="手机号或用户名"]', phone)
  await page.type('input[placeholder="输入登录密码"]', 'TenantSmoke!2026')
  await page.click('.auth-form-wrap .button-primary')
  await waitForText('最近的处理结果')

  await page.waitForNetworkIdle({ idleTime: 300 })
  await clickText('退出', true)
  await waitForText('登录租安')
  execFileSync(
    path.resolve('backend', '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python'),
    [
      '-m',
      'backend.cli',
      'bootstrap-admin',
      '--username',
      adminUsername,
      '--display-name',
      'Smoke Admin',
      '--password-stdin',
    ],
    { cwd: process.cwd(), encoding: 'utf8', input: `${adminPassword}\n` },
  )
  await page.type('input[placeholder="手机号或用户名"]', adminUsername)
  await page.type('input[placeholder="输入登录密码"]', adminPassword)
  await page.click('.auth-form-wrap .button-primary')
  await waitForText('账号发放')
  await waitForText(adminUsername)

  await page.type('input[placeholder="例如 counsel.lin"]', staffUsername)
  await page.type('input[placeholder="例如 林顾问"]', 'Smoke Counsel')
  await page.type('input[placeholder="至少 12 位"]', staffPassword)
  await page.type('input[placeholder="再次输入初始密码"]', staffPassword)
  await clickText('创建账号', true)
  await waitForText(staffUsername)

  await page.waitForNetworkIdle({ idleTime: 300 })
  await clickText('退出', true)
  await waitForText('登录租安')
  await page.type('input[placeholder="手机号或用户名"]', staffUsername)
  await page.type('input[placeholder="输入登录密码"]', staffPassword)
  await page.click('.auth-form-wrap .button-primary')
  await waitForText('尚无获授权案件')

  await page.waitForNetworkIdle({ idleTime: 300 })
  await clickText('退出', true)
  await waitForText('登录租安')
  await page.type('input[placeholder="手机号或用户名"]', phone)
  await page.type('input[placeholder="输入登录密码"]', 'TenantSmoke!2026')
  await page.click('.auth-form-wrap .button-primary')
  await waitForText('最近的处理结果')
  await clickText('授权与数据')
  await waitForText('允许法律顾问查看并回填当前案件的人工交接')
  await page.waitForFunction(
    (username) =>
      [...document.querySelectorAll('select')].some((element) =>
        [...element.options].some((option) => option.textContent?.includes(username)),
      ),
    { timeout: 15000 },
    staffUsername,
  )
  const counselValue = await page.evaluate((username) => {
    const select = [...document.querySelectorAll('select')].find((element) =>
      [...element.options].some((option) => option.textContent?.includes(username)),
    )
    return [...(select?.options ?? [])].find((option) => option.textContent?.includes(username))?.value ?? ''
  }, staffUsername)
  if (!counselValue) throw new Error('授权页面没有列出新创建的顾问账号')
  await page.select('select', counselValue)
  await clickText('授权该顾问', true)
  await waitForText('已获得本案的人工复核权限')

  await clickText('退出', true)
  await waitForText('登录租安')
  await page.type('input[placeholder="手机号或用户名"]', staffUsername)
  await page.type('input[placeholder="输入登录密码"]', staffPassword)
  await page.click('.auth-form-wrap .button-primary')
  await waitForText('接单并查看快照')
  await clickText('接单并查看快照', true)
  await waitForText('填写复核意见')
  const opinionInputs = await page.$$('.counsel-form textarea')
  await opinionInputs[0].type('请补充退租当日的房屋状态照片，并与入住记录逐项核对。')
  await opinionInputs[1].type('当前存证只覆盖入住时的部分区域。')
  await opinionInputs[2].type('补充退租照片后重新核算并确认。')
  await clickText('提交复核意见', true)
  await waitForText('复核意见已提交')

  await clickText('退出', true)
  await waitForText('登录租安')
  await page.type('input[placeholder="手机号或用户名"]', phone)
  await page.type('input[placeholder="输入登录密码"]', 'TenantSmoke!2026')
  await page.click('.auth-form-wrap .button-primary')
  await waitForText('最近的处理结果')
  await clickText('人工交接')
  await waitForText('意见待查看')
  await clickText('采纳这份意见', true)
  await waitForText('已采纳该意见')

  if (consoleErrors.length) {
    throw new Error(`浏览器控制台出现错误:\n${consoleErrors.join('\n')}`)
  }
  console.log(
    'browser smoke passed: tenant workflow → counsel grant → opinion → adoption → data management',
  )
} finally {
  await browser.close()
  rmSync(tempDir, { recursive: true, force: true })
}
