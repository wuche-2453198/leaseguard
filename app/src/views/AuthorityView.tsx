import { useEffect, useState } from 'react'
import { api, ApiError, setCsrfToken, type AuthUser, type DeletionPreview, type ServerFile } from '../api'
import { Badge, Button, ConfirmCheck, DownloadLink, Modal, Notice, PageHeader } from '../components/ui'
import { fullDate, openDownload } from '../lib/files'

const levels = [
  ['A0', '仅建议', '展示风险、解释和参考金额，不改变业务状态。'],
  ['A1', '确认后执行', '租客确认当前内容、对象与去向后才发送给模型、导出、确认核算或采纳意见。'],
  ['A2', '授权内自动', 'OCR、规则匹配、哈希计算、建单和站内提醒由后台自动完成。'],
  ['A3', '永久禁用', '不提供代发送、代提交、代签署或法律结论入口。'],
] as const

const roleLabels: Record<string, string> = {
  tenant: '租客',
  counsel: '法律顾问',
  operator: '运营标注员',
  admin: '系统管理员',
  system: '系统',
}

const resourceLabels: Record<string, string> = {
  user: '账号',
  case: '案件',
  file: '文件',
  contract_review: '合同审查',
  evidence: '入住存证',
  claim: '押金主张',
  reconciliation: '押金核算',
  handoff: '人工交接',
  material: '争议材料',
  rule_version: '规则版本',
  data_request: '数据请求',
  system: '系统',
}

