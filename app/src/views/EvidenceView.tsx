import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ApiError, type EvidenceResponse, type ServerFile } from '../api'
import { Badge, Button, Checkbox, DownloadLink, Modal, Notice, PageHeader } from '../components/ui'
import { formatBytes, fullDate, openDownload, shortDate } from '../lib/files'
import { EvidenceAgentPanel } from './EvidenceAgentPanel'

function inlinePreviewUrl(url: string) {
  return `${url}${url.includes('?') ? '&' : '?'}inline=1`
}

export function EvidenceView({ caseId }: { caseId: string }) {
  const [data, setData] = useState<EvidenceResponse | null>(null)
  const [busyKey, setBusyKey] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [exports, setExports] = useState<ServerFile[]>([])
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set())
  const [deleteIds, setDeleteIds] = useState<string[]>([])
  const [preview, setPreview] = useState<{ url: string; alt: string; mediaType: string } | null>(null)
  const [agentOpen, setAgentOpen] = useState(false)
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

  const toggleSelected = (evidenceId: string, checked: boolean) => {
    setSelectedIds((previous) => {
      const next = new Set(previous)
      if (checked) next.add(evidenceId)
      else next.delete(evidenceId)
      return next
    })
  }

  const selectMany = (evidenceIds: string[], checked: boolean) => {
    setSelectedIds((previous) => {
      const next = new Set(previous)
      setExports([])
      for (const evidenceId of evidenceIds) {
        if (checked) next.add(evidenceId)
        else next.delete(evidenceId)
      }
      return next
    })
  }

  const upload = async (checklistKey: string, files: File[]) => {
    if (files.length === 0) return
    setBusyKey(`upload:${checklistKey}`)
    setError('')
    setNotice('')
    try {
      for (const file of files) {
        const stored = await api.uploadFile(caseId, 'evidence', file)
        await api.addEvidence(caseId, {
          file_id: stored.id,
          checklist_key: checklistKey,
          captured_at: new Date().toISOString(),
        })
      }
      await load()
      setNotice(
        files.length === 1
          ? `${files[0].name} 已暂存，核对后点击归档。`
          : `${files.length} 张照片已暂存，核对后点击归档。`,
      )
    } catch (reason) {
      await load()
      setError(reason instanceof ApiError ? reason.message : '文件上传失败')
    } finally {
      setBusyKey(null)
      const input = inputs.current[checklistKey]
      if (input) input.value = ''
    }
  }

  const archiveAll = async (checklistKey: string, area: string, evidenceIds: string[]) => {
    if (evidenceIds.length === 0) return
    setBusyKey(`archive:${checklistKey}`)
    setError('')
    setNotice('')
    try {
      for (const evidenceId of evidenceIds) {
        await api.archiveEvidence(evidenceId)
      }
      for (let attempt = 0; attempt < 30; attempt += 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 1000))
        const latest = await api.listEvidence(caseId)
        setData(latest)
        if (
          evidenceIds.every(
            (evidenceId) => latest.items.find((item) => item.id === evidenceId)?.status === 'archived',
          )
        ) {
          selectMany(evidenceIds, false)
          setNotice(
            evidenceIds.length === 1
              ? `${area}照片已归档并写入哈希链。如已有核算或争议材料，请按新证据重新生成并确认。`
              : `${area}的 ${evidenceIds.length} 张照片已全部归档。如已有核算或争议材料，请按新证据重新生成并确认。`,
          )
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

  const deleteSelected = async () => {
    if (deleteIds.length === 0) return
    const ids = [...deleteIds]
    setBusyKey('delete')
    setError('')
    setNotice('')
    try {
      const result = await api.deleteEvidence(caseId, ids)
      setExports([])
      await load()
      selectMany(ids, false)
      setDeleteIds([])
      setNotice(
        result.invalidated
          ? `已删除 ${ids.length} 张照片，相关押金核算与争议材料已失效，需要重新生成并确认。`
          : `已删除 ${ids.length} 张照片。`,
      )
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : '删除照片失败')
    } finally {
      setBusyKey(null)
    }
  }

  const exportPack = async () => {
    setBusyKey('export')
    setError('')
    try {
      const result = await api.exportEvidence(caseId)
      const expiresAt = Date.now() + (result.files[0]?.expires_in || 600) * 1000
      setExports(result.files.map((file) => ({ ...file, expires_at: expiresAt })))
      setNotice('存证包已生成：含原件的 ZIP、清单 PDF、JSON 与 SHA-256 清单。')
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
      <PageHeader title="入住存证" description="按区域上传入住照片，归档后写入 SHA-256 哈希链，可作为押金核算与争议材料的证据。">
        <Button
          variant="ghost"
          aria-expanded={agentOpen}
          onClick={() => setAgentOpen(open => !open)}
        >
          {agentOpen ? '收起补证建议' : '智能补证建议'}
        </Button>
        <Button variant="secondary" disabled={busyKey === 'export' || archived.length === 0} onClick={exportPack}>
          {busyKey === 'export' ? '正在校验…' : '导出存证包（含原件）'}
        </Button>
      </PageHeader>

      <Notice tone="error" message={error} onClose={() => setError('')} />
      <Notice message={notice} onClose={() => setNotice('')} autoDismissMs={6000} />
      {exports.length > 0 && (
        <div className="notice-banner notice-blue">
          <div className="notice-symbol">✓</div>
          <div>
            <strong>存证包文件已就绪（含原件 ZIP）</strong>
            <p>
              {exports.map((file) => (
                <DownloadLink
                  key={file.id}
                  file={file}
                  label={`${file.original_name}（${formatBytes(file.size_bytes)}）`}
                />
              ))}
            </p>
          </div>
        </div>
      )}

      <section className="evidence-summary">
        <div className="evidence-stat evidence-stat-main">
          <span>已归档</span>
          <strong>{archived.length}</strong>
          <small>{archivedKeys.size} / {data.checklist.length} 类已覆盖{archived.at(-1)?.archived_at ? ` · 最近 ${fullDate(archived.at(-1)!.archived_at!)} · 已归档照片` : ''}</small>
        </div>
        <div className="evidence-stat">
          <span>必拍缺口</span>
          <strong>{missing.length}</strong>
          <small>{missing.length ? '还有必拍项待补齐，详见下方提示' : '必拍项已覆盖'}</small>
        </div>
        <div className="evidence-stat">
          <span>暂存待归档</span>
          <strong>{staged.length}</strong>
          <small>核对后点击归档</small>
        </div>
      </section>

      {missing.length > 0 && (
        <div className="notice-banner notice-warm">
          <div className="notice-symbol">!</div>
          <div>
            <strong>入住存证还有 {missing.length} 项必拍缺口</strong>
            <p>缺少：{missing.map((item) => item.label).join('、')}。可以先拍照上传，再归档。</p>
          </div>
        </div>
      )}

      {agentOpen && (
        <EvidenceAgentPanel caseId={caseId} onFilesChanged={() => {
          setExports([])
          void load()
        }} />
      )}

      <section className="area-list" aria-label="六类归档清单">
        {grouped.map(({ area, items }, areaIndex) => {
          const primaryItem = items[0]
          if (!primaryItem) return null
          const areaKeys = new Set(items.map((item) => item.key))
          const areaRecords = data.items.filter((record) => areaKeys.has(record.checklist_key))
          const areaMedia = areaRecords
            .filter(
              (record) =>
                record.file.media_type.startsWith('image/') || record.file.media_type.startsWith('video/'),
            )
            .sort((left, right) => new Date(right.captured_at).getTime() - new Date(left.captured_at).getTime())
          const stagedIds = areaRecords.filter((record) => record.status === 'staging').map((record) => record.id)
          const selectedInArea = areaMedia.filter((record) => selectedIds.has(record.id)).map((record) => record.id)
          const allSelected = areaMedia.length > 0 && selectedInArea.length === areaMedia.length
          const hasArchived = areaRecords.some((record) => record.status === 'archived')
          const statusLabel = stagedIds.length ? '待归档' : hasArchived ? '已归档' : primaryItem.required ? '必拍缺口' : '选拍缺口'
          const statusTone = stagedIds.length ? 'medium' : hasArchived ? 'ok' : 'neutral'
          const uploadBusy = busyKey === `upload:${primaryItem.key}`
          const archiveBusy = busyKey === `archive:${primaryItem.key}`

          return (
            <article className="area-block panel" key={area}>
              <div className="area-head">
                <div className="area-title">
                  <span>{String(areaIndex + 1).padStart(2, '0')}</span>
                  <div>
                    <h2>{area}</h2>
                    <small>{items.map((item) => item.label).join(' / ')}</small>
                  </div>
                  <Badge tone={statusTone}>{statusLabel}</Badge>
                </div>
                <div className="area-actions">
                  {areaMedia.length > 0 && (
                    <Checkbox
                      className="area-select-all"
                      checked={allSelected}
                      onChange={(checked) => selectMany(areaMedia.map((record) => record.id), checked)}
                    >
                      全选
                    </Checkbox>
                  )}
                  <input
                    ref={(element) => {
                      inputs.current[primaryItem.key] = element
                    }}
                    className="visually-hidden"
                    type="file"
                    accept="image/*,video/*"
                    multiple
                    onChange={(event) => {
                      const files = Array.from(event.target.files ?? [])
                      if (files.length > 0) void upload(primaryItem.key, files)
                    }}
                  />
                  <Button
                    variant="secondary"
                    disabled={uploadBusy}
                    onClick={() => inputs.current[primaryItem.key]?.click()}
                  >
                    {uploadBusy ? '上传中…' : areaMedia.length ? '继续上传' : '上传照片'}
                  </Button>
                  <Button
                    disabled={archiveBusy || busyKey === 'delete' || stagedIds.length === 0}
                    onClick={() => void archiveAll(primaryItem.key, area, stagedIds)}
                  >
                    {archiveBusy ? '归档中…' : '归档'}
                  </Button>
                  <Button
                    variant="danger"
                    disabled={busyKey === 'delete' || selectedInArea.length === 0}
                    onClick={() => setDeleteIds(selectedInArea)}
                  >
                    删除所选{selectedInArea.length ? ` (${selectedInArea.length})` : ''}
                  </Button>
                </div>
              </div>

              <div className="area-body">
                {areaMedia.length > 0 ? (
                  <div className="evidence-photo-grid">
                    {areaMedia.map((record) => {
                      const selected = selectedIds.has(record.id)
                      const isVideo = record.file.media_type.startsWith('video/')
                      const previewItem = {
                        url: inlinePreviewUrl(record.file.download_url),
                        alt: `${area}存证照片`,
                        mediaType: record.file.media_type,
                      }
                      return (
                        <figure
                          className={`evidence-photo-card ${selected ? 'is-selected' : ''}`}
                          key={record.id}
                        >
                          <div className="evidence-photo-select">
                            <Checkbox
                              checked={selected}
                              onChange={(checked) => toggleSelected(record.id, checked)}
                            >
                              选择
                            </Checkbox>
                          </div>
                          <button
                            type="button"
                            className="evidence-photo-open"
                            aria-label={`放大查看${record.file.original_name}`}
                            onClick={() => setPreview(previewItem)}
                          >
                            {isVideo ? (
                              <video src={previewItem.url} muted playsInline preload="metadata" />
                            ) : (
                              <img src={previewItem.url} alt={previewItem.alt} loading="lazy" />
                            )}
                          </button>
                          <div className="evidence-photo-meta">
                            <Badge tone={record.status === 'archived' ? 'ok' : 'medium'}>
                              {record.status === 'archived' ? '已归档' : '已暂存'}
                            </Badge>
                            <small title={record.file.original_name}>
                              {record.file.original_name} · {shortDate(record.captured_at)}
                            </small>
                          </div>
                        </figure>
                      )
                    })}
                  </div>
                ) : (
                  <p className="area-photo-empty">这一栏还没有提交照片。</p>
                )}
              </div>
            </article>
          )
        })}
      </section>

      <Modal
        open={deleteIds.length > 0}
        onClose={() => {
          if (busyKey !== 'delete') setDeleteIds([])
        }}
        title="确认删除照片"
        footer={
          <>
            <Button variant="ghost" disabled={busyKey === 'delete'} onClick={() => setDeleteIds([])}>
              取消
            </Button>
            <Button variant="danger" disabled={busyKey === 'delete'} onClick={() => void deleteSelected()}>
              {busyKey === 'delete' ? '正在删除…' : '确认删除'}
            </Button>
          </>
        }
      >
        <div className="confirmation-summary">
          <strong>将删除 {deleteIds.length} 张照片</strong>
          <span>删除后无法恢复。若所选包含已归档照片，相关押金核算与争议材料会失效，需要重新生成并确认。</span>
        </div>
      </Modal>

      <Modal
        open={preview !== null}
        onClose={() => setPreview(null)}
        title="查看照片"
        className="evidence-preview-modal"
      >
        {preview &&
          (preview.mediaType.startsWith('video/') ? (
            <video className="evidence-preview-media" src={preview.url} controls autoPlay playsInline />
          ) : (
            <img className="evidence-preview-media" src={preview.url} alt={preview.alt} />
          ))}
      </Modal>
    </div>
  )
}
