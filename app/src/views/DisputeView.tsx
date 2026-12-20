import { useEffect, useState } from 'react'
import { api, ApiError, type DisputeMaterial, type Reconciliation, type ServerFile } from '../api'
import { Badge, Button, ConfirmCheck } from '../components/ui'
import { money, openDownload, shortDate } from '../lib/files'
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
  '我理解文件由本人导出并自行提交，系统不代为提交。',
] as const

export function DisputeView({ caseId, onNavigate }: { caseId: string; onNavigate: (view: AppView) => void }) {
  const [materials, setMaterials] = useState<DisputeMaterial[]>([])
  const [reconciliations, setReconciliations] = useState<Reconciliation[]>([])
  const [channel, setChannel] = useState<keyof typeof channelInfo>('12315')
  const [checks, setChecks] = useState([false, false, false, false])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [exported, setExported] = useState<ServerFile | null>(null)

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

  const assemble = async () => {
    setBusy(true)
    setError('')
    try {
      const material = await api.assembleMaterial(caseId, channel)
      setMaterials((rows) => [material, ...rows])
      setChecks([false, false, false, false])
      setExported(null)
      setNotice('材料草稿已根据当前有效核算重新组装。')
    } catch (reason) {
      await actionError(reason, '组装材料失败')
    } finally {
      setBusy(false)
    }
  }

  const confirm = async () => {
    if (!current) return
    setBusy(true)
    try {
      const updated = await api.confirmMaterial(current.id)
      setMaterials((rows) => rows.map((item) => (item.id === updated.id ? updated : item)))
      setNotice('当前材料已确认，可以生成带版本水印的 PDF。')
    } catch (reason) {
      await actionError(reason, '确认失败')
    } finally {
      setBusy(false)
    }
  }

  const exportPdf = async () => {
    if (!current) return
    setBusy(true)
    try {
      const file = await api.exportMaterial(current.id)
      setExported(file)
      openDownload(file.download_url)
      setNotice('材料 PDF 已生成，链接十分钟内有效。')
    } catch (reason) {
      await actionError(reason, '导出失败')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="view-stack">
      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}

      {!reconciliation && (
        <div className="notice-banner notice-red">
          <div className="notice-symbol">锁</div>
          <div><strong>先确认当前押金核算</strong><p>未确认核算可以查看通道要求，但不能把金额和事实组装进争议材料。</p></div>
          <Button variant="ghost" onClick={() => onNavigate('deposit')}>去确认核算</Button>
        </div>
      )}

      <section className="channel-switcher">
        {(Object.entries(channelInfo) as Array<[keyof typeof channelInfo, (typeof channelInfo)[keyof typeof channelInfo]]>).map(([id, item]) => (
          <button key={id} className={`channel-card ${channel === id ? 'active' : ''}`} onClick={() => { setChannel(id); setChecks([false, false, false, false]); setExported(null) }}>
            <span className="channel-radio" /><div><strong>{item.name}</strong><p>{item.description}</p></div>
          </button>
        ))}
      </section>

      <div className="dispute-layout">
        <section className="panel material-preview">
          <div className="panel-head">
            <div><span className="eyebrow">当前文书</span><h2>{info.title}</h2></div>
            <Badge tone={current?.status === 'confirmed' ? 'ok' : current?.status === 'invalidated' ? 'high' : current ? 'medium' : 'neutral'}>
              {current?.status === 'confirmed' ? '已确认' : current ? '草稿' : '尚未组装'}
            </Badge>
          </div>
          {current ? (
            <div className="document-paper">
              <p className="document-kicker">提交对象 · {info.name}</p>
              <h3>{current.content.title}</h3>
              <p>{current.content.draft}</p>
              {reconciliation && <p>参考返还区间为 <strong>{money(reconciliation.result.refund_low)} 至 {money(reconciliation.result.refund_high)}</strong>。该区间为参考值，非结论。</p>}
              <h4>所需材料</h4>
              <div className="submission-list">{current.content.requirements.map((item) => <div key={item}><span className="check-circle done">✓</span><p><strong>{item}</strong><small>来自当前案件版本</small></p></div>)}</div>
              <h4>已归档证据</h4>
              <p>{current.content.evidence_directory.length ? current.content.evidence_directory.join('、') : '尚无符合准入条件的证据，请核对归档、物件关联和文件完整性。'}</p>
              {!!current.content.evidence_manifest?.length && <details className="packet-refs"><summary>核对证据来源和摘要</summary>
                {current.content.evidence_manifest.map(row => {
                  const titles = reconciliation?.result.claims.filter(c => c.evidence_item_id === row.id).map(c => c.title)
                  return <p key={row.id}>{row.name} · {row.reason === 'checked' ? '物件已核对' : '区域清单已归档'} ·
                    {titles?.length ? ' 关联主张 ' + titles.join('、') : ' 未用于扣款核算'} · SHA-256 <code>{row.sha256}</code>
                  </p>
                })}
              </details>}
              <p className="document-watermark">草稿 · 核算 v{reconciliation?.revision ?? '未绑定'} · 材料 {current.id.slice(0, 8)}</p>
            </div>
          ) : (
            <div className="empty-state">
              <img className="empty-photo" src="/media/materials-review.jpg" alt="整理核对文件的装饰示意图" />
              <p className="empty-photo-cap">装饰示意图，非案件材料</p>
              <strong>还没有 {info.name} 草稿</strong>
              <p>使用当前已确认核算生成材料，之后仍可以重新组装。</p>
              <Button disabled={!reconciliation || busy} onClick={assemble}>按此通道组装材料</Button>
            </div>
          )}
        </section>

        <section className="material-confirm panel">
          <span className="eyebrow">确认当前材料</span>
          <h2>{current?.status === 'confirmed' ? '当前版本已确认' : current ? '核对后确认' : '等待组装'}</h2>
          {confirmations.map((label, index) => <ConfirmCheck key={label} checked={checks[index]} disabled={!current} onChange={(checked) => setChecks((rows) => rows.map((item, itemIndex) => itemIndex === index ? checked : item))}>{label}</ConfirmCheck>)}
          <div className="confirm-actions">
            <Button className="full-width" disabled={busy || !current || current.status === 'confirmed' || !allChecked} onClick={confirm}>确认当前材料</Button>
            <Button className="full-width" disabled={busy || !current || current.status !== 'confirmed'} onClick={exportPdf}>导出带水印 PDF</Button>
            <Button variant="ghost" disabled={busy || !reconciliation} onClick={assemble}>重新组装当前通道</Button>
          </div>
          {current?.confirmed_at && <p className="success-note">已于 {shortDate(current.confirmed_at)} 确认。</p>}
          {exported && <button className="text-link" onClick={() => openDownload(exported.download_url)}>再次下载 {exported.original_name}</button>}
          <p className="modal-paragraph small">材料变化或核算重新确认后，旧材料会自动失效。</p>
        </section>

        {current && (
          <section className="panel timeline-panel">
            <div className="panel-head"><h2>事实时间线</h2></div>
            <div className="timeline">{current.content.timeline.length ? current.content.timeline.map((item) => <div key={`${item.at}-${item.event}`}><span>{shortDate(item.at)}</span><strong>{item.event}</strong><p>来自已归档存证</p></div>) : <div><span>当前</span><strong>暂未归档存证</strong><p>时间线保留证据缺口。</p></div>}</div>
          </section>
        )}
      </div>
    </div>
  )
}