export function AuthorityView({
  caseId,
  user,
  onLoggedOut,
}: {
  caseId: string | null
  user: AuthUser
  onLoggedOut: () => void
}) {
  const [audit, setAudit] = useState<Array<{ id: number; actor_role: string; action: string; resource_type: string | null; resource_id: string | null; created_at: string }>>([])
  const [auditFilter, setAuditFilter] = useState('all')
  const [exported, setExported] = useState<ServerFile | null>(null)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleteAck, setDeleteAck] = useState(false)
  const [deletePassword, setDeletePassword] = useState('')
  const [deletePreview, setDeletePreview] = useState<DeletionPreview | null>(null)
  const [deleteError, setDeleteError] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [counselors, setCounselors] = useState<Array<{ id: string; display_name: string; username: string | null }>>([])
  const [accessRows, setAccessRows] = useState<Array<{ id: string; user_id: string; display_name: string; access_level: string; created_at: string }>>([])
  const [counselorId, setCounselorId] = useState('')
  const [grantNotice, setGrantNotice] = useState('')
  const [grantError, setGrantError] = useState('')

  const load = async () => {
    try {
      setAudit(await api.listAudit())
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取审计记录')
    }
  }

  useEffect(() => {
    void load()
  }, [])

  useEffect(() => {
    if (user.role !== 'tenant' || !caseId) return
    void Promise.all([api.listCounselors(), api.listCaseAccess(caseId)])
      .then(([available, granted]) => {
        setCounselors(available)
        setAccessRows(granted)
        setCounselorId((current) => current || available[0]?.id || '')
      })
      .catch((reason) => setError(reason instanceof ApiError ? reason.message : '无法读取案件授权'))
  }, [caseId, user.role])

  const grantAccess = async () => {
    if (!caseId || !counselorId) return
    setBusy(true)
    setError('')
    setGrantNotice('')
    setGrantError('')
    try {
      const granted = await api.grantCaseAccess(caseId, counselorId)
      setAccessRows((rows) =>
        rows.some((item) => item.user_id === granted.user_id) ? rows : [...rows, { ...granted, created_at: new Date().toISOString() }],
      )
      setGrantNotice(`${granted.display_name} 已获得本案的人工复核权限。`)
    } catch (reason) {
      setGrantError(reason instanceof ApiError ? reason.message : '授权失败')
    } finally {
      setBusy(false)
    }
  }

  const exportData = async () => {
    setBusy(true)
    setError('')
    try {
      const result = await api.exportPersonalData()
      setExported({ ...result.file, expires_at: Date.now() + (result.file.expires_in || 600) * 1000 })
      setNotice('个人数据 JSON 已生成。')
      openDownload(result.file.download_url)
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '导出失败')
    } finally {
      setBusy(false)
    }
  }

  const openDelete = async () => {
    setDeleteAck(false)
    setDeletePassword('')
    setDeleteError('')
    setDeletePreview(null)
    setDeleteOpen(true)
    try {
      setDeletePreview(await api.deletionPreview())
    } catch (reason) {
      setDeleteError(reason instanceof ApiError ? reason.message : '无法读取删除影响范围')
    }
  }

  const deleteData = async () => {
    if (!deletePassword) {
      setDeleteError('请输入登录密码以确认删除')
      return
    }
    setBusy(true)
    setError('')
    setDeleteError('')
    try {
      const result = await api.deletePersonalData(deletePassword)
      setNotice(`已清理 ${result.deleted_cases} 个案件及关联文件，账户已匿名化。`)
      setDeleteOpen(false)
      setCsrfToken('')
      onLoggedOut()
    } catch (reason) {
      setDeleteError(reason instanceof ApiError ? reason.message : '删除失败')
    } finally {
      setBusy(false)
    }
  }

  const filteredAudit = auditFilter === 'all' ? audit : audit.filter((event) => (event.resource_type ?? 'system') === auditFilter)
  const resourceTypes = Array.from(new Set(audit.map((event) => event.resource_type ?? 'system')))

  return (
    <div className="view-stack">
      <PageHeader title="授权与数据" description="查看哪些事情可以自动做、哪些必须由你确认，以及案件授权、操作记录和个人数据出口。">
        <Button variant="secondary" disabled={busy} onClick={exportData}>{busy ? '处理中…' : '导出个人数据'}</Button>
      </PageHeader>

      <Notice tone="error" message={error} onClose={() => setError('')} />
      <Notice message={notice} onClose={() => setNotice('')} autoDismissMs={6000} />
      {exported && <DownloadLink file={exported} label={`再次下载 ${exported.original_name}`} />}

      <section className="autonomy-grid">
        {levels.map(([code, name, description]) => (
          <article className={`autonomy-card autonomy-${code.toLowerCase()}`} key={code}>
            <div><strong>{name}</strong><Badge tone={code === 'A3' ? 'high' : code === 'A1' ? 'ok' : code === 'A2' ? 'info' : 'neutral'}>{code === 'A0' ? '信息' : code === 'A1' ? '需确认' : code === 'A2' ? '自动' : '禁止'}</Badge></div>
            <p>{description}</p>
            <details className="tech-details"><summary>查看内部编号</summary><p>权限等级：{code}</p></details>
          </article>
        ))}
      </section>

      <div className="governance-layout">
        <section className="panel ledger-panel">
          <div className="panel-head"><h2>存储与处理位置</h2><Badge tone="ok">按次授权</Badge></div>
          <div className="ledger-summary">
            <div><span>合同、照片与视频</span><strong>租安服务端</strong></div>
            <div><span>规则与字段识别</span><strong>本地引擎</strong></div>
            <div><span>通知</span><strong>站内消息</strong></div>
          </div>
          <div className="ledger-row"><span>模型风险审查</span><Badge tone="info">单次同意</Badge><small>原文件留在租安服务端。每次发送前可预览、排除片段或仅用本地规则。已发送的内容无法撤回。</small></div>
          <div className="ledger-row"><span>时间记录</span><Badge tone="medium">本地记录</Badge><small>由本地服务记录归档时间</small></div>
          <div className="ledger-row"><span>代办提交</span><Badge tone="neutral">未开放</Badge><small>没有代发、代提交或代签署接口</small></div>
        </section>

        <section className="panel authority-records">
          <div className="panel-head"><h2>数据与权限原则</h2></div>
          <ul className="authority-principles">
            <li>合同识别与逐页置信度由本地引擎处理，低置信页面会要求人工核对。</li>
            <li>模型审查与规则辅助只在单次同意后发送选中的脱敏条文。</li>
            <li>存证归档与哈希链由后台自动完成，不改变原件。</li>
            <li>核算生成与确认失效由本地规则处理，必须由租客确认才生效。</li>
            <li>规则灰度和正式发布由运营与管理员审批。</li>
            <li>个人数据删除必须由租客再次输入密码确认。</li>
          </ul>
          <details className="tech-details">
            <summary>查看内部权限编号对照（技术详情）</summary>
            <div className="mini-table-wrap"><table className="mini-table"><tbody>
              <tr><td>A-JR-01</td><td>合同识别与逐页置信度</td><td>A2</td></tr>
              <tr><td>A-JR-04</td><td>模型审查与规则辅助</td><td>A1 / A2</td></tr>
              <tr><td>A-JR-06</td><td>存证归档与哈希链</td><td>A2</td></tr>
              <tr><td>A-JR-08</td><td>核算生成与确认失效</td><td>A2 / A1</td></tr>
              <tr><td>A-JR-11</td><td>规则灰度和正式发布</td><td>A1</td></tr>
              <tr><td>A-JR-12</td><td>个人数据删除</td><td>A1</td></tr>
            </tbody></table></div>
          </details>
        </section>
      </div>

      <section className="panel audit-panel">
        <div className="panel-head">
          <div><h2>操作记录</h2><Badge tone="neutral">{filteredAudit.length} 条</Badge></div>
          <label className="audit-filter">按类型筛选
            <select value={auditFilter} onChange={(event) => setAuditFilter(event.target.value)}>
              <option value="all">全部类型</option>
              {resourceTypes.map((type) => <option key={type} value={type}>{resourceLabels[type] ?? '其他'}</option>)}
            </select>
          </label>
        </div>
        <div className="audit-list">
          {filteredAudit.map((event) => (
            <div className="audit-row" key={event.id}>
              <span className="audit-actor">{roleLabels[event.actor_role] ?? '其他角色'}</span>
              <div>
                <strong>{event.action}</strong>
                <p>{resourceLabels[event.resource_type ?? 'system'] ?? '系统'} · {fullDate(event.created_at)}</p>
                <details className="tech-details">
                  <summary>查看技术详情</summary>
                  <p>事件 ID：{event.id} · 资源 ID：{event.resource_id ?? '—'} · 角色代码：{event.actor_role} · 资源代码：{event.resource_type ?? 'system'}</p>
                  <button type="button" className="text-link" onClick={() => void navigator.clipboard?.writeText(String(event.id))}>复制事件 ID</button>
                </details>
              </div>
              <time>{fullDate(event.created_at)}</time>
            </div>
          ))}
          {filteredAudit.length === 0 && <p className="empty-note">暂无符合条件的操作记录。</p>}
        </div>
      </section>

      {user.role === 'tenant' && (
        <section className="panel authority-section">
          <div className="panel-head"><h2>案件级授权</h2><Badge tone={accessRows.length ? 'ok' : 'neutral'}>{accessRows.length} 位顾问</Badge></div>
          <p>允许法律顾问查看并回填当前案件的人工交接。管理员和运营账号不会因为角色获得案件读取权。</p>
          {counselors.length === 0 && <p className="modal-paragraph small">当前没有可授权的顾问账号。管理员可以在后台发放顾问账号后再回来授权。</p>}
          <div className="grant-form">
            <label>选择有效顾问<select value={counselorId} onChange={(event) => { setCounselorId(event.target.value); setGrantNotice(''); setGrantError('') }}><option value="">暂无可授权顾问</option>{counselors.map((item) => <option key={item.id} value={item.id}>{item.display_name} · {item.username}</option>)}</select></label>
            <Button
              disabled={busy || !counselorId || !caseId || accessRows.some((item) => item.user_id === counselorId)}
              onClick={grantAccess}
            >
              {busy ? '正在授权…' : accessRows.some((item) => item.user_id === counselorId) ? '已授权' : '授权该顾问'}
            </Button>
          </div>
          <Notice message={grantNotice} onClose={() => setGrantNotice('')} autoDismissMs={6000} className="inline-notice" />
          <Notice tone="error" message={grantError} onClose={() => setGrantError('')} className="inline-notice" />
          {accessRows.length > 0 && <div className="missing-terms">{accessRows.map((item) => <div className="missing-row" key={item.id}><span>{item.display_name} · 人工复核权限</span><Badge tone="ok">已授权</Badge></div>)}</div>}
        </section>
      )}

      {user.role === 'tenant' && (
        <section className="panel authority-section">
          <div className="panel-head"><h2>删除个人数据</h2></div>
          <p>删除会立即移除当前账号拥有的案件、上传文件和导出物，停用并匿名化账户，同时保留最小系统审计事件。</p>
          <Button variant="danger" onClick={() => void openDelete()}>申请删除个人数据</Button>
        </section>
      )}

      <Modal
        open={deleteOpen}
        onClose={() => { if (!busy) setDeleteOpen(false) }}
        title="确认删除个人数据"
        footer={<><Button variant="ghost" disabled={busy} onClick={() => setDeleteOpen(false)}>取消</Button><Button variant="danger" disabled={!deleteAck || busy || !deletePassword} onClick={deleteData}>{busy ? '正在清理…' : '确认删除并退出'}</Button></>}
      >
        <div className="confirmation-summary">
          <strong>此操作不能从界面撤销</strong>
          <span>案件、文件、存证、核算和材料都会清理。请先导出并保存仍需保留的材料。</span>
        </div>
        {deletePreview && (
          <ul className="delete-preview-list">
            <li>将删除：{deletePreview.cases} 个案件、{deletePreview.files} 个文件（含 {deletePreview.evidence} 条存证）</li>
            <li>将删除：{deletePreview.reconciliations} 份押金核算、{deletePreview.materials} 份争议材料、{deletePreview.handoffs} 条交接任务</li>
            <li>{deletePreview.audit_retained}（当前 {deletePreview.audit_events} 条记录会匿名化）</li>
          </ul>
        )}
        {deleteError && <div className="form-error" role="alert">{deleteError}</div>}
        <div className="button-row">
          <Button variant="secondary" disabled={busy} onClick={exportData}>先导出个人数据</Button>
          <span className="modal-paragraph small">下载链接会显示剩余有效时间。</span>
        </div>
        <label className="field-label">再次输入登录密码
          <input type="password" value={deletePassword} autoComplete="current-password" onChange={(event) => { setDeletePassword(event.target.value); setDeleteError('') }} />
        </label>
        <ConfirmCheck checked={deleteAck} onChange={setDeleteAck}>我理解删除后无法继续登录该账号，也无法恢复已清理的业务数据。</ConfirmCheck>
      </Modal>
    </div>
  )
}
