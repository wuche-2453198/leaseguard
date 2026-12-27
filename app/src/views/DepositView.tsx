import { useEffect, useState } from 'react'
import { api, ApiError, type DepositClaim, type EvidenceItem, type EvidenceResponse, type Reconciliation } from '../api'
import { Badge, Button, ConfirmCheck, Modal, Notice, PageHeader } from '../components/ui'
import { money, shortDate } from '../lib/files'
import type { AppView } from '../ui-types'

const admissionLabel = {
  legacy: '区域清单已归档', checked: '物件已核对', staging: '尚未归档', pending: '待核对',
  unlinked: '物件未关联', invalid: '完整性异常', simulation: '模拟材料',
}

function allowed(item: EvidenceItem, claimId?: string) {
  return item.admission?.eligible && (!item.admission.claim_id || item.admission.claim_id === claimId)
}

function EvidencePicker({
  label,
  items,
  checklist,
  value,
  disabled,
  onChange,
}: {
  label: string
  items: EvidenceItem[]
  checklist: EvidenceResponse['checklist']
  value: string
  disabled?: boolean
  onChange: (value: string) => void
}) {
  const [open, setOpen] = useState(false)
  const areaName = (item: EvidenceItem) =>
    checklist.find((row) => row.key === item.checklist_key)?.area ?? item.checklist_key
  const selected = items.find((item) => item.id === value) ?? null
  const thumbUrl = (item: EvidenceItem) =>
    `${item.file.download_url}${item.file.download_url.includes('?') ? '&' : '?'}inline=1`
  return (
    <div className="evidence-picker">
      <span className="field-label">{label}</span>
      <div className={`evidence-current ${selected ? 'has-selection' : ''}`}>
        {selected ? (
          <img className="evidence-current-thumb" src={thumbUrl(selected)} alt={`${areaName(selected)}存证缩略图`} loading="lazy" />
        ) : (
          <span className="evidence-current-thumb evidence-current-empty" aria-hidden="true">—</span>
        )}
        <span className="evidence-current-copy">
          {selected ? (
            <>
              <strong>{areaName(selected)} · {shortDate(selected.captured_at)}</strong>
              <small title={selected.file.original_name}>{selected.file.original_name} · {admissionLabel[selected.admission.reason]}</small>
            </>
          ) : (
            <>
              <strong>暂未关联存证</strong>
              <small>可以选择一张已归档的存证，也可以稍后再关联。</small>
            </>
          )}
        </span>
        <Button type="button" variant="secondary" disabled={disabled} onClick={() => setOpen(true)}>
          {selected ? '更换存证' : '选择存证'}
        </Button>
      </div>
      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title={label}
        className="evidence-picker-modal"
        footer={<Button type="button" variant="ghost" onClick={() => setOpen(false)}>关闭</Button>}
      >
        <p className="modal-paragraph small">按区域、拍摄时间和缩略图选择证据。当前案件共 {items.length} 张可用存证。</p>
        <div className="evidence-picker-grid" role="radiogroup" aria-label={label}>
          <button
            type="button"
            role="radio"
            aria-checked={value === ''}
            className={`evidence-option evidence-option-none ${value === '' ? 'active' : ''}`}
            disabled={disabled}
            onClick={() => { onChange(''); setOpen(false) }}
          >
            不关联存证
          </button>
          {items.map((item) => (
            <button
              type="button"
              role="radio"
              aria-checked={value === item.id}
              key={item.id}
              className={`evidence-option ${value === item.id ? 'active' : ''}`}
              disabled={disabled}
              onClick={() => { onChange(item.id); setOpen(false) }}
            >
              <img src={thumbUrl(item)} alt={`${areaName(item)}存证缩略图`} loading="lazy" />
              <span>
                <strong>{areaName(item)} · {shortDate(item.captured_at)}</strong>
                <small title={item.file.original_name}>{item.file.original_name}</small>
                <small>{admissionLabel[item.admission.reason]}</small>
              </span>
            </button>
          ))}
        </div>
        {items.length === 0 && <p className="modal-paragraph small">当前没有可关联的可用存证。请先到入住存证页归档照片。</p>}
      </Modal>
    </div>
  )
}

