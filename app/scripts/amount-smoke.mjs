import { readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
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
const phone = `137${String(Date.now()).slice(-8)}`
const contractFile = path.resolve(process.argv[2], 'contract.png')
if (new URL(baseUrl).hostname !== '127.0.0.1' || createHash('sha256').update(readFileSync(contractFile)).digest('hex') !==
    '4a6c91afb854c965697b75662766feed89ee7814823d5bb6bf50b60cdee7c3da') {
  throw new Error('Use the isolated local application and the screened derivative only')
}

const browser = await puppeteer.launch({
  executablePath: chromePath,
  headless: true,
  args: ['--disable-gpu', '--no-sandbox'],
})
const page = await browser.newPage()
await page.setViewport({ width: 1440, height: 1100, deviceScaleFactor: 1 })
const consoleErrors = []
page.on('console', (message) => {
  if (message.type() === 'error' && !message.text().includes('Failed to load resource')) {
    consoleErrors.push(message.text())
  }
})
page.on('pageerror', (error) => consoleErrors.push(error.message))

await page.setRequestInterception(true)
page.on('request', (request) => {
  const url = new URL(request.url())
  if (url.protocol === 'data:' || (url.origin === new URL(baseUrl).origin && !url.pathname.endsWith('/semantic'))) {
    void request.continue()
  } else {
    void request.abort()
  }
})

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
      const target = [...document.querySelectorAll('button')].find((element) => {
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

try {
  await page.goto(baseUrl, { waitUntil: 'domcontentloaded' })
  await waitForText('登录租安')
  await clickButton('注册', true)
  await page.type('input[placeholder="13800138000"]', phone)
  await page.type('input[placeholder^="例如：林小姐"]', '回归检查租客')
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
  await input.uploadFile(contractFile)
  await page.waitForFunction(() => {
    const images = [...document.querySelectorAll('.amount-review img')]
    return images.length === 2 && images.every(img => img.naturalWidth > 0)
  }, {timeout: 60000})
  const cards = await page.$$eval('.amount-review figcaption', nodes => nodes.map(n => n.innerText))
  const alternateShown = await page.$$eval('.amount-review figure p', nodes => nodes.some(n => n.innerText.includes('另有读数')))
  if (!alternateShown) throw new Error('Missing conflicting reading')
  const gated = await page.evaluate(() => ['确认当前审查结果', '保存修正并重新分析'].every(
    label => [...document.querySelectorAll('button')].find(b => b.innerText === label)?.disabled))
  if (!gated || consoleErrors.length) throw new Error('Unexpected review gate or console failure')
  await page.setViewport({ width: 375, height: 812, deviceScaleFactor: 1 })
  const width = await page.evaluate(() => document.documentElement.scrollWidth)
  if (width > 375) throw new Error('Mobile overflow ' + width)
  console.log(JSON.stringify({cards, alternateShown, gated, width}))
} finally {
  await browser.close()
}
