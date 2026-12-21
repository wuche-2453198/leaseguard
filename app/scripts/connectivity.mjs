const origin = 'http://127.0.0.1:5173'

async function get(path) {
  const response = await fetch(origin + path, {
    signal: AbortSignal.timeout(5000),
    redirect: 'error',
  })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response
}

let path = '/'
try {
  const page = await get(path)
  if (!(await page.text()).includes('<title>租安 LeaseGuard</title>')) {
    throw new Error('未找到租安首页')
  }
  console.log('首页可访问')

  path = '/api/health'
  const health = await (await get(path)).json()
  if (health?.status !== 'ok' || health.database !== 'postgresql') {
    throw new Error('API 未返回 PostgreSQL 就绪状态')
  }
  console.log('前端代理、API 和 PostgreSQL 已连通')
} catch (error) {
  console.error(`${origin}${path} 检查失败，${error.cause?.message ?? error.message}`)
  process.exitCode = 1
}
