import { useEffect, useState } from 'react'
import { api, ApiError, type DisputeMaterial, type Reconciliation, type ServerFile } from '../api'
import { Badge, Button, ConfirmCheck, DownloadLink, Notice, PageHeader } from '../components/ui'
import { openDownload, shortDate } from '../lib/files'
import type { AppView } from '../ui-types'

const channelInfo = {
  '12315': { name: '12315 投诉', description: '请求市场监管部门介入调解消费争议。', title: '住宅租赁押金争议投诉材料' },
  mediation: { name: '人民调解', description: '通过调解组织协商处理押金返还争议。', title: '住宅租赁押金争议调解申请' },
  'small-claims': { name: '小额诉讼', description: '准备起诉状草稿、证据目录和事实时间线。', title: '民事起诉状草稿（小额诉讼）' },
} as const

const confirmations = [
  '我已核对事实时间线和材料来源。',
  '我已核对主张金额与参考返还区间，理解区间不是结论。',
  '我已核对拟提出的诉求和请求事项。',
  '我已核对以上内容，将由本人导出并提交。',
] as const

const eventTypes = [
  ['contract', '合同约定'],
  ['payment', '付款事实'],
  ['notice', '通知催告'],
  ['communication', '沟通记录'],
  ['repair', '报修维修'],
  ['moveout', '退租交接'],
  ['other', '其他'],
] as const

const eventLabels: Record<string, string> = {
  contract: '合同约定',
  payment: '付款事实',
  notice: '通知催告',
  communication: '沟通记录',
  repair: '报修维修',
  moveout: '退租交接',
  evidence: '存证归档',
  review: '合同审查',
  reconciliation: '押金核算',
  other: '其他',
}

const fieldLabels: Array<[string, string, boolean?]> = [
  ['applicant', '投诉人 / 申请人姓名'],
  ['contact', '联系电话'],
  ['respondent', '被投诉人（出租方）名称'],
  ['address', '房屋地址'],
  ['lease_term', '租赁期限'],
  ['move_out_date', '退租时间'],
]

const requirementLabel = { ready: '已具备', missing: '缺失（需补充）', self_prepare: '需自行准备' } as const
const requirementTone = { ready: 'ok', missing: 'high', self_prepare: 'medium' } as const

