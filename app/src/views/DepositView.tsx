import { useEffect, useState } from 'react'
import { api, ApiError, type DepositClaim, type EvidenceResponse, type Reconciliation } from '../api'
import { Badge, Button, ConfirmCheck, SectionHeader } from '../components/ui'
import { money, shortDate } from '../lib/files'
import type { AppView } from '../ui-types'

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
      setClaims(claimRows)
      setReconciliations(reconciliationRows)
      setEvidence(evidenceData)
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
  const archivedEvidence = evidence?.items.filter((item) => item.status === 'archived') ?? []

  const addClaim = async () => {
    const numericAmount = Number(amount)
    if (!title.trim() || !Number.isFinite(numericAmount) || numericAmount <= 0) return
    setBusy(true)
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
      setNotice('主张已保存，旧核算确认和争议材料已经失效。')
    } catch (reason) {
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
      await load()
      setNotice('新核算版本已生成。请逐项核对后确认当前版本。')
    } catch (reason) {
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
      setError(reason instanceof ApiError ? reason.message : '确认失败')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="view-stack">
      <SectionHeader
        eyebrow="03 · 退租押金核算"
        title="把每一项扣款放回合同和证据里"
        description="服务端比较主张、合同依据和已归档证据，给出参考返还区间。区间只整理事实与依据，不判断责任归属。"
        action={<div className="revision-chip"><span>核算版本</span><strong>v{latest?.revision ?? 0}</strong><Badge tone={confirmed ? 'ok' : 'medium'}>{confirmed ? '已确认' : latest ? '待确认' : '未核算'}</Badge></div>}
      />

      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}

      {latest ? (
        <section className="refund-panel">
          <div><span className="eyebrow">参考返还区间</span><div className="refund-range"><strong>{money(latest.result.refund_low)}</strong><i>至</i><strong>{money(latest.result.refund_high)}</strong></div><p>{latest.result.disclaimer}</p></div>
          <div className="refund-formula"><span>押金 {money(latest.deposit_amount)}</span><b>−</b><span>主张合计 {money(latest.result.total_claims)}</span><span className="formula-note">支持程度只反映现有依据与证据是否齐全</span></div>
          <div className="refund-status"><span>房东主张合计</span><strong>{money(latest.result.total_claims)}</strong><span>争议金额另记 {money(latest.result.disputed_amount)}</span></div>
        </section>
      ) : (
        <div className="notice-banner notice-blue"><div className="notice-symbol">1</div><div><strong>先录入房东主张，再生成核算</strong><p>合同依据和证据可以稍后补充，缺少时核算会明确标出缺口。</p></div></div>
      )}

      {latest?.status === 'superseded' && <div className="notice-banner notice-red"><div className="notice-symbol">!</div><div><strong>旧核算确认已失效</strong><p>主张、金额或证据发生变化后，旧确认和依赖它的争议材料不再有效。</p></div></div>}

      {latest && (
        <section className="claims-section">
          <div className="section-title-row"><div><span className="eyebrow">逐项对照</span><h2>房东主张、合同依据与存证证据</h2></div><Badge tone="neutral">{latest.result.claims.length} 条主张</Badge></div>
          <div className="claim-list">
            {latest.result.claims.map((item, index) => (
              <article className={`claim-card support-border-${item.support}`} key={item.claim_id}>
                <div className="claim-index">{String(index + 1).padStart(2, '0')}</div>
                <div className="claim-main">
                  <div className="claim-head"><div><h3>{item.title}</h3><small>核算版本 v{latest.revision}</small></div><strong>{money(item.amount)}</strong><Badge tone={supportTone[item.support]}>{supportLabel[item.support]}</Badge></div>
                  <div className="claim-comparison">
                    <div><span>合同依据</span><p>{item.contract_basis || '尚未关联合同条款'}</p></div>
                    <div><span>存证证据</span><p>{item.evidence_item_id ? '已关联本案归档存证' : '尚未关联存证项'}</p></div>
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
          <span className="eyebrow">补录主张</span>
          <h2>房东又提出了一项扣款？</h2>
          <div className="claim-form">
            <label>扣款项目<input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="例如：窗帘清洗费" /></label>
            <label>金额<input inputMode="decimal" value={amount} onChange={(event) => setAmount(event.target.value)} placeholder="300" /></label>
            <label>类别<select value={category} onChange={(event) => setCategory(event.target.value)}><option value="damage">人为损坏</option><option value="cleaning">清洁费</option><option value="repair">维修费</option><option value="natural_wear">自然损耗</option><option value="other">其他</option></select></label>
          </div>
          <label className="field-label">说明<textarea rows={2} value={description} onChange={(event) => setDescription(event.target.value)} /></label>
          <label className="field-label">合同依据<textarea rows={2} value={basis} onChange={(event) => setBasis(event.target.value)} placeholder="填写合同条款或原文摘录" /></label>
          <label className="field-label">关联已归档存证<select value={evidenceId} onChange={(event) => setEvidenceId(event.target.value)}><option value="">暂不关联</option>{archivedEvidence.map((item) => <option key={item.id} value={item.id}>{item.file.original_name} · {item.checklist_key}</option>)}</select></label>
          <Button disabled={busy || !title.trim() || !amount} onClick={addClaim}>加入核算</Button>
          {claims.length > 0 && <div className="missing-terms">{claims.map((item) => <div className="missing-row" key={item.id}><span>{item.title} · {money(item.amount)}</span><button className="text-link" disabled={busy} onClick={() => void removeClaim(item.id)}>删除</button></div>)}</div>}
        </section>

        <aside className="panel confirm-deposit-panel">
          <span className="eyebrow">生成并确认</span>
          <h2>{confirmed ? `当前版本 v${latest?.revision} 已确认` : '按当前输入重新核算'}</h2>
          {reviewGate === 'blocked' && <div className="binding-note">请先核对最新合同的押金并确认审查。
            <Button variant="ghost" onClick={() => onNavigate('review')}>前往合同审查</Button></div>}
          <label className="field-label">{reviewGate === 'bound' ? '已确认合同押金（元）' : '押金金额（元）'}<input readOnly={reviewGate !== 'manual'} inputMode="decimal" value={depositAmount} onChange={(event) => setDepositAmount(event.target.value)} /></label>
          <label className="field-label">争议金额<input inputMode="decimal" value={disputedAmount} onChange={(event) => setDisputedAmount(event.target.value)} /></label>
          <ConfirmCheck checked={litigation} onChange={setLitigation}>案件已经进入诉讼或仲裁</ConfirmCheck>
          <ConfirmCheck checked={manualHandoff} onChange={setManualHandoff}>同时申请人工复核</ConfirmCheck>
          <div className="confirm-actions"><Button disabled={busy || reviewGate === 'loading' || reviewGate === 'blocked'} onClick={calculate}>生成新核算版本</Button><Button variant="secondary" disabled={!confirmed} onClick={() => onNavigate('dispute')}>进入争议材料</Button></div>
          {latest?.status === 'draft' && (
            <div className="binding-note">
              <ConfirmCheck checked={ack} onChange={setAck}>我已核对逐项主张、依据、证据缺口和计算口径，理解该区间是参考值。</ConfirmCheck>
              <Button disabled={busy || !ack} onClick={confirm}>确认核算 v{latest.revision}</Button>
            </div>
          )}
          {latest?.confirmed_at && <p className="success-note">已于 {shortDate(latest.confirmed_at)} 确认。</p>}
        </aside>
      </div>
    </div>
  )
}
