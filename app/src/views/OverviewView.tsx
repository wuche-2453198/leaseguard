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
  const [notifications, setNotifications] = useState<Array<{ id: string; message: string; created_at: string }>>([])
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
  const scan = review?.agent && review.agent.status !== 'unavailable' ? review.agent.riskScan : null
  const reviewMode = scan?.status === 'done' ? '大模型已审查' : scan?.status === 'running' ? '大模型审查中'
    : scan?.status === 'ready' && !review?.confirmed_at ? '待核对脱敏预览' : review?.status === 'completed' ? '仅本地规则' : review?.status === 'failed' ? '识别失败' : '本地处理中'
  const archived = evidence?.items.filter((item) => item.status === 'archived') ?? []
  const staged = evidence?.items.filter((item) => item.status === 'staging') ?? []
  const archivedKeys = new Set(archived.map((item) => item.checklist_key).filter((key) => evidence?.checklist.some((row) => row.key === key)))
  const missing = evidence?.checklist.filter((item) => item.required && !archivedKeys.has(item.key)) ?? []
  const reconciliation = reconciliations[0] ?? null
  const confirmed = reconciliation?.status === 'confirmed'
  const material = materials.find((item) => item.status === 'confirmed') ?? materials.find((item) => item.status === 'draft') ?? null
  const activeHandoff = handoffs.find((item) => ['pending', 'accepted', 'opinion_returned'].includes(item.status))

  return (
    <div className="view-stack">
      {error && <div className="form-error">{error}</div>}

      {activeHandoff && (
        <section className="notice-banner notice-blue">
          <div className="notice-symbol">人</div>
          <div><strong>人工复核正在进行</strong><p>触发原因：{activeHandoff.trigger}。当前状态：{activeHandoff.status}。</p></div>
          <Button variant="ghost" onClick={() => onNavigate('handoff')}>查看交接</Button>
        </section>
      )}

      <section className="overview-grid">
        <div className="overview-lines" aria-label="业务线路">
          <div className="line-grid">
            <button className="line-card line-red" onClick={() => onNavigate('review')}>
              <div className="line-card-top"><span className="line-number">01</span><Badge tone={review?.confirmed_at ? 'ok' : review ? 'medium' : 'neutral'}>{review?.confirmed_at ? '审查已确认' : review ? '审查待核对' : '尚未审查'}</Badge></div>
              <h3>合同审查</h3>
              <p>{review ? `${review.findings.length} 处风险，${review.missing_terms.length} 项缺失条款。` : '上传合同或试用合成示例，核对原文后可用大模型查找风险。'}</p>
              <div className="line-card-foot"><span>{review ? reviewMode : '支持大模型审查'}</span><span>{review?.confirmed_at ? '查看风险清单' : review?.agent?.reason === 'deposit_conflict' ? '核对多笔合同押金' : scan?.status === 'ready' ? '可用大模型审查' : review ? '核对最新合同' : '上传或试用示例'}</span></div>
            </button>

            <button className="line-card line-green" onClick={() => onNavigate('evidence')}>
              <div className="line-card-top"><span className="line-number">02</span><Badge tone={missing.length ? 'medium' : evidence ? 'ok' : 'neutral'}>{missing.length ? `${missing.length} 项必拍缺口` : evidence ? '必拍项已覆盖' : '尚未存证'}</Badge></div>
              <h3>入住存证</h3>
              <p>已归档 {archived.length} 项，覆盖 {archivedKeys.size} 类；{staged.length} 项暂存待确认。</p>
              <div className="progress-track"><span style={{ width: `${evidence ? Math.min(100, (archivedKeys.size / Math.max(1, evidence.checklist.length)) * 100) : 0}%` }} /></div>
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
        </div>

        <aside className="panel overview-notifications" aria-label="站内通知">
          <div className="panel-head"><div><span className="eyebrow">站内通知</span><h2>最近的处理结果</h2></div></div>
          <div className="notification-list">
            {notifications.slice(0, 5).map((item) => (
              <div className="notification-row" key={item.id}>
                <div className="notification-copy">
                  <small>{shortDate(item.created_at)}</small>
                  <p>{item.message}</p>
                </div>
              </div>
            ))}
            {notifications.length === 0 && <p className="empty-note">暂时没有站内通知。后台任务完成后会在这里留下消息。</p>}
          </div>
        </aside>
      </section>
    </div>
  )
}
