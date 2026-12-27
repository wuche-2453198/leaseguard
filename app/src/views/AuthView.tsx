import { useEffect, useState, type FormEvent } from 'react'
import { api, ApiError, type AuthPayload } from '../api'
import { BrandMark, Button, Checkbox, Modal } from '../components/ui'

type AuthTab = 'login' | 'register'

const policyText = {
  privacy: {
    title: '隐私政策（本地演示版）',
    body: [
      '租安 LeaseGuard 为完成合同审查、入住存证、押金核算和争议材料整理，会保存你主动上传的合同、照片、押金主张和操作记录。',
      '合同识别、规则匹配和哈希计算在本地服务端完成。只有你在预览并勾选同意后，选中的脱敏条文才会发送给模型服务；原文件、账号和案件号不随条文发送。',
      '你可以在“授权与数据”页导出个人数据，或在再次输入登录密码后删除账号级数据。删除后仅保留匿名化的最小审计事件。',
      '本演示版本不接入短信验证码、邮箱或第三方登录，也不会把数据用于广告或向第三方出售。',
    ],
  },
  terms: {
    title: '用户协议（本地演示版）',
    body: [
      '租安 LeaseGuard 提供合同信息整理、风险提示、证据归档和参考金额计算，不构成法律意见，也不代为发送、提交或签署任何材料。',
      '风险提示、参考返还区间和争议材料草稿均需你本人核对原文和证据后使用。是否投诉、调解、起诉以及提交哪些材料由你自行决定并承担相应后果。',
      '请仅上传你有权处理的材料，不要上传与案件无关的他人隐私。模型审查是可选功能，发送前你可以预览、排除片段或选择仅用本地规则。',
      '演示环境中的拍摄时间和哈希链为本地模拟记录，不代表第三方可信时间戳。',
    ],
  },
} as const

