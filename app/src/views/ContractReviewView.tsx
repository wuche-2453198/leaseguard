import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowDown, ArrowUp, Check, Copy, FilePlus2, FileText, ScanLine, Upload } from 'lucide-react'
import demoText from '../contract-risks.txt?raw'
import { api, ApiError, type ServerCase, type ContractReview, type GuidanceAnswer, type ProcessingJob, type RiskFinding, type SemanticCommand, type ServerFile } from '../api'
import { Badge, Button, ConfirmCheck, DownloadLink, Modal, Notice, PageActions } from '../components/ui'
import { RiskScanPanel } from './RiskScanPanel'
import { SemanticPanel } from './SemanticPanel'
import { ReviewAssistant } from './ReviewAssistant'
import { ReviewGuidancePanel } from './ReviewGuidancePanel'
import { fullDate, money, openDownload } from '../lib/files'
import { randomUuid } from '../lib/ids'
import type { AppView } from '../ui-types'

const riskLabels = { high: '高风险', medium: '中风险', low: '低风险' } as const
const tone = { high: 'high', medium: 'medium', low: 'low' } as const

function sourceLabel(item: RiskFinding) {
  if (item.explanation_kind === 'model_verified') return item.matched_rules?.length ? '模型与规则' : '模型发现'
  return '本地规则'
}

function shortLocator(locator: string) {
  return locator.match(/^第[一二三四五六七八九十百零〇0-9]+条/)?.[0] ?? locator
}

const stageLabels: Record<string, string> = {
  queued: '排队等待处理',
  started: '开始处理',
  extract: '解析 PDF 并提取文字',
  extract_fields: '提取合同字段',
  rule_match: '匹配本地规则',
  retry_wait: '等待重试',
  completed: '处理完成',
  failed: '处理失败',
  cancelled: '已取消',
}

