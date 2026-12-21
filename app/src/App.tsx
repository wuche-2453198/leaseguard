import { useEffect, useMemo, useState } from 'react'
import { api, ApiError, setCsrfToken, type AuthPayload, type AuthUser, type ServerCase } from './api'
import { Badge, Button, Modal } from './components/ui'
import type { AppRole, AppView } from './ui-types'
import { AdminAccountsView } from './views/AdminAccountsView'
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

// 首次打开先展示进入介绍页；同一浏览器会话内点击进入后不再重复。
// 自动化脚本可用 ?skip-entry=1 直接进入登录页/工作台。
function entrySeen() {
  try {
    const params = new URLSearchParams(window.location.search)
    if (params.has('skip-entry')) return true
    if (params.has('entry')) return false
    return sessionStorage.getItem(ENTRY_KEY) === '1'
  } catch {
    return false
  }
}

export function App() {
  const [auth, setAuth] = useState<AuthPayload | null | undefined>(undefined)
  const [entered, setEntered] = useState(entrySeen)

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
  }

  if (!entered) {
    return (
      <EntryView
        onEnter={() => {
          try {
            sessionStorage.setItem(ENTRY_KEY, '1')
          } catch {
            /* 会话存储不可用时仍允许进入 */
          }
          setEntered(true)
          window.scrollTo(0, 0)
        }}
      />
    )
  }

  if (auth === undefined) {
    return (
      <div className="auth-loading">
        <span className="brand-mark"><i /><i /><i /><i /></span>
        <p>正在检查登录会话…</p>
      </div>
    )
  }

  return auth ? (
    <Workspace user={auth.user} onLoggedOut={() => setAuth(null)} />
  ) : (
    <AuthView onAuthenticated={authenticated} />
  )
}

function Workspace({
  user,
  onLoggedOut,
}: {
  user: AuthUser
  onLoggedOut: () => void
}) {
  const [view, setView] = useState<AppView>(navItems[user.role][0].id)
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [ready, setReady] = useState(false)
  const [caseId, setCaseId] = useState<string | null>(null)
  const [caseTitle, setCaseTitle] = useState('')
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
          if (cases[0]) {
            setCaseId(cases[0].id)
            setCaseTitle(cases[0].title)
          } else {
            setCaseId(null)
            setCaseTitle('')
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
      .createCase(caseList.length === 0 ? '我的租赁案件' : `租赁案件 ${caseList.length + 1}`, { schemaVersion: 2 })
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
          setView(items[0].id)
          window.scrollTo({ top: 0, behavior: 'smooth' })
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
        onLoggedOut()
      })
  }

  const renderView = () => {
    if (role === 'tenant' && !caseId) {
      return (
        <div className="empty-state panel">
          <Badge tone="neutral">暂无案件</Badge>
          <strong>还没有租赁案件</strong>
          <p>新建案件后，可以整理合同、入住存证、押金核算和争议材料。</p>
          <Button disabled={caseBusy} onClick={createNewCase}>{caseBusy ? '正在创建…' : '新建案件'}</Button>
        </div>
      )
    }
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
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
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
          <small>{user.display_name} · {user.role_label}</small>
        </div>
        {(role === 'tenant' || role === 'counsel') && (
          <div className="case-history">
            <span className="nav-group-label">案件记录</span>
            {caseList.length === 0 ? (
              <p className="case-history-empty">还没有案件记录。</p>
            ) : (
              <div className="case-history-list" aria-label="案件记录">
                {caseList.map((item) => (
                  <div
                    key={item.id}
                    className={`case-history-item ${caseId === item.id ? 'active' : ''}`}
                  >
                    <button type="button" className="case-history-select" onClick={() => selectCase(item)} title={item.id}>
                      <span className="case-history-dot" aria-hidden="true" />
                      <span>
                        <strong>{item.title}</strong>
                        <small>案件 #{item.id.slice(0, 8)}</small>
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
        <footer className="app-footer">
          {role !== 'tenant' && (
            <>
              <span>本工具提供信息整理与风险提示，不构成法律意见。</span>
              <span>账户、会话与业务记录保存在本机 PostgreSQL 16。</span>
            </>
          )}
          {items.some((item) => item.id === 'authority') && <Button variant="ghost" onClick={() => navigate('authority')}>查看授权边界</Button>}
        </footer>
      </div>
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
