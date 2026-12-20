import { useEffect, useState } from 'react'
import { api, ApiError, type ContractReview, type DisputeMaterial, type EvidenceResponse, type HandoffTask, type Reconciliation } from '../api'
import { Badge, Button } from '../components/ui'
import { money, shortDate } from '../lib/files'
import type { AppView } from '../ui-types'

export function OverviewView({ caseId, onNavigate }: { caseId: string; onNavigate: (view: AppView) => void }) {
  const [reviews, setReviews] = useState<ContractReview[]>([])
  const [evidence, setEvidence] = useState<EvidenceResponse | null>(null)
  const [reconciliations, setReconciliations] = useState<Reconciliation[]>([])
  const [materials, setMaterials] = useState<DisputeMaterial[]>([])
  const [handoffs, setHandoffs] = useState<HandoffTask[]>([])
  const [notifications, setNotifications] = useState<Array<{ id: string; message: string; read_at: string | null; created_at: string }>>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    void Promise.all([
      api.listContractReviews(caseId),
      api.listEvidence(caseId),
      api.listReconciliations(caseId),
      api.listMaterials(caseId),
      api.listHandoffs(),
      api.listNotifications(),
    ])
      .then(([reviewRows, evidenceData, reconciliationRows, materialRows, handoffRows, notificationRows]) => {
        if (!active) return
        setReviews(reviewRows)
        setEvidence(evidenceData)
        setReconciliations(reconciliationRows)
        setMaterials(materialRows)
        setHandoffs(handoffRows.filter((item) => item.case_id === caseId))
        setNotifications(notificationRows)
      })
      .catch((reason) => {
        if (active) setError(reason instanceof ApiError ? reason.message : '无法加载案件总览')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [caseId])

  if (loading) return <div className="content-loading">正在汇总案件进度…</div>

  const review = reviews[0] ?? null
  const archived = evidence?.items.filter((item) => item.status === 'archived') ?? []
  const staged = evidence?.items.filter((item) => item.status === 'staging') ?? []
  const archivedKeys = new Set(archived.map((item) => item.checklist_key))
  const missing = evidence?.checklist.filter((item) => item.required && !archivedKeys.has(item.key)) ?? []
  const reconciliation = reconciliations[0] ?? null
  const confirmed = reconciliation?.status === 'confirmed'
  const material = materials.find((item) => item.status === 'confirmed') ?? materials.find((item) => item.status === 'draft') ?? null
  const activeHandoff = handoffs.find((item) => ['pending', 'accepted', 'opinion_returned'].includes(item.status))

  return (
    <div className="view-stack">
      {error && <div className="form-error">{error}</div>}
      <section className="case-hero">
        <div className="case-hero-copy">
          <span className="eyebrow">当前案件 · 服务端记录</span>
          <h1>从合同到争议材料，四项业务共用同一组事实</h1>
          <p>合同审查、入住存证、押金核算和争议材料分别保存版本，并通过案件、确认和引用关系连接。输入发生变化时，旧确认会自动失效。</p>
          <div className="hero-actions">
            <Button onClick={() => onNavigate(review?.confirmed_at ? 'evidence' : 'review')}>{review?.confirmed_at ? '继续整理入住存证' : review ? '核对最新合同' : '上传并审查合同'}</Button>
            <Button variant="secondary" onClick={() => onNavigate('deposit')}>进入押金核算</Button>
          </div>
        </div>
        <div className="case-summary-card">
          <div className="summary-card-head"><span>案件摘要</span><Badge tone={review?.confirmed_at ? 'ok' : 'info'}>{review?.confirmed_at ? '合同已确认' : '等待合同审查'}</Badge></div>
          <dl>
            <div><dt>合同风险</dt><dd>{review ? `${review.findings.length} 处` : '未审查'}</dd></div>
            <div><dt>核算版本</dt><dd>{reconciliation ? `v${reconciliation.revision}` : '未生成'}</dd></div>
            <div><dt>已归档存证</dt><dd>{archived.length} 项</dd></div>
            <div><dt>参考返还区间</dt><dd className="money-emphasis">{reconciliation ? `${money(reconciliation.result.refund_low)} 至 ${money(reconciliation.result.refund_high)}` : '待核算'}</dd></div>
          </dl>
          <span className="reference-note">参考值、非结论，不构成法律意见</span>
        </div>
      </section>

      {activeHandoff && (
        <section className="notice-banner notice-blue">
          <div className="notice-symbol">人</div>
          <div><strong>人工复核正在进行</strong><p>触发原因：{activeHandoff.trigger}。当前状态：{activeHandoff.status}。</p></div>
          <Button variant="ghost" onClick={() => onNavigate('handoff')}>查看交接</Button>
        </section>
      )}

      <section>
        <div className="section-title-row"><div><span className="eyebrow">LeaseLine</span><h2>四条业务线路</h2></div><span className="muted">所有状态来自当前案件的服务端记录</span></div>
        <div className="line-grid">
          <button className="line-card line-red" onClick={() => onNavigate('review')}>
            <div className="line-card-top"><span className="line-number">01</span><Badge tone={review?.confirmed_at ? 'ok' : review ? 'medium' : 'neutral'}>{review?.confirmed_at ? '审查已确认' : review ? '审查待核对' : '尚未审查'}</Badge></div>
            <h3>合同审查</h3>
            <p>{review ? `${review.findings.length} 处风险，${review.missing_terms.length} 项缺失条款。` : '上传 PDF、图片或文本，后台提取条款并匹配规则。'}</p>
            <div className="line-card-foot"><span>{review ? `修订号 ${review.revision}` : '支持本地 OCR'}</span><span>{review ? '查看风险清单' : '上传合同'}</span></div>
          </button>

          <button className="line-card line-green" onClick={() => onNavigate('evidence')}>
            <div className="line-card-top"><span className="line-number">02</span><Badge tone={missing.length ? 'medium' : evidence ? 'ok' : 'neutral'}>{missing.length ? `${missing.length} 项必拍缺口` : evidence ? '必拍项已覆盖' : '尚未存证'}</Badge></div>
            <h3>入住存证</h3>
            <p>已归档 {archived.length} 项，覆盖 {archivedKeys.size} 类；{staged.length} 项暂存待确认。</p>
            <div className="progress-track"><span style={{ width: `${evidence ? Math.min(100, (archived.length / Math.max(1, evidence.checklist.length)) * 100) : 0}%` }} /></div>
            <div className="line-card-foot"><span>SHA-256 · 模拟时间</span><span>查看证据</span></div>
          </button>

          <button className="line-card line-gold" onClick={() => onNavigate('deposit')}>
            <div className="line-card-top"><span className="line-number">03</span><Badge tone={confirmed ? 'ok' : reconciliation ? 'medium' : 'neutral'}>{reconciliation ? `v${reconciliation.revision} ${confirmed ? '已确认' : '待确认'}` : '未核算'}</Badge></div>
            <h3>退租押金核算</h3>
            <p>{reconciliation ? `房东主张 ${money(reconciliation.result.total_claims)}，参考应退 ${money(reconciliation.result.refund_low)} 至 ${money(reconciliation.result.refund_high)}。` : '录入房东主张、合同依据与存证证据。'}</p>
            <div className="line-card-foot"><span>{reconciliation ? `${reconciliation.result.claims.length} 条主张` : '尚未录入主张'}</span><span>查看逐项对照</span></div>
          </button>

          <button className="line-card line-blue" onClick={() => onNavigate('dispute')}>
            <div className="line-card-top"><span className="line-number">04</span><Badge tone={material?.status === 'confirmed' ? 'ok' : 'neutral'}>{material?.status === 'confirmed' ? '材料已确认' : material?.status === 'draft' ? '材料草稿' : '等待核算'}</Badge></div>
            <h3>争议材料</h3>
            <p>按所选通道整理证据目录、事实时间线、文书草稿和提交要求。</p>
            <div className="line-card-foot"><span>{confirmed ? '核算版本已锁定' : '先确认核算'}</span><span>{material ? `已生成 ${shortDate(material.created_at)}` : '查看通道要求'}</span></div>
          </button>
        </div>
      </section>

      <section className="overview-lower">
        <div className="panel">
          <div className="panel-head"><div><span className="eyebrow">下一步</span><h2>按当前缺口推进</h2></div></div>
          <div className="todo-list">
            {!review && <button className="todo-item" onClick={() => onNavigate('review')}><span className="todo-index">1</span><span><strong>上传并确认合同审查</strong><small>生成风险清单、缺失条款和修订函草稿。</small></span><span className="todo-arrow">→</span></button>}
            {review && !review.confirmed_at && <button className="todo-item" onClick={() => onNavigate('review')}><span className="todo-index">1</span><span><strong>{review.agent?.reason === 'deposit_conflict' ? '核对多笔合同押金' : '确认最新合同审查'}</strong><small>查看合同原文和 Agent 核对建议。</small></span><span className="todo-arrow">→</span></button>}
            {missing.length > 0 && <button className="todo-item" onClick={() => onNavigate('evidence')}><span className="todo-index">2</span><span><strong>补录 {missing.length} 项必拍存证</strong><small>上传后逐项核对并确认归档。</small></span><span className="todo-arrow">→</span></button>}
            {(!reconciliation || !confirmed) && <button className="todo-item" onClick={() => onNavigate('deposit')}><span className="todo-index">3</span><span><strong>{reconciliation ? '确认当前押金核算' : '生成押金核算'}</strong><small>绑定主张、证据和计算口径。</small></span><span className="todo-arrow">→</span></button>}
            {confirmed && !material && <button className="todo-item" onClick={() => onNavigate('dispute')}><span className="todo-index">4</span><span><strong>组装并确认争议材料</strong><small>选择通道后生成草稿，核对后导出 PDF。</small></span><span className="todo-arrow">→</span></button>}
            {review && !missing.length && confirmed && material && <div className="todo-item todo-done"><span className="todo-index">✓</span><span><strong>主要业务步骤已建立</strong><small>仍可回到任一页面补充材料或重新核算。</small></span></div>}
          </div>
        </div>
        <div className="panel">
          <div className="panel-head"><div><span className="eyebrow">站内通知</span><h2>最近的处理结果</h2></div></div>
          <div className="metric-stack">
            {notifications.slice(0, 5).map((item) => (
              <div className="missing-row" key={item.id}>
                <span>{shortDate(item.created_at)} · {item.message}</span>
                {item.read_at ? <Badge tone="neutral">已读</Badge> : <button className="text-link" onClick={() => { void api.readNotification(item.id).then(() => setNotifications((rows) => rows.map((row) => row.id === item.id ? { ...row, read_at: new Date().toISOString() } : row))) }}>标为已读</button>}
              </div>
            ))}
            {notifications.length === 0 && <p className="empty-note">暂时没有站内通知。后台任务完成后会在这里留下消息。</p>}
          </div>
        </div>
      </section>
    </div>
  )
}
