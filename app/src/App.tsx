import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ApiError, setCsrfToken, type AuthPayload, type AuthUser, type ServerCase } from './api'
import { Badge, Button } from './components/ui'
import { CaseProgress } from './components/CaseProgress'
import type { AppRole, AppView } from './ui-types'
import { AdminAccountsView } from './views/AdminAccountsView'
import { AdvisorWorkbenchView } from './views/AdvisorWorkbenchView'
import { AuthorityView } from './views/AuthorityView'
import { AuthView } from './views/AuthView'
import { ContractReviewView } from './views/ContractReviewView'
import { DepositView } from './views/DepositView'
import { DisputeView } from './views/DisputeView'
import { EntryView } from './views/EntryView'
import { EvidenceView } from './views/EvidenceView'
import { HandoffView } from './views/HandoffView'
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

const ENTRY_KEY = 'lg-entry-seen'
const caseBootPromises = new Map<string, Promise<ServerCase[]>>()

// 首次进入先展示介绍页；同一浏览器会话内不再重复（刷新/退出登录都直接到登录或工作台）。
function entrySeen() {
  try {
    return sessionStorage.getItem(ENTRY_KEY) === '1'
  } catch {
    return false
  }
}

function bootstrapTenantCases(userId: string) {
  const existing = caseBootPromises.get(userId)
  if (existing) return existing
  const pending = (async () => {
    const cases = await api.listCases()
    if (cases[0]) return cases
    const created = await api.createCase('我的租赁案件', { schemaVersion: 2 })
    return [created]
  })()
  caseBootPromises.set(userId, pending)
  void pending
    .finally(() => {
      if (caseBootPromises.get(userId) === pending) caseBootPromises.delete(userId)
    })
    .catch(() => undefined)
  return pending
}

export function App() {
  const [auth, setAuth] = useState<AuthPayload | null | undefined>(undefined)
  const [phase, setPhase] = useState<'entry' | 'leaving' | 'ready'>(() => (entrySeen() ? 'ready' : 'entry'))
  const [curtain, setCurtain] = useState<'' | 'on' | 'out'>('')
  const timers = useRef<number[]>([])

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

  useEffect(() => () => timers.current.forEach((timer) => window.clearTimeout(timer)), [])

  const authenticated = (payload: AuthPayload) => {
    setCsrfToken(payload.csrf_token)
    setAuth(payload)
  }

  const remember = (ms: number, work: () => void) => {
    timers.current.push(window.setTimeout(work, ms))
  }

  const enter = () => {
    if (phase !== 'entry') return
    setPhase('leaving')
    setCurtain('on')
    remember(560, () => {
      try {
        sessionStorage.setItem(ENTRY_KEY, '1')
      } catch {
        /* 会话存储不可用时仍允许进入 */
      }
      setPhase('ready')
      window.scrollTo(0, 0)
    })
    remember(1000, () => setCurtain('out'))
    remember(1600, () => setCurtain(''))
  }

  const replay = () => {
    timers.current.forEach((timer) => window.clearTimeout(timer))
    timers.current = []
    setCurtain('')
    setPhase('entry')
    window.scrollTo(0, 0)
  }

  const curtainEl = (
    <div className={`entry-curtain ${curtain}`} data-testid="entry-curtain" aria-hidden="true">
      <div className="entry-curtain-inner">
        <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
        <strong>租安 LeaseGuard</strong>
        <div className="entry-bar"><i /></div>
        <small>正在进入案件工作台…</small>
      </div>
    </div>
  )

  if (phase === 'entry' || phase === 'leaving') {
    return (
      <>
        <EntryView onEnter={enter} />
        {curtainEl}
      </>
    )
  }

  if (auth === undefined) {
    return (
      <>
        <div className="auth-loading">
          <span className="brand-mark"><i /><i /><i /><i /></span>
          <p>正在检查登录会话…</p>
        </div>
        {curtainEl}
      </>
    )
  }

  return (
    <>
      {auth ? (
        <Workspace user={auth.user} onLoggedOut={() => setAuth(null)} onReplayEntry={replay} />
      ) : (
        <AuthView onAuthenticated={authenticated} />
      )}
      {curtainEl}
    </>
  )
}

