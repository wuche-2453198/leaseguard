import { useEffect, useMemo, useState } from 'react'
import { api, ApiError, setCsrfToken, type AuthPayload, type AuthUser, type ServerCase } from './api'
import { Badge, BrandMark, Button, Modal } from './components/ui'
import { shortDate } from './lib/files'
import type { AppRole, AppView } from './ui-types'
import { AdminAccountsView } from './views/AdminAccountsView'
import { AuthorityView } from './views/AuthorityView'
import { AuthView } from './views/AuthView'
import { CaseListView } from './views/CaseListView'
import { ContractReviewView } from './views/ContractReviewView'
import { DepositView } from './views/DepositView'
import { DisputeView } from './views/DisputeView'
import { EvidenceView } from './views/EvidenceView'
import { HandoffView } from './views/HandoffView'
import { HomeView, type WorkspaceTarget } from './views/HomeView'
import { OverviewView } from './views/OverviewView'
import { RulesView } from './views/RulesView'

const navItems: Record<
  AppRole,
  { id: AppView; label: string; sub: string; color: string }[]
> = {
  tenant: [
    { id: 'overview', label: '案件总览', sub: '进度与下一步', color: 'nav-slate' },
    { id: 'review', label: '合同审查', sub: '风险与修订函', color: 'nav-red' },
    { id: 'evidence', label: '入住存证', sub: '清单与归档', color: 'nav-green' },
    { id: 'deposit', label: '押金核算', sub: '逐项对照', color: 'nav-gold' },
    { id: 'dispute', label: '争议材料', sub: '通道与确认', color: 'nav-blue' },
    { id: 'handoff', label: '人工交接', sub: '排队与意见', color: 'nav-purple' },
    { id: 'authority', label: '授权与数据', sub: '边界与记录', color: 'nav-slate' },
  ],
  counsel: [{ id: 'handoff', label: '顾问工作台', sub: '受权案件与回填', color: 'nav-purple' }],
  operator: [{ id: 'rules', label: '规则运营', sub: '回归与灰度', color: 'nav-slate' }],
  admin: [
    { id: 'accounts', label: '账号发放', sub: '工作人员账号', color: 'nav-purple' },
    { id: 'rules', label: '规则发布', sub: '回归与审批', color: 'nav-slate' },
    { id: 'authority', label: '审计与边界', sub: '记录与导出', color: 'nav-blue' },
  ],
}

const LAST_CASE_KEY = 'leaseguard.lastCaseId'
const LAST_VIEW_KEY = 'leaseguard.lastView'

type PublicRoute = 'home' | 'login' | 'register' | 'app'

function readPublicRoute(pathname: string): PublicRoute {
  const path = pathname.replace(/\/+$/, '') || '/'
  if (path === '/' || path === '/home') return 'home'
  if (path === '/register') return 'register'
  if (path === '/login' || path === '/auth') return 'login'
  return 'app'
}

function validView(role: AppRole, value: string | null | undefined): AppView | null {
  if (!value) return null
  return navItems[role].some((item) => item.id === value) ? (value as AppView) : null
}

function readRoute(role: AppRole): { caseId: string | null; view: AppView | null; caseList: boolean } {
  const parts = window.location.pathname.split('/').filter(Boolean).map((part) => decodeURIComponent(part))
  if (parts[0] === 'cases' && !parts[1]) {
    return { caseId: null, view: null, caseList: true }
  }
  if (parts[0] === 'cases' && parts[1]) {
    return { caseId: parts[1], view: validView(role, parts[2]), caseList: false }
  }
  if (parts[0] === role && parts[1]) {
    return { caseId: null, view: validView(role, parts[1]), caseList: false }
  }
  return { caseId: null, view: null, caseList: false }
}

function buildPath(role: AppRole, view: AppView, caseId: string | null): string {
  if ((role === 'tenant' || role === 'counsel') && caseId) {
    return `/cases/${encodeURIComponent(caseId)}/${view}`
  }
  return `/${role}/${view}`
}

