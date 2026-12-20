import type { ContractReview } from '../api'
import { Badge, Button } from '../components/ui'
import { money } from '../lib/files'

export function ReviewAssistant({ review, disabled, onChoose }: {
  review: ContractReview
  disabled: boolean
  onChoose: (todoId: string, optionId: string) => void
}) {
  const plan = review.agent
  if (!plan) return null
  if (plan.status === 'unavailable' || plan.status === 'failed') {
    const reason = plan.reason === 'too_long' ? '合同超过 12,000 字，自动核对已暂停。请保留完整合同并申请人工复核。'
      : '当前无法可靠识别押金。请核对原文，修正识别错误或申请人工复核。'
    return <section className="panel agent-review"><strong>Agent 暂停核对</strong><p>{reason}</p></section>
  }
  const needsPage = review.pages.some(p => p.needs_review)
  const conflict = plan.todos.find(t => t.kind === 'resolve_deposit')
  return (
    <section className="panel agent-review" aria-label="Agent 合同核对">
      <div className="panel-head">
        <div>
          <span className="eyebrow">Agent 合同核对 · 本地分析</span>
          <h2>{conflict ? '哪一笔是本次合同押金？' : plan.depositFen === null ? '合同押金待补充' :
            (plan.selectedOptionId ? '已选押金 ' : '合同押金 ') + money(plan.depositFen / 100)}</h2>
        </div>
        <Badge tone={review.confirmed_at ? 'ok' : 'info'}>{review.confirmed_at ? '已确认审查' : '待你核对'}</Badge>
      </div>
      {needsPage && <p>请先核对标记页的金额和原文，保存修正后再确认审查。</p>}
      {plan.depositRef && <p>{plan.selectedRefs[0] && '第 ' + plan.selectedRefs[0].page + ' 页 · '}{plan.depositRef}</p>}
      {conflict && <>
        <p>{conflict.message}</p>
        <div className="agent-options">
          {conflict.options.map(o => <div key={o.id}>
            {o.refs.map((r, i) => <p key={i}>第 {r.page} 页 · {r.text}</p>)}
            <Button variant="secondary" disabled={disabled || needsPage} onClick={() => onChoose(conflict.id, o.id)}>
              选择 {money(o.amountFen / 100)}
            </Button>
          </div>)}
        </div>
      </>}
      {plan.depositFen === null && !conflict && <p>正文中没有定位到可靠的押金金额。请核对识别文字或上传完整合同，暂不能核算。</p>}
      {!review.confirmed_at && plan.todos.some(t => t.kind === 'check_clause') &&
        <p>请对照原文核实自然损耗是否可扣款。若与规则提示不一致，可申请人工复核。</p>}
      {plan.clauseRisk === 'hit' && <p>原文提到租客承担自然损耗赔偿，请重点核对责任范围。</p>}
    </section>
  )
}
