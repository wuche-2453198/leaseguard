import { useEffect, useState } from 'react'
import { api, ApiError, type HandoffTask } from '../api'
import { Badge, Button, Notice, PageHeader } from '../components/ui'
import { shortDate } from '../lib/files'
import type { AppRole } from '../ui-types'

const labels: Record<string, string> = {
  pending: '等待顾问接单',
  withdrawn: '已撤回',
  accepted: '顾问已接单',
  opinion_returned: '意见待查看',
  adopted: '已采纳',
  declined: '暂不采纳',
}

const tones: Record<string, 'ok' | 'medium' | 'high' | 'neutral' | 'info'> = {
  pending: 'medium',
  withdrawn: 'neutral',
  accepted: 'info',
  opinion_returned: 'high',
  adopted: 'ok',
  declined: 'neutral',
}

const triggerLabels: Record<string, string> = {
  tenant_request: '租客主动申请',
  amount_over_5000: '争议金额超过 ¥5,000',
  litigation_or_arbitration: '已进入诉讼或仲裁',
  low_confidence_high_risk: '识别置信度较低且存在高风险条款',
}

const focusOptions = ['押金金额', '扣款依据', '自然损耗条款', '合同条款理解', '其他'] as const

function triggerLabel(trigger: string) {
  return triggerLabels[trigger] ?? '系统记录的复核事项'
}

