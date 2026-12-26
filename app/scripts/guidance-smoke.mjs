import path from 'node:path'
import process from 'node:process'
import { mkdir } from 'node:fs/promises'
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
const contractFile = path.resolve('demo', '演示上传文件/01_合同审查/Agent双押金合同-6200与6500元.txt')
const shotsDir = process.env.GUIDANCE_SHOTS_DIR
if (shotsDir) await mkdir(shotsDir, { recursive: true })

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

async function shot(name) {
  if (shotsDir) await page.screenshot({ path: path.join(shotsDir, name) })
}

async function fillGoal(text) {
  await page.click('#review-guidance-goal')
  await page.$eval('#review-guidance-goal', (input) => {
    input.focus()
    input.select()
  })
  await page.keyboard.press('Backspace')
  await page.type('#review-guidance-goal', text)
}

try {
  await page.goto(baseUrl, { waitUntil: 'domcontentloaded' })
  await waitForText('登录租安')
  await clickButton('注册', true)
  await page.type('input[placeholder="13800138000"]', phone)
  await page.type('input[placeholder^="例如：林小姐"]', '下一步建议回归租客')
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
  await waitForText('辅助核对 · 按需展开', 60000)
  await shot('01-assistant-collapsed.png')
  await clickButton('展开下一步建议', true)
  await page.waitForSelector('.guidance-panel')
  await shot('02-guidance-form.png')
  if (!(await page.$('.guidance-panel .guidance-form'))) throw new Error('默认没有显示下一步建议表单')

  // 本地规则：不勾选同意，不发送给模型服务。
  await fillGoal('先核对押金是否实际支付')
  await clickButton('生成下一步建议', true)
  await waitForText('原文有 2 个不同押金金额')
  await waitForText('你手上有注明实收押金的收据吗？')
  const localText = await page.$eval('.guidance-panel', (element) => element.innerText)
  if (!localText.includes('本地规则') || localText.includes('同济')) {
    throw new Error('本地下一步建议的来源标签或文案不正确')
  }
  await shot('03-guidance-asking.png')
  await clickButton('能提供', true)
  await waitForText('已记录可提供（待归档）')
  await waitForText('请对照实际付款记录核实金额')
  if (await page.$('.guidance-ask')) throw new Error('回答“能提供”后不应再显示第二问')
  await shot('04-guidance-available.png')

  // 选押金会让旧建议过期；切回下一步建议应只显示过期提示与重新生成表单。
  await clickButton('展开押金核对', true)
  await page.waitForSelector('.agent-options')
  await clickButton('选择 ¥6,500', true)
  await waitForText('已记录押金选择')
  await clickButton('展开下一步建议', true)
  await waitForText('旧建议不再适用')
  await waitForText('建议已过期')
  if (await page.$('.guidance-ask')) throw new Error('过期的建议不应继续显示回答按钮')
  await shot('05-guidance-outdated.png')

  // 过期后可重新生成；已选押金后，“自然损耗责任”仍应由本地规则生成追问。
  await fillGoal('先解释自然损耗责任')
  await clickButton('生成下一步建议', true)
  await waitForText('能找到写明自然损耗由谁承担的完整条款吗？')
  const regenerated = await page.$eval('.guidance-panel', (element) => element.innerText)
  if (!regenerated.includes('本地规则') || regenerated.includes('已过期')) {
    throw new Error('过期后重新生成下一步建议失败')
  }

  // 新案件验证可选模型建议：勾选后才尝试 provider；当前环境无密钥，应回退本地并明确标识。
  await clickButton('新建案件')
  await waitForText('最近的处理结果')
  await clickButton('合同审查')
  await waitForText('从合同照片或 PDF 开始')
  const secondInput = await page.$('.content input[type="file"]')
  if (!secondInput) throw new Error('新案件找不到合同上传入口')
  await secondInput.uploadFile(contractFile)
  await waitForText('辅助核对 · 按需展开', 60000)
  await clickButton('展开下一步建议', true)
  await page.waitForSelector('.guidance-panel .guidance-form')
  await fillGoal('先核对押金付款记录')
  await page.click('.guidance-form .confirm-check input')
  await clickButton('生成下一步建议', true)
  await waitForText('已回退本地')
  await waitForText('你手上有注明实收押金的收据吗？')
  const fallbackText = await page.$eval('.guidance-panel', (element) => element.innerText)
  if (fallbackText.includes('同济')) throw new Error('模型回退文案不应出现供应商名称')
  await shot('06-guidance-fallback.png')

  if (consoleErrors.length) {
    throw new Error(`浏览器控制台出现错误:\n${consoleErrors.join('\n')}`)
  }
  console.log(
    'guidance smoke passed: 展开下一步建议 → 本地规则追问 → 能提供记录 → 选押金后旧建议过期 → 重新生成自然损耗追问 → 新案件勾选模型同意后无密钥回退',
  )
} finally {
  await browser.close()
}
