import { useEffect, useState, type FormEvent } from 'react'
import { api, ApiError, type AuthUser } from '../api'
import { Badge, Button, SectionHeader } from '../components/ui'
import { fullDate } from '../lib/files'

export function AdminAccountsView() {
  const [accounts, setAccounts] = useState<AuthUser[]>([])
  const [username, setUsername] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [role, setRole] = useState<'counsel' | 'operator' | 'admin'>('counsel')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [success, setSuccess] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const load = async () => {
    try {
      setAccounts(await api.listStaff())
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取工作人员账号')
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const create = (event: FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    setSuccess('')
    void api
      .createStaff({ username: username.trim(), display_name: displayName.trim(), role, password })
      .then((result) => {
        setSuccess(`${result.user.username} 已创建，可以直接使用用户名和初始密码登录。`)
        setUsername('')
        setDisplayName('')
        setPassword('')
        setConfirmPassword('')
        return load()
      })
      .catch((reason) => setError(reason instanceof ApiError ? reason.message : '账号发放失败'))
      .finally(() => setBusy(false))
  }

  const toggle = (account: AuthUser) => {
    const status = account.status === 'disabled' ? 'active' : 'disabled'
    void api
      .patchStaff(account.id, { status })
      .then(load)
      .catch((reason) => setError(reason instanceof ApiError ? reason.message : '状态更新失败'))
  }

  return (
    <div className="view-stack">
      <SectionHeader
        eyebrow="系统管理 · 工作人员账号"
        title="账号由系统发放，不在网页公开注册"
        description="创建后立即生效。管理员设置至少 12 位初始密码，系统只保存密码哈希。"
      />
      {success && <div className="form-success">{success}</div>}
      {error && <div className="form-error">{error}</div>}
      <div className="accounts-layout">
        <section className="panel issue-account">
          <span className="eyebrow">发放新账号</span>
          <h2>选择固定角色</h2>
          <form onSubmit={create}>
            <label>用户名<input value={username} onChange={(event) => setUsername(event.target.value)} placeholder="例如 counsel.lin" /></label>
            <label>显示名称<input value={displayName} onChange={(event) => setDisplayName(event.target.value)} placeholder="例如 林顾问" /></label>
            <label>角色
              <select value={role} onChange={(event) => setRole(event.target.value as typeof role)}>
                <option value="counsel">法律顾问</option>
                <option value="operator">运营标注员</option>
                <option value="admin">系统管理员</option>
              </select>
            </label>
            <label>初始密码<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="至少 12 位" autoComplete="new-password" /></label>
            <label>确认初始密码<input type="password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} placeholder="再次输入初始密码" autoComplete="new-password" /></label>
            <Button disabled={busy || username.length < 3 || displayName.length < 2 || password.length < 12 || password !== confirmPassword}>
              {busy ? '正在创建…' : '创建账号'}
            </Button>
          </form>
          <p className="account-rule">这里不能创建租客账号。租客账号只能由本人通过手机号和密码注册。初始密码需要由管理员告知对应工作人员。</p>
        </section>
        <section className="panel staff-list">
          <div className="panel-head"><div><span className="eyebrow">已发放账号</span><h2>{accounts.length} 个工作人员账号</h2></div></div>
          <div className="staff-rows">
            {accounts.map((account) => (
              <div className="staff-row" key={account.id}>
                <span className="staff-avatar">{account.display_name.slice(0, 1)}</span>
                <div><strong>{account.display_name}</strong><small>{account.username} · {account.role_label}</small></div>
                <Badge tone={account.status === 'active' ? 'ok' : account.status === 'disabled' ? 'high' : 'medium'}>
                  {account.status === 'active' ? '正常' : account.status === 'disabled' ? '已停用' : '未设置密码'}
                </Badge>
                <Button variant="ghost" onClick={() => toggle(account)}>{account.status === 'disabled' ? '恢复' : '停用'}</Button>
              </div>
            ))}
          </div>
          <small className="loaded-at">最近刷新：{fullDate(new Date().toISOString())}</small>
        </section>
      </div>
    </div>
  )
}
