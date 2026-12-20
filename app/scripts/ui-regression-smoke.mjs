import path from 'node:path'
import process from 'node:process'
import puppeteer from 'puppeteer-core'

const baseUrl = process.env.LEASE_GUARD_URL ?? 'http://127.0.0.1:5173/'
const chromePath =
  process.env.CHROME_PATH ??
  (process.platform === 'darwin'
    ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    : 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe')
const phone = `137${String(Date.now()).slice(-8)}`
const contractFile = path.resolve('demo', 'contract-3500.txt')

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

let failEvidence = false
await page.setRequestInterception(true)
page.on('request', (request) => {
  const pathname = new URL(request.url()).pathname
  if (failEvidence && request.method() === 'GET' && /\/api\/v1\/cases\/[^/]+\/evidence$/.test(pathname)) {
    failEvidence = false
    void request.abort('connectionrefused')
    return
  }
  void request.continue()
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
  await page.type('input[placeholder^="例如：林小姐"]', '回归检查租客')
  await page.type('input[placeholder="至少 8 位"]', 'TenantSmoke!2026')
  await page.type('input[placeholder="两次密码保持一致"]', 'TenantSmoke!2026')
  await page.click('.auth-consent input')
  await clickButton('注册并登录')
  await waitForText('从合同到争议材料')

  const progressCount = await page.$$eval('.case-progress-step', (rows) => rows.length)
  if (progressCount !== 3) throw new Error(`三步进度数量错误：${progressCount}`)

  await clickButton('合同审查')
  await waitForText('每一条风险都能回到原文')
  const input = await page.$('.section-action input[type="file"]')
  if (!input) throw new Error('找不到合同上传入口')
  await input.uploadFile(contractFile)
  await waitForText('确认当前审查结果', 60000)
  await clickButton('确认当前审查结果')
  await waitForText('当前审查结果已确认')

  await clickButton('押金核算')
  await waitForText('把每一项扣款放回合同和证据里')
  const metrics = await page.evaluate(() => {
    const measure = (element) => {
      const style = getComputedStyle(element)
      const box = element.getBoundingClientRect()
      return {
        width: Math.round(box.width),
        height: Math.round(box.height),
        radius: style.borderRadius,
        appearance: style.appearance,
        background: style.backgroundColor,
        border: style.borderTopWidth,
      }
    }
    return {
      rightInputs: [...document.querySelectorAll('.confirm-deposit-panel .field-label input')].map(measure),
      leftInputs: [...document.querySelectorAll('.add-claim-panel .claim-form input')].map(measure),
      selects: [...document.querySelectorAll('.add-claim-panel select')].map(measure),
    }
  })
  if (metrics.rightInputs.length !== 2) throw new Error(`右侧数值框数量错误：${metrics.rightInputs.length}`)
  if (metrics.leftInputs.length !== 2) throw new Error(`左侧输入框数量错误：${metrics.leftInputs.length}`)
  if (metrics.selects.length !== 2) throw new Error(`核算页 select 数量错误：${metrics.selects.length}`)
  for (const control of [...metrics.rightInputs, ...metrics.leftInputs, ...metrics.selects]) {
    if (control.height < 38) throw new Error(`控件高度过矮：${JSON.stringify(control)}`)
    if (parseFloat(control.radius) < 6) throw new Error(`控件圆角缺失：${JSON.stringify(control)}`)
    if (control.width < 90) throw new Error(`控件过窄：${JSON.stringify(control)}`)
  }
  for (const select of metrics.selects) {
    if (select.appearance !== 'none') throw new Error(`select 仍是原生外观：${JSON.stringify(select)}`)
  }
  const leftHeight = metrics.leftInputs[0].height
  for (const control of metrics.rightInputs) {
    if (Math.abs(control.height - leftHeight) > 2) {
      throw new Error(`右侧数值框与左侧输入框高度不一致：${control.height} vs ${leftHeight}`)
    }
  }

  // Simulate a backend outage only for the evidence GET; the page must show
  // an error and a retry button instead of an endless loading message.
  failEvidence = true
  await clickButton('入住存证')
  await waitForText('无法连接服务端', 15000)
  await waitForText('重新读取入住存证', 15000)
  await clickButton('重新读取入住存证', true)
  await waitForText('按物件和材料类型核对缺口', 15000)
  await waitForText('先暂存，再确认归档')

  if (consoleErrors.length) {
    throw new Error(`浏览器控制台出现错误:\n${consoleErrors.join('\n')}`)
  }
  console.log(
    'ui regression smoke passed: 三步进度；核算页右侧输入框与左侧一致（高度/圆角/宽度）；两个 select 非原生外观；存证 API 连接失败时显示错误与重试并能恢复',
  )
} finally {
  await browser.close()
}
