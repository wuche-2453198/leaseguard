import { useEffect, useRef, useState } from 'react'
import { api, ApiError, type ContractReview, type DisputeMaterial, type EvidenceResponse, type HandoffTask, type NotificationItem, type Reconciliation } from '../api'
import { Badge, Button, Notice, PageHeader } from '../components/ui'
import { money, shortDate } from '../lib/files'
import type { AppView } from '../ui-types'

const handoffStatusLabels: Record<string, string> = {
  pending: '等待顾问接单',
  accepted: '顾问已接单，正在复核',
  opinion_returned: '顾问意见待查看',
  adopted: '已采纳顾问意见',
  declined: '已记录暂不采纳',
  withdrawn: '已撤回',
}

const triggerLabels: Record<string, string> = {
  tenant_request: '租客主动申请',
  amount_over_5000: '争议金额超过 ¥5,000',
  litigation_or_arbitration: '已进入诉讼或仲裁',
  low_confidence_high_risk: '识别置信度较低且存在高风险条款',
}

const linkViews: AppView[] = ['overview', 'review', 'evidence', 'deposit', 'dispute', 'handoff', 'authority']

export function OverviewView({ caseId, onNavigate }: { caseId: string; onNavigate: (view: AppView) => void }) {
  const [reviews, setReviews] = useState<ContractReview[]>([])
  const [evidence, setEvidence] = useState<EvidenceResponse | null>(null)
  const [reconciliations, setReconciliations] = useState<Reconciliation[]>([])
  const [materials, setMaterials] = useState<DisputeMaterial[]>([])
  const [handoffs, setHandoffs] = useState<HandoffTask[]>([])
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const overviewGridRef = useRef<HTMLElement | null>(null)
  const lineGridRef = useRef<HTMLDivElement | null>(null)
  const notificationListRef = useRef<HTMLDivElement | null>(null)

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

  const syncNotificationScrollable = () => {
    const list = notificationListRef.current
    if (!list) return
    list.classList.toggle(
      'is-scrollable',
      window.innerWidth > 1180 && list.scrollHeight > list.clientHeight + 1,
    )
  }

  // Keep the notification card exactly as tall as the left-hand line cards.
  // The card then scrolls its own list instead of stretching the overview row.
  useEffect(() => {
    if (loading) return
    const grid = overviewGridRef.current
    const lines = lineGridRef.current
    if (!grid || !lines) return
    const syncHeight = () => {
      const next = Math.ceil(lines.getBoundingClientRect().height)
      if (next > 0) grid.style.setProperty('--overview-lines-height', `${next}px`)
      syncNotificationScrollable()
    }
    let frame = requestAnimationFrame(syncHeight)
    const schedule = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(syncHeight)
    }
    if (typeof ResizeObserver === 'undefined') {
      window.addEventListener('resize', schedule)
      return () => {
        cancelAnimationFrame(frame)
        window.removeEventListener('resize', schedule)
      }
    }
    const observer = new ResizeObserver(schedule)
    observer.observe(lines)
    window.addEventListener('resize', schedule)
    return () => {
      cancelAnimationFrame(frame)
      observer.disconnect()
      window.removeEventListener('resize', schedule)
    }
  }, [loading])

  // Adding / dismissing a notification can change whether the list overflows.
  useEffect(() => {
    if (loading) return
    const frame = requestAnimationFrame(syncNotificationScrollable)
    return () => cancelAnimationFrame(frame)
  }, [notifications, loading])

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
  const visibleNotifications = notifications.filter((item) => !item.dismissed_at && (item.case_id === caseId || item.case_id === null))
  const unreadCount = visibleNotifications.filter((item) => !item.read_at).length

  const nextStep = !review
    ? { label: '上传第一份租赁合同', view: 'review' as AppView, hint: '上传 PDF、图片或文本合同，先做本地规则审查。' }
    : !review.confirmed_at
      ? { label: '核对并确认合同审查', view: 'review' as AppView, hint: '确认审查结果后，押金金额才能用于核算。' }
      : archived.length === 0
        ? { label: '上传入住存证照片', view: 'evidence' as AppView, hint: '按玄关、客厅、卧室等区域上传并归档。' }
        : !reconciliation
          ? { label: '录入押金主张并生成核算', view: 'deposit' as AppView, hint: '逐项填写房东扣款主张、合同依据与存证。' }
          : !confirmed
            ? { label: '核对并确认押金核算', view: 'deposit' as AppView, hint: '确认参考返还区间后，才能组装争议材料。' }
            : material?.status !== 'confirmed'
              ? { label: '组装并确认争议材料', view: 'dispute' as AppView, hint: '选择通道，补全信息并导出可提交的文书。' }
              : null
  const showOnboarding = !review && archived.length === 0 && !reconciliation
  const reconciliationSuperseded = reconciliation?.status === 'superseded'
  const materialInvalidated = !material && materials.some((item) => item.status === 'invalidated')

  const patchNotification = async (id: string, payload: { read?: boolean; dismissed?: boolean }) => {
    try {
      const updated = await api.updateNotification(id, payload)
      setNotifications((rows) => rows.map((item) => (item.id === id ? updated : item)))
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '更新通知失败')
    }
  }

  const markAllRead = async () => {
    try {
      await api.markAllNotificationsRead()
      const now = new Date().toISOString()
      setNotifications((rows) => rows.map((item) => (item.read_at || item.dismissed_at ? item : { ...item, read_at: now })))
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '更新通知失败')
    }
  }

  return (
    <div className="view-stack">
      <PageHeader title="案件总览" description="查看四条业务线路的进度、推荐下一步和最近的处理结果。" />
      <Notice tone="error" message={error} onClose={() => setError('')} />

      {nextStep && !showOnboarding && (
        <section className="next-step-banner">
          <div>
            <span className="eyebrow">推荐下一步</span>
            <strong>{nextStep.label}</strong>
            <p>{nextStep.hint}</p>
          </div>
          <Button onClick={() => onNavigate(nextStep.view)}>去{nextStep.label}</Button>
        </section>
      )}

      {showOnboarding && (
        <section className="panel onboarding-panel">
          <h2>三步开始你的租赁案件</h2>
          <ol className="onboarding-steps">
            <li><span>1</span><div><strong>上传合同</strong><p>本地规则先找出风险，核对后再确认。</p></div><Button variant="secondary" onClick={() => onNavigate('review')}>上传合同</Button></li>
            <li><span>2</span><div><strong>记录入住存证</strong><p>按区域拍照归档，写入 SHA-256 哈希链。</p></div><Button variant="secondary" onClick={() => onNavigate('evidence')}>上传照片</Button></li>
            <li><span>3</span><div><strong>核算押金并整理材料</strong><p>录入房东主张，得到参考返还区间，再组装争议材料。</p></div><Button variant="secondary" onClick={() => onNavigate('deposit')}>去押金核算</Button></li>
          </ol>
        </section>
      )}

      {activeHandoff && (
        <section className="notice-banner notice-blue">
          <div className="notice-symbol">人</div>
          <div>
            <strong>{handoffStatusLabels[activeHandoff.status] ?? '人工复核处理中'}</strong>
            <p>触发原因：{triggerLabels[activeHandoff.trigger] ?? '系统记录的复核事项'}。</p>
          </div>
          <Button variant="ghost" onClick={() => onNavigate('handoff')}>查看交接</Button>
        </section>
      )}

      <section className="overview-grid" ref={overviewGridRef}>
        <div className="overview-lines" aria-label="业务线路">
          <div className="line-grid" ref={lineGridRef}>
            <button className="line-card line-red" onClick={() => onNavigate('review')}>
              <div className="line-card-top"><span className="line-number">01</span><Badge tone={review?.confirmed_at ? 'ok' : review ? 'medium' : 'neutral'}>{review?.confirmed_at ? '审查已确认' : review ? '审查待核对' : '尚未审查'}</Badge></div>
              <h3>合同审查</h3>
              <p>{review ? `${review.findings.length} 处风险，${review.missing_terms.length} 项待核对条款。` : '上传合同或试用合成示例，核对原文后可用大模型查找风险。'}</p>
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
              <div className="line-card-top"><span className="line-number">03</span><Badge tone={reconciliationSuperseded ? 'high' : confirmed ? 'ok' : reconciliation ? 'medium' : 'neutral'}>{reconciliationSuperseded ? `v${reconciliation!.revision} 已失效` : reconciliation ? `v${reconciliation.revision} ${confirmed ? '已确认' : '待确认'}` : '未核算'}</Badge></div>
              <h3>退租押金核算</h3>
              <p>{reconciliationSuperseded ? `旧核算已失效，已有 ${reconciliation!.result.claims.length} 条主张。${review?.confirmed_at ? '请重新生成核算。' : '请先确认最新合同审查，再重新生成核算。'}` : reconciliation ? `房东主张 ${money(reconciliation.result.total_claims)}，参考应退 ${money(reconciliation.result.refund_low)} 至 ${money(reconciliation.result.refund_high)}。` : '录入房东主张、合同依据与存证证据。'}</p>
              <div className="line-card-foot"><span>{reconciliation ? `${reconciliation.result.claims.length} 条主张` : '尚未录入主张'}</span><span>{reconciliationSuperseded ? '需重新生成核算' : '查看逐项对照'}</span></div>
            </button>

            <button className="line-card line-blue" onClick={() => onNavigate('dispute')}>
              <div className="line-card-top"><span className="line-number">04</span><Badge tone={material?.status === 'confirmed' ? 'ok' : materialInvalidated ? 'medium' : 'neutral'}>{material?.status === 'confirmed' ? '材料已确认' : material?.status === 'draft' ? '材料草稿' : materialInvalidated ? '旧材料已失效' : '等待核算'}</Badge></div>
              <h3>争议材料</h3>
              <p>{materialInvalidated ? '上游材料变化后旧文书已失效，重新组装会沿用你上次补充的信息与手工时间线。' : '按所选通道整理证据目录、事实时间线、文书草稿和提交要求。'}</p>
              <div className="line-card-foot"><span>{materialInvalidated ? '需重新组装' : confirmed ? '核算版本已锁定' : '先确认核算'}</span><span>{material ? `已生成 ${shortDate(material.created_at)}` : materialInvalidated ? '查看并重新组装' : '查看通道要求'}</span></div>
            </button>
          </div>
        </div>

        <aside className="panel overview-notifications" aria-label="站内通知">
          <div className="panel-head">
            <div><span className="eyebrow">站内通知</span><h2>最近的处理结果 {unreadCount > 0 && <Badge tone="high">{unreadCount} 条未读</Badge>}</h2></div>
            {unreadCount > 0 && <Button variant="ghost" onClick={() => void markAllRead()}>全部标为已读</Button>}
          </div>
          <div ref={notificationListRef} className="notification-list" role="region" aria-label="最近的处理结果列表" tabIndex={0}>
            {visibleNotifications.map((item) => (
              <div className={`notification-row ${item.read_at ? 'is-read' : 'is-unread'}`} key={item.id}>
                <div className="notification-copy">
                  <small>{shortDate(item.created_at)}{!item.read_at && <span className="unread-dot">未读</span>}</small>
                  <p>{item.message}</p>
                </div>
                <div className="notification-actions">
                  {item.link_view && linkViews.includes(item.link_view as AppView) && (
                    <button type="button" className="text-link" onClick={() => onNavigate(item.link_view as AppView)}>查看</button>
                  )}
                  {!item.read_at && <button type="button" className="text-link" onClick={() => void patchNotification(item.id, { read: true })}>标为已读</button>}
                  <button type="button" className="text-link" onClick={() => void patchNotification(item.id, { dismissed: true })}>忽略</button>
                </div>
              </div>
            ))}
            {visibleNotifications.length === 0 && <p className="empty-note">暂时没有站内通知。后台任务完成、核算确认或交接状态变化时会在这里留下消息。</p>}
          </div>
        </aside>
      </section>
    </div>
  )
}
