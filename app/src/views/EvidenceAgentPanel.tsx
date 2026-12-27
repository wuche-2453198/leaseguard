import { useCallback, useEffect, useState } from 'react'
import {
  Check,
  ChevronDown,
  CircleAlert,
  CircleHelp,
  ClipboardList,
  Crosshair,
  FileCheck2,
  Info,
  Link2,
  LoaderCircle,
  MessageSquareText,
  Paperclip,
  PauseCircle,
  Plus,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react'
import {
  api,
  ApiError,
  type DepositClaim,
  type EvidenceAnswer,
  type EvidenceCommand,
  type EvidenceItemView,
  type EvidenceKind,
  type EvidencePlan,
  type EvidenceTopic,
} from '../api'
import { Badge, Button, Notice } from '../components/ui'
import {
  answerLabels,
  focusedQuestion,
  itemStatus,
  refStatus,
  topicOrder,
  uploadableKinds,
} from '../lib/evidence'
import { randomUuid } from '../lib/ids'
import '../evidence-agent.css'

function message(reason: unknown, fallback: string) {
  return reason instanceof ApiError ? reason.message : reason instanceof Error ? reason.message : fallback
}

function requestId() {
  return randomUuid()
}

const statusOrder: EvidenceItemView['status'][] = ['missing', 'pending', 'checked']

export function EvidenceAgentPanel({ caseId, onFilesChanged }: { caseId: string; onFilesChanged: () => void }) {
  const [plan, setPlan] = useState<EvidencePlan | null>(null)
  const [claims, setClaims] = useState<DepositClaim[]>([])
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [statement, setStatement] = useState('')
  const [label, setLabel] = useState('')
  const [topic, setTopic] = useState<EvidenceTopic>('deduction')
  const [claimId, setClaimId] = useState('')

  const load = useCallback(
    async (quiet = false) => {
      try {
        const [nextPlan, nextClaims] = await Promise.all([
          api.getItemPlan(caseId),
          api.listClaims(caseId),
        ])
        setPlan(nextPlan)
        setClaims(nextClaims)
        if (!quiet) setError('')
      } catch (reason) {
        if (!quiet) setError(message(reason, '无法读取物件补证计划'))
      }
    },
    [caseId],
  )

  useEffect(() => {
    void load()
  }, [load])

  const run = async (
    key: string,
    build: (revision: number) => EvidenceCommand,
    success: string,
  ): Promise<boolean> => {
    if (!plan) return false
    setBusy(key)
    setError('')
    setNotice('')
    try {
      const next = await api.sendItemCommand(caseId, build(plan.revision))
      setPlan(next)
      setNotice(success)
      return true
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 409) {
        await load(true)
        setError(`${reason.message} 已重新读取最新补证计划，请再核对后操作。`)
      } else {
        setError(message(reason, '操作失败'))
      }
      return false
    } finally {
      setBusy(null)
    }
  }

  const selectItem = (itemId: string | null) =>
    run(
      `focus:${itemId ?? 'none'}`,
      (revision) => ({ action: 'focus', expectedRev: revision, requestId: requestId(), itemId }),
      itemId ? '已切换当前核对项。' : '已暂停当前核对项。',
    )

  const answer = (itemId: string, kind: EvidenceKind, value: EvidenceAnswer) =>
    run(
      `answer:${itemId}:${kind}:${value}`,
      (revision) => ({
        action: 'answer',
        expectedRev: revision,
        requestId: requestId(),
        itemId,
        kind,
        answer: value,
      }),
      value === 'available'
        ? '已记录“能提供”，请上传对应材料；回答本身不算补证。'
        : '已记录“暂时没有”，可继续核对其他材料或申请人工复核。',
    )

  const addStatement = async () => {
    const text = statement.trim()
    if (!text) {
      setError('请先输入一句合成陈述。')
      return
    }
    const ok = await run(
      'statement',
      (revision) => ({ action: 'statement', expectedRev: revision, requestId: requestId(), text }),
      '已记录陈述并更新核对项。',
    )
    if (ok) setStatement('')
  }

  const addTarget = async () => {
    const name = label.trim()
    if (!name) {
      setError('请先填写要核对的物件或扣款名称。')
      return
    }
    const linkedClaim = topic === 'deduction' && claimId ? claimId : null
    const ok = await run(
      'add',
      (revision) => ({
        action: 'add',
        expectedRev: revision,
        requestId: requestId(),
        label: name,
        topic,
        claimId: linkedClaim,
      }),
      '已添加核对项。',
    )
    if (ok) {
      setLabel('')
      setClaimId('')
    }
  }

  const uploadAndBind = async (
    itemId: string,
    kind: EvidenceKind,
    file: File | undefined,
    input: HTMLInputElement,
  ) => {
    if (!file || !plan) return
    const key = `upload:${itemId}:${kind}`
    setBusy(key)
    setError('')
    setNotice('')
    try {
      const stored = await api.uploadFile(caseId, 'evidence', file)
      const added = await api.addEvidence(caseId, {
        file_id: stored.id,
        checklist_key: `item:${kind}`,
        captured_at: new Date().toISOString(),
      })
      onFilesChanged()
      const next = await api.sendItemCommand(caseId, {
        action: 'bind',
        expectedRev: plan.revision,
        requestId: requestId(),
        itemId,
        kind,
        evidenceId: added.id,
      })
      setPlan(next)
      setNotice('文件已上传并关联，当前仅暂存、尚未归档。请点击“确认归档”。')
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 409) {
        await load(true)
        setError(`${reason.message} 已重新读取最新补证计划；文件若已上传但未关联，可重新选择上传。`)
      } else {
        setError(message(reason, '上传或关联失败'))
      }
    } finally {
      setBusy(null)
      input.value = ''
    }
  }

  const archive = async (evidenceId: string) => {
    const key = `archive:${evidenceId}`
    setBusy(key)
    setError('')
    setNotice('')
    try {
      const started = await api.archiveEvidence(evidenceId)
      let job = started.job
      for (let attempt = 0; attempt < 20 && job.status !== 'completed' && job.status !== 'failed'; attempt += 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 500))
        job = await api.getProcessingJob(job.id)
      }
      if (job.status === 'completed') {
        onFilesChanged()
        await load(true)
        setNotice('归档成功并写入哈希链。当前文件等待用户核对，请点击“核对为相符”。')
      } else if (job.status === 'failed') {
        await load(true)
        setError(job.error ?? '归档任务失败，文件仍为暂存。')
      } else {
        setError('归档任务仍在排队或处理中，请确认 Worker 正在运行后刷新补证计划。')
      }
    } catch (reason) {
      setError(message(reason, '归档失败'))
    } finally {
      setBusy(null)
    }
  }

  const check = (itemId: string, evidenceId: string) =>
    run(
      `check:${evidenceId}`,
      (revision) => ({
        action: 'check',
        expectedRev: revision,
        requestId: requestId(),
        itemId,
        evidenceId,
      }),
      '已核对：该归档文件与当前物件相符（本机模拟人工核对）。',
    )

  const detach = (itemId: string, evidenceId: string) =>
    run(
      `detach:${evidenceId}`,
      (revision) => ({
        action: 'detach',
        expectedRev: revision,
        requestId: requestId(),
        itemId,
        evidenceId,
      }),
      '已解除关联；文件仍保留在存证记录中，未删除。',
    )

  if (!plan) {
    return (
      <section className="panel ea-panel ea-panel-boot" aria-label="物件与材料补证" aria-busy={!error}>
        <div className="ea-boot">
          <span className="ea-eyebrow">
            <span className="ea-eyebrow-mark" aria-hidden="true">
              <Sparkles size={12} />
            </span>
            <span>Agent · 物件补证</span>
          </span>
          {error ? (
            <div className="ea-boot-error" role="alert">
              <CircleAlert size={20} aria-hidden="true" />
              <div className="ea-boot-error-body">
                <p>{error}</p>
                <Button variant="secondary" onClick={() => void load()}>重试</Button>
              </div>
            </div>
          ) : (
            <div className="ea-boot-loading" role="status">
              <LoaderCircle size={18} className="ea-spin" aria-hidden="true" />
              <span>正在读取物件补证计划…</span>
            </div>
          )}
        </div>
      </section>
    )
  }

  const focused = plan.focusId ? plan.items.find((item) => item.focus.itemId === plan.focusId) : undefined
  const focusedIndex = focused ? plan.items.findIndex((item) => item.focus.itemId === focused.focus.itemId) : -1
  const pendingQuestion = focusedQuestion(plan)
  const answerTarget = pendingQuestion && focused ? pendingQuestion : null
  const question = plan.question ?? (focused ? '当前核对项暂无追问，可继续补证或核对。' : '请先添加或选择一个核对项。')
  const focusMode = focused ? (answerTarget ? 'is-asking' : 'is-focused') : 'is-idle'
  const focusHint = !answerTarget && !plan.question
    ? focused
      ? focused.status === 'checked'
        ? '该项已完成核对，可切换到其他核对项继续处理。'
        : '可继续上传缺失材料、归档并核对，或切换到其他核对项。'
      : plan.items.length > 0
        ? '在下方清单里选择一项，点「设为当前核对」开始追问。'
        : ''
    : ''
  const statusCounts: Record<EvidenceItemView['status'], number> = { missing: 0, pending: 0, checked: 0 }
  for (const item of plan.items) statusCounts[item.status] += 1

  const renderItem = (item: EvidenceItemView) => {
    const active = plan.focusId === item.focus.itemId
    const claim = item.focus.claimId ? claims.find((row) => row.id === item.focus.claimId) : undefined
    const uploadable = uploadableKinds(item)
    const answers = Object.keys(item.answers) as EvidenceKind[]
    const topicLabel = plan.topics[item.topic]
    const showTopic = topicLabel !== item.label
    return (
      <article
        className={`ea-item is-${item.status}${active ? ' is-active' : ''}`}
        key={item.focus.itemId}
        aria-current={active ? 'true' : undefined}
      >
        <header className="ea-item-head">
          <div className="ea-item-title-block">
            {(showTopic || claim) && (
              <div className="ea-item-meta">
                {showTopic && <span className="ea-topic">{topicLabel}</span>}
                {claim && (
                  <span className="ea-claim">
                    <Link2 size={12} aria-hidden="true" />
                    关联扣款：{claim.title}
                  </span>
                )}
              </div>
            )}
            <h3 className="ea-item-title">{item.label}</h3>
          </div>
          <div className="ea-item-badges">
            <Badge tone={itemStatus[item.status].tone}>{itemStatus[item.status].label}</Badge>
            {active && <Badge tone="info">当前核对</Badge>}
          </div>
        </header>

        <div className="ea-gaps">
          <div className={`ea-gap-group ${item.missing.length ? 'is-missing' : 'is-clear'}`}>
            <span className="ea-gap-label">
              <span className="ea-gap-dot" aria-hidden="true" />
              缺少
            </span>
            <div className="ea-kind-list">
              {item.missing.length ? (
                item.missing.map((kind) => (
                  <span className="ea-kind is-missing" key={kind}>{plan.names[kind]}</span>
                ))
              ) : (
                <span className="ea-kind is-clear">
                  <Check size={12} aria-hidden="true" />
                  无
                </span>
              )}
            </div>
          </div>
          <div className={`ea-gap-group ${item.pending.length ? 'is-pending' : 'is-clear'}`}>
            <span className="ea-gap-label">
              <span className="ea-gap-dot" aria-hidden="true" />
              待核对
            </span>
            <div className="ea-kind-list">
              {item.pending.length ? (
                item.pending.map((kind) => (
                  <span className="ea-kind is-pending" key={kind}>{plan.names[kind]}</span>
                ))
              ) : (
                <span className="ea-kind is-clear">
                  <Check size={12} aria-hidden="true" />
                  无
                </span>
              )}
            </div>
          </div>
        </div>

        {answers.length > 0 && (
          <div className="ea-answers">
            <span className="ea-answers-label">回答记录</span>
            <ul className="ea-answer-list">
              {answers.map((kind) => (
                <li className="ea-answer" key={kind}>
                  <span className="ea-answer-kind">{plan.names[kind]}</span>
                  <span className={`ea-answer-value is-${item.answers[kind]}`}>
                    {answerLabels[item.answers[kind]!]}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {item.refs.length > 0 && (
          <section className="ea-refs" aria-label="关联文件">
            <div className="ea-subhead">
              <span className="ea-subhead-title">
                <Paperclip size={14} aria-hidden="true" />
                关联文件
              </span>
              <span className="ea-subhead-count">{item.refs.length} 份</span>
            </div>
            <ul className="ea-ref-list">
              {item.refs.map((ref) => (
                <li className={`ea-ref is-${ref.status}`} key={ref.evidenceId}>
                  <div className="ea-ref-info">
                    <div className="ea-ref-head">
                      <strong className="ea-ref-name">{plan.names[ref.kind]}</strong>
                      <Badge tone={refStatus[ref.status].tone}>{refStatus[ref.status].label}</Badge>
                      {ref.simulated && <Badge tone="medium">模拟材料</Badge>}
                    </div>
                    <span className="ea-ref-id">
                      存证编号 <code>{ref.evidenceId.slice(0, 8)}…</code>
                    </span>
                  </div>
                  <div className="ea-ref-actions">
                    {ref.status === 'staging' && (
                      <Button
                        variant="primary"
                        className="ea-btn-compact"
                        disabled={!!busy}
                        onClick={() => void archive(ref.evidenceId)}
                      >
                        <FileCheck2 size={14} aria-hidden="true" />
                        {busy === `archive:${ref.evidenceId}` ? '归档中…' : '确认归档'}
                      </Button>
                    )}
                    {ref.status === 'pending' && (
                      <Button
                        variant="primary"
                        className="ea-btn-compact"
                        disabled={!!busy}
                        onClick={() => void check(item.focus.itemId, ref.evidenceId)}
                      >
                        <Check size={14} aria-hidden="true" />
                        核对为相符
                      </Button>
                    )}
                    {ref.status !== 'invalid' && (
                      <Button
                        variant="ghost"
                        className="ea-btn-compact ea-quiet-danger"
                        disabled={!!busy}
                        onClick={() => void detach(item.focus.itemId, ref.evidenceId)}
                      >
                        解除关联
                      </Button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}

        {uploadable.length > 0 && (
          <div className="ea-upload">
            <div className="ea-upload-head">
              <Upload size={14} aria-hidden="true" />
              <span>上传补证材料</span>
            </div>
            <div className="ea-upload-row">
              {uploadable.map((kind) => (
                <label className={`ea-upload-btn${busy ? ' is-disabled' : ''}`} key={kind}>
                  <input
                    className="visually-hidden"
                    type="file"
                    accept="image/*,video/*,.pdf,.txt,.md,text/plain,application/pdf"
                    disabled={!!busy}
                    onChange={(event) => {
                      const input = event.currentTarget
                      void uploadAndBind(item.focus.itemId, kind, input.files?.[0], input)
                    }}
                  />
                  <Upload size={15} aria-hidden="true" />
                  <span>{busy === `upload:${item.focus.itemId}:${kind}` ? '上传中…' : `上传 ${plan.names[kind]}`}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {item.missing.length > 0 && uploadable.length === 0 && (
          <p className="ea-hint">
            <Info size={14} aria-hidden="true" />
            <span>当前缺口的文件已暂存，等待点击“确认归档”。</span>
          </p>
        )}

        <div className="ea-item-foot">
          {!active && (
            <Button
              variant="secondary"
              disabled={!!busy}
              onClick={() => void selectItem(item.focus.itemId)}
            >
              <Crosshair size={15} aria-hidden="true" />
              设为当前核对
            </Button>
          )}
          {active && (
            <Button variant="ghost" disabled={!!busy} onClick={() => void selectItem(null)}>
              <PauseCircle size={15} aria-hidden="true" />
              暂停核对
            </Button>
          )}
        </div>
      </article>
    )
  }

  return (
    <section className="panel ea-panel" aria-label="物件与材料补证" aria-busy={!!busy}>
      <header className="ea-head">
        <div className="ea-head-main">
          <span className="ea-eyebrow">
            <span className="ea-eyebrow-mark" aria-hidden="true">
              <Sparkles size={12} />
            </span>
            <span>Agent · 物件补证</span>
          </span>
          <h2 className="ea-title">按物件和材料类型核对缺口</h2>
          <p className="ea-note">
            回答“能提供 / 暂时没有”只记录线索。文件上传后先暂存，点击确认归档并由 Worker 写入哈希链后才算归档；
            归档后仍需用户核对“与当前物件相符”。同一份文件内容不能同时关联两个核对项。
          </p>
        </div>
        <div className="ea-tools">
          <Badge tone="neutral">计划版本 r{plan.revision}</Badge>
          <Button variant="secondary" className="ea-refresh" disabled={!!busy} onClick={() => void load()}>
            <RefreshCw size={15} aria-hidden="true" />
            刷新计划
          </Button>
        </div>
      </header>

      <Notice tone="error" message={error} onClose={() => setError('')} />
      <Notice message={notice} onClose={() => setNotice('')} autoDismissMs={6000} />

      <section className={`ea-focus ${focusMode}`} aria-live="polite">
        <div className="ea-focus-main">
          <div className="ea-focus-top">
            <span className="ea-focus-tag">
              <CircleHelp size={14} aria-hidden="true" />
              当前核对问题
            </span>
            {focusedIndex >= 0 && (
              <span className="ea-focus-step">第 {focusedIndex + 1} / {plan.items.length} 项</span>
            )}
          </div>
          {plan.question ? (
            <h3 className="ea-focus-question">{question}</h3>
          ) : (
            <p className="ea-focus-guidance">{question}</p>
          )}
          {focusHint && <p className="ea-focus-hint">{focusHint}</p>}
          <p className="ea-focus-note">
            <Info size={14} aria-hidden="true" />
            <span>回答仅作线索，不归档文件、不改变金额。</span>
          </p>
        </div>
        <div className="ea-focus-side">
          <span className="ea-focus-item-label">当前核对项</span>
          <strong className={`ea-focus-item-name${focused ? '' : ' is-unset'}`}>
            {focused?.label ?? '未选择'}
          </strong>
          {focused && plan.topics[focused.topic] !== focused.label && (
            <span className="ea-focus-item-meta">{plan.topics[focused.topic]}</span>
          )}
          {answerTarget && (
            <div className="ea-focus-actions">
              <Button
                variant="primary"
                disabled={!!busy}
                onClick={() => void answer(answerTarget.itemId, answerTarget.kind, 'available')}
              >
                能提供{plan.names[answerTarget.kind]}
              </Button>
              <Button
                variant="secondary"
                disabled={!!busy}
                onClick={() => void answer(answerTarget.itemId, answerTarget.kind, 'missing')}
              >
                暂时没有{plan.names[answerTarget.kind]}
              </Button>
            </div>
          )}
        </div>
      </section>

      <div className="ea-layout">
        <section className="ea-list" aria-label="核对项清单">
          <header className="ea-list-head">
            <div className="ea-list-heading">
              <ClipboardList size={16} aria-hidden="true" />
              <h3>核对项</h3>
              <span className="ea-list-count">{plan.items.length} 项</span>
            </div>
            {plan.items.length > 0 && (
              <ul className="ea-legend" aria-label="核对项状态汇总">
                {statusOrder.filter((key) => statusCounts[key] > 0).map((key) => (
                  <li key={key} className={`ea-legend-item is-${key}`}>
                    <span className="ea-legend-dot" aria-hidden="true" />
                    {itemStatus[key].label} {statusCounts[key]}
                  </li>
                ))}
              </ul>
            )}
          </header>
          {plan.items.length === 0 ? (
            <div className="ea-empty">
              <div className="ea-empty-head">
                <span className="ea-empty-icon" aria-hidden="true">
                  <ClipboardList size={22} strokeWidth={1.8} />
                </span>
                <div>
                  <h3>还没有核对项</h3>
                  <p>用一句合成陈述生成，或手动添加物件 / 扣款，即可开始核对。</p>
                </div>
              </div>
              <ol className="ea-empty-steps" aria-label="如何开始">
                <li>
                  <span className="ea-step-no" aria-hidden="true">1</span>
                  <span>用一句合成陈述描述情况，或添加物件 / 扣款</span>
                </li>
                <li>
                  <span className="ea-step-no" aria-hidden="true">2</span>
                  <span>按当前追问上传对应材料</span>
                </li>
                <li>
                  <span className="ea-step-no" aria-hidden="true">3</span>
                  <span>确认归档，再核对为相符</span>
                </li>
              </ol>
            </div>
          ) : (
            <div className="ea-items">{plan.items.map(renderItem)}</div>
          )}
        </section>

        <aside className="ea-side" aria-label="生成或添加核对项">
          <form
            className="ea-card ea-form"
            onSubmit={(event) => {
              event.preventDefault()
              void addStatement()
            }}
          >
            <div className="ea-form-head">
              <span className="ea-form-mark" aria-hidden="true">
                <Sparkles size={16} />
              </span>
              <div className="ea-form-heading">
                <h3>用一句陈述生成核对项</h3>
                <p>用一句合成陈述描述情况，系统会拆出要核对的物件与材料。</p>
              </div>
            </div>
            <div className="ea-field">
              <div className="ea-field-top">
                <label className="ea-field-label" htmlFor="evidence-agent-statement">合成陈述</label>
                <span className="ea-field-count" aria-hidden="true">{statement.length} / 800</span>
              </div>
              <textarea
                id="evidence-agent-statement"
                rows={4}
                value={statement}
                maxLength={800}
                onChange={(event) => setStatement(event.target.value)}
                placeholder="例如：房子是转租的，需要核对原房东授权；后来换房，也要核对新房产权和换房交接记录。"
              />
            </div>
            <Button type="submit" variant="primary" className="ea-submit" disabled={!!busy}>
              记录陈述并更新
            </Button>
          </form>

          <form
            className="ea-card ea-form"
            onSubmit={(event) => {
              event.preventDefault()
              void addTarget()
            }}
          >
            <div className="ea-form-head">
              <span className="ea-form-mark" aria-hidden="true">
                <Plus size={16} />
              </span>
              <div className="ea-form-heading">
                <h3>手动添加物件 / 扣款</h3>
                <p>清单里没有的物件或扣款，可在这里补一项核对。</p>
              </div>
            </div>
            <div className="ea-field">
              <div className="ea-field-top">
                <label className="ea-field-label" htmlFor="evidence-agent-label">物件 / 扣款名称</label>
                <span className="ea-field-count" aria-hidden="true">{label.length} / 64</span>
              </div>
              <input
                id="evidence-agent-label"
                value={label}
                maxLength={64}
                onChange={(event) => setLabel(event.target.value)}
                placeholder="例如：换锁、水管维修"
              />
            </div>
            <div className="ea-field">
              <div className="ea-field-top">
                <label className="ea-field-label" htmlFor="evidence-agent-topic">核对主题</label>
              </div>
              <select
                id="evidence-agent-topic"
                value={topic}
                onChange={(event) => setTopic(event.target.value as EvidenceTopic)}
              >
                {topicOrder.map((key) => (
                  <option key={key} value={key}>{plan.topics[key]}</option>
                ))}
              </select>
            </div>
            {topic === 'deduction' && (
              <div className="ea-field">
                <div className="ea-field-top">
                  <label className="ea-field-label" htmlFor="evidence-agent-claim">关联扣款主张（可选）</label>
                </div>
                <select
                  id="evidence-agent-claim"
                  value={claimId}
                  onChange={(event) => setClaimId(event.target.value)}
                >
                  <option value="">不关联扣款主张</option>
                  {claims.map((claim) => (
                    <option key={claim.id} value={claim.id}>
                      {claim.title}（¥{claim.amount}）
                    </option>
                  ))}
                </select>
              </div>
            )}
            <Button type="submit" variant="primary" className="ea-submit" disabled={!!busy}>
              添加核对项
            </Button>
          </form>

          {plan.statements.length > 0 && (
            <details className="ea-statements">
              <summary>
                <span className="ea-statements-title">
                  <MessageSquareText size={15} aria-hidden="true" />
                  已记录陈述（{plan.statements.length}）
                </span>
                <ChevronDown size={16} className="ea-statements-chevron" aria-hidden="true" />
              </summary>
              <ul>
                {plan.statements.map((text, index) => (
                  <li key={`${index}-${text}`}>{text}</li>
                ))}
              </ul>
            </details>
          )}

          <p className="ea-help">
            <ShieldCheck size={15} aria-hidden="true" />
            <span>原房授权与换房权属是两个不同的核对项。这里只使用合成材料；上传内容不会发送给外部模型。</span>
          </p>
        </aside>
      </div>
    </section>
  )
}