const supportLabel = { supported: '支持', partial: '部分支持', insufficient: '依据不足', excluded: '暂不扣减' } as const
const supportTone = { supported: 'ok', partial: 'medium', insufficient: 'low', excluded: 'info' } as const

export function DepositView({ caseId, onNavigate }: { caseId: string; onNavigate: (view: AppView) => void }) {
  const [claims, setClaims] = useState<DepositClaim[]>([])
  const [reconciliations, setReconciliations] = useState<Reconciliation[]>([])
  const [evidence, setEvidence] = useState<EvidenceResponse | null>(null)
  const [title, setTitle] = useState('')
  const [amount, setAmount] = useState('')
  const [category, setCategory] = useState('damage')
  const [description, setDescription] = useState('')
  const [basis, setBasis] = useState('')
  const [evidenceId, setEvidenceId] = useState('')
  const [depositAmount, setDepositAmount] = useState('')
  const [reviewGate, setReviewGate] = useState<'loading' | 'manual' | 'blocked' | 'bound'>('loading')
  const [disputedAmount, setDisputedAmount] = useState('0')
  const [litigation, setLitigation] = useState(false)
  const [manualHandoff, setManualHandoff] = useState(false)
  const [ack, setAck] = useState(false)
  const [recalcAck, setRecalcAck] = useState(false)
  const [changes, setChanges] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = async () => {
    try {
      const [claimRows, reconciliationRows, evidenceData, reviews] = await Promise.all([
        api.listClaims(caseId),
        api.listReconciliations(caseId),
        api.listEvidence(caseId),
        api.listContractReviews(caseId),
      ])
      const review = reviews[0]
      const plan = review?.agent
      const fen = plan && plan.status !== 'unavailable' ? plan.depositFen : null
      if (review && (!review.confirmed_at || (plan && fen === null))) {
        setReviewGate('blocked')
        setDepositAmount('')
      } else if (fen !== null) {
        setReviewGate('bound')
        setDepositAmount((fen / 100).toFixed(2))
      } else {
        setReviewGate('manual')
      }
      setChanges({})
      setAck(false)
      setRecalcAck(false)
      setClaims(claimRows)
      setReconciliations(reconciliationRows)
      setEvidence(evidenceData)
      setEvidenceId(id => evidenceData.items.some(item => item.id === id && allowed(item)) ? id : '')
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取押金核算资料')
    }
  }

  useEffect(() => {
    void load()
  }, [caseId])

  const latest = reconciliations[0] ?? null
  const confirmed = latest?.status === 'confirmed'
  const records = evidence?.items ?? []
  const pendingChanges = claims.some(c => c.id in changes && changes[c.id] !== (c.evidence_item_id ?? ''))
  const deductionTotal = latest ? latest.result.claims.reduce((sum, item) => sum + item.deduction_high, 0) : 0
  const excludedTotal = latest ? Math.max(0, latest.result.total_claims - deductionTotal) : 0
  const available = records.filter(item => allowed(item))
  const excluded = records.filter(item => !item.admission?.eligible)
  const updateEvidence = async (claim: DepositClaim) => {
    setBusy(true)
    setNotice('')
    const hadPrior = reconciliations.length > 0
    try {
      await api.updateClaimEvidence(claim, changes[claim.id] || null)
      await load()
      setNotice(hadPrior ? '证据关联已更新，旧核算确认与争议材料已失效，请重新生成并确认。' : '证据关联已更新。录入全部主张后即可生成核算。')
    } catch (reason) {
      await load()
      setError(reason instanceof ApiError ? reason.message : '无法更新证据关联')
    } finally {
      setBusy(false)
    }
  }

  const addClaim = async () => {
    const numericAmount = Number(amount)
    if (!title.trim() || !Number.isFinite(numericAmount) || numericAmount <= 0) return
    setBusy(true)
    const hadPrior = reconciliations.length > 0
    try {
      await api.createClaim(caseId, {
        title: title.trim(),
        amount: numericAmount,
        category,
        description: description.trim(),
        contract_basis: basis.trim() || null,
        evidence_item_id: evidenceId || null,
      })
      setTitle('')
      setAmount('')
      setDescription('')
      setBasis('')
      setEvidenceId('')
      await load()
      setNotice(hadPrior ? '主张已保存，旧核算确认和争议材料已经失效，请重新生成并确认。' : '主张已保存。录入全部主张后即可生成核算。')
    } catch (reason) {
      if (reason instanceof ApiError && [409, 422].includes(reason.status)) await load()
      setError(reason instanceof ApiError ? reason.message : '保存主张失败')
    } finally {
      setBusy(false)
    }
  }

  const removeClaim = async (claimId: string) => {
    setBusy(true)
    try {
      await api.deleteClaim(claimId)
      await load()
      setNotice('主张已删除，需要重新生成核算。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '删除主张失败')
    } finally {
      setBusy(false)
    }
  }

  const calculate = async () => {
    const deposit = Number(depositAmount)
    const disputed = Number(disputedAmount)
    if (!Number.isFinite(deposit) || deposit <= 0 || !Number.isFinite(disputed) || disputed < 0) {
      setError('请输入有效的押金和争议金额')
      return
    }
    setBusy(true)
    try {
      await api.createReconciliation(caseId, {
        deposit_amount: deposit,
        disputed_amount: disputed,
        litigation,
        manual_handoff: manualHandoff,
      })
      setAck(false)
      setRecalcAck(false)
      await load()
      setNotice('新核算版本已生成。请逐项核对后确认当前版本。')
    } catch (reason) {
      if (reason instanceof ApiError && [409, 422].includes(reason.status)) await load()
      setError(reason instanceof ApiError ? reason.message : '生成核算失败')
    } finally {
      setBusy(false)
    }
  }

  const confirm = async () => {
    if (!latest || !ack) return
    setBusy(true)
    try {
      await api.confirmReconciliation(latest.id)
      setAck(false)
      await load()
      setNotice('当前核算版本已确认，可以组装争议材料。')
    } catch (reason) {
      if (reason instanceof ApiError && [409, 422].includes(reason.status)) await load()
      setError(reason instanceof ApiError ? reason.message : '确认失败')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="view-stack">
      <PageHeader title="押金核算" description="逐项对照房东主张、合同依据与存证，得到参考返还区间。">
        <div className="revision-chip"><span>核算版本</span><strong>v{latest?.revision ?? 0}</strong><Badge tone={latest?.status === 'superseded' ? 'high' : confirmed ? 'ok' : 'medium'}>{latest?.status === 'superseded' ? '已失效' : confirmed ? '已确认' : latest ? '待确认' : '未核算'}</Badge></div>
      </PageHeader>

      <Notice tone="error" message={error} onClose={() => setError('')} />
      <Notice message={notice} onClose={() => setNotice('')} autoDismissMs={6000} />

      {latest && latest.status !== 'superseded' ? (
        <>
          <section className="refund-panel refund-panel-simple">
            <div className="refund-main">
              <span className="eyebrow">参考返还区间</span>
              <div className="refund-range"><strong>{money(latest.result.refund_low)}</strong><i>至</i><strong>{money(latest.result.refund_high)}</strong></div>
            </div>
            <div className="refund-formula">
              <span>押金 {money(latest.deposit_amount)}</span><b>−</b><span>可参考扣减 {money(deductionTotal)}</span><b>=</b><span>参考下限 {money(latest.result.refund_low)}</span>
            </div>
            <div className="refund-status">
              <span>房东主张合计</span><strong>{money(latest.result.total_claims)}</strong>
              {excludedTotal > 0 && <span>未计入扣减 {money(excludedTotal)}</span>}
            </div>
          </section>
          <details className="refund-notes">
            <summary>查看计算口径与说明</summary>
            <div className="refund-notes-body">
              <p>参考上限为押金全额 {money(latest.result.refund_high)}（不扣减时）。支持程度只反映现有依据与证据是否齐全。</p>
              {excludedTotal > 0 && <p>未计入扣减的 {money(excludedTotal)}：依据不足或属于自然损耗，暂不计入参考扣减。</p>}
              <p>另记争议金额 {money(latest.result.disputed_amount)}（不参与计算）：是你与房东另有分歧、尚未计入上述主张的金额，仅作记录。</p>
            </div>
          </details>
        </>
      ) : latest?.status === 'superseded' ? (
        <div className="notice-banner notice-warm">
          <div className="notice-symbol">↻</div>
          <div><strong>已有 {claims.length} 条主张，旧核算已失效</strong><p>旧核算确认与依赖它的争议材料不再有效。{reviewGate === 'blocked' ? '请先确认最新合同审查，再按当前主张与存证重新生成核算。' : '请按当前主张与存证重新生成核算。'}</p></div>
          <Button variant="ghost" onClick={() => onNavigate('review')}>前往合同审查</Button>
        </div>
      ) : (
        <div className="notice-banner notice-blue"><div className="notice-symbol">1</div><div><strong>先录入房东主张，再生成核算</strong><p>合同依据和证据可以稍后补充，缺少时核算会明确标出缺口。</p></div></div>
      )}

      {latest && latest.status !== 'superseded' && (
        <section className="claims-section">
          <div className="section-title-row"><h2>逐项对照</h2><Badge tone="neutral">{latest.result.claims.length} 条主张</Badge></div>
          <div className="claim-list">
            {latest.result.claims.map((item, index) => (
              <article className={`claim-card support-border-${item.support}`} key={item.claim_id}>
                <div className="claim-index">{String(index + 1).padStart(2, '0')}</div>
                <div className="claim-main">
                  <div className="claim-head"><div><h3>{item.title}</h3><small>核算版本 v{latest.revision}</small></div><strong>{money(item.amount)}</strong><Badge tone={supportTone[item.support]}>{supportLabel[item.support]}</Badge></div>
                  <div className="claim-comparison">
                    <div><span>合同依据</span><p>{item.contract_basis || '尚未关联合同条款'}</p></div>
                    <div><span>存证证据</span><p>{item.evidence_item_id ? '已关联符合条件的存证' : '尚未关联存证项'}</p></div>
                    <div><span>计算口径</span><p>{item.deduction_high === 0 ? '当前不计入扣减。' : `参考扣减上限 ${money(item.deduction_high)}，下限为零。`}</p></div>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      <div className="deposit-lower-grid">
        <section className="panel add-claim-panel">
          <h2>补录主张</h2>
          <div className="claim-form">
            <label>扣款项目<input value={title} onChange={(event) => { setTitle(event.target.value); setNotice('') }} placeholder="例如：窗帘清洗费" /></label>
            <label>金额<input inputMode="decimal" value={amount} onChange={(event) => { setAmount(event.target.value); setNotice('') }} placeholder="300" /></label>
            <label>类别<select value={category} onChange={(event) => { setCategory(event.target.value); setNotice('') }}><option value="damage">人为损坏</option><option value="cleaning">清洁费</option><option value="repair">维修费</option><option value="natural_wear">自然损耗</option><option value="other">其他</option></select></label>
          </div>
          <label className="field-label">说明<textarea rows={2} value={description} onChange={(event) => { setDescription(event.target.value); setNotice('') }} /></label>
          <label className="field-label">合同依据<textarea rows={2} value={basis} onChange={(event) => { setBasis(event.target.value); setNotice('') }} placeholder="填写合同条款或原文摘录" /></label>
          <EvidencePicker
            label="关联可用存证（可选，可按区域和拍摄时间选择）"
            items={available}
            checklist={evidence?.checklist ?? []}
            value={evidenceId}
            disabled={busy}
            onChange={(value) => { setEvidenceId(value); setNotice('') }}
          />
          {!!excluded.length && <details className="packet-refs"><summary>{excluded.length} 份存证暂不可用</summary>
            {excluded.map(item => <p key={item.id}>{item.file.original_name} · {admissionLabel[item.admission?.reason] ?? '请刷新'}</p>)}
            <Button variant="ghost" onClick={() => onNavigate('evidence')}>前往存证页核对</Button>
          </details>}
          <Button disabled={busy || !title.trim() || !amount} onClick={addClaim}>加入核算</Button>
          {claims.map(claim => {
            const items = records.filter(row => allowed(row, claim.id))
            const current = claim.evidence_item_id ?? ''
            const selected = changes[claim.id] ?? current
            return <div key={claim.id} className="claim-reference">
              <EvidencePicker
                label={`${claim.title} · ${money(claim.amount)} 的证据`}
                items={items}
                checklist={evidence?.checklist ?? []}
                value={selected}
                disabled={busy}
                onChange={(value) => { setChanges({ ...changes, [claim.id]: value }); setNotice('') }}
              />
              {current && !items.some(row => row.id === current) && <small className="form-error">原证据已失效，请更换或解除。</small>}
              <div className="button-row">
                <Button disabled={busy || selected === current} onClick={() => void updateEvidence(claim)}>更新关联</Button>
                <button className="text-link" disabled={busy} onClick={() => void removeClaim(claim.id)}>删除主张</button>
              </div>
              {current !== selected && <small>关联尚未保存。请点击“更新关联”，再重新核算并确认材料。</small>}
            </div>
          })}
        </section>

        <aside className="panel confirm-deposit-panel">
          <h2>{confirmed ? `当前版本 v${latest?.revision} 已确认` : '押金核算与确认'}</h2>
          {reviewGate === 'blocked' && <div className="binding-note">请先核对最新合同的押金并确认审查。
            <Button variant="ghost" onClick={() => onNavigate('review')}>前往合同审查</Button></div>}
          <label className="field-label">{reviewGate === 'bound' ? '已确认合同押金（元）' : '押金金额（元）'}<input readOnly={reviewGate !== 'manual'} inputMode="decimal" value={depositAmount} onChange={(event) => { setDepositAmount(event.target.value); setNotice('') }} /></label>
          <label className="field-label">争议金额<input inputMode="decimal" value={disputedAmount} onChange={(event) => { setDisputedAmount(event.target.value); setNotice('') }} /></label>
          <ConfirmCheck checked={litigation} onChange={(checked) => { setLitigation(checked); setNotice('') }}>案件已经进入诉讼或仲裁</ConfirmCheck>
          <ConfirmCheck checked={manualHandoff} onChange={(checked) => { setManualHandoff(checked); setNotice('') }}>同时申请人工复核</ConfirmCheck>
          <div className="confirm-actions">
            <Button disabled={busy || pendingChanges || reviewGate === 'loading' || reviewGate === 'blocked' || confirmed} onClick={calculate}>生成新核算版本</Button>
            <Button variant="secondary" disabled={pendingChanges || !confirmed} onClick={() => onNavigate('dispute')}>进入争议材料</Button>
          </div>
          {confirmed && (
            <div className="binding-note">
              <p className="modal-paragraph small">当前版本已确认并锁定。如需重新核算，请先修改主张、押金金额或存证，再确认旧确认将失效。</p>
              <ConfirmCheck checked={recalcAck} onChange={setRecalcAck}>我理解重新核算会生成新版本，当前已确认版本和依赖它的争议材料将失效。</ConfirmCheck>
              <Button variant="secondary" disabled={busy || pendingChanges || !recalcAck || reviewGate === 'loading' || reviewGate === 'blocked'} onClick={calculate}>生成新核算版本（替换已确认版本）</Button>
            </div>
          )}
          {latest?.status === 'draft' && (
            <div className="binding-note">
              <ConfirmCheck checked={ack} onChange={setAck}>我已核对逐项主张、依据、证据缺口和计算口径。</ConfirmCheck>
              <Button disabled={busy || pendingChanges || !ack} onClick={confirm}>确认核算 v{latest.revision}</Button>
            </div>
          )}
          {latest?.confirmed_at && latest.status === 'confirmed' && <p className="success-note">已于 {shortDate(latest.confirmed_at)} 确认。</p>}
        </aside>
      </div>
    </div>
  )
}
