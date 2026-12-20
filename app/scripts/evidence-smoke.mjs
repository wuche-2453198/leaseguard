import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import process from 'node:process'
import puppeteer from 'puppeteer-core'

const baseUrl = process.env.LEASE_GUARD_URL ?? 'http://127.0.0.1:5173/'
const chromePath =
  process.env.CHROME_PATH ??
  (process.platform === 'darwin'
    ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    : 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe')
const suffix = String(Date.now()).slice(-8)
const phone = `138${suffix}`
const tempDir = mkdtempSync(path.join(tmpdir(), 'leaseguard-evidence-smoke-'))
const invoiceFile = path.join(tempDir, 'synthetic-invoice.txt')
const breakdownFile = path.join(tempDir, 'synthetic-breakdown.txt')
writeFileSync(invoiceFile, '合成样例：换锁维修凭证说明。仅供接口回放，不是真实票据。\n')
writeFileSync(breakdownFile, '合成样例：换锁费用明细。仅供接口回放，不是真实账单。\n')

const browser = await puppeteer.launch({
  executablePath: chromePath,
  headless: true,
  args: ['--disable-gpu', '--no-sandbox'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1440, height: 1100, deviceScaleFactor: 1 })
const consoleErrors = []
let expectingConflict = false
page.on('console', (message) => {
  if (message.type() !== 'error') return
  const text = message.text()
  if (expectingConflict && text.includes('409')) {
    expectingConflict = false
    return
  }
  consoleErrors.push(text)
})
page.on('pageerror', (error) => consoleErrors.push(error.message))

async function clickButton(text, exact = false) {
  await page.waitForFunction(
    ({ text, exact }) => {
      const elements = [...document.querySelectorAll('button')]
      return elements.some((element) => {
        const content = element.textContent?.replace(/\s+/g, ' ').trim() ?? ''
        return (exact ? content === text : content.includes(text)) && !element.disabled
      })
    },
    { timeout: 15000 },
    { text, exact },
  )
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
  await page.waitForFunction((value) => document.body.innerText.includes(value), { timeout }, text)
}

async function waitForItem(label) {
  await page.waitForFunction(
    (value) =>
      [...document.querySelectorAll('.evidence-agent-item')].some(
        (card) => card.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === value,
      ),
    { timeout: 15000 },
    label,
  )
}

async function itemText(label) {
  return page.evaluate((value) => {
    const card = [...document.querySelectorAll('.evidence-agent-item')].find(
      (element) => element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === value,
    )
    return card?.innerText ?? ''
  }, label)
}

async function clickInItem(label, text, exact = false) {
  await page.waitForFunction(
    ({ label, text, exact }) => {
      const card = [...document.querySelectorAll('.evidence-agent-item')].find(
        (element) => element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === label,
      )
      if (!card) return false
      return [...card.querySelectorAll('button')].some((button) => {
        const content = button.textContent?.replace(/\s+/g, ' ').trim() ?? ''
        return (exact ? content === text : content.includes(text)) && !button.disabled
      })
    },
    { timeout: 15000 },
    { label, text, exact },
  )
  await page.evaluate(
    ({ label, text, exact }) => {
      const card = [...document.querySelectorAll('.evidence-agent-item')].find(
        (element) => element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === label,
      )
      const button = [...card.querySelectorAll('button')].find((element) => {
        const content = element.textContent?.replace(/\s+/g, ' ').trim() ?? ''
        return (exact ? content === text : content.includes(text)) && !element.disabled
      })
      button.click()
    },
    { label, text, exact },
  )
}

async function clickInRef(itemLabel, kindLabel, buttonText) {
  await page.waitForFunction(
    ({ itemLabel, kindLabel, buttonText }) => {
      const card = [...document.querySelectorAll('.evidence-agent-item')].find(
        (element) =>
          element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === itemLabel,
      )
      const row = card
        ? [...card.querySelectorAll('.evidence-agent-refs > li')].find(
            (element) => element.querySelector('strong')?.textContent?.trim() === kindLabel,
          )
        : undefined
      return !!row && [...row.querySelectorAll('button')].some(
        (button) => button.textContent?.trim() === buttonText && !button.disabled,
      )
    },
    { timeout: 15000 },
    { itemLabel, kindLabel, buttonText },
  )
  await page.evaluate(
    ({ itemLabel, kindLabel, buttonText }) => {
      const card = [...document.querySelectorAll('.evidence-agent-item')].find(
        (element) =>
          element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === itemLabel,
      )
      const row = [...card.querySelectorAll('.evidence-agent-refs > li')].find(
        (element) => element.querySelector('strong')?.textContent?.trim() === kindLabel,
      )
      ;[...row.querySelectorAll('button')]
        .find((button) => button.textContent?.trim() === buttonText && !button.disabled)
        ?.click()
    },
    { itemLabel, kindLabel, buttonText },
  )
}

async function uploadToItem(itemLabel, kindLabel, filePath) {
  const handle = await page.evaluateHandle(
    ({ itemLabel, kindLabel }) => {
      const card = [...document.querySelectorAll('.evidence-agent-item')].find(
        (element) =>
          element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === itemLabel,
      )
      const upload = card
        ? [...card.querySelectorAll('.evidence-agent-upload')].find((label) =>
            label.textContent?.includes(kindLabel),
          )
        : undefined
      return upload?.querySelector('input[type="file"]') ?? null
    },
    { itemLabel, kindLabel },
  )
  const input = handle.asElement()
  if (!input) throw new Error(`找不到 ${itemLabel} 的上传入口：${kindLabel}`)
  await input.uploadFile(filePath)
  await handle.dispose()
}

async function addTarget(label) {
  const input = await page.$('#evidence-agent-label')
  if (!input) throw new Error('找不到手动添加核对项输入框')
  await input.click({ clickCount: 3 })
  await input.type(label)
  const topic = await page.$('.evidence-agent-form select')
  if (!topic) throw new Error('找不到核对项类型选择框')
  await topic.select('deduction')
  await clickButton('添加核对项', true)
  await waitForItem(label)
}

async function selectItem(label) {
  await clickInItem(label, '设为当前核对', true)
  await page.waitForFunction(
    (value) =>
      [...document.querySelectorAll('.evidence-agent-item')].some(
        (card) =>
          card.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === value &&
          card.innerText.includes('当前核对'),
      ),
    { timeout: 15000 },
    label,
  )
}

async function archiveAndCheck(itemLabel, kindLabel) {
  await clickInRef(itemLabel, kindLabel, '确认归档')
  await waitForText('归档成功并写入哈希链', 30000)
  await clickInRef(itemLabel, kindLabel, '核对为相符')
  await waitForText('已核对：该归档文件与当前物件相符', 15000)
}

try {
  await page.goto(baseUrl, { waitUntil: 'domcontentloaded' })
  await waitForText('进入案件工作台')
  await clickButton('进入案件工作台', true)
  await page.waitForFunction(
    () => {
      const curtain = document.querySelector('[data-testid="entry-curtain"]')
      return !curtain || (!curtain.classList.contains('on') && !curtain.classList.contains('out'))
    },
    { timeout: 6000 },
  )
  await waitForText('登录租安')
  await clickButton('注册', true)
  await page.type('input[placeholder="13800138000"]', phone)
  await page.type('input[placeholder^="例如：林小姐"]', '补证回放租客')
  await page.type('input[placeholder="至少 8 位"]', 'TenantSmoke!2026')
  await page.type('input[placeholder="两次密码保持一致"]', 'TenantSmoke!2026')
  await page.click('.auth-consent input')
  await clickButton('注册并登录')
  await waitForText('从合同到争议材料')

  await clickButton('入住存证')
  await waitForText('先暂存，再确认归档')
  await waitForText('按物件和材料类型核对缺口')

  await addTarget('换锁')
  await addTarget('水管维修')
  await waitForItem('换锁')
  await waitForItem('水管维修')

  // 两个物件各自的缺口应保持独立，且后添加的水管维修当前被选中。
  if (!(await itemText('换锁')).includes('缺少：维修凭证、费用明细')) {
    throw new Error('换锁缺口未按材料类型列出')
  }
  if (!(await itemText('水管维修')).includes('当前核对')) {
    throw new Error('新添加的水管维修应成为当前核对项')
  }
  await selectItem('换锁')
  await waitForText('能提供维修凭证')
  await clickButton('能提供维修凭证')
  await waitForText('已记录“能提供”')
  await waitForText('能提供费用明细')

  // 让服务端计划前进一个版本，再用旧页面上的按钮提交，验证 409 后自动刷新。
  const stale = await page.evaluate(async () => {
    const cases = await (await fetch('/api/cases')).json()
    const caseId = cases[0].id
    const plan = await (await fetch(`/api/v1/cases/${caseId}/agent/items`)).json()
    const me = await (await fetch('/api/auth/me')).json()
    const response = await fetch(`/api/v1/cases/${caseId}/agent/items`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': me.csrf_token },
      body: JSON.stringify({
        action: 'focus',
        expectedRev: plan.revision,
        requestId: crypto.randomUUID(),
        itemId: null,
      }),
    })
    return { status: response.status, caseId }
  })
  if (stale.status !== 200) throw new Error(`外部计划推进失败：${stale.status}`)
  expectingConflict = true
  await clickButton('能提供费用明细')
  await waitForText('已重新读取最新补证计划')
  await selectItem('换锁')
  await waitForText('能提供费用明细')
  await clickButton('能提供费用明细')
  await waitForText('已记录“能提供”')

  await uploadToItem('换锁', '维修凭证', invoiceFile)
  await waitForText('文件已上传并关联，当前仅暂存、尚未归档')
  await waitForText('待归档（仅暂存）')
  await archiveAndCheck('换锁', '维修凭证')

  await uploadToItem('换锁', '费用明细', breakdownFile)
  await waitForText('文件已上传并关联，当前仅暂存、尚未归档')
  await waitForText('待归档（仅暂存）')
  await archiveAndCheck('换锁', '费用明细')

  await page.waitForFunction(
    () => {
      const card = [...document.querySelectorAll('.evidence-agent-item')].find(
        (element) => element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === '换锁',
      )
      return card?.innerText.includes('缺少：无') && card?.innerText.includes('已核对')
    },
    { timeout: 15000 },
  )
  const water = await itemText('水管维修')
  if (!water.includes('仍有缺口') || !water.includes('缺少：维修凭证、费用明细')) {
    throw new Error('换锁补证不应改变水管维修的缺口')
  }
  await selectItem('水管维修')
  await waitForText('能提供维修凭证')
  await clickButton('暂时没有维修凭证')
  await waitForText('已记录“暂时没有”')
  await page.waitForFunction(
    () => {
      const card = [...document.querySelectorAll('.evidence-agent-item')].find(
        (element) => element.querySelector('.evidence-agent-item-head strong')?.textContent?.trim() === '换锁',
      )
      return card?.innerText.includes('已核对') && card?.innerText.includes('缺少：无')
    },
    { timeout: 15000 },
  )

  const statement = await page.$('#evidence-agent-statement')
  if (!statement) throw new Error('找不到陈述输入框')
  await statement.type(
    '房子是转租的，需要核对原房东授权；后来换房，也要核对新房产权和换房交接记录。',
  )
  await clickButton('记录陈述并更新')
  await waitForItem('原房出租权限')
  await waitForItem('换房与交接')
  const authority = await itemText('原房出租权限')
  const relocation = await itemText('换房与交接')
  if (!authority.includes('缺少：') || !authority.includes('对应房屋权属证明')) {
    throw new Error('原房授权项未包含独立权属材料')
  }
  if (!relocation.includes('缺少：') || !relocation.includes('对应房屋权属证明')) {
    throw new Error('换房项未包含独立权属材料')
  }
  if (!relocation.includes('换房书面约定') || !relocation.includes('换房交接记录')) {
    throw new Error('换房项缺少换房专属材料')
  }

  await page.setViewport({ width: 375, height: 812, deviceScaleFactor: 1 })
  if (await page.evaluate(() => document.documentElement.scrollWidth > 375)) {
    throw new Error('补证面板在 375px 下横向溢出')
  }
  await page.setViewport({ width: 1440, height: 1100, deviceScaleFactor: 1 })

  await page.reload({ waitUntil: 'domcontentloaded' })
  await waitForText('从合同到争议材料')
  await clickButton('入住存证')
  await waitForText('按物件和材料类型核对缺口')
  await waitForItem('换锁')
  await waitForItem('原房出租权限')
  if (!(await itemText('换锁')).includes('已核对')) {
    throw new Error('刷新后换锁的核对状态未恢复')
  }

  if (consoleErrors.length) {
    throw new Error(`浏览器控制台出现错误:\n${consoleErrors.join('\n')}`)
  }
  console.log(
    'evidence smoke passed: 两个扣款物件缺口分离 → 回答与暂存 → 真实归档任务 → 用户核对 → 补证重规划 → 旧版本 409 刷新 → 陈述生成原房授权/换房项 → 375px → 刷新恢复',
  )
} finally {
  await browser.close()
  rmSync(tempDir, { recursive: true, force: true })
}
