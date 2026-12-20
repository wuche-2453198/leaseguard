import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ApiError, type EvidenceResponse, type ServerFile } from '../api'
import { Badge, Button, SectionHeader } from '../components/ui'
import { fullDate, openDownload, shortDate } from '../lib/files'
import { EvidenceAgentPanel } from './EvidenceAgentPanel'

export function EvidenceView({ caseId }: { caseId: string }) {
  const [data, setData] = useState<EvidenceResponse | null>(null)
  const [busyKey, setBusyKey] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [exports, setExports] = useState<ServerFile[]>([])
  const inputs = useRef<Record<string, HTMLInputElement | null>>({})

  const load = async () => {
    try {
      setData(await api.listEvidence(caseId))
      setError('')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '无法读取存证记录')
    }
  }

  useEffect(() => {
    void load()
  }, [caseId])

  const grouped = useMemo(() => {
    if (!data) return []
    const areas = [...new Set(data.checklist.map((item) => item.area))]
    return areas.map((area) => ({ area, items: data.checklist.filter((item) => item.area === area) }))
  }, [data])

  const upload = async (checklistKey: string, file?: File) => {
    if (!file) return
    setBusyKey(checklistKey)
    setError('')
    setNotice('')
    try {
      const stored = await api.uploadFile(caseId, 'evidence', file)
      await api.addEvidence(caseId, {
        file_id: stored.id,
        checklist_key: checklistKey,
        captured_at: new Date().toISOString(),
      })
      setNotice(`${file.name} 已暂存，核对后点击确认归档。`)
      await load()
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '文件上传失败')
    } finally {
      setBusyKey(null)
      const input = inputs.current[checklistKey]
      if (input) input.value = ''
    }
  }

  const archive = async (evidenceId: string) => {
    setBusyKey(evidenceId)
    setError('')
    try {
      await api.archiveEvidence(evidenceId)
      for (let attempt = 0; attempt < 15; attempt += 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 1000))
        const latest = await api.listEvidence(caseId)
        setData(latest)
        if (latest.items.find((item) => item.id === evidenceId)?.status === 'archived') {
          setNotice('存证已归档并写入哈希链。核算与争议材料需要按新证据重新确认。')
          return
        }
      }
      throw new Error('归档仍在处理中，请稍后刷新页面')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : '归档失败')
    } finally {
      setBusyKey(null)
    }
  }

  const exportPack = async () => {
    setBusyKey('export')
    setError('')
    try {
      const result = await api.exportEvidence(caseId)
      setExports(result.files)
      setNotice('存证包已生成，导出的三个文件均使用十分钟有效的签名链接。')
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '导出失败')
    } finally {
      setBusyKey(null)
    }
  }

  if (!data) {
    if (error) {
      return (
        <div className="view-stack">
          <SectionHeader
            eyebrow="02 · 入住存证"
            title="先暂存，再确认归档"
            description="服务端保存原件、SHA-256 和模拟拍摄时间。归档会写入哈希链，导出前重新校验全部文件。"
          />
          <div className="form-error" role="alert">
            {error}
            <Button variant="ghost" onClick={() => void load()}>重新读取入住存证</Button>
          </div>
        </div>
      )
    }
    return <div className="content-loading">正在读取入住存证…</div>
  }

  const archived = data.items.filter((item) => item.status === 'archived')
  const staged = data.items.filter((item) => item.status === 'staging')
  const checklistKeys = new Set(data.checklist.map((item) => item.key))
  const archivedKeys = new Set(
    archived.map((item) => item.checklist_key).filter((key) => checklistKeys.has(key)),
  )
  const missing = data.checklist.filter((item) => item.required && !archivedKeys.has(item.key))

  return (
    <div className="view-stack">
      <SectionHeader
        eyebrow="02 · 入住存证"
        title="先暂存，再确认归档"
        description="服务端保存原件、SHA-256 和模拟拍摄时间。归档会写入哈希链，导出前重新校验全部文件。"
        action={
          <div className="header-actions">
            <Button variant="secondary" disabled={busyKey === 'export' || archived.length === 0} onClick={exportPack}>{busyKey === 'export' ? '正在校验…' : '导出存证包'}</Button>
          </div>
        }
      />

      {error && <div className="form-error">{error}</div>}
      {notice && <div className="form-success">{notice}</div>}
      {exports.length > 0 && (
        <div className="notice-banner notice-blue">
          <div className="notice-symbol">✓</div>
          <div><strong>存证包文件已就绪</strong><p>{exports.map((file) => <button key={file.id} className="text-link" onClick={() => openDownload(file.download_url)}>{file.original_name}</button>)}</p></div>
        </div>
      )}

      <section className="evidence-summary">
        <div className="evidence-stat evidence-stat-main"><span>最近归档</span><strong>{archived.length}</strong><small>{archived.at(-1)?.archived_at ? fullDate(archived.at(-1)!.archived_at!) : '尚未归档'}</small></div>
        <div className="evidence-stat"><span>已归档</span><strong>{archived.length}</strong><small>{archivedKeys.size} / {data.checklist.length} 类已覆盖</small></div>
        <div className="evidence-stat"><span>必拍缺口</span><strong>{missing.length}</strong><small>{missing.length ? missing.map((item) => item.label).join('、') : '必拍项已覆盖'}</small></div>
        <div className="evidence-stat"><span>暂存待归档</span><strong>{staged.length}</strong><small>归档后旧核算确认失效</small></div>
      </section>

      {missing.length > 0 && (
        <div className="notice-banner notice-warm">
          <div className="notice-symbol">!</div>
          <div><strong>入住存证还有 {missing.length} 项必拍缺口</strong><p>缺少：{missing.map((item) => item.label).join('、')}。可以先拍照上传，再逐项确认归档。</p></div>
        </div>
      )}

      <EvidenceAgentPanel caseId={caseId} />

      <section className="area-grid">
        {grouped.map(({ area, items }, areaIndex) => (
          <article className="area-card panel" key={area}>
            <div className="area-head"><span>{String(areaIndex + 1).padStart(2, '0')}</span><div><h2>{area}</h2><small>{items.filter((item) => archivedKeys.has(item.key)).length} / {items.length} 类已归档</small></div></div>
            <div className="checklist">
              {items.map((item) => {
                const records = data.items.filter((record) => record.checklist_key === item.key)
                const latest = records.at(-1)
                const status = latest?.status === 'archived' ? 'archived' : latest ? 'staged' : 'missing'
                return (
                  <div className={`check-item check-${status}`} key={item.key}>
                    <span className={`check-indicator ${item.required ? 'is-required' : ''}`} />
                    <div className="check-copy">
                      <div><strong>{item.label}</strong><Badge tone={status === 'archived' ? 'ok' : status === 'staged' ? 'medium' : 'neutral'}>{status === 'archived' ? '已归档' : status === 'staged' ? '已暂存' : item.required ? '必拍缺口' : '选拍缺口'}</Badge></div>
                      <p>{item.hint}</p>
                      {latest && (
                        <div className="hash-line">
                          <code title={latest.file.sha256}>{latest.file.sha256.slice(0, 20)}…</code>
                          <span>{latest.file.original_name} · {shortDate(latest.captured_at)} · 模拟时间</span>
                        </div>
                      )}
                    </div>
                    <input ref={(element) => { inputs.current[item.key] = element }} className="visually-hidden" type="file" accept="image/*,video/*" onChange={(event) => void upload(item.key, event.target.files?.[0])} />
                    <div className="button-row">
                      <Button variant="ghost" disabled={busyKey === item.key} onClick={() => inputs.current[item.key]?.click()}>{busyKey === item.key ? '上传中…' : latest ? '重新选择' : '补录文件'}</Button>
                      {latest?.status === 'staging' && <Button disabled={busyKey === latest.id} onClick={() => archive(latest.id)}>{busyKey === latest.id ? '归档中…' : '确认归档'}</Button>}
                    </div>
                  </div>
                )
              })}
            </div>
          </article>
        ))}
      </section>
    </div>
  )
}
