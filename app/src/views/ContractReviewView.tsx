import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ApiError, type ContractReview, type GuidanceAnswer, type ProcessingJob, type SemanticCommand } from '../api'
import { Badge, Button, ConfirmCheck, PageActions } from '../components/ui'
import { SemanticPanel } from './SemanticPanel'
import { ReviewAssistant } from './ReviewAssistant'
import { ReviewGuidancePanel } from './ReviewGuidancePanel'
import { fullDate, money, openDownload } from '../lib/files'
import type { AppView } from '../ui-types'

const riskLabels = { high: '高风险', medium: '中风险', low: '低风险' } as const
const tone = { high: 'high', medium: 'medium', low: 'low' } as const

export function ContractReviewView({
  caseId,
  onNavigate,
}: {
  caseId: string
  onNavigate: (view: AppView) => void
}) {
  const [reviews, setReviews] = useState<ContractReview[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [findingId, setFindingId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [reviewing, setReviewing] = useState(false)
  const [job, setJob] = useState<ProcessingJob | null>(null)
  const [amountsReviewed, setAmountsReviewed] = useState(false)
  const [pageText, setPageText] = useState('')
  const [editingPage, setEditingPage] = useState(1)
  const [assistantPanel, setAssistantPanel] = useState<'agent' | 'semantic' | 'guidance' | null>(null)
  const [guidanceBusy, setGuidanceBusy] = useState(false)
  const [guidanceError, setGuidanceError] = useState('')
  const inputRef = useRef<HTMLInputElement | null>(null)
  const guidanceRequestRef = useRef<{ key: string; requestId: string } | null>(null)

  const load = async (preferred?: string) => {
    try {
      const rows = await api.listContractReviews(caseId)
      setReviews(rows)
      setActiveId((current) => preferred ?? current ?? rows[0]?.id ?? null)
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取合同审查记录')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [caseId])

  const active = reviews.find((item) => item.id === activeId) ?? reviews[0] ?? null
  const finding = useMemo(
    () => active?.findings.find((item, i) => `${active.id}-${active.revision}-${item.rule_id}-${i}` === findingId) ?? active?.findings[0] ?? null,
    [active, findingId],
  )

  useEffect(() => {
    if (!active) return
    const page = active.pages.find((item) => item.page === editingPage) ?? active.pages[0]
    if (page) {
      setEditingPage(page.page)
      setPageText(page.text)
    }
  }, [active?.id, active?.revision, active?.updated_at])

  useEffect(() => {
    setAssistantPanel(null)
    setGuidanceError('')
  }, [active?.id, active?.revision])

  useEffect(() => {
    if (assistantPanel !== 'guidance') setGuidanceError('')
  }, [assistantPanel])

  const waitForReview = async (reviewId: string, firstJob?: ProcessingJob) => {
    if (firstJob) setJob(firstJob)
    for (let attempt = 0; attempt < 150; attempt += 1) {
      await new Promise((resolve) => window.setTimeout(resolve, 1200))
      const currentJob = firstJob ? await api.getProcessingJob(firstJob.id) : null
      setJob(currentJob)
      const current = await api.getContractReview(reviewId)
      setReviews((rows) => [current, ...rows.filter((item) => item.id !== current.id)])
      if (current.status === 'completed') {
        setActiveId(current.id)
        if (current.pages.some(p => p.needs_review)) setNotice('审查完成，有页面需核对识别结果，请特别检查金额和日期。')
        else if (current.agent?.reason === 'deposit_conflict') setNotice('发现多笔押金，请先核对原文。')
        else if (current.agent?.status === 'unavailable' || current.agent?.status === 'failed') setNotice('规则审查已完成，自动核对暂停。')
        else setNotice('审查完成，可以查看风险并确认。')
        return
      }
      if (current.status === 'failed' || currentJob?.status === 'failed') {
        throw new Error(currentJob?.error || '合同处理失败')
      }
    }
    throw new Error('任务仍在处理中，请稍后重新进入页面查看')
  }

  const uploadAndReview = async (file?: File) => {
    if (!file) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const stored = await api.uploadFile(caseId, 'contract', file)
      const started = await api.startContractReview(caseId, stored.id, crypto.randomUUID())
      setReviews((rows) => [started.review, ...rows.filter((item) => item.id !== started.review.id)])
      setActiveId(started.review.id)
      await waitForReview(started.review.id, started.job)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : '合同上传失败')
    } finally {
      setBusy(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const historical = active?.id !== reviews[0]?.id
  const currentPage = active?.pages.find(page => page.page === editingPage)
  const hints = currentPage?.amount_hints ?? []
  useEffect(() => setAmountsReviewed(false), [editingPage, active?.id, active?.revision, pageText])
  const dirty = pageText !== (active?.pages.find(p => p.page === editingPage)?.text ?? '')
  const plan = active?.agent
  const semanticView = plan && plan.status !== 'unavailable' && plan.status !== 'failed' ? plan.semantic : null
  const planRunId = plan && plan.status !== 'unavailable' ? plan.runId : null
  useEffect(() => {
    setGuidanceError('')
  }, [active?.id, planRunId])
  const depositConflict = plan && plan.status !== 'unavailable'
    ? plan.todos.find(todo => todo.kind === 'resolve_deposit')
    : undefined
  const pendingPages = active?.pages.filter(page => page.needs_review).length ?? 0
  const agentSummary = !plan ? '未生成核对计划'
    : plan.status === 'unavailable' || plan.status === 'failed' ? '自动核对暂停'
      : pendingPages > 0 ? `先修正 ${pendingPages} 个待核对页面`
        : depositConflict ? `押金有 ${depositConflict.options.length} 个候选，需选择`
          : plan.depositFen === null ? '押金金额待补充'
            : plan.selectedOptionId ? `已选押金 ${money(plan.depositFen / 100)}`
              : `合同押金 ${money(plan.depositFen / 100)}`
  const semanticSummary = semanticView
    ? ({
        ready: '待你决定是否复核',
        blocked: '当前资料不满足外发条件',
        asking: '有 1 个追问待回答',
        done: '本轮复核已结束',
        fallback: '已降级为本地核对',
      } as const)[semanticView.status]
    : '不适用'
  const guidanceAvailable = !!plan && plan.status !== 'unavailable' && plan.status !== 'failed'
  const guidanceView = plan && plan.status !== 'unavailable' && plan.status !== 'failed' ? plan.guidance ?? null : null
  const guidanceSummary = !guidanceAvailable ? '不适用'
    : !guidanceView ? '未生成'
      : ({
          asking: '有 1 个追问待回答',
          available: '已记录可提供',
          unresolved: '暂未找到相关材料',
          outdated: '建议已过期，可重新生成',
        } as const)[guidanceView.status] ?? '待核对'
  const guidanceBlocked = pendingPages > 0 || dirty || active?.status !== 'completed'
  const guidanceBlockNote = pendingPages > 0
    ? '当前有页面待核对，请先修正并保存合同文字，再生成下一步建议。'
    : dirty
      ? '文字已修改，请先保存修正，再生成下一步建议。'
      : active && active.status !== 'completed'
        ? '审查尚未完成，完成后再生成下一步建议。'
        : ''
  const blocked = historical || dirty || active?.status !== 'completed' ||
    plan?.status === 'unavailable' || plan?.status === 'failed' ||
    plan?.reason === 'deposit_conflict' || active?.pages.some(p => p.needs_review)

  const choose = async (todoId: string, optionId: string) => {
    if (!active || !plan || plan.status === 'unavailable' || busy || historical || dirty) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const updated = await api.resolveDeposit(active.id, plan, todoId, optionId)
      setReviews(rows => rows.map(row => row.id === updated.id ? updated : row))
      setNotice('已记录押金选择。请核对其他条款，再确认本次审查。')
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 409) await load()
      setError(reason instanceof ApiError ? reason.message : '押金选择未保存，请重试。')
    } finally {
      setBusy(false)
    }
  }

  const semantic = async (command: SemanticCommand) => {
    if (!active || !plan || plan.status === 'unavailable' || busy || historical || dirty || active.confirmed_at) return
    setBusy(true)
    setReviewing(true)
    setError('')
    setNotice('')
    try {
      const updated = await api.semanticReview(active.id, plan, command)
      setReviews(rows => rows.map(row => row.id === updated.id ? updated : row))
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 409) await load()
      setError(reason instanceof ApiError ? reason.message : '复核未完成，请刷新核对。')
    } finally {
      setBusy(false)
      setReviewing(false)
    }
  }

  const guidanceRequestId = (key: string) => {
    if (guidanceRequestRef.current?.key !== key) {
      guidanceRequestRef.current = { key, requestId: crypto.randomUUID() }
    }
    return guidanceRequestRef.current.requestId
  }

  const requestGuidance = async (goal: string, syntheticConsent: boolean) => {
    if (!active || !plan || plan.status === 'unavailable' || plan.status === 'failed' || busy || historical || dirty || pendingPages > 0 || active.status !== 'completed' || active.confirmed_at) return false
    const text = goal.trim()
    if (!text) return false
    const requestId = guidanceRequestId(['request_guidance', active.id, plan.runId, plan.inputRev, plan.progressRev, text, syntheticConsent].join('|'))
    setBusy(true)
    setGuidanceBusy(true)
    setError('')
    setNotice('')
    setGuidanceError('')
    try {
      const updated = await api.requestGuidance(active.id, plan, text, syntheticConsent, requestId)
      guidanceRequestRef.current = null
      setReviews(rows => rows.map(row => row.id === updated.id ? updated : row))
      const next = updated.agent && updated.agent.status !== 'unavailable' && updated.agent.status !== 'failed'
        ? updated.agent.guidance ?? null
        : null
      if (!next) {
        setGuidanceError('当前目标没有生成可执行的下一步建议，请换一种说法，例如核对押金、签署版本或自然损耗责任')
        return false
      }
      setNotice('已更新下一步建议。')
      return true
    } catch (reason) {
      const message = reason instanceof ApiError ? reason.message : '下一步建议未生成，请稍后重试。'
      if (reason instanceof ApiError && reason.status === 409) await load()
      setError(message)
      setGuidanceError(message)
      return false
    } finally {
      setBusy(false)
      setGuidanceBusy(false)
    }
  }

  const answerGuidance = async (questionId: string, answer: GuidanceAnswer) => {
    if (!active || !plan || plan.status === 'unavailable' || plan.status === 'failed' || busy || historical || dirty || pendingPages > 0 || active.status !== 'completed' || active.confirmed_at) return false
    const requestId = guidanceRequestId(['answer_question', active.id, plan.runId, plan.inputRev, plan.progressRev, questionId, answer].join('|'))
    setBusy(true)
    setGuidanceBusy(true)
    setError('')
    setNotice('')
    setGuidanceError('')
    try {
      const updated = await api.answerGuidance(active.id, plan, questionId, answer, requestId)
      guidanceRequestRef.current = null
      setReviews(rows => rows.map(row => row.id === updated.id ? updated : row))
      const next = updated.agent && updated.agent.status !== 'unavailable' && updated.agent.status !== 'failed'
        ? updated.agent.guidance ?? null
        : null
      setNotice(
        !next ? '回答已记录，但当前没有可执行的下一步建议。'
          : next.status === 'asking' ? '已记录回答，请继续回答下一个问题。'
            : next.status === 'available' ? '已记录回答，请按下一步提示归档对应材料。'
              : next.status === 'unresolved' ? '已记录回答，请查看下一步提示。'
                : '已记录回答，但建议已过期，请重新生成。',
      )
      return true
    } catch (reason) {
      const message = reason instanceof ApiError ? reason.message : '回答未保存，请稍后重试。'
      if (reason instanceof ApiError && reason.status === 409) await load()
      setError(message)
      setGuidanceError(message)
      return false
    } finally {
      setBusy(false)
      setGuidanceBusy(false)
    }
  }

  const correctPage = async () => {
    if (!active || !pageText.trim()) return
    setBusy(true)
    setNotice('')
    setError('')
    try {
      const updated = await api.correctReviewPage(active, editingPage, pageText, amountsReviewed)
      setReviews((rows) => rows.map((item) => (item.id === updated.id ? updated : item)))
      setNotice('页面文字已更新，风险结果已按当前文本重新计算。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '页面文字保存失败')
    } finally {
      setBusy(false)
    }
  }

  const confirm = async () => {
    if (!active) return
    setBusy(true)
    setNotice('')
    setError('')
    try {
      const updated = await api.confirmReview(active)
      setReviews((rows) => rows.map((item) => (item.id === updated.id ? updated : item)))
      setNotice('当前审查结果已确认，可以导出修订函。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '确认失败')
    } finally {
      setBusy(false)
    }
  }

  const exportLetter = async () => {
    if (!active) return
    setBusy(true)
    setNotice('')
    setError('')
    try {
      const file = await api.exportRevisionLetter(active.id)
      openDownload(file.download_url)
      setNotice('修订函 PDF 已生成，下载链接十分钟内有效。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '导出失败')
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <div className="content-loading">正在读取合同审查…</div>

  return (
    <div className="view-stack">
      <input ref={inputRef} className="visually-hidden" type="file" accept=".pdf,.txt,.md,image/*" onChange={(event) => void uploadAndReview(event.target.files?.[0])} />
      {active && (
        <PageActions>
          <Button disabled={busy} onClick={() => inputRef.current?.click()}>{busy ? '处理中…' : '上传新版合同'}</Button>
        </PageActions>
      )}

      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}
      {job && job.status !== 'completed' && job.status !== 'failed' && (
        <div className="notice-banner notice-blue">
          <div className="notice-symbol">{job.progress}%</div>
          <div><strong>后台正在处理合同</strong><p>当前阶段：{job.stage}。可以离开页面，Worker 会继续执行。</p></div>
        </div>
      )}

      {!active ? (
        <section className="empty-state panel">
          <img className="empty-photo" src="/media/review-signing.jpg" alt="手写签署文件的装饰示意图" />
          <p className="empty-photo-cap">装饰示意图，非案件证据</p>
          <Badge tone="neutral">尚未上传合同</Badge>
          <strong>从合同照片或 PDF 开始</strong>
          <p>支持 PDF、图片和文本，单份合同最多 20 页，单个文件不超过 25 MB。</p>
          <Button disabled={busy} onClick={() => inputRef.current?.click()}>选择合同文件</Button>
        </section>
      ) : (
        <>
          <section className="panel review-summary-panel">
            <div className="panel-head">
              <div><span className="eyebrow">当前审查 · 修订号 {active.revision}</span><h2>{active.findings.length} 处风险 · {active.missing_terms.length} 项缺失条款</h2></div>
              <Badge tone={active.confirmed_at ? 'ok' : active.status === 'completed' ? 'medium' : 'info'}>{active.confirmed_at ? '已确认' : active.status === 'completed' ? '待核对' : active.status}</Badge>
            </div>
            <div className="meta-strip">
              <span>识别页面 {active.pages.length}</span>
              <span>待核对 {active.pages.filter((page) => page.needs_review).length}</span>
              <span>规则 {active.findings[0]?.rule_version ?? '服务端规则'}</span>
              <span>{fullDate(active.updated_at)}</span>
            </div>
            <div className="button-row">
              <Button variant="secondary" disabled={busy || blocked || !!active.confirmed_at} onClick={confirm}>确认当前审查结果</Button>
              <Button disabled={busy || historical || dirty || !active.confirmed_at} onClick={exportLetter}>导出修订函 PDF</Button>
              <Button variant="ghost" disabled={busy || historical || dirty} onClick={() => { void api.createHandoff(caseId, 'tenant_request').then(() => onNavigate('handoff')).catch((reason) => setError(reason instanceof ApiError ? reason.message : '创建交接失败')) }}>请求人工复核</Button>
            </div>
          </section>

          {reviews.length > 1 && (
            <div className="segmented">
              {reviews.map((item) => <button key={item.id} disabled={busy} className={item.id === active.id ? 'active' : ''} onClick={() => { setNotice(''); setError(''); setActiveId(item.id) }}>修订 r{item.revision} · {item.status}</button>)}
            </div>
          )}

          {historical ? <div className="binding-note">这是历史合同，请切换到最新合同进行核对。</div> : null}
          {!historical && !active.confirmed_at && plan && (
            <section className="panel assistant-dock" aria-label="辅助核对">
              <div className="assistant-dock-head">
                <div className="assistant-dock-copy">
                  <span className="eyebrow">辅助核对 · 按需展开</span>
                  <p><strong>Agent：</strong>{agentSummary}<span className="assistant-dock-sep"> · </span><strong>模型建议：</strong>{semanticSummary}<span className="assistant-dock-sep"> · </span><strong>下一步建议：</strong>{guidanceSummary}</p>
                </div>
                <div className="assistant-dock-actions">
                  <Button
                    variant={assistantPanel === 'agent' ? 'secondary' : 'ghost'}
                    aria-expanded={assistantPanel === 'agent'}
                    onClick={() => setAssistantPanel(assistantPanel === 'agent' ? null : 'agent')}
                  >
                    {assistantPanel === 'agent' ? '收起押金核对' : '展开押金核对'}
                  </Button>
                  {semanticView && (
                    <Button
                      variant={assistantPanel === 'semantic' ? 'secondary' : 'ghost'}
                      aria-expanded={assistantPanel === 'semantic'}
                      onClick={() => setAssistantPanel(assistantPanel === 'semantic' ? null : 'semantic')}
                    >
                      {assistantPanel === 'semantic' ? '收起模型建议' : '展开模型建议'}
                    </Button>
                  )}
                  {guidanceAvailable && (
                    <Button
                      variant={assistantPanel === 'guidance' ? 'secondary' : 'ghost'}
                      aria-expanded={assistantPanel === 'guidance'}
                      onClick={() => setAssistantPanel(assistantPanel === 'guidance' ? null : 'guidance')}
                    >
                      {assistantPanel === 'guidance' ? '收起下一步建议' : '展开下一步建议'}
                    </Button>
                  )}
                </div>
              </div>
              {assistantPanel === 'agent' && (
                <div className="assistant-dock-body">
                  <ReviewAssistant review={active} disabled={busy || dirty} onChoose={choose} />
                </div>
              )}
              {assistantPanel === 'semantic' && semanticView && (
                <div className="assistant-dock-body">
                  <SemanticPanel key={planRunId ?? undefined} view={semanticView} confirmed={false}
                    working={reviewing} disabled={busy || dirty} onSubmit={semantic} />
                </div>
              )}
              {assistantPanel === 'guidance' && guidanceAvailable && (
                <div className="assistant-dock-body">
                  <ReviewGuidancePanel
                    key={`${active.id}:${planRunId ?? 'none'}`}
                    review={active}
                    disabled={busy || guidanceBlocked}
                    working={guidanceBusy}
                    blockedNote={guidanceBlockNote}
                    error={guidanceError}
                    onRequest={requestGuidance}
                    onAnswer={answerGuidance}
                  />
                </div>
              )}
            </section>
          )}
          {dirty && <div className="binding-note">文字已修改，请保存修正后再选择金额或确认审查。</div>}

          <div className="doc-desk">
            <section className="doc-sheet panel">
              <div className="doc-sheet-head">
                <h2>合同原文</h2>
                <Badge tone={active.pages[editingPage - 1]?.needs_review ? 'medium' : 'neutral'}>请对照原件核对金额和日期</Badge>
              </div>
              <div className="page-chips" role="tablist" aria-label="合同页面">
                {active.pages.map((page) => (
                  <button
                    key={page.page}
                    type="button"
                    role="tab"
                    aria-selected={editingPage === page.page}
                    className={`page-chip ${editingPage === page.page ? 'active' : ''}`}
                    onClick={() => { setEditingPage(page.page); setPageText(page.text) }}
                  >
                    第 {page.page} 页 {page.needs_review ? '· 待核对' : ''}
                  </button>
                ))}
              </div>
              {currentPage?.amount_retry_failed && <p role="alert">金额局部识别失败，请核对原件。</p>}
              {hints.length > 0 && <section className="amount-review" aria-label="本页金额识别结果">
                <strong>局部金额识别 · 第 {editingPage} 页</strong>
                <p>仅供对照。下列读数来自同一张图的不同裁切，不会自动参与核算。</p>
                {hints.map((hint, i) => <figure key={i}>
                  <figcaption>
                    {hint.field === 'monthly_rent' ? '月租' : '押金'} · {hint.candidate_fen === null
                      ? '读数不稳定'
                      : <>候选 <strong>{money(hint.candidate_fen / 100)}</strong>（{hint.votes}/{hint.attempts} 次）</>}
                  </figcaption>
                  <img src={`/api/v1/contract-reviews/${active.id}/pages/${editingPage}/amounts/${i}`}
                    alt="合同金额原图局部，加载失败时请核对本地原件" />
                  {hint.variants.filter(v => v.fen !== hint.candidate_fen).map(v =>
                    <p key={v.fen}>另有读数 {money(v.fen / 100)}（{v.votes} 次），请核对手写数字。</p>
                  )}
                </figure>)}
                {currentPage?.ocr_text && <details><summary>初次识别文字</summary><pre>{currentPage.ocr_text}</pre></details>}
                <p>请按原件修正下方文字，保留金额单位“元”。看不清时请补充清晰原件。</p>
              </section>}
              <label className="doc-textarea-label">
                第 {editingPage} 页文本
                <textarea readOnly={historical || busy} rows={16} value={pageText} onChange={(event) => setPageText(event.target.value)} />
              </label>
              {hints.length > 0 && !historical && <ConfirmCheck checked={amountsReviewed} disabled={busy}
                onChange={setAmountsReviewed}>我已对照原件核对本页金额和日期，确认保存本页修正。</ConfirmCheck>}
              <div className="doc-sheet-actions">
                <Button disabled={busy || historical || !pageText.trim() || (hints.length > 0 && !amountsReviewed)} onClick={correctPage}>保存修正并重新分析</Button>
                <span className="doc-sheet-note">重新分析会清除押金选择，并使旧核算和材料失效。</span>
              </div>
            </section>

            <aside className="doc-side">
              <section className="risk-rail panel">
                <div className="summary-ribbon">
                  <div><strong>{active.findings.length} 处风险</strong><span>按高风险优先排列</span></div>
                  <div className="risk-counts">
                    <span className="count-high">高 {active.findings.filter((item) => item.risk_level === 'high').length}</span>
                    <span className="count-medium">中 {active.findings.filter((item) => item.risk_level === 'medium').length}</span>
                    <span className="count-low">低 {active.findings.filter((item) => item.risk_level === 'low').length}</span>
                  </div>
                </div>
                <div className="risk-list">
                  {active.findings.map((item, i) => (
                    <button key={`${active.id}-${active.revision}-${item.rule_id}-${i}`} className={`risk-row ${finding === item ? 'active' : ''}`} onClick={() => setFindingId(`${active.id}-${active.revision}-${item.rule_id}-${i}`)}>
                      <span className={`risk-station risk-${item.risk_level}`} />
                      <span className="risk-row-copy"><small>{item.rule_id} · {item.locator} · 第 {item.page} 页</small><strong>{item.title}</strong><span>置信度 {item.confidence.toFixed(2)}</span></span>
                      <span className="risk-row-level">{riskLabels[item.risk_level]}</span>
                    </button>
                  ))}
                </div>
                <div className="missing-terms">
                  <div className="missing-title"><span className="missing-station" /><div><strong>合同没有写清的内容</strong></div></div>
                  {active.missing_terms.map((item) => <div className="missing-row" key={item.key}><span>{item.label}</span><Badge tone="low">建议补谈</Badge></div>)}
                </div>
              </section>

              <section className="risk-card panel">
                {finding ? (
                  <>
                    <div className="risk-card-head"><div><span className="eyebrow">{finding.rule_id} · {riskLabels[finding.risk_level]}</span><h2>{finding.title}</h2></div><Badge tone={tone[finding.risk_level]}>置信度 {finding.confidence.toFixed(2)}</Badge></div>
                    <div className="meta-strip"><span>{finding.locator}</span><span>第 {finding.page} 页</span><span>规则 {finding.rule_version}</span></div>
                    <div className="evidence-block"><span className="block-label">合同原文</span><blockquote>{finding.quote}</blockquote></div>
                    <div className="card-grid"><article><span className="block-label">为什么是风险</span><p>{finding.why}</p></article><article><span className="block-label">依据与边界</span><p>{finding.basis}</p><small>规则引用，不构成法律意见</small></article></div>
                    <div className="suggestion-box"><span className="block-label">建议表述</span><p>{finding.suggestion}</p><button className="copy-button" onClick={() => navigator.clipboard?.writeText(finding.suggestion)}>复制建议表述</button></div>
                    <div className="keep-evidence"><span className="block-label">应留证据</span><div className="chip-row">{finding.evidence.map((item) => <span className="evidence-chip" key={item}>{item}</span>)}</div></div>
                  </>
                ) : <div className="empty-state"><strong>规则没有命中风险条款</strong><p>仍需核对缺失条款和全部合同原文，规则结果只覆盖当前规则库。</p></div>}
              </section>
            </aside>
          </div>
        </>
      )}
    </div>
  )
}