export function HandoffView({
  caseId,
  role,
}: {
  caseId: string | null
  role: AppRole
}) {
  const [tasks, setTasks] = useState<HandoffTask[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [opinion, setOpinion] = useState('')
  const [basis, setBasis] = useState('')
  const [nextAction, setNextAction] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [formError, setFormError] = useState('')
  const [counselors, setCounselors] = useState<Array<{ id: string; display_name: string; username: string | null }>>([])
  const [question, setQuestion] = useState('')
  const [focus, setFocus] = useState<string>(focusOptions[0])
  const [contact, setContact] = useState('')
  const [preferredTime, setPreferredTime] = useState('')
  const [editingRequest, setEditingRequest] = useState(false)

  const load = async () => {
    try {
      const rows = await api.listHandoffs()
      setTasks(rows)
      const scoped = caseId ? rows.filter((item) => item.case_id === caseId) : rows
      setActiveId((current) =>
        current && scoped.some((item) => item.id === current)
          ? current
          : scoped.find((item) => item.status === 'pending')?.id ?? scoped[0]?.id ?? null,
      )
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取人工交接')
    }
  }

  useEffect(() => {
    void load()
  }, [caseId, role])

  useEffect(() => {
    if (role !== 'tenant') return
    void api.listCounselors().then(setCounselors).catch(() => setCounselors([]))
  }, [role])

  // 交接任务只在当前案件内展示，避免多案件时把意见填到另一个案件的任务上。
  const scopedTasks = caseId ? tasks.filter((item) => item.case_id === caseId) : tasks
  const active = scopedTasks.find((item) => item.id === activeId) ?? scopedTasks[0] ?? null
  const openTask = scopedTasks.find((item) => ['pending', 'accepted', 'opinion_returned'].includes(item.status)) ?? null
  const pendingTask = openTask?.status === 'pending' ? openTask : null
  const hasCounselors = counselors.length > 0

  useEffect(() => {
    setEditingRequest(false)
    if (pendingTask?.request) {
      setQuestion(pendingTask.request.question ?? '')
      setFocus(pendingTask.request.focus || focusOptions[0])
      setContact(pendingTask.request.contact ?? '')
      setPreferredTime(pendingTask.request.preferred_time ?? '')
    }
  }, [pendingTask?.id, caseId])

  const perform = async (action: () => Promise<HandoffTask>, message: string) => {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const updated = await action()
      setTasks((rows) => rows.map((item) => (item.id === updated.id ? updated : item)))
      setActiveId(updated.id)
      setNotice(message)
      if (updated.status === 'opinion_returned') {
        setOpinion('')
        setBasis('')
        setNextAction('')
      }
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '操作失败')
    } finally {
      setBusy(false)
    }
  }

  const submitRequest = async () => {
    if (!caseId) return
    const text = question.trim()
    if (text.length < 4) {
      setFormError('请先写清想请顾问复核的问题（至少 4 个字）')
      return
    }
    setFormError('')
    setBusy(true)
    setError('')
    setNotice('')
    const payload = {
      trigger: 'tenant_request',
      question: text,
      focus,
      contact: contact.trim(),
      preferred_time: preferredTime.trim(),
    }
    try {
      if (pendingTask) {
        const updated = await api.updateHandoff(pendingTask.id, payload)
        setTasks((rows) => rows.map((item) => (item.id === updated.id ? updated : item)))
        setEditingRequest(false)
        setNotice('复核问题已更新。')
      } else {
        const created = await api.createHandoff(caseId, payload)
        setTasks((rows) => [created, ...rows.filter((item) => item.id !== created.id)])
        setActiveId(created.id)
        setEditingRequest(false)
        setNotice(hasCounselors
          ? '人工复核申请已提交，等待顾问接单。你可以在本页查看状态或撤回。'
          : '已提交意向。当前暂无顾问可接单，预计恢复时间未知；请留意站内通知，也可以随时撤回。')
      }
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '提交人工复核失败')
    } finally {
      setBusy(false)
    }
  }

  const submitOpinion = () => {
    if (!active) return
    const problems: string[] = []
    if (opinion.trim().length < 10) problems.push(`复核意见至少 10 个字（当前 ${opinion.trim().length} 字）`)
    if (basis.trim().length < 2) problems.push('依据与材料来源至少 2 个字')
    if (nextAction.trim().length < 2) problems.push('建议下一步至少 2 个字')
    if (problems.length > 0) {
      setFormError(problems.join('；'))
      return
    }
    setFormError('')
    void perform(() => api.submitHandoffOpinion(active.id, { opinion: opinion.trim(), basis: basis.trim(), next_action: nextAction.trim() }), '复核意见已提交，等待租客决定是否采纳。')
  }

  const requestForm = role === 'tenant' && (!openTask || (pendingTask && editingRequest)) && (
    <section className="panel handoff-request-panel">
      <h2>{pendingTask ? '编辑复核问题' : '提交人工复核申请'}</h2>
      <p className="modal-paragraph small">写清你的问题、争议焦点和方便联系的时间，顾问可以更快理解你的情况。</p>
      <label className="field-label">
        想请顾问复核的问题
        <textarea rows={4} maxLength={2000} value={question} placeholder="例如：房东以“墙面污渍”扣 ¥1,800，但只有入住照片，没有退租照片，这笔扣款是否合理？" onChange={(event) => { setQuestion(event.target.value); setFormError(''); setNotice('') }} />
      </label>
      <div className="handoff-request-grid">
        <label className="field-label">争议焦点
          <select value={focus} onChange={(event) => { setFocus(event.target.value); setNotice('') }}>
            {focusOptions.map((option) => <option key={option} value={option}>{option}</option>)}
          </select>
        </label>
        <label className="field-label">联系方式（选填）
          <input value={contact} maxLength={200} placeholder="例如：手机号或站内消息" onChange={(event) => { setContact(event.target.value); setNotice('') }} />
        </label>
        <label className="field-label">方便联系的时间（选填）
          <input value={preferredTime} maxLength={200} placeholder="例如：工作日晚 7 点后" onChange={(event) => { setPreferredTime(event.target.value); setNotice('') }} />
        </label>
      </div>
      {formError && <div className="form-error" role="alert">{formError}</div>}
      <div className="button-row">
        <Button disabled={busy || question.trim().length < 4} onClick={() => void submitRequest()}>
          {busy ? '正在提交…' : pendingTask ? '保存问题修改' : hasCounselors ? '提交人工复核申请' : '提交意向（当前暂无顾问可接单）'}
        </Button>
        {pendingTask && <Button variant="ghost" disabled={busy} onClick={() => setEditingRequest(false)}>取消编辑</Button>}
        {pendingTask && <span className="modal-paragraph small">修改不会改变排队顺序。</span>}
      </div>
    </section>
  )

  return (
    <div className="view-stack">
      <PageHeader title="人工交接" description="把问题写清并保存当时的审查与核算快照，由接单顾问给出复核意见；是否采纳由你决定。" />

      <Notice tone="error" message={error} onClose={() => setError('')} />
      <Notice message={notice} onClose={() => setNotice('')} autoDismissMs={6000} />

      {role === 'tenant' && !hasCounselors && (
        <div className="notice-banner notice-warm">
          <div className="notice-symbol">!</div>
          <div>
            <strong>当前暂无顾问可接单</strong>
            <p>预计恢复时间未知。你仍然可以提交意向并写清问题，顾问上线后会看到；提交后也可以随时撤回。系统不会承诺 48 小时内一定有人处理。</p>
          </div>
        </div>
      )}

      {requestForm}

      {scopedTasks.length === 0 ? (
        <section className="empty-state panel">
          <img className="empty-photo" src="/media/advisor-handover.jpg" alt="交接钥匙的装饰示意图" />
          <Badge tone="neutral">暂无交接任务</Badge>
          <strong>{role === 'counsel' ? '当前案件没有待处理的交接任务' : '当前案件还没有人工复核任务'}</strong>
          <p>{role === 'counsel' ? '请先在左侧「案件记录」切换到租客授权的案件；任务只显示在当前案件下。' : '在上方填写想复核的问题后提交，系统会保存当时的审查与核算快照。'}</p>
        </section>
      ) : (
        <>
          {scopedTasks.length > 1 && (
            <div className="segmented">
              {scopedTasks.map((item) => <button key={item.id} className={item.id === active?.id ? 'active' : ''} onClick={() => setActiveId(item.id)}>{labels[item.status]} · {shortDate(item.created_at)}</button>)}
            </div>
          )}

          {active && (
            <>
              <section className="handoff-hero">
                <div className="handoff-status-mark"><span className={active.status === 'accepted' ? 'pulse' : ''}>人</span></div>
                <div className="handoff-hero-copy">
                  <span className="eyebrow">人工复核任务</span>
                  <h2>{labels[active.status]}</h2>
                  <p>触发原因：{triggerLabel(active.trigger)}</p>
                </div>
                <div className="handoff-meta">
                  <div><span>建单时间</span><strong>{shortDate(active.created_at)}</strong></div>
                  <div><span>任务状态</span><Badge tone={tones[active.status]}>{labels[active.status]}</Badge></div>
                  <div><span>升级状态</span><strong>{active.escalated_at ? `已于 ${shortDate(active.escalated_at)} 升级` : '尚未升级'}</strong></div>
                </div>
              </section>

              {active.request && (
                <section className="panel handoff-question-card">
                  <div className="panel-head">
                    <h2>想复核的问题</h2>
                    <div className="handoff-question-actions">
                      <Badge tone="info">{active.request.focus || '未指定焦点'}</Badge>
                      {role === 'tenant' && pendingTask && !editingRequest && (
                        <Button variant="secondary" onClick={() => { setEditingRequest(true); setNotice('') }}>编辑问题</Button>
                      )}
                    </div>
                  </div>
                  <p className="opinion-text">{active.request.question || '未填写复核问题'}</p>
                  {(active.request.contact || active.request.preferred_time) && (
                    <p className="modal-paragraph small">
                      {active.request.contact ? `联系方式：${active.request.contact}` : ''}
                      {active.request.contact && active.request.preferred_time ? ' · ' : ''}
                      {active.request.preferred_time ? `方便联系：${active.request.preferred_time}` : ''}
                    </p>
                  )}
                </section>
              )}

              {role === 'counsel' && active.status === 'pending' && (
                <section className="counsel-ticket panel">
                  <div className="counsel-ticket-head"><h2>{triggerLabel(active.trigger)}</h2><Badge tone="medium">等待接单</Badge></div>
                  <div className="counsel-actions"><Button disabled={busy} onClick={() => void perform(() => api.acceptHandoff(active.id), '已接单，可以查看快照并填写意见。')}>接单并查看快照</Button><span>接单只获得当前任务所需材料，不会继承其他案件权限。</span></div>
                </section>
              )}

              {role === 'counsel' && active.status === 'accepted' && (
                <div className="counsel-layout">
                  <section className="panel counsel-snapshot"><h2>审查与核算摘要</h2><pre className="document-paper">{JSON.stringify(active.snapshot, null, 2)}</pre></section>
                  <section className="panel counsel-form">
                    <h2>填写复核意见</h2>
                    <label>复核意见<textarea rows={5} value={opinion} onChange={(event) => { setOpinion(event.target.value); setFormError(''); setNotice('') }} /><small>{opinion.trim().length} / 至少 10 字</small></label>
                    <label>依据与材料来源<textarea rows={3} value={basis} onChange={(event) => { setBasis(event.target.value); setFormError(''); setNotice('') }} /><small>{basis.trim().length} / 至少 2 字</small></label>
                    <label>建议下一步<textarea rows={3} value={nextAction} onChange={(event) => { setNextAction(event.target.value); setFormError(''); setNotice('') }} /><small>{nextAction.trim().length} / 至少 2 字</small></label>
                    {formError && <div className="form-error" style={{ marginTop: 10 }}>{formError}</div>}
                    <Button disabled={busy} onClick={submitOpinion}>提交复核意见</Button>
                    <small>提交后由租客决定是否采纳，顾问不能代替租客确认。</small>
                  </section>
                </div>
              )}

              {role === 'tenant' && active.status === 'pending' && (
                <div className="notice-banner notice-blue"><div className="notice-symbol">待</div><div><strong>任务正在等待顾问接单</strong><p>接单前可以修改问题或撤回。{hasCounselors ? '超过 48 小时无人接单时，系统会通知管理员升级处理。' : ''}</p></div><Button variant="ghost" disabled={busy} onClick={() => void perform(() => api.withdrawHandoff(active.id), '任务已撤回。')}>撤回任务</Button></div>
              )}

              {active.opinion && (
                <section className="opinion-card panel">
                  <div className="opinion-head"><div><span className="eyebrow">顾问意见</span><h2>{labels[active.status]}</h2></div><Badge tone="info">提交于 {shortDate(active.opinion.submitted_at)}</Badge></div>
                  <p className="opinion-text">{active.opinion.opinion}</p>
                  <div className="opinion-grid"><div><span>依据</span><p>{active.opinion.basis}</p></div><div><span>建议下一步</span><p>{active.opinion.next_action}</p></div></div>
                  {role === 'tenant' && active.status === 'opinion_returned' && (
                    <div className="opinion-actions">
                      <Button disabled={busy} onClick={() => void perform(() => api.decideHandoff(active.id, 'adopted'), '已采纳该意见，旧争议材料需要重新组装。')}>采纳这份意见</Button>
                      <Button variant="ghost" disabled={busy} onClick={() => void perform(() => api.decideHandoff(active.id, 'declined'), '已记录暂不采纳，原核算保持不变。')}>暂不采纳</Button>
                    </div>
                  )}
                </section>
              )}

              {role === 'tenant' && (
                <details className="panel handoff-snapshot">
                  <summary>查看任务快照与技术详情</summary>
                  <p className="modal-paragraph small">任务编号：{active.id} · 触发代码：{active.trigger} · 状态代码：{active.status}</p>
                  <pre className="document-paper">{JSON.stringify(active.snapshot, null, 2)}</pre>
                </details>
              )}
            </>
          )}
        </>
      )}
    </div>
  )
}