function readStored(key: string): string | null {
  try {
    return window.localStorage.getItem(key)
  } catch {
    return null
  }
}

function writeStored(key: string, value: string | null) {
  try {
    if (value === null) window.localStorage.removeItem(key)
    else window.localStorage.setItem(key, value)
  } catch {
    // Private browsing or disabled storage: routing still works via the URL.
  }
}

function suggestCaseTitle(cases: ServerCase[]): string {
  const titles = new Set(cases.map((item) => item.title))
  if (cases.length === 0) return '我的租赁案件'
  for (let index = cases.length + 1; index < cases.length + 200; index += 1) {
    const candidate = `租赁案件 ${index}`
    if (!titles.has(candidate)) return candidate
  }
  return `租赁案件 ${Date.now().toString().slice(-4)}`
}

export function App() {
  const [auth, setAuth] = useState<AuthPayload | null | undefined>(undefined)
  const [route, setRoute] = useState<PublicRoute>(() => readPublicRoute(window.location.pathname))

  useEffect(() => {
    const onPop = () => setRoute(readPublicRoute(window.location.pathname))
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])

  useEffect(() => {
    void api
      .me()
      .then((payload) => {
        if (payload.authenticated) {
          setCsrfToken(payload.csrf_token)
          setAuth(payload)
        } else {
          setAuth(null)
        }
      })
      .catch(() => setAuth(null))
  }, [])

  const authenticated = (payload: AuthPayload) => {
    setCsrfToken(payload.csrf_token)
    setAuth(payload)
    if (route === 'login' || route === 'register') setRoute('app')
  }

  const go = (path: string) => {
    if (window.location.pathname !== path) window.history.pushState({}, '', path)
    setRoute(readPublicRoute(path))
    window.scrollTo({ top: 0, behavior: 'auto' })
  }

  const replaceRoute = (path: string) => {
    if (window.location.pathname !== path) window.history.replaceState({}, '', path)
    setRoute(readPublicRoute(path))
  }

  const handleLoggedOut = () => {
    setAuth(null)
    go('/')
  }

  const enterWorkspace = (target: WorkspaceTarget = 'default') => {
    const role = auth?.user.role
    if (target === 'cases' && (role === 'tenant' || role === 'counsel')) {
      go('/cases')
      return
    }
    if (target === 'authority' && (role === 'tenant' || role === 'admin')) {
      go(`/${role}/authority`)
      return
    }
    go('/workspace')
  }

  useEffect(() => {
    if (route === 'home') return
    if (route === 'register') document.title = '注册 · 租安 LeaseGuard'
    else if (route === 'login' || !auth) document.title = '登录 · 租安 LeaseGuard'
  }, [auth, route])

  if (auth === undefined) {
    return (
      <div className="auth-loading">
        <BrandMark size={48} />
        <p>正在检查登录会话…</p>
      </div>
    )
  }

  if (route === 'home') {
    return (
      <HomeView
        authenticatedUser={auth ? auth.user : null}
        onNavigateAuth={(tab) => go(tab === 'register' ? '/register' : '/login')}
        onEnterWorkspace={enterWorkspace}
      />
    )
  }

  if (!auth) {
    return (
      <AuthView
        onAuthenticated={authenticated}
        initialTab={route === 'register' ? 'register' : 'login'}
        onTabChange={(next) => replaceRoute(next === 'register' ? '/register' : '/login')}
        onBackHome={() => go('/')}
      />
    )
  }

  return <Workspace user={auth.user} onLoggedOut={handleLoggedOut} />
}