export function AuthView({
  onAuthenticated,
  initialTab = 'login',
  onTabChange,
  onBackHome,
}: {
  onAuthenticated: (payload: AuthPayload) => void
  initialTab?: AuthTab
  onTabChange?: (tab: AuthTab) => void
  onBackHome?: () => void
}) {
  const [tab, setTab] = useState<AuthTab>(initialTab)
  const [phone, setPhone] = useState('')
  const [account, setAccount] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [consent, setConsent] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [forgotOpen, setForgotOpen] = useState(false)
  const [policy, setPolicy] = useState<'privacy' | 'terms' | null>(null)
  const [registerTouched, setRegisterTouched] = useState(false)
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

  useEffect(() => {
    setTab(initialTab)
  }, [initialTab])

  const switchTab = (next: AuthTab) => {
    setTab(next)
    setPassword('')
    setConfirmPassword('')
    setShowPassword(false)
    setShowConfirm(false)
    setRegisterTouched(false)
    setError('')
    onTabChange?.(next)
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

  const registrationHints: string[] = []
  if (phone.length !== 11) registrationHints.push('手机号需为中国大陆 11 位号码')
  if (displayName.trim().length < 2) registrationHints.push('称呼至少 2 个字')
  if (password.length < 8) registrationHints.push('密码至少 8 位')
  if (password !== confirmPassword) registrationHints.push('两次输入的密码需一致')
  if (!consent) registrationHints.push('请阅读并勾选同意隐私政策与用户协议')
  const registrationReady = registrationHints.length === 0

  return (
    <div className="auth-page">
      <section className="auth-story">
        <div className="auth-story-inner">
          <div className="auth-story-glow" aria-hidden="true" />
          <div className="auth-story-top">
            <button className="brand auth-brand">
              <BrandMark size={44} />
              <span><strong>租安</strong><small>LeaseGuard</small></span>
            </button>
            {onBackHome && (
              <button type="button" className="auth-back-home" onClick={onBackHome}>
                ← 返回首页
              </button>
            )}
          </div>
          <div className="auth-story-copy">
            <span className="eyebrow">住房租赁证据与押金核算</span>
            <h1>
              <span>一份案件，</span>
              <span>四条<span className="no-break">可以</span>回查的线路。</span>
            </h1>
            <p>每一步确认、版本和证据来源都保存在同一案件里。</p>
          </div>
          <div className="auth-cover-sheet" aria-hidden="true">
            <div className="cover-sheet-head">
              <span>案件卷宗</span>
              <small>CASE FILE · 2026</small>
            </div>
            <div className="cover-sheet-title">
              <strong>租赁案件卷宗</strong>
              <small>合同 · 存证 · 核算 · 争议材料</small>
            </div>
            <div className="cover-sheet-rows">
              <div className="cover-row cover-red"><i>01</i><strong>合同审查</strong><span>逐条核对风险与修订建议</span></div>
              <div className="cover-row cover-green"><i>02</i><strong>入住存证</strong><span>照片、区域与 SHA-256 哈希链</span></div>
              <div className="cover-row cover-gold"><i>03</i><strong>押金核算</strong><span>逐项主张、依据与参考区间</span></div>
              <div className="cover-row cover-blue"><i>04</i><strong>争议材料</strong><span>可核对、可导出的文书草稿</span></div>
            </div>
            <div className="cover-sheet-foot">
              <span className="cover-seal">租安<br />存证</span>
              <span>每一条结论，都能回到原文与证据。</span>
            </div>
          </div>
          <span className="auth-story-watermark" aria-hidden="true">租安</span>
        </div>
      </section>

      <main className="auth-panel">
        <div className="auth-card">
          <div className="auth-tabs" role="tablist">
            <button type="button" className={tab === 'login' ? 'active' : ''} onClick={() => switchTab('login')}>登录</button>
            <button type="button" className={tab === 'register' ? 'active' : ''} onClick={() => switchTab('register')}>注册</button>
          </div>

          {tab === 'login' && (
            <form className="auth-form-wrap" onSubmit={loginAccount}>
              <h2>登录租安</h2>
              <label>账号<input value={account} onChange={(event) => setAccount(event.target.value)} placeholder="手机号或用户名" autoComplete="username" /></label>
              <label>密码
                <span className="password-field">
                  <input type={showPassword ? 'text' : 'password'} value={password} onChange={(event) => setPassword(event.target.value)} placeholder="输入登录密码" autoComplete="current-password" />
                  <button type="button" className="password-toggle" aria-label={showPassword ? '隐藏密码' : '显示密码'} onClick={() => setShowPassword((value) => !value)}>{showPassword ? '隐藏' : '显示'}</button>
                </span>
              </label>
              <div className="auth-row-between">
                <button type="button" className="text-link" onClick={() => setForgotOpen(true)}>忘记密码？</button>
                {(Boolean(account.trim()) !== Boolean(password)) && <small className="auth-hint">{account.trim() ? '还差密码' : '还差账号'}</small>}
              </div>
              <Button className="full-width" disabled={busy || !account.trim() || !password}>{busy ? '正在登录…' : '登录'}</Button>
            </form>
          )}

          {tab === 'register' && (
            <form className="auth-form-wrap" onSubmit={tenantRegister}>
              <h2>注册租客账号</h2>
              <label>手机号
                <input value={phone} onChange={(event) => { setPhone(event.target.value.replace(/\D/g, '').slice(0, 11)); setRegisterTouched(true) }} placeholder="13800138000" inputMode="tel" autoComplete="tel" />
                <small className="auth-hint">目前仅支持中国大陆 11 位手机号</small>
              </label>
              <label>怎么称呼你<input value={displayName} onChange={(event) => { setDisplayName(event.target.value); setRegisterTouched(true) }} placeholder="例如：林小姐" maxLength={40} /></label>
              <label>设置密码
                <span className="password-field">
                  <input type={showPassword ? 'text' : 'password'} value={password} onChange={(event) => { setPassword(event.target.value); setRegisterTouched(true) }} placeholder="至少 8 位" autoComplete="new-password" />
                  <button type="button" className="password-toggle" aria-label={showPassword ? '隐藏密码' : '显示密码'} onClick={() => setShowPassword((value) => !value)}>{showPassword ? '隐藏' : '显示'}</button>
                </span>
                <small className="auth-hint">至少 8 位，建议混合字母、数字和符号</small>
              </label>
              <label>再次输入密码
                <span className="password-field">
                  <input type={showConfirm ? 'text' : 'password'} value={confirmPassword} onChange={(event) => { setConfirmPassword(event.target.value); setRegisterTouched(true) }} placeholder="两次密码保持一致" autoComplete="new-password" />
                  <button type="button" className="password-toggle" aria-label={showConfirm ? '隐藏确认密码' : '显示确认密码'} onClick={() => setShowConfirm((value) => !value)}>{showConfirm ? '隐藏' : '显示'}</button>
                </span>
              </label>
              <Checkbox
                className="auth-consent-check"
                checked={consent}
                onChange={(checked) => { setConsent(checked); setRegisterTouched(true) }}
              >
                我同意租安处理完成合同审查与押金核算所需的个人信息。合同原件保存在租安服务端，外部模型审查另行授权。
              </Checkbox>
              <p className="auth-policy-links">
                <button type="button" className="text-link" onClick={() => setPolicy('privacy')}>查看《隐私政策》</button>
                <span>·</span>
                <button type="button" className="text-link" onClick={() => setPolicy('terms')}>查看《用户协议》</button>
              </p>
              {registerTouched && registrationHints.length > 0 && (
                <ul className="auth-hints" aria-live="polite">
                  {registrationHints.map((hint) => <li key={hint}>{hint}</li>)}
                </ul>
              )}
              <Button className="full-width" disabled={busy || !registrationReady}>{busy ? '正在创建账号…' : '注册并登录'}</Button>
            </form>
          )}

          {error && <div className="auth-message error" role="alert">{error}</div>}
        </div>
      </main>

      <Modal open={forgotOpen} onClose={() => setForgotOpen(false)} title="忘记密码" footer={<Button onClick={() => setForgotOpen(false)}>知道了</Button>}>
        <div className="confirmation-summary">
          <strong>当前演示版本暂未开放租客自助找回密码</strong>
          <span>请联系案件管理员或系统管理员重置你的账号密码。工作人员可以在服务端运行重置命令；重置后旧会话会失效，需要重新登录。请不要通过公开聊天发送密码。</span>
        </div>
      </Modal>

      <Modal open={policy !== null} onClose={() => setPolicy(null)} title={policy ? policyText[policy].title : ''} footer={<Button onClick={() => setPolicy(null)}>我已阅读</Button>}>
        {policy && policyText[policy].body.map((paragraph) => <p key={paragraph} className="modal-paragraph">{paragraph}</p>)}
      </Modal>
    </div>
  )
}
