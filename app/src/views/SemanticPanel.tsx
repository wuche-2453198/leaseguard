import { useState } from 'react'
import type { SemanticAnswer, SemanticCommand, SemanticView } from '../api'
import { Badge, Button, ConfirmCheck } from '../components/ui'

const topics = { wear: '自然损耗', repair: '维修责任', deposit: '押金金额' }
const answers = { yes: '是', no: '否', unsure: '暂不确定' } as const
const reasons: Record<string, string> = {
  low_confidence: '请先核对并保存低置信页面。',
  screened: '相关片段可能含身份信息、未替换的数字或不支持的内容，已停止外发。',
  no_scope: '没有找到适合复核的自然损耗、维修或押金条款。',
  over_limit: '相关条款超过 6 条或共 360 字，请人工核对完整合同。',
  unconfigured: '服务端尚未配置同济模型。',
  unavailable: '同济服务暂时不可用。',
  invalid: '模型答复未通过格式或原文引用校验。',
  timeout: '等待同济服务超时。',
}

export function SemanticPanel({ view, disabled, working, confirmed, onSubmit }: {
  view: SemanticView
  disabled: boolean
  working: boolean
  confirmed: boolean
  onSubmit: (command: SemanticCommand) => void
}) {
  const [consent, setConsent] = useState(false)
  const question = view.question
  const preview = view.status === 'ready'
  if (confirmed && (preview || view.status === 'blocked')) return null
  return <section className="panel semantic-panel" aria-label="同济模型语义复核" aria-busy={working}>
    <div className="panel-head">
      <div><span className="eyebrow">同济模型 · 可选复核</span>
        <h2>{preview ? '复核条款中的否定与矛盾' : view.conflicts.length ?
          '发现 ' + view.conflicts.length + ' 组待核对的约定' : '条款语义复核'}</h2>
      </div>
      <Badge tone={view.conflicts.length ? 'medium' : 'neutral'}>
        {working ? '处理中' : preview ? '尚未发送' : view.status === 'blocked' ? '仅本地' :
          view.status === 'fallback' ? '已回退' : '辅助意见'}
      </Badge>
    </div>
    {view.reason && <p role="status">{reasons[view.reason]} 本地核对和人工复核仍可使用。</p>}
    {preview && <p>请检查下方将发送的片段。押金用编号代替，相同编号代表同一金额。发现真实信息请勿发送。</p>}
    {view.snippets.map(s => {
      const reading = view.readings.find(r => r.ref === s.id)
      return <div className="semantic-item" key={s.id}>
        <small>片段 {s.id} · 第 {s.page} 页 · {topics[s.topic]}</small>
        <div>{s.text}</div>
        {reading && <strong>{reading.text}</strong>}
        {reading?.ruleMismatch && <div className="semantic-alert">
          与规则 {reading.ruleMismatch} 的风险提示可能不一致，请核对该句的否定词和责任主体。
        </div>}
      </div>
    })}
    {preview && <>
      <ConfirmCheck disabled={disabled} checked={consent} onChange={setConsent}>
        我确认仅含合成信息，同意将以上片段及后续选项回答交给同济模型复核。
      </ConfirmCheck>
      <Button disabled={disabled || !consent} onClick={() => onSubmit({ action: 'review_semantics', syntheticConsent: true })}>
        {working ? '正在复核…' : '开始语义复核'}
      </Button>
    </>}
    {view.conflicts.map(c => <div className="semantic-alert" key={c.first + '-' + c.second}>
      片段 {c.first} 与 {c.second} 对{topics[c.topic]}的约定可能不一致，请核对适用条件与签署版本。
    </div>)}
    {view.readings.length > 0 && <p>以上为模型辅助判断，保留原有规则提示。若两者不一致，可请求人工复核。</p>}
    {view.history.map(h => <div key={h.question.id}>{h.question.text} <strong>{answers[h.answer]}</strong></div>)}
    {question && !confirmed && <div className="semantic-ask" aria-live="polite">
      <strong>{question.text}</strong>
      <div className="button-row">
        {(Object.keys(answers) as SemanticAnswer[]).map(answer =>
          <Button variant="secondary" disabled={disabled} key={answer}
            onClick={() => onSubmit({ action: 'answer_semantic', questionId: question.id, answer })}>
            {answers[answer]}
          </Button>)}
      </div>
    </div>}
    {view.history.length > 0 && <p>回答仅记录为线索，不会归档凭证或变更押金。{view.status === 'done' && '本轮追问已结束。'}</p>}
  </section>
}
