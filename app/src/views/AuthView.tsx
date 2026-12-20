import { useState, type FormEvent } from 'react'
import { api, ApiError, type AuthPayload } from '../api'
import { Button } from '../components/ui'

type AuthTab = 'login' | 'register'

export function AuthView({ onAuthenticated }: { onAuthenticated: (payload: AuthPayload) => void }) {
  const [tab, setTab] = useState<AuthTab>('login')
  const [phone, setPhone] = useState('')
  const [account, setAccount] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [consent, setConsent] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const run = async (work: () => Promise<void>) => {
    setBusy(true)
    setError('')
    try {
      await work()
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '操作失败，请稍后重试')
    } finally {
      setBusy(false)
    }
  }

  const switchTab = (next: AuthTab) => {
    setTab(next)
    setPassword('')
    setConfirmPassword('')
    setError('')
  }

  const loginAccount = (event: FormEvent) => {
    event.preventDefault()
    void run(async () => {
      const payload = await api.login(account.trim(), password)
      onAuthenticated(payload)
    })
  }

  const tenantRegister = (event: FormEvent) => {
    event.preventDefault()
    if (password !== confirmPassword) {
      setError('两次输入的密码不一致')
      return
    }
    void run(async () => {
      const payload = await api.register({
        phone,
        display_name: displayName.trim(),
        password,
        consent_version: 'mvp-2026-12',
      })
      onAuthenticated(payload)
    })
  }

  const registrationReady =
    phone.length === 11 &&
    displayName.trim().length >= 2 &&
    password.length >= 8 &&
    password === confirmPassword &&
    consent

  return (
    <div className="auth-page">
      <section className="auth-story">
        <button className="brand auth-brand">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
          <span><strong>租安</strong><small>LeaseGuard</small></span>
        </button>
        <div className="auth-story-copy">
          <span className="eyebrow">住房租赁证据与押金核算</span>
          <h1>一份案件，四条可以回查的线路。</h1>
          <p>合同审查、入住存证、退租核算和争议材料通过同一账号保存。每一步确认、版本和证据来源都留在数据库里。</p>
        </div>
        <div className="auth-lines" aria-hidden="true">
          <div className="auth-line red"><span>01</span><i /><b>合同审查</b></div>
          <div className="auth-line green"><span>02</span><i /><b>入住存证</b></div>
          <div className="auth-line gold"><span>03</span><i /><b>押金核算</b></div>
          <div className="auth-line blue"><span>04</span><i /><b>争议材料</b></div>
        </div>
        <div className="auth-photos" aria-label="装饰配图">
          <figure>
            <img src="/media/review-signing.jpg" alt="手写签署文件的装饰示意图" />
            <figcaption>装饰示意图 · 非案件证据</figcaption>
          </figure>
          <figure>
            <img src="/media/materials-review.jpg" alt="整理核对文件的装饰示意图" />
            <figcaption>装饰示意图 · 非案件证据</figcaption>
          </figure>
        </div>
        <p className="auth-story-foot">本工具提供信息整理与风险提示，不构成法律意见。</p>
      </section>

      <main className="auth-panel">
        <div className="auth-card">
          <div className="auth-tabs" role="tablist">
            <button type="button" className={tab === 'login' ? 'active' : ''} onClick={() => switchTab('login')}>登录</button>
            <button type="button" className={tab === 'register' ? 'active' : ''} onClick={() => switchTab('register')}>注册</button>
          </div>

          {tab === 'login' && (
            <form className="auth-form-wrap" onSubmit={loginAccount}>
              <span className="eyebrow">账号登录</span>
              <h2>登录租安</h2>
              <p className="auth-intro">输入账号和密码。系统读取用户记录中的角色，并进入对应工作台。</p>
              <label>账号<input value={account} onChange={(event) => setAccount(event.target.value)} placeholder="手机号或用户名" autoComplete="username" /></label>
              <label>密码<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="输入登录密码" autoComplete="current-password" /></label>
              <Button className="full-width" disabled={busy || !account.trim() || !password}>{busy ? '正在登录…' : '登录'}</Button>
            </form>
          )}

          {tab === 'register' && (
            <form className="auth-form-wrap" onSubmit={tenantRegister}>
              <span className="eyebrow">网页自助注册</span>
              <h2>用手机号和密码建立租客账号</h2>
              <p className="auth-intro">网页只能注册租客账号。密码至少 8 位，由服务端使用 Argon2id 哈希后保存。</p>
              <label>手机号<input value={phone} onChange={(event) => setPhone(event.target.value.replace(/\D/g, '').slice(0, 11))} placeholder="13800138000" inputMode="tel" autoComplete="tel" /></label>
              <label>怎么称呼你<input value={displayName} onChange={(event) => setDisplayName(event.target.value)} placeholder="例如：林小姐" maxLength={40} /></label>
              <label>设置密码<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="至少 8 位" autoComplete="new-password" /></label>
              <label>再次输入密码<input type="password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} placeholder="两次密码保持一致" autoComplete="new-password" /></label>
              <label className="auth-consent">
                <input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
                <span>我同意租安处理完成合同审查与押金核算所需的个人信息。合同原件不上传出域。</span>
              </label>
              <Button className="full-width" disabled={busy || !registrationReady}>{busy ? '正在创建账号…' : '注册并登录'}</Button>
            </form>
          )}

          {error && <div className="auth-message error" role="alert">{error}</div>}
          <div className="auth-database"><i /> PostgreSQL 会话认证 · 密码使用 Argon2id 哈希</div>
        </div>
      </main>
    </div>
  )
}
