import { spawn, spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import path from 'node:path'
import process from 'node:process'
import { fileURLToPath } from 'node:url'

const appDir = path.dirname(fileURLToPath(import.meta.url))
const isWindows = process.platform === 'win32'
const powershell = isWindows ? 'powershell.exe' : 'pwsh'
const python = path.join(
  appDir,
  'backend',
  '.venv',
  isWindows ? 'Scripts' : 'bin',
  isWindows ? 'python.exe' : 'python',
)
const viteBin = path.join(appDir, 'node_modules', 'vite', 'bin', 'vite.js')
const healthUrl = 'http://127.0.0.1:8000/api/health'
const webUrl = 'http://127.0.0.1:5173/'
const children = new Set()
let stopping = false

function fail(message) {
  console.error(message)
  process.exit(1)
}

function runCommand(command, args, label) {
  const result = spawnSync(command, args, {
    cwd: appDir,
    stdio: 'inherit',
    windowsHide: true,
  })
  if (result.error) fail(`${label}：${result.error.message}`)
  if (result.status !== 0) fail(`${label}失败，退出码 ${result.status ?? '未知'}。`)
}

function terminate(child) {
  if (!child || child.exitCode !== null) return
  if (isWindows) {
    spawnSync('taskkill', ['/pid', String(child.pid), '/T', '/F'], {
      stdio: 'ignore',
      windowsHide: true,
    })
    return
  }
  child.kill('SIGTERM')
}

function stopAll(code) {
  if (stopping) return
  stopping = true
  for (const child of children) terminate(child)
  process.exit(code)
}

function startChild(label, command, args) {
  const child = spawn(command, args, {
    cwd: appDir,
    env: process.env,
    stdio: 'inherit',
    windowsHide: true,
  })
  children.add(child)
  child.on('error', (error) => {
    if (stopping) return
    console.error(`${label}无法启动：${error.message}`)
    stopAll(1)
  })
  child.on('exit', (code, signal) => {
    if (stopping) return
    console.error(`${label}已退出，退出码 ${code ?? signal ?? '未知'}。`)
    stopAll(code && code !== 0 ? code : 1)
  })
  return child
}

async function waitForUrl(url, child, attempts = 40) {
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    if (child.exitCode !== null) return false
    try {
      const response = await fetch(url)
      if (response.ok) return true
    } catch {
      // The process may still be binding its port.
    }
    await new Promise((resolve) => setTimeout(resolve, 500))
  }
  return false
}

if (!existsSync(python)) {
  fail('找不到后端虚拟环境。请先在 app 目录创建 backend\\.venv 并安装依赖。')
}
if (!existsSync(viteBin)) {
  fail('找不到前端依赖。请先在 app 目录运行 npm install。')
}

process.on('SIGINT', () => {
  console.log('\n正在停止 API、Worker 和前端…')
  stopAll(0)
})
process.on('SIGTERM', () => stopAll(0))

console.log('正在检查 PostgreSQL…')
runCommand(
  powershell,
  ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'scripts/db.ps1', 'start'],
  'PostgreSQL 启动',
)

console.log('正在应用数据库迁移…')
runCommand(
  powershell,
  ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'scripts/db.ps1', 'migrate'],
  '数据库迁移',
)

console.log('正在启动 FastAPI…')
const api = startChild('API ', python, [
  '-m',
  'uvicorn',
  'backend.main:app',
  '--host',
  '127.0.0.1',
  '--port',
  '8000',
])

if (!(await waitForUrl(healthUrl, api))) {
  console.error('API 在 20 秒内没有就绪。')
  stopAll(1)
}

console.log('正在启动后台任务 Worker…')
startChild('Worker', python, ['-m', 'backend.cli', 'worker'])

console.log('正在启动 Vite 前端…')
const web = startChild('前端', process.execPath, [viteBin])

if (!(await waitForUrl(webUrl, web))) {
  console.error('前端在 20 秒内没有就绪。')
  stopAll(1)
}

console.log('')
console.log('LeaseGuard 已启动')
console.log('网页：http://127.0.0.1:5173/')
console.log('API：http://127.0.0.1:8000')
console.log('接口文档：http://127.0.0.1:8000/docs')
console.log('按 Ctrl+C 停止 API、Worker 和前端。PostgreSQL 会继续运行，可用 npm run db:stop 停止。')
