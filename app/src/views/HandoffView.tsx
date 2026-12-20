import { useEffect, useState } from 'react'
import { api, ApiError, type HandoffTask } from '../api'
import { Badge, Button, SectionHeader } from '../components/ui'
import { fullDate, shortDate } from '../lib/files'
import type { AppRole } from '../ui-types'

const labels: Record<string, string> = {
  pending: '待接单',
  withdrawn: '已撤回',
  accepted: '顾问复核中',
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

  // 交接任务只在当前案件内展示，避免多案件时把意见填到另一个案件的任务上。
  const scopedTasks = caseId ? tasks.filter((item) => item.case_id === caseId) : tasks
  const active = scopedTasks.find((item) => item.id === activeId) ?? scopedTasks[0] ?? null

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

  const create = async () => {
    if (!caseId) return
    setBusy(true)
    try {
      const created = await api.createHandoff(caseId, 'tenant_request')
      setTasks((rows) => [created, ...rows.filter((item) => item.id !== created.id)])
      setActiveId(created.id)
      setNotice('人工复核任务已创建。任务保存当时的审查与核算快照。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '创建交接失败')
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

  return (
    <div className="view-stack">
      <SectionHeader
        eyebrow={role === 'counsel' ? '顾问工作台' : '支撑业务 · 人工交接'}
        title={role === 'counsel' ? '只处理被授权的任务快照' : '建单不等于已受理'}
        description="任务由服务端保存快照并独立推进。顾问接单和填写意见属于人工处理，租客自行决定是否采纳。"
        action={role === 'tenant' ? <Button disabled={busy || !caseId} onClick={create}>请求人工复核</Button> : undefined}
      />

      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}

      {scopedTasks.length === 0 ? (
        <section className="empty-state panel">
          <img className="empty-photo" src="/media/advisor-handover.jpg" alt="交接钥匙的装饰示意图" />
          <p className="empty-photo-cap">装饰示意图，非案件证据</p>
          <Badge tone="neutral">暂无交接任务</Badge>
          <strong>{role === 'counsel' ? '当前案件没有待处理的交接任务' : '当前案件没有人工复核任务'}</strong>
          <p>{role === 'counsel' ? '请先在左侧「案件记录」切换到租客授权的案件；任务只显示在当前案件下。' : '金额达到阈值、进入诉讼或主动申请时，系统会保存快照并建单。'}</p>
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
                <div className="handoff-hero-copy"><span className="eyebrow">交接任务 {active.id.slice(0, 8)}</span><h2>{labels[active.status]}</h2><p>触发原因：{active.trigger}</p></div>
                <div className="handoff-meta">
                  <div><span>建单时间</span><strong>{shortDate(active.created_at)}</strong></div>
                  <div><span>任务状态</span><Badge tone={tones[active.status]}>{labels[active.status]}</Badge></div>
                  <div><span>升级状态</span><strong>{active.escalated_at ? `已于 ${shortDate(active.escalated_at)} 升级` : '尚未升级'}</strong></div>
                </div>
              </section>

              {role === 'counsel' && active.status === 'pending' && (
                <section className="counsel-ticket panel">
                  <div className="counsel-ticket-head"><div><span className="eyebrow">待接单</span><h2>{active.trigger}</h2></div><Badge tone="medium">等待接单</Badge></div>
                  <div className="counsel-actions"><Button disabled={busy} onClick={() => void perform(() => api.acceptHandoff(active.id), '已接单，可以查看快照并填写意见。')}>接单并查看快照</Button><span>接单只获得当前任务所需材料，不会继承其他案件权限。</span></div>
                </section>
              )}

              {role === 'counsel' && active.status === 'accepted' && (
                <div className="counsel-layout">
                  <section className="panel counsel-snapshot"><span className="eyebrow">任务快照</span><h2>审查与核算摘要</h2><pre className="document-paper">{JSON.stringify(active.snapshot, null, 2)}</pre></section>
                  <section className="panel counsel-form">
                    <span className="eyebrow">结构化回填</span><h2>填写复核意见</h2>
                    <label>复核意见<textarea rows={5} value={opinion} onChange={(event) => { setOpinion(event.target.value); setFormError('') }} /><small style={{ color: 'var(--muted)', fontSize: 10 }}>{opinion.trim().length} / 至少 10 字</small></label>
                    <label>依据与材料来源<textarea rows={3} value={basis} onChange={(event) => { setBasis(event.target.value); setFormError('') }} /><small style={{ color: 'var(--muted)', fontSize: 10 }}>{basis.trim().length} / 至少 2 字</small></label>
                    <label>建议下一步<textarea rows={3} value={nextAction} onChange={(event) => { setNextAction(event.target.value); setFormError('') }} /><small style={{ color: 'var(--muted)', fontSize: 10 }}>{nextAction.trim().length} / 至少 2 字</small></label>
                    {formError && <div className="form-error" style={{ marginTop: 10 }}>{formError}</div>}
                    <Button disabled={busy} onClick={submitOpinion}>提交复核意见</Button>
                    <small>提交后由租客决定是否采纳，顾问不能代替租客确认。</small>
                  </section>
                </div>
              )}

              {role === 'tenant' && active.status === 'pending' && (
                <div className="notice-banner notice-blue"><div className="notice-symbol">48h</div><div><strong>任务正在等待顾问接单</strong><p>接单前可以撤回。超过 48 小时无人接单时，Worker 会通知管理员升级处理。</p></div><Button variant="ghost" disabled={busy} onClick={() => void perform(() => api.withdrawHandoff(active.id), '任务已撤回。')}>撤回任务</Button></div>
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

              {(role === 'tenant' || active.status === 'accepted') && (
                <section className="handoff-snapshot panel">
                  <div><span className="eyebrow">服务端快照</span><h2>建单时冻结的最小必要材料</h2></div>
                  <pre className="document-paper">{JSON.stringify(active.snapshot, null, 2)}</pre>
                  <small>查看时间：{fullDate(new Date().toISOString())}</small>
                </section>
              )}
            </>
          )}
        </>
      )}
    </div>
  )
}