function Workspace({
  user,
  onLoggedOut,
}: {
  user: AuthUser
  onLoggedOut: () => void
}) {
  const initialRoute = readRoute(user.role)
  const caseListRole = user.role === 'tenant' || user.role === 'counsel' ? user.role : null
  const [caseListMode, setCaseListMode] = useState(caseListRole !== null && initialRoute.caseList)
  const [view, setView] = useState<AppView>(() => {
    if (initialRoute.view) return initialRoute.view
    if (user.role === 'tenant') {
      const stored = validView(user.role, readStored(LAST_VIEW_KEY))
      if (stored) return stored
    }
    return navItems[user.role][0].id
  })
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [ready, setReady] = useState(false)
  const [caseId, setCaseId] = useState<string | null>(initialRoute.caseId)
  const [caseTitle, setCaseTitle] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [createTitle, setCreateTitle] = useState('')
  const [createAddress, setCreateAddress] = useState('')
  const [createLeaseTerm, setCreateLeaseTerm] = useState('')
  const [createError, setCreateError] = useState('')
  const [caseList, setCaseList] = useState<ServerCase[]>([])
  const [caseBusy, setCaseBusy] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState<ServerCase | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [renameOpen, setRenameOpen] = useState(false)
  const [renameTitle, setRenameTitle] = useState('')
  const [renameBusy, setRenameBusy] = useState(false)
  const [renameError, setRenameError] = useState('')
  const [bootError, setBootError] = useState('')
  const role = user.role
  const items = navItems[role]
  const currentItem = useMemo(() => items.find((item) => item.id === view) ?? items[0], [items, view])
  const currentCase = useMemo(
    () => caseList.find((item) => item.id === caseId) ?? null,
    [caseId, caseList],
  )

  useEffect(() => {
    let active = true
    const boot = async () => {
      try {
        if (role === 'tenant' || role === 'counsel') {
          const cases = await api.listCases()
          if (!active) return
          setCaseList(cases)
          const route = readRoute(role)
          const storedCase = role === 'tenant' ? readStored(LAST_CASE_KEY) : null
          const chosen =
            cases.find((item) => item.id === route.caseId) ??
            cases.find((item) => item.id === storedCase) ??
            cases[0] ??
            null
          if (chosen) {
            setCaseId(chosen.id)
            setCaseTitle(chosen.title)
            writeStored(LAST_CASE_KEY, chosen.id)
          } else {
            setCaseId(null)
            setCaseTitle('')
            writeStored(LAST_CASE_KEY, null)
          }
          if (route.view) setView(route.view)
        }
        if (active) setReady(true)
      } catch (reason) {
        if (active) {
          setBootError(reason instanceof ApiError ? reason.message : '无法从服务端加载工作区')
          setReady(true)
        }
      }
    }
    void boot()
    return () => {
      active = false
    }
  }, [role, user.id])

  useEffect(() => {
    if (!ready) return
    if (caseListRole && caseListMode) {
      if (window.location.pathname !== '/cases') window.history.replaceState({}, '', '/cases')
      return
    }
    const path = buildPath(role, view, role === 'tenant' || role === 'counsel' ? caseId : null)
    if (window.location.pathname !== path) window.history.replaceState({}, '', path)
    if (role === 'tenant') writeStored(LAST_VIEW_KEY, view)
  }, [ready, role, view, caseId, caseListMode, caseListRole])

  useEffect(() => {
    if (caseListRole && caseListMode) {
      document.title = '案件列表 · 租安 LeaseGuard'
      return
    }
    const current = items.find((item) => item.id === view) ?? items[0]
    document.title =
      role === 'tenant' || role === 'counsel'
        ? `${current?.label ?? '租安'} · ${caseTitle || '案件'} · 租安 LeaseGuard`
        : `${current?.label ?? '租安'} · 租安 LeaseGuard`
  }, [role, view, caseTitle, items, caseListMode, caseListRole])

  useEffect(() => {
    const onPop = () => {
      const route = readRoute(role)
      setCaseListMode(caseListRole !== null && route.caseList)
      setView(route.view ?? items[0].id)
      if (route.caseId) {
        const found = caseList.find((item) => item.id === route.caseId)
        if (found) {
          setCaseId(found.id)
          setCaseTitle(found.title)
        }
      }
      setMobileNavOpen(false)
    }
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [role, items, caseList, caseListRole])

  const go = (nextView: AppView, nextCaseId: string | null) => {
    const path = buildPath(role, nextView, role === 'tenant' || role === 'counsel' ? nextCaseId : null)
    if (window.location.pathname !== path) window.history.pushState({}, '', path)
  }

  const navigate = (nextView: AppView) => {
    setCaseListMode(false)
    setView(nextView)
    go(nextView, caseId)
    setMobileNavOpen(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const selectCase = (item: ServerCase) => {
    setCaseListMode(false)
    setCaseId(item.id)
    setCaseTitle(item.title)
    setBootError('')
    setView(items[0].id)
    writeStored(LAST_CASE_KEY, item.id)
    go(items[0].id, item.id)
    setMobileNavOpen(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const openCaseList = () => {
    setCaseListMode(true)
    setMobileNavOpen(false)
    if (window.location.pathname !== '/cases') window.history.pushState({}, '', '/cases')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const openCreateCase = () => {
    setCreateTitle(suggestCaseTitle(caseList))
    setCreateAddress('')
    setCreateLeaseTerm('')
    setCreateError('')
    setCreateOpen(true)
  }

  const confirmCreateCase = () => {
    if (caseBusy) return
    const title = createTitle.trim()
    if (title.length < 2) {
      setCreateError('案件名称至少需要 2 个字符')
      return
    }
    if (title.length > 160) {
      setCreateError('案件名称不能超过 160 个字符')
      return
    }
    if (caseList.some((item) => item.title === title)) {
      setCreateError('已有同名案件，请换一个名称以便区分')
      return
    }
    setCaseBusy(true)
    setCreateError('')
    setBootError('')
    void api
      .createCase(title, {
        schemaVersion: 2,
        address: createAddress.trim(),
        lease_term: createLeaseTerm.trim(),
      })
      .then((created) => {
        setCaseList((rows) => [...rows, created])
        setCaseListMode(false)
        setCaseId(created.id)
        setCaseTitle(created.title)
        setView(items[0].id)
        writeStored(LAST_CASE_KEY, created.id)
        go(items[0].id, created.id)
        setCreateOpen(false)
        setMobileNavOpen(false)
        window.scrollTo({ top: 0, behavior: 'smooth' })
      })
      .catch((reason) => {
        setCreateError(reason instanceof ApiError ? reason.message : '创建案件失败')
      })
      .finally(() => setCaseBusy(false))
  }

  const openRenameCase = () => {
    if (!currentCase) return
    setRenameTitle(currentCase.title)
    setRenameError('')
    setRenameOpen(true)
  }

  const confirmRenameCase = () => {
    if (!currentCase || renameBusy) return
    const title = renameTitle.trim()
    if (title.length < 2) {
      setRenameError('案件名称至少需要 2 个字符')
      return
    }
    if (title.length > 160) {
      setRenameError('案件名称不能超过 160 个字符')
      return
    }
    if (title === currentCase.title) {
      setRenameOpen(false)
      return
    }
    setRenameBusy(true)
    setRenameError('')
    void api
      .updateCase(currentCase.id, {
        title,
        state: currentCase.state,
        revision: currentCase.revision,
      })
      .then((updated) => {
        setCaseList((rows) => rows.map((row) => (row.id === updated.id ? { ...row, ...updated } : row)))
        if (caseId === updated.id) setCaseTitle(updated.title)
        setRenameOpen(false)
        setRenameTitle('')
      })
      .catch((reason) => {
        setRenameError(reason instanceof ApiError ? reason.message : '案件改名失败')
      })
      .finally(() => setRenameBusy(false))
  }

  const confirmDeleteCase = () => {
    if (!deleteTarget || deleting) return
    const target = deleteTarget
    setDeleting(true)
    setBootError('')
    void api
      .deleteCase(target.id)
      .then(() => {
        const remaining = caseList.filter((item) => item.id !== target.id)
        setCaseList(remaining)
        setDeleteTarget(null)
        if (caseId === target.id) {
          const next = remaining[0] ?? null
          setCaseId(next?.id ?? null)
          setCaseTitle(next?.title ?? '')
          writeStored(LAST_CASE_KEY, next?.id ?? null)
          if (caseListRole && caseListMode) {
            // Keep the case list open; the deleted row disappears in place.
          } else {
            setView(items[0].id)
            go(items[0].id, next?.id ?? null)
            window.scrollTo({ top: 0, behavior: 'smooth' })
          }
        }
      })
      .catch((reason) => {
        setBootError(reason instanceof ApiError ? reason.message : '删除案件失败')
      })
      .finally(() => setDeleting(false))
  }

  const logout = () => {
    void api
      .logout()
      .catch(() => undefined)
      .finally(() => {
        setCsrfToken('')
        writeStored(LAST_CASE_KEY, null)
        writeStored(LAST_VIEW_KEY, null)
        onLoggedOut()
      })
  }

  const renderView = () => {
    if (caseListRole && caseListMode) {
      return (
        <CaseListView
          cases={caseList}
          currentCaseId={caseId}
          role={caseListRole}
          busy={caseBusy}
          onCreate={openCreateCase}
          onSelect={selectCase}
        />
      )
    }
    if (role === 'tenant' && !caseId) {
      return (
        <div className="empty-state panel">
          <Badge tone="neutral">暂无案件</Badge>
          <strong>还没有租赁案件</strong>
          <p>新建案件后，可以整理合同、入住存证、押金核算和争议材料。</p>
          <Button disabled={caseBusy} onClick={openCreateCase}>{caseBusy ? '正在创建…' : '新建案件'}</Button>
        </div>
      )
    }
    if (role === 'counsel' && !caseId) {
      return (
        <div className="empty-state panel">
          <img className="empty-photo" src="/media/advisor-handover.jpg" alt="交接钥匙的装饰示意图" />
          <Badge tone="medium">尚无获授权案件</Badge>
          <strong>当前账号还没有进入工作台的案件</strong>
          <p>租客或管理员将具体案件授权给该顾问后，交接任务才会显示。</p>
        </div>
      )
    }
    switch (view) {
      case 'overview':
        return <OverviewView key={caseId} caseId={caseId!} onNavigate={navigate} />
      case 'review':
        return <ContractReviewView key={caseId} caseId={caseId!} caseTitle={currentCase?.title ?? caseTitle} caseDemo={Boolean(currentCase?.state?.demo) || (currentCase?.title ?? caseTitle).includes('示例')} onNavigate={navigate}
          onDemoCreated={created => {
            setCaseList(rows => [created, ...rows])
            setCaseId(created.id)
            setCaseTitle(created.title)
            writeStored(LAST_CASE_KEY, created.id)
            go('review', created.id)
            window.scrollTo({ top: 0 })
          }} />
      case 'evidence':
        return <EvidenceView key={caseId} caseId={caseId!} />
      case 'deposit':
        return <DepositView key={caseId} caseId={caseId!} onNavigate={navigate} />
      case 'dispute':
        return <DisputeView key={caseId} caseId={caseId!} onNavigate={navigate} />
      case 'handoff':
        return <HandoffView key={caseId} caseId={caseId} role={role} />
      case 'authority':
        return <AuthorityView key={caseId} caseId={caseId} user={user} onLoggedOut={onLoggedOut} />
      case 'rules':
        return <RulesView role={role} />
      case 'accounts':
        return <AdminAccountsView />
      default:
        return <OverviewView caseId={caseId!} onNavigate={navigate} />
    }
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNavOpen ? 'mobile-open' : ''}`}>
        <button className="brand" onClick={() => navigate(items[0].id)}>
          <BrandMark size={40} />
          <span><strong>租安</strong><small>LeaseGuard</small></span>
        </button>
        <div className="case-chip">
          <div className="case-chip-head">
            <span>{role === 'tenant' || role === 'counsel' ? '当前案件' : '工作空间'}</span>
            {role === 'tenant' && caseId && (
              <button type="button" className="case-chip-action" onClick={openRenameCase}>改名</button>
            )}
          </div>
          <strong>
            {role === 'tenant' || role === 'counsel'
              ? caseId
                ? caseTitle
                : role === 'tenant'
                  ? '暂无案件'
                  : '尚无获授权案件'
              : 'LeaseGuard 后台'}
          </strong>
          {currentCase && typeof currentCase.state?.address === 'string' && currentCase.state.address && (
            <small className="case-chip-address" title={currentCase.state.address}>{currentCase.state.address}</small>
          )}
          <small>{user.display_name} · {user.role_label}</small>
        </div>
        {(role === 'tenant' || role === 'counsel') && (
          <div className="case-history">
            <div className="case-history-head">
              <span className="nav-group-label">案件记录</span>
              {caseListRole && (
                <button
                  type="button"
                  className={`case-history-all ${caseListMode ? 'is-active' : ''}`}
                  onClick={openCaseList}
                >
                  全部案件
                </button>
              )}
            </div>
            {caseList.length === 0 ? (
              <p className="case-history-empty">还没有案件记录。</p>
            ) : (
              <div className="case-history-list" aria-label="案件记录">
                {caseList.map((item) => (
                  <div
                    key={item.id}
                    className={`case-history-item ${caseId === item.id ? 'active' : ''}`}
                  >
                    <button
                      type="button"
                      className="case-history-select"
                      onClick={() => selectCase(item)}
                      title={`${item.title}${typeof item.state?.address === 'string' && item.state.address ? ` · ${item.state.address}` : ''} · 更新于 ${shortDate(item.updated_at)}`}
                    >
                      <span className="case-history-dot" aria-hidden="true" />
                      <span>
                        <strong>{item.title}</strong>
                        <small>更新于 {shortDate(item.updated_at)}</small>
                      </span>
                    </button>
                    {role === 'tenant' && (
                      <button
                        type="button"
                        className="case-history-delete"
                        aria-label={`删除案件 ${item.title}`}
                        disabled={deleting && deleteTarget?.id === item.id}
                        onClick={() => setDeleteTarget(item)}
                      >
                        删除
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
            {role === 'tenant' && (
              <button type="button" className="case-history-new" disabled={caseBusy} onClick={openCreateCase}>
                {caseBusy ? '正在创建…' : '＋ 新建案件'}
              </button>
            )}
          </div>
        )}
        <nav className="side-nav" aria-label="主导航">
          <span className="nav-group-label">{role === 'tenant' ? '案件线路' : '工作台'}</span>
          {items.map((item) => (
            <button key={item.id} className={`nav-item ${item.color} ${view === item.id ? 'active' : ''}`} onClick={() => navigate(item.id)}>
              <span className="nav-line" />
              <span><strong>{item.label}</strong>{role !== 'tenant' && <small>{item.sub}</small>}</span>
            </button>
          ))}
        </nav>
        {role !== 'tenant' && (
          <div className="sidebar-bottom">
            <div className="rule-chip">
              <span className="rule-chip-dot" />
              <div><small>业务状态</small><strong>服务端记录</strong></div>
              <span>统一身份认证</span>
            </div>
            <button className="reset-button" onClick={logout}>退出当前账号</button>
          </div>
        )}
      </aside>

      <div className="app-main">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu" aria-label="打开导航" onClick={() => setMobileNavOpen((open) => !open)}><span /><span /><span /></button>
            {role !== 'tenant' && (
              <div className="breadcrumb"><span>租安工作台</span><i>/</i><strong>{currentItem?.label}</strong></div>
            )}
          </div>
          <div className="topbar-right">
            {role !== 'tenant' && <span className="save-badge save-saved"><i />服务端业务状态</span>}
            <div className="user-menu">
              <span className="user-avatar">{user.display_name.slice(0, 1)}</span>
              <div><strong>{user.display_name}</strong><small>{user.role_label}</small></div>
              <button onClick={logout}>退出</button>
            </div>
          </div>
        </header>
        {bootError && <div className="global-error">{bootError}<button onClick={() => setBootError('')}>关闭</button></div>}
        <main className="content">{!ready ? <div className="content-loading">正在从服务端加载…</div> : renderView()}</main>
        {items.some((item) => item.id === 'authority') && (
          <footer className="app-footer">
            <Button variant="ghost" onClick={() => navigate('authority')}>查看授权边界</Button>
          </footer>
        )}
      </div>
      <Modal
        open={createOpen}
        onClose={() => {
          if (!caseBusy) setCreateOpen(false)
        }}
        title="新建案件"
        footer={
          <>
            <Button variant="ghost" disabled={caseBusy} onClick={() => setCreateOpen(false)}>取消</Button>
            <Button disabled={caseBusy || createTitle.trim().length < 2} onClick={confirmCreateCase}>
              {caseBusy ? '正在创建…' : '创建案件'}
            </Button>
          </>
        }
      >
        <div className="create-case-form">
          <label className="case-rename-field">
            案件名称（必填）
            <input
              autoFocus
              value={createTitle}
              maxLength={160}
              onChange={(event) => {
                setCreateTitle(event.target.value)
                setCreateError('')
              }}
              onKeyDown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault()
                  confirmCreateCase()
                }
              }}
            />
          </label>
          <label className="case-rename-field">
            房屋地址（选填，用于争议材料）
            <input
              value={createAddress}
              maxLength={200}
              placeholder="例如：上海市浦东新区张江路 100 弄 2 号 301 室"
              onChange={(event) => setCreateAddress(event.target.value)}
            />
          </label>
          <label className="case-rename-field">
            租赁期限（选填）
            <input
              value={createLeaseTerm}
              maxLength={80}
              placeholder="例如：2026 年 1 月至 2026 年 12 月"
              onChange={(event) => setCreateLeaseTerm(event.target.value)}
            />
          </label>
          <p className="modal-paragraph small">之后仍可在侧边栏“改名”，地址和租期可在争议材料中补充修改。</p>
          {createError && <div className="form-error">{createError}</div>}
        </div>
      </Modal>
      <Modal
        open={renameOpen}
        onClose={() => {
          if (!renameBusy) setRenameOpen(false)
        }}
        title="案件改名"
        footer={
          <>
            <Button variant="ghost" disabled={renameBusy} onClick={() => setRenameOpen(false)}>取消</Button>
            <Button
              disabled={
                renameBusy ||
                renameTitle.trim().length < 2 ||
                renameTitle.trim().length > 160 ||
                renameTitle.trim() === currentCase?.title
              }
              onClick={confirmRenameCase}
            >
              {renameBusy ? '正在保存…' : '保存名称'}
            </Button>
          </>
        }
      >
        <label className="case-rename-field">
          案件名称
          <input
            autoFocus
            value={renameTitle}
            maxLength={160}
            onChange={(event) => {
              setRenameTitle(event.target.value)
              setRenameError('')
            }}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault()
                confirmRenameCase()
              }
            }}
          />
        </label>
        {renameError && <div className="form-error">{renameError}</div>}
      </Modal>
      <Modal
        open={deleteTarget !== null}
        onClose={() => {
          if (!deleting) setDeleteTarget(null)
        }}
        title="确认删除案件"
        footer={
          <>
            <Button variant="ghost" disabled={deleting} onClick={() => setDeleteTarget(null)}>取消</Button>
            <Button variant="danger" disabled={deleting} onClick={confirmDeleteCase}>{deleting ? '正在删除…' : '确认删除'}</Button>
          </>
        }
      >
        <div className="confirmation-summary">
          <strong>将删除“{deleteTarget?.title}”</strong>
          <span>案件中的合同、存证、核算、争议材料、人工交接和授权记录都会一并删除，无法恢复。</span>
        </div>
      </Modal>
      {mobileNavOpen && <button className="mobile-scrim" aria-label="关闭导航" onClick={() => setMobileNavOpen(false)} />}
    </div>
  )
}
