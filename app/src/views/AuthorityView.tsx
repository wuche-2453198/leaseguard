import { useEffect, useState } from 'react'
import { api, ApiError, setCsrfToken, type AuthUser, type ServerFile } from '../api'
import { Badge, Button, ConfirmCheck, Modal, PageActions } from '../components/ui'
import { fullDate, openDownload } from '../lib/files'

const levels = [
  ['A0', '仅建议', '展示风险、解释和参考金额，不改变业务状态。'],
  ['A1', '确认后执行', '租客确认当前内容、对象与去向后才发送给模型、导出、确认核算或采纳意见。'],
  ['A2', '授权内自动', 'OCR、规则匹配、哈希计算、建单和站内提醒由后台自动完成。'],
  ['A3', '永久禁用', '不提供代发送、代提交、代签署或法律结论入口。'],
] as const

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
  const [exported, setExported] = useState<ServerFile | null>(null)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [deleteAck, setDeleteAck] = useState(false)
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
      const message = `${granted.display_name} 已获得本案的人工复核权限。`
      setNotice(message)
      setGrantNotice(message)
    } catch (reason) {
      const message = reason instanceof ApiError ? reason.message : '授权失败'
      setError(message)
      setGrantError(message)
    } finally {
      setBusy(false)
    }
  }

  const exportData = async () => {
    setBusy(true)
    setError('')
    try {
      const result = await api.exportPersonalData()
      setExported(result.file)
      setNotice('个人数据 JSON 已生成，下载链接十分钟内有效。')
      openDownload(result.file.download_url)
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '导出失败')
    } finally {
      setBusy(false)
    }
  }

  const deleteData = async () => {
    setBusy(true)
    setError('')
    try {
      const result = await api.deletePersonalData()
      setNotice(`已清理 ${result.deleted_cases} 个案件及关联文件，账户已匿名化。`)
      setDeleteOpen(false)
      setCsrfToken('')
      onLoggedOut()
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '删除失败')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="view-stack">
      <PageActions>
        <Button variant="secondary" disabled={busy} onClick={exportData}>{busy ? '处理中…' : '导出个人数据'}</Button>
      </PageActions>

      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}
      {exported && <button className="text-link" onClick={() => openDownload(exported.download_url)}>再次下载 {exported.original_name}</button>}

      <section className="autonomy-grid">
        {levels.map(([code, name, description]) => (
          <article className={`autonomy-card autonomy-${code.toLowerCase()}`} key={code}>
            <div><span>{code}</span><Badge tone={code === 'A3' ? 'high' : code === 'A1' ? 'ok' : code === 'A2' ? 'info' : 'neutral'}>{name}</Badge></div>
            <p>{description}</p>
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
          <div className="ledger-row"><span>可信时间戳</span><Badge tone="medium">模拟标识</Badge><small>不宣称具有第三方认证效力</small></div>
          <div className="ledger-row"><span>代办提交</span><Badge tone="neutral">未开放</Badge><small>没有代发、代提交或代签署接口</small></div>
        </section>

        <section className="panel authority-records">
          <div className="panel-head"><h2>数据与权限原则</h2></div>
          <div className="mini-table-wrap"><table className="mini-table"><tbody>
            <tr><td>A-JR-01</td><td>合同识别与逐页置信度</td><td>A2</td></tr>
            <tr><td>A-JR-04</td><td>模型审查与规则辅助</td><td>A1 / A2</td></tr>
            <tr><td>A-JR-06</td><td>存证归档与哈希链</td><td>A2</td></tr>
            <tr><td>A-JR-08</td><td>核算生成与确认失效</td><td>A2 / A1</td></tr>
            <tr><td>A-JR-11</td><td>规则灰度和正式发布</td><td>A1</td></tr>
            <tr><td>A-JR-12</td><td>个人数据删除</td><td>A1</td></tr>
          </tbody></table></div>
        </section>
      </div>

      <section className="panel audit-panel">
        <div className="panel-head"><h2>操作记录</h2><Badge tone="neutral">{audit.length} 条</Badge></div>
        <div className="audit-list">
          {audit.map((event) => (
            <div className="audit-row" key={event.id}>
              <span className="audit-actor">{event.actor_role}</span>
              <div><strong>{event.action}</strong><p>{event.resource_type ?? 'system'} · {event.resource_id ?? '—'}</p></div>
              <time>{fullDate(event.created_at)}</time>
            </div>
          ))}
        </div>
      </section>

      {user.role === 'tenant' && (
        <section className="panel authority-section">
          <div className="panel-head"><h2>案件级授权</h2><Badge tone={accessRows.length ? 'ok' : 'neutral'}>{accessRows.length} 位顾问</Badge></div>
          <p>允许法律顾问查看并回填当前案件的人工交接。管理员和运营账号不会因为角色获得案件读取权。</p>
          <div className="grant-form">
            <label>选择有效顾问<select value={counselorId} onChange={(event) => { setCounselorId(event.target.value); setGrantNotice(''); setGrantError('') }}><option value="">暂无可授权顾问</option>{counselors.map((item) => <option key={item.id} value={item.id}>{item.display_name} · {item.username}</option>)}</select></label>
            <Button
              disabled={busy || !counselorId || !caseId || accessRows.some((item) => item.user_id === counselorId)}
              onClick={grantAccess}
            >
              {busy ? '正在授权…' : accessRows.some((item) => item.user_id === counselorId) ? '已授权' : '授权该顾问'}
            </Button>
          </div>
          {grantNotice && <div className="form-success" style={{ marginTop: 10 }}>{grantNotice}</div>}
          {grantError && <div className="form-error" style={{ marginTop: 10 }}>{grantError}</div>}
          {accessRows.length > 0 && <div className="missing-terms">{accessRows.map((item) => <div className="missing-row" key={item.id}><span>{item.display_name} · {item.access_level}</span><Badge tone="ok">已授权</Badge></div>)}</div>}
        </section>
      )}

      {user.role === 'tenant' && (
        <section className="panel authority-section">
          <div className="panel-head"><h2>删除个人数据</h2></div>
          <p>删除会立即移除当前账号拥有的案件、上传文件和导出物，停用并匿名化账户，同时保留最小系统审计事件。</p>
          <Button variant="danger" onClick={() => { setDeleteAck(false); setDeleteOpen(true) }}>申请删除个人数据</Button>
        </section>
      )}

      <Modal
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="确认删除个人数据"
        footer={<><Button variant="ghost" onClick={() => setDeleteOpen(false)}>取消</Button><Button variant="danger" disabled={!deleteAck || busy} onClick={deleteData}>{busy ? '正在清理…' : '确认删除并退出'}</Button></>}
      >
        <div className="confirmation-summary"><strong>此操作不能从界面撤销</strong><span>案件、文件、存证、核算和材料都会清理。</span></div>
        <ConfirmCheck checked={deleteAck} onChange={setDeleteAck}>我理解删除后无法继续登录该账号，也无法恢复已清理的业务数据。</ConfirmCheck>
      </Modal>
    </div>
  )
}