export function ContractReviewView({
  caseId,
  caseTitle,
  caseDemo,
  onNavigate,
  onDemoCreated,
}: {
  caseId: string
  caseTitle?: string
  caseDemo?: boolean
  onNavigate: (view: AppView) => void
  onDemoCreated: (created: ServerCase) => void
}) {
  const [reviews, setReviews] = useState<ContractReview[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [findingId, setFindingId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [pending, setBusy] = useState(false)
  const [demoBusy, setDemoBusy] = useState(false)
  const [demoConfirmOpen, setDemoConfirmOpen] = useState(false)
  const [retryConfirmOpen, setRetryConfirmOpen] = useState(false)
  const [exportedLetter, setExportedLetter] = useState<ServerFile | null>(null)
  const [retryContext, setRetryContext] = useState({ historical: false, latestConfirmed: false, confirmedReconciliations: 0, confirmedMaterials: 0 })
  const [filter, setFilter] = useState('全部')
  const [copied, setCopied] = useState('')
  const textRef = useRef<HTMLTextAreaElement>(null)
  const detailRef = useRef<HTMLElement>(null)
  const listRef = useRef<HTMLElement>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [scanning, setScanning] = useState(false)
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
  const visible = useMemo(() => active?.findings.filter(item => filter === '全部' || sourceLabel(item) === filter) ?? [], [active, filter])
  const finding = useMemo(
    () => active && (visible.find((item, i) => `${active.id}-${active.revision}-${item.rule_id}-${i}` === findingId) ?? visible[0] ?? null),
    [active, visible, findingId],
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
    setFilter('全部')
    setCopied('')
    setFindingId(null)
    setAssistantPanel(null)
    setGuidanceError('')
  }, [active?.id, active?.revision])

  useEffect(() => {
    if (assistantPanel !== 'guidance') setGuidanceError('')
  }, [assistantPanel])

  const processing = active?.status === 'queued' || active?.status === 'running' || active?.status === 'retrying'
  const remoteScan = active?.agent?.status !== 'unavailable' && active?.agent?.riskScan?.status === 'running'
  const busy = pending || remoteScan || processing

  // Restore an in-flight job after navigating away without resubmitting the contract.
  useEffect(() => {
    if (!active || (!processing && !remoteScan)) return
    const id = active.id
    let cancelled = false
    let timer: number
    const refresh = async () => {
      try {
        const current = await api.getContractReview(id)
        if (cancelled) return
        setReviews(rows => rows.map(row => row.id === id ? current : row))
        if (current.status === 'failed') setError(current.error || '合同处理失败，请查看失败原因后重试或改用文本版。')
        if (current.status === 'completed' && processing) {
          if (current.pages.some(p => p.needs_review)) setNotice('请先核对标记页面，特别是金额和日期。')
          else if (current.agent?.reason === 'deposit_conflict') setNotice('发现多笔押金，请先核对原文。')
        }
        if (processing && job?.id && current.status !== 'completed') {
          const latest = await api.getProcessingJob(job.id)
          if (cancelled) return
          setJob(latest)
          if (latest.status === 'failed') {
            setError(latest.error || '合同处理失败，请查看失败原因后重试或改用文本版。')
            return
          }
        }
      } catch (reason) {
        if (!cancelled) setError(reason instanceof ApiError ? reason.message : '无法读取审查进度，请刷新。')
      }
      if (!cancelled) timer = window.setTimeout(refresh, 1500)
    }
    timer = window.setTimeout(refresh, 900)
    return () => { cancelled = true; window.clearTimeout(timer) }
  }, [active?.id, processing, remoteScan, job?.id])

  const tryDemo = async () => {
    if (busy) return
    setDemoBusy(true)
    setBusy(true)
    setError('')
    try {
      const now = new Date()
      const stamp = `${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')} ${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`
      const created = await api.createCase(`模型审查示例 · 演示 ${stamp}`, { schemaVersion: 2, demo: true })
      const file = new File([demoText], '合成租约.txt', { type: 'text/plain' })
      const stored = await api.uploadFile(created.id, 'contract', file)
      await api.startContractReview(created.id, stored.id, randomUuid())
      onDemoCreated(created)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : '创建示例失败，请稍后重试。')
    } finally {
      setBusy(false)
      setDemoBusy(false)
      setDemoConfirmOpen(false)
    }
  }

  const retryReview = async () => {
    if (!active || busy) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const started = await api.startContractReview(caseId, active.file_id, randomUuid())
      setReviews((rows) => [started.review, ...rows.filter((item) => item.id !== started.review.id)])
      setActiveId(started.review.id)
      setJob(started.job)
      setRetryConfirmOpen(false)
      const invalidated = started.invalidated
      if (invalidated && (invalidated.reconciliations > 0 || invalidated.materials > 0)) {
        setNotice(`已生成新的当前合同审查。原有 ${invalidated.reconciliations} 份押金核算和 ${invalidated.materials} 份争议材料的确认已失效，请重新核对并确认。`)
      }
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '重试失败，请稍后再试')
    } finally {
      setBusy(false)
    }
  }

  const requestRetry = async () => {
    if (!active || busy) return
    let confirmedReconciliations = 0
    let confirmedMaterials = 0
    try {
      const [reconciliationRows, materialRows] = await Promise.all([
        api.listReconciliations(caseId),
        api.listMaterials(caseId),
      ])
      confirmedReconciliations = reconciliationRows.filter((item) => item.status === 'confirmed').length
      confirmedMaterials = materialRows.filter((item) => item.status === 'confirmed').length
    } catch {
      // A failed lookup must not silently bypass the warning; assume there is downstream data.
      confirmedReconciliations = 1
    }
    const latest = reviews[0]
    const latestConfirmed = Boolean(latest?.confirmed_at)
    if (!historical && !latestConfirmed && confirmedReconciliations === 0 && confirmedMaterials === 0) {
      void retryReview()
      return
    }
    setRetryContext({ historical, latestConfirmed, confirmedReconciliations, confirmedMaterials })
    setRetryConfirmOpen(true)
  }

  const uploadAndReview = async (file?: File) => {
    if (!file) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const stored = await api.uploadFile(caseId, 'contract', file)
      const started = await api.startContractReview(caseId, stored.id, randomUuid())
      setReviews((rows) => [started.review, ...rows.filter((item) => item.id !== started.review.id)])
      setActiveId(started.review.id)
      setJob(started.job)
      const invalidated = started.invalidated
      if (invalidated && (invalidated.reconciliations > 0 || invalidated.materials > 0)) {
        setNotice(`新合同审查已提交。原有 ${invalidated.reconciliations} 份押金核算和 ${invalidated.materials} 份争议材料的确认已失效，请重新核对并确认。`)
      }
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
  const dirty = pageText !== (currentPage?.text ?? '')
  const plan = active?.agent
  const scan = plan && plan.status !== 'unavailable' && plan.status !== 'failed' ? plan.riskScan : null
  const added = active?.findings.filter(item => sourceLabel(item) === '模型发现').length ?? 0
  const locked = historical ? '历史版本仅供查看，请切换到最新合同。'
    : active?.confirmed_at ? '已确认的合同不会自动重审。如需使用模型，请上传新版或新建示例案件。'
    : plan?.status === 'unavailable' && plan.reason === 'too_long' ? '合同超过 12,000 字，请拆分后审查。'
    : plan?.status === 'unavailable' || plan?.status === 'failed' ? '当前合同无法生成核对计划，请检查原文或申请人工复核。' : ''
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
  const demoCase = caseDemo ?? (caseTitle ? caseTitle.includes('示例') : false)
  const semanticSummary = !demoCase ? '演示功能（仅合成材料）'
    : semanticView
    ? ({
        ready: '待你决定是否复核',
        blocked: '暂无可用追问',
        asking: '有 1 个追问待回答',
        done: '本轮复核已结束',
        fallback: '已降级为本地核对',
      } as const)[semanticView.status]
    : '不适用'
  const guidanceAvailable = !!plan && plan.status !== 'unavailable' && plan.status !== 'failed'
  const guidanceView = plan && plan.status !== 'unavailable' && plan.status !== 'failed' ? plan.guidance ?? null : null
  const guidanceSummary = !demoCase ? '演示功能（仅合成材料）'
    : !guidanceAvailable ? '不适用'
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

  const chooseTotal = async (todoId: string, optionIds: string[]) => {
    if (!active || busy || historical || dirty || active.confirmed_at) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const updated = await api.resolveDepositTotal(active.id, todoId, optionIds)
      setReviews(rows => rows.map(row => row.id === updated.id ? updated : row))
      setNotice('已按所选押金合计记录。请核对其他条款，再确认本次审查。')
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 409) await load()
      setError(reason instanceof ApiError ? reason.message : '押金合计未保存，请重试。')
    } finally {
      setBusy(false)
    }
  }

  const scanRisks = async (passageIds: number[]) => {
    if (!active || !plan || plan.status === 'unavailable' || (scan?.status !== 'ready' && !scan?.retry) ||
      busy || historical || dirty || active.confirmed_at) return
    setBusy(true)
    setScanning(true)
    setError('')
    setNotice('')
    try {
      const updated = await api.scanRisks(active.id, plan, passageIds)
      setReviews(rows => rows.map(row => row.id === updated.id ? updated : row))
      setFindingId(null)
      setFilter('全部')
    } catch (reason) {
      await load()
      setError(reason instanceof ApiError ? reason.message : '模型风险审查未完成，请刷新核对。')
    } finally {
      setBusy(false)
      setScanning(false)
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
      guidanceRequestRef.current = { key, requestId: randomUuid() }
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
      setNotice('已按新文本重算规则结果。如需模型审查，请重新核对预览。')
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
      setExportedLetter({ ...file, expires_at: Date.now() + (file.expires_in || 600) * 1000 })
      openDownload(file.download_url)
      setNotice('修订函 PDF 已生成。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '导出失败')
    } finally {
      setBusy(false)
    }
  }

  const showFinding = (item: RiskFinding, i: number) => {
    if (!active) return
    setFindingId(`${active.id}-${active.revision}-${item.rule_id}-${i}`)
    setCopied('')
    if (!dirty && item.page !== editingPage) {
      setEditingPage(item.page)
      setPageText(active.pages.find(p => p.page === item.page)?.text ?? '')
    }
    requestAnimationFrame(() => detailRef.current?.scrollIntoView({ block: 'nearest' }))
  }

  const locate = (ref: { page: number; quote: string }) => {
    if (dirty || !active) return
    const page = active.pages.find(p => p.page === ref.page)
    if (!page) return
    // The extractor trims line endings when it joins multi-line clauses.
    const pattern = ref.quote.split('\n').map(line => line.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('\\s+')
    const match = new RegExp(pattern).exec(page.text)
    setEditingPage(page.page)
    setPageText(page.text)
    requestAnimationFrame(() => {
      const field = textRef.current
      if (!field) return
      field.focus({ preventScroll: true })
      if (match) field.setSelectionRange(match.index, match.index + match[0].length, 'backward')
      field.scrollIntoView({ block: 'center' })
    })
  }

  const copySuggestion = async () => {
    if (!finding) return
    try {
      await navigator.clipboard.writeText(finding.suggestion)
      setCopied('已复制')
    } catch {
      setCopied('请手动复制')
    }
  }

  const demoButton = <Button variant="secondary" disabled={busy || (!!active && dirty)} onClick={() => setDemoConfirmOpen(true)}>
    <FilePlus2 size={16} />{demoBusy ? '正在准备示例…' : '新建模型审查示例'}
  </Button>

  if (loading) return <div className="content-loading">正在读取合同审查…</div>

  return (
    <div className="view-stack review-workspace">
      <input ref={inputRef} className="visually-hidden" type="file" accept=".pdf,.txt,.md,image/*" onChange={(event) => void uploadAndReview(event.target.files?.[0])} />
      <header className="review-toolbar">
        <div>
          <h1>合同审查</h1>
          <p className="page-subtitle">上传合同、核对原文与风险；确认审查结果后可导出修订函。{caseTitle ? `当前案件：${caseTitle}` : ''}</p>
        </div>
        {active && <PageActions>
          <Button variant="secondary" disabled={busy || dirty} onClick={() => inputRef.current?.click()}><Upload size={16} />上传新版合同</Button>
        </PageActions>}
      </header>
      <Notice tone="error" message={error} onClose={() => setError('')} />
      <Notice message={notice} onClose={() => setNotice('')} autoDismissMs={6000} />
      {processing && <section className="panel review-progress" role="status">
        <div>
          <strong>{job?.stage === 'retry_wait' ? '处理未完成，正在等待自动重试' : '正在本地解析合同并进行规则初筛'}</strong>
          <span>{job ? `${job.progress}%` : '处理中'}</span>
        </div>
        <div className="scan-track"><span style={{ width: `${job?.progress ?? 0}%` }} /></div>
        <p>
          当前阶段：{job ? (stageLabels[job.stage] ?? job.stage) : '排队中'}
          {job?.attempts ? ` · 第 ${job.attempts} 次尝试（最多 3 次）` : ''}
          。处理在本地进行，核对预览并授权前不会调用外部模型。期间可以先切换到其他页面，回来后会继续显示进度。
        </p>
      </section>}

      {!active ? (
        <section className="empty-state panel">
          <img className="empty-photo" src="/media/review-signing.jpg" alt="手写签署文件的装饰示意图" />

          <Badge tone="neutral">尚未上传合同</Badge>
          <strong>从合同照片或 PDF 开始</strong>
          <p>支持 PDF、图片和文本，单份合同最多 20 页，单个文件不超过 25 MB。</p>
          <div className="button-row">
            <Button disabled={busy} onClick={() => inputRef.current?.click()}><Upload size={16} />上传我的合同</Button>
            {demoButton}
          </div>
          <p>原文件保存在租安服务端。上传后可以先核对本地规则结果；如要使用大模型，再预览并授权发送脱敏条文。示例会在独立案件中打开，属于演示功能，仅使用合成材料。</p>
        </section>
      ) : processing ? null : active.status === 'failed' ? (
        <section className="panel failure-panel" role="alert">
          <div className="form-error">{active.error || '合同未能完成识别。请查看失败原因后重试，或改用文本版/图片版合同。'}</div>
          <p className="modal-paragraph small">
            失败原因已经翻译为可操作的提示。可以重试识别、上传其他文件，或申请人工复核。
          </p>
          <div className="button-row">
            <Button disabled={busy} onClick={() => void requestRetry()}>重试识别</Button>
            <Button variant="secondary" disabled={busy} onClick={() => inputRef.current?.click()}><Upload size={16} />上传其他文件</Button>
            <Button variant="ghost" disabled={busy} onClick={() => onNavigate('handoff')}>申请人工复核</Button>
          </div>
        </section>
      ) : (
        <>
          <section className="panel review-summary-panel">
            <div className="panel-head">
              <div><span className="eyebrow">{historical ? '历史审查' : '当前审查'} · 修订号 {active.revision}</span><h2>{active.findings.length} 处风险 · {active.missing_terms.length} 项缺失条款</h2></div>
              <Badge tone={active.confirmed_at ? 'ok' : active.status === 'completed' ? 'medium' : 'info'}>{active.confirmed_at ? '已确认' : active.status === 'completed' ? '待核对' : active.status}</Badge>
            </div>
            <div className="meta-strip">
              <span>识别页面 {active.pages.length}</span>
              <span>待核对 {active.pages.filter((page) => page.needs_review).length}</span>
              <span>{scan?.status === 'done' ? '大模型主审' : scanning || remoteScan ? '模型审查中' : '本地初筛'}</span>
              <span>{fullDate(active.updated_at)}</span>
            </div>
            <RiskScanPanel key={`${planRunId ?? active.id}-${scan?.previewDigest}-${scan?.status}`} scan={scan} disabled={busy} dirty={dirty}
              working={scanning || remoteScan} locked={locked} added={added} onScan={scanRisks} />
            <div className="button-row">
              {!active.confirmed_at && <Button variant={scan?.status === 'done' ? 'primary' : 'secondary'} disabled={busy || blocked} onClick={confirm}>
                确认当前审查结果{!blocked && scan?.status !== 'done' && '（仅规则）'}
              </Button>}
              {active.confirmed_at && <Button disabled={busy || historical || dirty} onClick={exportLetter}><FileText size={16} />导出修订函 PDF</Button>}
              <Button variant="ghost" disabled={busy || historical || dirty} onClick={() => onNavigate('handoff')}>请求人工复核</Button>
            </div>
            {exportedLetter && (
              <DownloadLink file={exportedLetter} label={`再次下载 ${exportedLetter.original_name}`} />
            )}
          </section>

          {reviews.length > 1 && (
            <div className="segmented">
              {reviews.map((item, index) => <button key={item.id} disabled={busy || dirty} className={item.id === active.id ? 'active' : ''} onClick={() => { setNotice(''); setError(''); setActiveId(item.id) }}>{index === 0 ? '最新合同' : '历史合同'} · {fullDate(item.created_at)} · {item.confirmed_at ? '已确认' : item.status === 'completed' ? '待核对' : item.status === 'failed' ? '失败' : '处理中'}</button>)}
            </div>
          )}

          {historical ? <div className="binding-note">这是历史合同，请切换到最新合同进行核对。</div> : null}
          {!historical && !active.confirmed_at && plan && (
            <section className="panel assistant-dock" aria-label="辅助核对">
              <div className="assistant-dock-head">
                <div className="assistant-dock-copy">
                  <span className="eyebrow">辅助核对 · 按需展开</span>
                  <p><strong>押金：</strong>{agentSummary}<span className="assistant-dock-sep"> · </span><strong>专项追问：</strong>{semanticSummary}<span className="assistant-dock-sep"> · </span><strong>下一步建议：</strong>{guidanceSummary}</p>
                  {!demoCase && <p className="assistant-demo-note">专项追问与下一步建议是演示功能，仅在内置示例案件中开放（仅使用合成材料）。当前真实案件不提供这两项入口。</p>}
                </div>
                <div className="assistant-dock-actions">
                  <Button
                    variant={assistantPanel === 'agent' ? 'secondary' : 'ghost'}
                    aria-expanded={assistantPanel === 'agent'}
                    onClick={() => setAssistantPanel(assistantPanel === 'agent' ? null : 'agent')}
                  >
                    {assistantPanel === 'agent' ? '收起押金核对' : '展开押金核对'}
                  </Button>
                  {demoCase && semanticView && (
                    <Button
                      variant={assistantPanel === 'semantic' ? 'secondary' : 'ghost'}
                      aria-expanded={assistantPanel === 'semantic'}
                      onClick={() => setAssistantPanel(assistantPanel === 'semantic' ? null : 'semantic')}
                    >
                      {assistantPanel === 'semantic' ? '收起模型建议' : '展开模型建议'}
                    </Button>
                  )}
                  {demoCase && guidanceAvailable && (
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
                  <ReviewAssistant review={active} disabled={busy || dirty} onChoose={choose} onChooseTotal={chooseTotal} />
                </div>
              )}
              {demoCase && assistantPanel === 'semantic' && semanticView && (
                <div className="assistant-dock-body">
                  <SemanticPanel key={planRunId ?? undefined} view={semanticView} confirmed={false}
                    working={reviewing} disabled={busy || dirty} onSubmit={semantic} />
                </div>
              )}
              {demoCase && assistantPanel === 'guidance' && guidanceAvailable && (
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
                    disabled={dirty && editingPage !== page.page}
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
                <textarea ref={textRef} readOnly={historical || busy} rows={16} value={pageText} onChange={(event) => { setPageText(event.target.value); setNotice('') }} />
              </label>
              {hints.length > 0 && !historical && <ConfirmCheck checked={amountsReviewed} disabled={busy}
                onChange={setAmountsReviewed}>我已对照原件核对本页金额和日期，确认保存本页修正。</ConfirmCheck>}
              <div className="doc-sheet-actions">
                <Button disabled={busy || historical || !pageText.trim() || (hints.length > 0 && !amountsReviewed)} onClick={correctPage}>保存修正并重新分析</Button>
                <span className="doc-sheet-note">重新分析会清除模型结果和押金选择，并使旧核算和材料失效。</span>
              </div>
            </section>

            <aside className="doc-side">
              <section className="risk-rail panel" ref={listRef}>
                <div className="summary-ribbon">
                  <div><strong>{active.findings.length} 处风险</strong><span>按高风险优先排列</span></div>
                  <div className="risk-counts">
                    <span className="count-high">高 {active.findings.filter((item) => item.risk_level === 'high').length}</span>
                    <span className="count-medium">中 {active.findings.filter((item) => item.risk_level === 'medium').length}</span>
                    <span className="count-low">低 {active.findings.filter((item) => item.risk_level === 'low').length}</span>
                  </div>
                </div>
                {scan?.status === 'done' && active.findings.length > 0 && (
                  <div className="risk-filters" aria-label="按风险来源筛选">
                    {['全部', '模型发现', '模型与规则', '本地规则'].map(label => {
                      const count = active.findings.filter(item => label === '全部' || sourceLabel(item) === label).length
                      return count > 0 && <button key={label} aria-pressed={filter === label}
                        onClick={() => { setFilter(label); setFindingId(null); setCopied('') }}>{label} {count}</button>
                    })}
                  </div>
                )}
                <div className="risk-list" key={filter + scan?.status}>
                  {visible.map((item, i) => (
                    <button key={`${active.id}-${active.revision}-${item.rule_id}-${i}`} className={`risk-row ${finding === item ? 'active' : ''}`} aria-pressed={finding === item} onClick={() => showFinding(item, i)}>
                      <span className={`risk-station risk-${item.risk_level}`} />
                      <span className="risk-row-copy"><small>{shortLocator(item.locator)} · 第 {item.page} 页</small><strong>{item.title}</strong><span>{sourceLabel(item)}</span></span>
                      <span className={`risk-row-level badge badge-${tone[item.risk_level]}`}>{riskLabels[item.risk_level]} <ArrowDown size={12} /></span>
                    </button>
                  ))}
                </div>
                {active.missing_terms.length > 0 && <div className="missing-terms">
                  <div className="missing-title"><span className="missing-station" /><div><strong>系统未识别的必备项，请核对原文</strong></div></div>
                  {active.missing_terms.map((item) => <div className="missing-row" key={item.key}><span>{item.label}</span><Badge tone="low">待核对</Badge></div>)}
                </div>}
              </section>

              {scan?.status === 'done' && scan.auxiliary?.length > 0 && (
                <details className="panel rule-notes">
                  <summary>规则补充提示 · {scan.auxiliary.length} 项</summary>
                  <p>以下事项未经模型采纳或不在发送范围内，仅供自查，不计入风险总数和修订函。</p>
                  {scan.auxiliary.map((rule, index) => <article key={index}>
                    <strong>{rule.title} · 第 {rule.page} 页</strong>
                    <p>{rule.why}</p><p>{rule.suggestion}</p>
                    <Button variant="secondary" disabled={dirty || busy} onClick={() => locate(rule)}>定位原文</Button>
                  </article>)}
                </details>
              )}
              <section className="risk-card panel" ref={detailRef} key={findingId ?? filter + active.id + scan?.status}>
                {finding ? (
                  <>
                    <div className="risk-card-head"><div><span className="eyebrow">{riskLabels[finding.risk_level]} · {shortLocator(finding.locator)}</span><h2>{finding.title}</h2></div><Badge tone={tone[finding.risk_level]}>{sourceLabel(finding)}</Badge></div>
                    <div className="meta-strip"><span>{shortLocator(finding.locator)}</span><span>第 {finding.page} 页</span></div>
                    <details className="tech-details"><summary>查看技术详情</summary><p>规则编号：{finding.rule_id}{finding.matched_rules?.length ? `；关联规则：${finding.matched_rules.join('、')}` : ''}{finding.rule_version ? `；规则版本：${finding.rule_version}` : ''}</p></details>
                    {[finding, ...(finding.related ?? [])].map((ref, index) => (
                      <div className="evidence-block" key={index}>
                        <div className="quote-tools">
                          <span className="block-label">{index ? `关联原文 · 第 ${ref.page} 页 · ${shortLocator(ref.locator)}` : '合同原文'}</span>
                          <Button variant="ghost" disabled={busy || dirty} onClick={() => locate(ref)}><ScanLine size={14} />定位原文</Button>
                        </div>
                        <blockquote>{ref.quote}</blockquote>
                      </div>
                    ))}
                    <div className="card-grid"><article><span className="block-label">为什么是风险</span><p>{finding.why}</p></article><article><span className="block-label">依据与边界</span><p>{finding.basis}</p></article></div>
                    <div className="suggestion-box"><span className="block-label">建议表述</span><p>{finding.suggestion}</p><button className="copy-button" onClick={copySuggestion} aria-live="polite">{copied === '已复制' ? <Check size={13} /> : <Copy size={13} />}{copied || '复制建议'}</button></div>
                    <div className="keep-evidence"><span className="block-label">应留证据</span><div className="chip-row">{finding.evidence.map((item) => <span className="evidence-chip" key={item}>{item}</span>)}</div></div>
                    <Button variant="ghost" className="back-to-risks" onClick={() => listRef.current?.scrollIntoView({ block: 'start' })}><ArrowUp size={14} />返回风险清单</Button>
                  </>
                ) : <div className="empty-state"><strong>{scan?.status === 'done' ? '所选条文中暂无通过复核的模型风险' : '本地规则暂无命中'}</strong><p>请继续核对缺失条款和全部合同原文。</p></div>}
              </section>
            </aside>
          </div>
        </>
      )}
      <Modal
        open={retryConfirmOpen}
        onClose={() => { if (!busy) setRetryConfirmOpen(false) }}
        title="重试识别会生成新的当前审查"
        footer={
          <>
            <Button variant="ghost" disabled={busy} onClick={() => setRetryConfirmOpen(false)}>取消</Button>
            <Button disabled={busy} onClick={() => void retryReview()}>{busy ? '正在提交…' : '确认重试并生成新审查'}</Button>
          </>
        }
      >
        <div className="confirmation-summary">
          <strong>这不是只修复那条历史记录</strong>
          <span>重试会在当前案件中生成一份新的“最新合同审查”，原最新合同会退为历史合同。</span>
        </div>
        {(retryContext.latestConfirmed || retryContext.confirmedReconciliations > 0 || retryContext.confirmedMaterials > 0) ? (
          <div className="form-error" role="alert">
            当前已有已确认的合同审查、押金核算或争议材料。重试成功后，这些确认会失效，需要重新核对并确认。
            {retryContext.confirmedReconciliations > 0 && ` 将影响 ${retryContext.confirmedReconciliations} 份已确认核算。`}
            {retryContext.confirmedMaterials > 0 && ` 将影响 ${retryContext.confirmedMaterials} 份已确认材料。`}
          </div>
        ) : (
          <p className="modal-paragraph">当前没有已确认的核算或材料。重试成功后，新审查会成为当前审查，需要你重新核对后确认。</p>
        )}
        <p className="modal-paragraph small">如果只是想查看这份历史失败合同，可以取消并继续查看，不会修改任何数据。</p>
      </Modal>
      <Modal
        open={demoConfirmOpen}
        onClose={() => { if (!demoBusy) setDemoConfirmOpen(false) }}
        title="新建模型审查示例"
        footer={
          <>
            <Button variant="ghost" disabled={demoBusy} onClick={() => setDemoConfirmOpen(false)}>取消</Button>
            <Button disabled={demoBusy || busy} onClick={() => void tryDemo()}>{demoBusy ? '正在准备示例…' : '新建示例并切换案件'}</Button>
          </>
        }
      >
        <div className="confirmation-summary">
          <strong>这会新建一个演示案件，并切换到该案件</strong>
          <span>示例使用合成合同文本，仅用于体验模型审查流程。你当前的案件不会被修改或删除，之后可以在侧边栏切回。</span>
        </div>
      </Modal>
    </div>
  )
}
