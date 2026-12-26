import { useCallback, useEffect, useState } from 'react'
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
import { Badge, Button } from '../components/ui'
import {
  answerLabels,
  focusedQuestion,
  itemStatus,
  refStatus,
  topicOrder,
  uploadableKinds,
} from '../lib/evidence'

function message(reason: unknown, fallback: string) {
  return reason instanceof ApiError ? reason.message : reason instanceof Error ? reason.message : fallback
}

function requestId() {
  return crypto.randomUUID()
}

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
      // The server binds only to the focused item. Uploading from a card should
      // move the focus there first, otherwise the file is stored but never linked.
      let revision = plan.revision
      if (plan.focusId !== itemId) {
        const focused = await api.sendItemCommand(caseId, {
          action: 'focus',
          expectedRev: revision,
          requestId: requestId(),
          itemId,
        })
        revision = focused.revision
        setPlan(focused)
      }
      const next = await api.sendItemCommand(caseId, {
        action: 'bind',
        expectedRev: revision,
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
      <section className="panel evidence-agent" aria-label="物件与材料补证">
        {error ? (
          <div className="form-error">
            {error}
            <Button variant="ghost" onClick={() => void load()}>重试</Button>
          </div>
        ) : (
          <div className="content-loading">正在读取物件补证计划…</div>
        )}
      </section>
    )
  }

  const focused = plan.focusId ? plan.items.find((item) => item.focus.itemId === plan.focusId) : undefined
  const pendingQuestion = focusedQuestion(plan)

  const renderItem = (item: EvidenceItemView) => {
    const active = plan.focusId === item.focus.itemId
    const claim = item.focus.claimId ? claims.find((row) => row.id === item.focus.claimId) : undefined
    const uploadable = uploadableKinds(item)
    return (
      <article className={`evidence-agent-item ${active ? 'is-active' : ''}`} key={item.focus.itemId}>
        <div className="evidence-agent-item-head">
          <div>
            <strong>{item.label}</strong>
            <small>
              {plan.topics[item.topic]}
              {claim ? ` · 关联扣款：${claim.title}` : ''}
            </small>
          </div>
          <div className="evidence-agent-badges">
            <Badge tone={itemStatus[item.status].tone}>{itemStatus[item.status].label}</Badge>
            {active && <Badge tone="info">当前核对</Badge>}
          </div>
        </div>
        <p className="evidence-agent-gaps">
          缺少：{item.missing.length ? item.missing.map((kind) => plan.names[kind]).join('、') : '无'}
          ；待核对：{item.pending.length ? item.pending.map((kind) => plan.names[kind]).join('、') : '无'}
        </p>
        {Object.keys(item.answers).length > 0 && (
          <p className="evidence-agent-answers">
            回答记录：
            {(Object.keys(item.answers) as EvidenceKind[]).map(
              (kind) => `${plan.names[kind]}：${answerLabels[item.answers[kind]!]}`,
            ).join('；')}
          </p>
        )}
        {item.refs.length > 0 && (
          <ul className="evidence-agent-refs">
            {item.refs.map((ref) => (
              <li key={ref.evidenceId}>
                <div className="evidence-agent-ref-head">
                  <strong>{plan.names[ref.kind]}</strong>
                  <Badge tone={refStatus[ref.status].tone}>{refStatus[ref.status].label}</Badge>
                  {ref.simulated && <Badge tone="medium">模拟材料</Badge>}
                </div>
                <small>存证编号 {ref.evidenceId.slice(0, 8)}…</small>
                <div className="button-row">
                  {ref.status === 'staging' && (
                    <Button disabled={!!busy} onClick={() => void archive(ref.evidenceId)}>
                      {busy === `archive:${ref.evidenceId}` ? '归档中…' : '确认归档'}
                    </Button>
                  )}
                  {ref.status === 'pending' && (
                    <Button disabled={!!busy} onClick={() => void check(item.focus.itemId, ref.evidenceId)}>
                      核对为相符
                    </Button>
                  )}
                  {ref.status !== 'invalid' && (
                    <Button
                      variant="ghost"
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
        )}
        {uploadable.length > 0 && (
          <div className="evidence-agent-upload-row">
            {uploadable.map((kind) => (
              <label className="evidence-agent-upload" key={kind}>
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
                <span>{busy === `upload:${item.focus.itemId}:${kind}` ? '上传中…' : `上传 ${plan.names[kind]}`}</span>
              </label>
            ))}
          </div>
        )}
        {item.missing.length > 0 && uploadable.length === 0 && (
          <p className="evidence-agent-hint">当前缺口的文件已暂存，等待点击“确认归档”。</p>
        )}
        <div className="button-row">
          {!active && (
            <Button variant="secondary" disabled={!!busy} onClick={() => void selectItem(item.focus.itemId)}>
              设为当前核对
            </Button>
          )}
          {active && (
            <Button variant="ghost" disabled={!!busy} onClick={() => void selectItem(null)}>
              暂停核对
            </Button>
          )}
        </div>
      </article>
    )
  }

  return (
    <section className="panel evidence-agent" aria-label="物件与材料补证">
      <div className="panel-head">
        <div>
          <span className="eyebrow">Agent · 物件补证</span>
          <h2>按物件和材料类型核对缺口</h2>
        </div>
        <div className="evidence-agent-tools">
          <Badge tone="neutral">计划版本 r{plan.revision}</Badge>
          <Button variant="ghost" disabled={!!busy} onClick={() => void load()}>刷新计划</Button>
        </div>
      </div>
      <p className="evidence-agent-note">
        回答“能提供 / 暂时没有”只记录线索。文件上传后先暂存，点击确认归档并由 Worker 写入哈希链后才算归档；
        归档后仍需用户核对“与当前物件相符”。同一份文件内容不能同时关联两个核对项。
      </p>
      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}

      <div className="evidence-agent-question" aria-live="polite">
        <strong>
          {plan.question ?? (focused ? '当前核对项暂无追问，可继续补证或核对。' : '请先添加或选择一个核对项。')}
        </strong>
        {pendingQuestion && focused && (
          <div className="button-row">
            <Button
              variant="secondary"
              disabled={!!busy}
              onClick={() => void answer(pendingQuestion.itemId, pendingQuestion.kind, 'available')}
            >
              能提供{plan.names[pendingQuestion.kind]}
            </Button>
            <Button
              variant="ghost"
              disabled={!!busy}
              onClick={() => void answer(pendingQuestion.itemId, pendingQuestion.kind, 'missing')}
            >
              暂时没有{plan.names[pendingQuestion.kind]}
            </Button>
          </div>
        )}
        <small>回答仅作线索，不归档文件、不改变金额。当前核对项：{focused?.label ?? '未选择'}</small>
      </div>

      <div className="evidence-agent-layout">
        <div className="evidence-agent-list">
          {plan.items.length === 0 ? (
            <div className="empty-note">还没有核对项。可在右侧用一句合成陈述生成，或手动添加物件/扣款。</div>
          ) : (
            plan.items.map(renderItem)
          )}
        </div>
        <aside className="evidence-agent-side">
          <form
            className="evidence-agent-form"
            onSubmit={(event) => {
              event.preventDefault()
              void addStatement()
            }}
          >
            <label htmlFor="evidence-agent-statement">用一句合成陈述生成核对项</label>
            <textarea
              id="evidence-agent-statement"
              value={statement}
              maxLength={800}
              onChange={(event) => setStatement(event.target.value)}
              placeholder="例如：房子是转租的，需要核对原房东授权；后来换房，也要核对新房产权和换房交接记录。"
            />
            <Button type="submit" variant="secondary" disabled={!!busy}>记录陈述并更新</Button>
          </form>
          <form
            className="evidence-agent-form"
            onSubmit={(event) => {
              event.preventDefault()
              void addTarget()
            }}
          >
            <label htmlFor="evidence-agent-label">手动添加物件 / 扣款</label>
            <input
              id="evidence-agent-label"
              value={label}
              maxLength={64}
              onChange={(event) => setLabel(event.target.value)}
              placeholder="例如：换锁、水管维修"
            />
            <select value={topic} onChange={(event) => setTopic(event.target.value as EvidenceTopic)}>
              {topicOrder.map((key) => (
                <option key={key} value={key}>{plan.topics[key]}</option>
              ))}
            </select>
            {topic === 'deduction' && (
              <select value={claimId} onChange={(event) => setClaimId(event.target.value)}>
                <option value="">不关联扣款主张</option>
                {claims.map((claim) => (
                  <option key={claim.id} value={claim.id}>
                    {claim.title}（¥{claim.amount}）
                  </option>
                ))}
              </select>
            )}
            <Button type="submit" variant="secondary" disabled={!!busy}>添加核对项</Button>
          </form>
          {plan.statements.length > 0 && (
            <details className="evidence-agent-statements">
              <summary>已记录陈述（{plan.statements.length}）</summary>
              <ul>
                {plan.statements.map((text, index) => (
                  <li key={`${index}-${text}`}>{text}</li>
                ))}
              </ul>
            </details>
          )}
          <p className="evidence-agent-help">
            原房授权与换房权属是两个不同的核对项。这里只使用合成材料；上传内容不会发送给外部模型。
          </p>
        </aside>
      </div>
    </section>
  )
}