function Workspace({
  user,
  onLoggedOut,
  onReplayEntry,
}: {
  user: AuthUser
  onLoggedOut: () => void
  onReplayEntry: () => void
}) {
  const [view, setView] = useState<AppView>(navItems[user.role][0].id)
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [ready, setReady] = useState(false)
  const [caseId, setCaseId] = useState<string | null>(null)
  const [caseTitle, setCaseTitle] = useState('我的租赁案件')
  const [caseList, setCaseList] = useState<ServerCase[]>([])
  const [caseBusy, setCaseBusy] = useState(false)
  const [bootError, setBootError] = useState('')
  const role = user.role
  const items = navItems[role]
  const currentItem = useMemo(() => items.find((item) => item.id === view) ?? items[0], [items, view])

  useEffect(() => {
    let active = true
    const boot = async () => {
      try {
        if (role === 'tenant') {
          const cases = await bootstrapTenantCases(user.id)
          if (!active) return
          setCaseList(cases)
          if (cases[0]) {
            setCaseId(cases[0].id)
            setCaseTitle(cases[0].title)
          }
        } else if (role === 'counsel') {
          const cases = await api.listCases()
          if (!active) return
          setCaseList(cases)
          if (cases[0]) {
            setCaseId(cases[0].id)
            setCaseTitle(cases[0].title)
          }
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

  const navigate = (nextView: AppView) => {
    setView(nextView)
    setMobileNavOpen(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const selectCase = (item: ServerCase) => {
    setCaseId(item.id)
    setCaseTitle(item.title)
    setBootError('')
    setView(items[0].id)
    setMobileNavOpen(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const createNewCase = () => {
    if (caseBusy) return
    setCaseBusy(true)
    setBootError('')
    void api
      .createCase(`租赁案件 ${caseList.length + 1}`, { schemaVersion: 2 })
      .then((created) => {
        setCaseList((rows) => [...rows, created])
        setCaseId(created.id)
        setCaseTitle(created.title)
        setView(items[0].id)
        setMobileNavOpen(false)
        window.scrollTo({ top: 0, behavior: 'smooth' })
      })
      .catch((reason) => {
        setBootError(reason instanceof ApiError ? reason.message : '创建案件失败')
      })
      .finally(() => setCaseBusy(false))
  }

  const logout = () => {
    void api
      .logout()
      .catch(() => undefined)
      .finally(() => {
        setCsrfToken('')
        onLoggedOut()
      })
  }

  const renderView = () => {
    if (role === 'counsel' && !caseId) {
      return (
        <div className="empty-state panel">
          <img className="empty-photo" src="/media/advisor-handover.jpg" alt="交接钥匙的装饰示意图" />
          <p className="empty-photo-cap">装饰示意图，非案件证据</p>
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
        return <ContractReviewView key={caseId} caseId={caseId!} onNavigate={navigate} />
      case 'evidence':
        return <EvidenceView key={caseId} caseId={caseId!} />
      case 'deposit':
        return <DepositView key={caseId} caseId={caseId!} onNavigate={navigate} />
      case 'dispute':
        return <DisputeView key={caseId} caseId={caseId!} onNavigate={navigate} />
      case 'handoff':
        return role === 'counsel'
          ? <AdvisorWorkbenchView key={caseId} caseId={caseId} />
          : <HandoffView key={caseId} caseId={caseId} role={role} />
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
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
          <span><strong>租安</strong><small>LeaseGuard</small></span>
        </button>
        <div className="case-chip">
          <span>{role === 'tenant' || role === 'counsel' ? '当前案件' : '工作空间'}</span>
          <strong>{role === 'tenant' || role === 'counsel' ? caseTitle : 'LeaseGuard 后台'}</strong>
          <small>{user.display_name} · {user.role_label}</small>
        </div>
        {role === 'tenant' && caseId && (
          <CaseProgress caseId={caseId} view={view} onNavigate={navigate} />
        )}
        {(role === 'tenant' || role === 'counsel') && (
          <div className="case-history">
            <span className="nav-group-label">案件记录</span>
            {caseList.length === 0 ? (
              <p className="case-history-empty">还没有案件记录。</p>
            ) : (
              <div className="case-history-list" aria-label="案件记录">
                {caseList.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`case-history-item ${caseId === item.id ? 'active' : ''}`}
                    onClick={() => selectCase(item)}
                    title={item.id}
                  >
                    <span className="case-history-dot" aria-hidden="true" />
                    <span>
                      <strong>{item.title}</strong>
                      <small>案件 #{item.id.slice(0, 8)}</small>
                    </span>
                  </button>
                ))}
              </div>
            )}
            {role === 'tenant' && (
              <button type="button" className="case-history-new" disabled={caseBusy} onClick={createNewCase}>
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
              <span><strong>{item.label}</strong><small>{item.sub}</small></span>
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="rule-chip">
            <span className="rule-chip-dot" />
            <div><small>业务状态</small><strong>服务端记录</strong></div>
            <span>统一身份认证</span>
          </div>
          <button className="reset-button" onClick={onReplayEntry}>重播进入介绍</button>
          <button className="reset-button" onClick={logout}>退出当前账号</button>
        </div>
      </aside>

      <div className="app-main">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu" aria-label="打开导航" onClick={() => setMobileNavOpen((open) => !open)}><span /><span /><span /></button>
            <div className="breadcrumb"><span>租安工作台</span><i>/</i><strong>{currentItem?.label}</strong></div>
          </div>
          <div className="topbar-right">
            <span className="save-badge save-saved"><i />服务端业务状态</span>
            <div className="user-menu">
              <span className="user-avatar">{user.display_name.slice(0, 1)}</span>
              <div><strong>{user.display_name}</strong><small>{user.role_label}</small></div>
              <button onClick={logout}>退出</button>
            </div>
          </div>
        </header>
        {bootError && <div className="global-error">{bootError}<button onClick={() => setBootError('')}>关闭</button></div>}
        <main className="content">{!ready ? <div className="content-loading">正在从服务端加载…</div> : renderView()}</main>
        <footer className="app-footer">
          <span>本工具提供信息整理与风险提示，不构成法律意见。</span>
          <span>账户、会话与业务记录保存在本机 PostgreSQL 16。</span>
          {items.some((item) => item.id === 'authority') && <Button variant="ghost" onClick={() => navigate('authority')}>查看授权边界</Button>}
        </footer>
      </div>
      {mobileNavOpen && <button className="mobile-scrim" aria-label="关闭导航" onClick={() => setMobileNavOpen(false)} />}
    </div>
  )
}
