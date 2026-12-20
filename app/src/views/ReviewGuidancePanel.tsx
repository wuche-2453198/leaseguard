import { useEffect, useState } from 'react'
import type { ContractReview, GuidanceAnswer, ReviewGuidance } from '../api'
import { Badge, Button, ConfirmCheck } from '../components/ui'

const MAX_GOAL = 120

const sourceLabels: Record<ReviewGuidance['source'], string> = {
  provider: '模型建议',
  rules: '本地规则',
  fallback: '已回退本地',
  fixture: '辅助建议',
}

const sourceTones: Record<ReviewGuidance['source'], 'info' | 'neutral' | 'medium'> = {
  provider: 'info',
  rules: 'neutral',
  fallback: 'medium',
  fixture: 'neutral',
}

const statusLabels: Record<ReviewGuidance['status'], string> = {
  asking: '待回答',
  available: '已记录可提供（待归档）',
  unresolved: '暂未找到',
  outdated: '已过期',
}

const statusTones: Record<ReviewGuidance['status'], 'info' | 'ok' | 'neutral' | 'medium'> = {
  asking: 'info',
  available: 'ok',
  unresolved: 'neutral',
  outdated: 'medium',
}

const headings: Record<ReviewGuidance['status'], string> = {
  asking: '请确认是否持有相关材料',
  available: '按提示继续核对',
  unresolved: '按提示继续核对',
  outdated: '建议已过期',
}

export function ReviewGuidancePanel({
  review,
  disabled,
  working,
  blockedNote,
  error,
  onRequest,
  onAnswer,
}: {
  review: ContractReview
  disabled: boolean
  working: boolean
  blockedNote: string
  error: string
  onRequest: (goal: string, syntheticConsent: boolean) => Promise<boolean>
  onAnswer: (questionId: string, answer: GuidanceAnswer) => Promise<boolean>
}) {
  const [goal, setGoal] = useState('')
  const [consent, setConsent] = useState(false)

  const plan = review.agent
  const guidance = plan && plan.status !== 'unavailable' && plan.status !== 'failed' ? plan.guidance ?? null : null
  const runId = plan && plan.status !== 'unavailable' ? plan.runId : null

  // 新一轮 Agent 运行（例如修正合同后重新分析）必须重新确认是否同意外发。
  useEffect(() => {
    setGoal('')
    setConsent(false)
  }, [runId])

  const questions = guidance?.questions ?? []
  const asking = guidance?.status === 'asking'
  const outdated = guidance?.status === 'outdated'
  // 只有 asking 才有“当前问题”；available/unresolved 时第二问可能仍未回答，不能再提交答案。
  const question = asking ? questions.find((item) => item.answer == null) ?? null : null
  const answered = questions.filter((item) => item.answer != null)
  const locked = disabled || working
  const canSubmit = !locked && goal.trim().length > 0
  const title = guidance ? headings[guidance.status] ?? '下一步建议' : '告诉我你最想先核对什么'
  const formLabel = !guidance ? '先核对的目标' : outdated ? '重新生成下一步建议' : '换一个目标，重新生成下一步建议'

  const submit = async () => {
    const text = goal.trim()
    if (!text || locked) return
    const ok = await onRequest(text, consent)
    if (!ok) return
    setGoal('')
    setConsent(false)
  }

  const answer = async (value: GuidanceAnswer) => {
    if (!question || locked) return
    await onAnswer(question.id, value)
  }

  const answeredBlock = answered.length > 0 ? (
    <div className={`guidance-answered ${outdated ? 'is-stale' : ''}`}>
      <span className="block-label">{outdated ? '已答问题（历史）' : '已答问题'}</span>
      <ul>
        {answered.map((item) => (
          <li key={item.id}>
            <span>{item.text}</span>
            <Badge tone={item.answer === 'available' ? 'ok' : 'neutral'}>
              {item.answer === 'available' ? '能提供' : '暂时没有'}
            </Badge>
          </li>
        ))}
      </ul>
    </div>
  ) : null

  return (
    <section className="guidance-panel" aria-label="下一步建议" aria-busy={working}>
      <div className="panel-head">
        <div>
          <span className="eyebrow">下一步建议 · 按需生成</span>
          <h2>{title}</h2>
        </div>
        {guidance && (
          <div className="guidance-badges">
            <Badge tone={sourceTones[guidance.source] ?? 'neutral'}>
              {sourceLabels[guidance.source] ?? '辅助建议'}
            </Badge>
            <Badge tone={statusTones[guidance.status] ?? 'neutral'}>
              {statusLabels[guidance.status] ?? '待核对'}
            </Badge>
          </div>
        )}
      </div>

      {error && <div className="form-error guidance-error" role="alert">{error}</div>}
      {blockedNote && <p className="guidance-blocked-note" role="status">{blockedNote}</p>}

      {guidance && !outdated && (
        <>
          <p className="guidance-finding">{guidance.finding}</p>
          {answeredBlock}
          {asking && question && (
            <div className="guidance-ask" aria-live="polite">
              <span className="block-label">当前问题</span>
              <strong>{question.text}</strong>
              <div className="button-row">
                <Button type="button" variant="secondary" disabled={locked} onClick={() => void answer('available')}>
                  能提供
                </Button>
                <Button type="button" variant="ghost" disabled={locked} onClick={() => void answer('missing')}>
                  暂时没有
                </Button>
              </div>
              <small>回答仅作线索，不会自动归档材料或改变押金。</small>
            </div>
          )}
          {guidance.nextTip && (guidance.status === 'available' || guidance.status === 'unresolved') && (
            <div className="guidance-tip" role="status">
              <span className="block-label">下一步提示</span>
              <p>{guidance.nextTip}</p>
            </div>
          )}
        </>
      )}

      {outdated && (
        <>
          <div className="guidance-outdated" role="status">
            <strong>旧建议不再适用</strong>
            <p>合同或核对进度已变化，请重新生成下一步建议。</p>
          </div>
          {answeredBlock}
        </>
      )}

      {!asking && (
        <form
          className="guidance-form"
          onSubmit={(event) => {
            event.preventDefault()
            if ((event.nativeEvent as SubmitEvent & { isComposing?: boolean }).isComposing) return
            void submit()
          }}
        >
          <label className="guidance-form-label" htmlFor="review-guidance-goal">{formLabel}</label>
          <input
            id="review-guidance-goal"
            type="text"
            value={goal}
            maxLength={MAX_GOAL}
            disabled={locked}
            autoComplete="off"
            placeholder="例如：先核对押金是否实际支付"
            aria-describedby="review-guidance-goal-help"
            onChange={(event) => setGoal(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.nativeEvent.isComposing) {
                event.preventDefault()
                void submit()
              }
            }}
          />
          <div className="guidance-form-meta">
            <small id="review-guidance-goal-help">只写合成信息，不要填写真实姓名、电话或账号。</small>
            <span>{goal.length}/{MAX_GOAL}</span>
          </div>
          <ConfirmCheck checked={consent} onChange={setConsent} disabled={locked}>
            仅含合成信息，同意交给模型服务帮助选择追问
          </ConfirmCheck>
          <small className="guidance-consent-note">不勾选时仅按本地规则选择追问，不会把目标发送给模型服务。</small>
          <div className="button-row">
            <Button type="submit" disabled={!canSubmit}>
              {working ? '正在生成…' : '生成下一步建议'}
            </Button>
          </div>
        </form>
      )}
    </section>
  )
}