export function DisputeView({ caseId, onNavigate }: { caseId: string; onNavigate: (view: AppView) => void }) {
  const [materials, setMaterials] = useState<DisputeMaterial[]>([])
  const [reconciliations, setReconciliations] = useState<Reconciliation[]>([])
  const [channel, setChannel] = useState<keyof typeof channelInfo>('12315')
  const [checks, setChecks] = useState([false, false, false, false])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [exported, setExported] = useState<ServerFile | null>(null)
  const [form, setForm] = useState<Record<string, string>>({})
  const [formDirty, setFormDirty] = useState(false)
  const [eventDate, setEventDate] = useState(() => new Date().toISOString().slice(0, 10))
  const [eventType, setEventType] = useState('notice')
  const [eventDesc, setEventDesc] = useState('')
  const [copied, setCopied] = useState(false)

  const load = async () => {
    try {
      const [materialRows, reconciliationRows] = await Promise.all([api.listMaterials(caseId), api.listReconciliations(caseId)])
      setMaterials(materialRows)
      setReconciliations(reconciliationRows)
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取争议材料')
    }
  }

  useEffect(() => {
    void load()
  }, [caseId])

  const reconciliation = reconciliations.find((item) => item.status === 'confirmed') ?? null
  const current = materials.find((item) => item.channel === channel && item.status !== 'invalidated') ?? null
  const info = channelInfo[channel]
  const allChecked = checks.every(Boolean)
  const statuses = current?.content.requirement_status
    ?? (current?.content.requirements ?? []).map((name) => ({
      name,
      status: 'missing' as const,
      note: '请重新组装当前通道，以获取最新的材料状态。',
    }))
  const missing = statuses.filter((item) => item.status === 'missing')
  const readyCount = statuses.filter((item) => item.status === 'ready').length
  const selfPrepareCount = statuses.filter((item) => item.status === 'self_prepare').length
  const manualEvents = current?.content.manual_events ?? []

  useEffect(() => {
    setForm(current?.content.fields ?? {})
    setFormDirty(false)
    setCopied(false)
  }, [current?.id, current?.status, channel])

  const actionError = async (reason: unknown, fallback: string) => {
    setNotice('')
    if (reason instanceof ApiError && reason.status === 409) {
      setExported(null)
      setChecks([false, false, false, false])
      setMaterials([])
      await load()
    }
    setError(reason instanceof ApiError ? reason.message : fallback)
  }

  const replaceMaterial = (updated: DisputeMaterial) => {
    setMaterials((rows) => rows.map((item) => (item.id === updated.id ? updated : item)))
  }

  const assemble = async () => {
    setBusy(true)
    setError('')
    try {
      const material = await api.assembleMaterial(caseId, channel)
      setMaterials((rows) => [material, ...rows])
      setChecks([false, false, false, false])
      setExported(null)
      const inherited = material.content.inherited
      const inheritedText = inherited
        ? `已沿用你上次补充的 ${inherited.fields.length} 项信息${inherited.events ? `和 ${inherited.events} 条手工时间线` : ''}。`
        : ''
      setNotice(`材料草稿已根据当前有效核算重新组装。${inheritedText}请核对正文、材料清单和事实时间线。`)
    } catch (reason) {
      await actionError(reason, '组装材料失败')
    } finally {
      setBusy(false)
    }
  }

  const saveFields = async () => {
    if (!current) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const wasConfirmed = current.status === 'confirmed'
      const updated = await api.updateMaterial(current.id, { fields: form })
      replaceMaterial(updated)
      setFormDirty(false)
      if (wasConfirmed) setChecks([false, false, false, false])
      setNotice(wasConfirmed ? '补充信息已保存，文书正文已更新。材料已回到草稿，请重新核对并确认。' : '补充信息已保存，文书正文已更新。')
    } catch (reason) {
      await actionError(reason, '保存补充信息失败')
    } finally {
      setBusy(false)
    }
  }

  const addEvent = async () => {
    if (!current) return
    const description = eventDesc.trim()
    if (!eventDate || description.length < 2) {
      setError('请填写事件日期和至少 2 个字的说明。')
      return
    }
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const updated = await api.updateMaterial(current.id, {
        events: [...manualEvents, { date: eventDate, type: eventType, description }],
      })
      replaceMaterial(updated)
      setEventDesc('')
      if (current.status === 'confirmed') setChecks([false, false, false, false])
      setNotice('事件已补录，并已写入文书的事实时间线。')
    } catch (reason) {
      await actionError(reason, '补录事件失败')
    } finally {
      setBusy(false)
    }
  }

  const removeEvent = async (index: number) => {
    if (!current) return
    setBusy(true)
    setError('')
    try {
      const updated = await api.updateMaterial(current.id, {
        events: manualEvents.filter((_, itemIndex) => itemIndex !== index),
      })
      replaceMaterial(updated)
      if (current.status === 'confirmed') setChecks([false, false, false, false])
      setNotice('已删除补录事件。')
    } catch (reason) {
      await actionError(reason, '删除事件失败')
    } finally {
      setBusy(false)
    }
  }

  const confirm = async () => {
    if (!current) return
    setBusy(true)
    try {
      const updated = await api.confirmMaterial(current.id)
      replaceMaterial(updated)
      setNotice('当前材料已确认，可以生成带版本水印的 PDF。')
    } catch (reason) {
      await actionError(reason, '确认失败')
    } finally {
      setBusy(false)
    }
  }

  const exportPdf = async (includeAppendix: boolean) => {
    if (!current) return
    setBusy(true)
    try {
      const file = await api.exportMaterial(current.id, includeAppendix)
      setExported({ ...file, expires_at: Date.now() + (file.expires_in || 600) * 1000 })
      openDownload(file.download_url)
      setNotice(includeAppendix ? '完整版 PDF 已生成（含核对附录）。' : '正文版 PDF 已生成。')
    } catch (reason) {
      await actionError(reason, '导出失败')
    } finally {
      setBusy(false)
    }
  }

  const copyDraft = async () => {
    if (!current) return
    try {
      await navigator.clipboard.writeText(current.content.draft)
      setCopied(true)
      setNotice('正文已复制到剪贴板。')
    } catch {
      setError('浏览器未允许复制，请手动选择正文复制。')
    }
  }

  const wordCount = current?.content.word_count ?? (current ? current.content.draft.replace(/\s+/g, '').length : 0)
  const factTimeline = current?.content.timeline.filter((item) => item.scope === 'fact' || item.source === 'manual') ?? []
  const systemTimeline = current?.content.timeline.filter((item) => item.scope !== 'fact' && item.source !== 'manual') ?? []

  return (
    <div className="view-stack">
      <PageHeader title="争议材料" description="按通道把已确认的核算、证据和时间线整理成可导出的文书草稿。">
        {reconciliation && <Badge tone="ok">已确认核算 v{reconciliation.revision}</Badge>}
      </PageHeader>
      <Notice tone="error" message={error} onClose={() => setError('')} />
      <Notice message={notice} onClose={() => setNotice('')} autoDismissMs={6000} />

      {!reconciliation && (
        <div className="notice-banner notice-red">
          <div className="notice-symbol">锁</div>
          <div><strong>先确认当前押金核算</strong><p>未确认核算可以查看通道要求，但不能把金额和事实组装进争议材料。</p></div>
          <Button variant="ghost" onClick={() => onNavigate('deposit')}>去确认核算</Button>
        </div>
      )}

      <section className="channel-switcher">
        {(Object.entries(channelInfo) as Array<[keyof typeof channelInfo, (typeof channelInfo)[keyof typeof channelInfo]]>).map(([id, item]) => (
          <button key={id} className={`channel-card ${channel === id ? 'active' : ''}`} onClick={() => { setChannel(id); setChecks([false, false, false, false]); setExported(null); setNotice(''); setError('') }}>
            <span className="channel-radio" /><div><strong>{item.name}</strong><p>{item.description}</p></div>
          </button>
        ))}
      </section>

      <div className="dispute-layout">
        <div className="dispute-main">
          <section className="panel material-preview">
            <div className="panel-head">
              <div><span className="eyebrow">当前文书</span><h2>文书正文预览</h2></div>
              <Badge tone={current?.status === 'confirmed' ? 'ok' : current?.status === 'invalidated' ? 'high' : current ? 'medium' : 'neutral'}>
                {current?.status === 'confirmed' ? '已确认' : current ? '草稿' : '尚未组装'}
              </Badge>
            </div>
            {current ? (
              <>
                <div className="document-paper">
                  <p className="document-kicker">提交对象 · {info.name}</p>
                  <h3>{current.content.title}</h3>
                  <pre className="draft-paper">{current.content.draft}</pre>
                  <p className="document-watermark">草稿 · 核算 v{reconciliation?.revision ?? '未绑定'} · 材料 {current.id.slice(0, 8)}</p>
                </div>
                {current.content.appendix && (
                  <details className="appendix-paper">
                    <summary>查看核对说明与系统记录（仅供自查，不进入正文）</summary>
                    <pre>{current.content.appendix}</pre>
                  </details>
                )}
                <div className="button-row document-actions">
                  <Button variant="secondary" disabled={busy} onClick={() => void copyDraft()}>{copied ? '已复制正文' : '复制正文'}</Button>
                  <span className="modal-paragraph small">正文约 {wordCount} 字。导出的正文版 PDF 只包含上面的文书正文。</span>
                </div>

                <section className="material-section" aria-labelledby="material-required-title">
                  <header className="material-section-head">
                    <span className="material-section-no" aria-hidden="true">01</span>
                    <div className="material-section-copy">
                      <h4 id="material-required-title">所需材料</h4>
                      <p>确认前请核对提交材料；“需自行准备”的项目请随申请另行附上。</p>
                    </div>
                    <span className="material-section-meta">
                      {readyCount} 项已具备{selfPrepareCount > 0 ? ` · ${selfPrepareCount} 项需自行准备` : ''}
                    </span>
                  </header>
                  <div className="submission-list">
                    {statuses.map((row) => (
                      <div key={row.name} className={`submission-row submission-${row.status}`}>
                        <span className={`check-circle ${row.status}`}>{row.status === 'ready' ? '✓' : row.status === 'missing' ? '!' : '…'}</span>
                        <p><strong>{row.name}</strong><small>{row.note}</small></p>
                        <Badge tone={requirementTone[row.status]}>{requirementLabel[row.status]}</Badge>
                      </div>
                    ))}
                  </div>
                  {missing.length > 0 && (
                    <div className="form-error material-section-alert" role="alert">
                      材料尚缺：{missing.map((item) => item.name).join('、')}。请先补齐后再确认材料；标为“需自行准备”的项目请随申请自行附上。
                    </div>
                  )}
                </section>

                <section className="material-section" aria-labelledby="material-supplement-title">
                  <header className="material-section-head">
                    <span className="material-section-no" aria-hidden="true">02</span>
                    <div className="material-section-copy">
                      <h4 id="material-supplement-title">补充信息（将写入文书正文）</h4>
                      <p>保存后正文会同步更新；如需补充租赁事实，请继续在下方「事实时间线」补录。</p>
                    </div>
                    {formDirty && <span className="material-section-meta is-dirty" aria-live="polite">有未保存的修改</span>}
                  </header>
                  <div className="material-fields">
                    {fieldLabels.map(([key, label]) => (
                      <label key={key} className="field-label">
                        {label}
                        <input
                          value={form[key] ?? ''}
                          maxLength={200}
                          onChange={(event) => {
                            setForm((rows) => ({ ...rows, [key]: event.target.value }))
                            setFormDirty(true)
                            setNotice('')
                          }}
                        />
                      </label>
                    ))}
                    <label className="field-label material-field-wide">
                      请求事项
                      <textarea rows={5} value={form.requests ?? ''} onChange={(event) => { setForm((rows) => ({ ...rows, requests: event.target.value })); setFormDirty(true); setNotice('') }} />
                    </label>
                    <label className="field-label material-field-wide">
                      补充事实与理由（选填）
                      <textarea rows={4} value={form.facts ?? ''} placeholder="例如：退租当日已与房东共同验收，房东承诺 X 日内退还押金。" onChange={(event) => { setForm((rows) => ({ ...rows, facts: event.target.value })); setFormDirty(true); setNotice('') }} />
                    </label>
                  </div>
                  <div className="button-row material-section-actions">
                    <Button disabled={busy || !formDirty} onClick={() => void saveFields()}>{busy ? '正在保存…' : '保存补充信息并更新正文'}</Button>
                  </div>
                </section>

                {!!current.content.evidence_manifest?.length && (
                  <details className="packet-refs material-evidence-refs">
                    <summary>核对证据来源和摘要</summary>
                    {current.content.evidence_manifest.map((row) => {
                      const titles = reconciliation?.result.claims.filter((claim) => claim.evidence_item_id === row.id).map((claim) => claim.title)
                      return <p key={row.id}>{row.name} · {row.reason === 'checked' ? '物件已核对' : '区域清单已归档'} ·
                        {titles?.length ? ' 关联主张 ' + titles.join('、') : ' 未用于扣款核算'} · SHA-256 <code>{row.sha256}</code>
                      </p>
                    })}
                  </details>
                )}
              </>
            ) : (
              <div className="empty-state">
                <img className="empty-photo" src="/media/materials-review.jpg" alt="整理核对文件的装饰示意图" />
                <strong>还没有 {info.name} 草稿</strong>
                <p>使用当前已确认核算生成材料，之后仍可以重新组装。</p>
                <Button disabled={!reconciliation || busy} onClick={assemble}>按此通道组装材料</Button>
              </div>
            )}
          </section>

          {current && (
            <section className="panel timeline-panel">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">租赁事实</span>
                  <h2>事实时间线</h2>
                  <p className="modal-paragraph small">只有下方补录的租赁事实会写进正文；系统操作记录仅供自查。</p>
                </div>
                <Badge tone="neutral">{factTimeline.length} 条事实</Badge>
              </div>
              <h3 className="timeline-group-title">案件事实（写入正文）</h3>
              {factTimeline.length ? (
                <ol className="fact-timeline">
                  {factTimeline.map((item, index) => {
                    const manualIndex = manualEvents.findIndex((event) => event.date === item.date && event.description === item.event)
                    return (
                      <li key={`${item.at}-${index}`} className="fact-timeline-item">
                        <span className="fact-timeline-date">{item.date ?? shortDate(item.at)}</span>
                        <div className="fact-timeline-body">
                          <div className="fact-timeline-head">
                            <span className="fact-timeline-type">{eventLabels[item.type ?? 'other'] ?? '其他'}</span>
                            {manualIndex >= 0 && (
                              <button type="button" className="fact-timeline-remove" disabled={busy} onClick={() => void removeEvent(manualIndex)}>删除</button>
                            )}
                          </div>
                          <p className="fact-timeline-event">{item.event}</p>
                          <small>手工补录</small>
                        </div>
                      </li>
                    )
                  })}
                </ol>
              ) : (
                <p className="empty-note timeline-empty">还没有案件事实。请在下方补录签约、付款、催告、报修或退租交接等关键事件。</p>
              )}
              <details className="timeline-system">
                <summary>系统记录（仅供自查，不进入正文） · {systemTimeline.length} 条</summary>
                <ul className="system-timeline">
                  {systemTimeline.map((item, index) => (
                    <li key={`${item.at}-${index}`}>
                      <span>{item.date ?? shortDate(item.at)}</span>
                      <div>
                        <strong>{eventLabels[item.type ?? 'other'] ?? '其他'} · {item.event}</strong>
                        <small>自动记录</small>
                      </div>
                    </li>
                  ))}
                  {systemTimeline.length === 0 && <li className="empty-note">暂无系统记录。</li>}
                </ul>
              </details>
              <div className="timeline-form">
                <div className="timeline-form-head">
                  <h3>补录关键事件</h3>
                  <p className="modal-paragraph small">补充签约、付款、催告、报修或退租交接等事实，保存后会写入正文，并可在此删除。</p>
                </div>
                <div className="timeline-form-row">
                  <label className="field-label">日期<input type="date" value={eventDate} onChange={(event) => { setEventDate(event.target.value); setNotice('') }} /></label>
                  <label className="field-label">类型<select value={eventType} onChange={(event) => { setEventType(event.target.value); setNotice('') }}>{eventTypes.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
                  <label className="field-label timeline-desc">说明<input value={eventDesc} maxLength={200} placeholder="例如：2026-12-01 与房东微信沟通，房东拒绝退还押金" onChange={(event) => { setEventDesc(event.target.value); setNotice('') }} /></label>
                  <Button className="timeline-submit" disabled={busy || eventDesc.trim().length < 2} onClick={() => void addEvent()}>添加事件</Button>
                </div>
              </div>
            </section>
          )}
        </div>

        <section className="material-confirm panel">
          <span className="eyebrow">确认当前材料</span>
          <h2>{current?.status === 'confirmed' ? '当前版本已确认' : current ? '核对后确认' : '等待组装'}</h2>
          {confirmations.map((label, index) => <ConfirmCheck key={label} checked={checks[index]} disabled={!current} onChange={(checked) => setChecks((rows) => rows.map((item, itemIndex) => itemIndex === index ? checked : item))}>{label}</ConfirmCheck>)}
          <div className="confirm-actions">
            <Button className="full-width" disabled={busy || !current || current.status === 'confirmed' || !allChecked || missing.length > 0} onClick={confirm}>确认当前材料</Button>
            <Button className="full-width" disabled={busy || !current || current.status !== 'confirmed'} onClick={() => void exportPdf(false)}>导出正文版 PDF</Button>
            <Button className="full-width" variant="secondary" disabled={busy || !current || current.status !== 'confirmed'} onClick={() => void exportPdf(true)}>导出完整版 PDF（含核对附录）</Button>
            {current && <Button variant="ghost" disabled={busy || !reconciliation} onClick={assemble}>重新组装当前通道</Button>}
          </div>
          {current && <p className="modal-paragraph small">重新组装会沿用你上次补充的信息和手工时间线，无需重新填写。</p>}
          {current?.confirmed_at && <p className="success-note">已于 {shortDate(current.confirmed_at)} 确认。</p>}
          {exported && <DownloadLink file={exported} label={`再次下载 ${exported.original_name}`} />}
          <p className="modal-paragraph small">材料变化或核算重新确认后，旧材料会自动失效。修改补充信息或时间线后需要重新确认。</p>
        </section>
      </div>
    </div>
  )
}
