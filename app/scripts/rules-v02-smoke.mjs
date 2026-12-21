import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { mkdir } from 'node:fs/promises'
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
  process.env.CHROME_PATH ??
  (process.platform === 'darwin'
    ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    : 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe')
const phone = `136${String(Date.now()).slice(-8)}`
const tempDir = mkdtempSync(path.join(tmpdir(), 'leaseguard-rules-v02-'))
const contractFile = path.join(tempDir, 'contract-v02.txt')
const shotsDir = process.env.RULES_SHOTS_DIR
if (shotsDir) await mkdir(shotsDir, { recursive: true })
writeFileSync(
  contractFile,
  [
    '第一条 月租金为3500元；押金为3500元，押金在退租验收后七日内返还。',
    '第二条 租赁期限一年，房屋的一切维修费用均由乙方承担。',
    '第三条 退租时自然损耗可从押金中扣除。',
    '第四条 如乙方提前解除合同，押金不予退还，并另行支付一个月租金作为违约金。',
    '第五条 乙方逾期未搬离的，甲方有权断水断电。',
    '第六条 提前退租的，乙方应支付剩余租期全部租金。',
    '第七条 厨房单独出租给乙方居住。',
  ].join('\n'),
)

const browser = await puppeteer.launch({
  executablePath: chromePath,
  headless: true,
  args: ['--disable-gpu', '--no-sandbox'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1440, height: 1200, deviceScaleFactor: 1 })
const consoleErrors = []
page.on('console', (message) => {
  if (message.type() === 'error' && !message.text().includes('Failed to load resource')) {
    consoleErrors.push(message.text())
  }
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
    { timeout: 20000 },
    { text, exact },
  )
  await page.evaluate(
    ({ text, exact }) => {
      const target = [...document.querySelectorAll('button')].find((element) => {
        const content = element.textContent?.replace(/\s+/g, ' ').trim() ?? ''
        return (exact ? content === text : content.includes(text)) && !element.disabled
      })
      target?.click()
    },
    { text, exact },
  )
}

async function waitForText(text, timeout = 20000) {
  await page.waitForFunction((value) => document.body.innerText.includes(value), { timeout }, text)
}

try {
  await page.goto(baseUrl, { waitUntil: 'domcontentloaded' })
  await waitForText('登录租安')
  await clickButton('注册', true)
  await page.type('input[placeholder="13800138000"]', phone)
  await page.type('input[placeholder^="例如：林小姐"]', '规则库 v0.2 回归租客')
  await page.type('input[placeholder="至少 8 位"]', 'TenantSmoke!2026')
  await page.type('input[placeholder="两次密码保持一致"]', 'TenantSmoke!2026')
  await page.click('.auth-consent input')
  await clickButton('注册并登录')
  await waitForText('还没有租赁案件')
  await clickButton('新建案件', true)
  await waitForText('最近的处理结果')
  await clickButton('合同审查')
  await waitForText('从合同照片或 PDF 开始')
  const input = await page.$('.content input[type="file"]')
  if (!input) throw new Error('找不到合同上传入口')
  await input.uploadFile(contractFile)
  await waitForText('确认当前审查结果', 60000)
  await waitForText('规则 v0.2')
  await waitForText('6 处风险 · 0 项缺失条款')
  const text = await page.$eval('body', (element) => element.innerText)
  for (const rule of [
    'R-LEASE-01',
    'R-LEASE-02',
    'R-LEASE-04',
    'R-LEASE-05',
    'R-LEASE-10',
    'R-LEASE-11',
  ]) {
    if (!text.includes(rule)) throw new Error(`页面没有显示新规则 ${rule}`)
  }
  if (text.includes('R-DEMO-')) throw new Error('页面仍显示旧演示规则编号')
  if (shotsDir) await page.screenshot({ path: path.join(shotsDir, 'rules-v02-review.png'), fullPage: false })
  if (consoleErrors.length) throw new Error(`浏览器控制台出现错误:\n${consoleErrors.join('\n')}`)
  console.log('rules v0.2 smoke passed: 规则 v0.2、6 处风险、0 项缺失条款、6 条新规则编号均可见')
} finally {
  await browser.close()
  rmSync(tempDir, { recursive: true, force: true })
}
