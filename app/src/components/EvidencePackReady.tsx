import { useEffect, useId, useRef, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Download,
  FileArchive,
  FileJson,
  FileText,
  Hash,
  RefreshCw,
  ShieldCheck,
  type LucideIcon,
} from 'lucide-react'
import type { ServerFile } from '../api'
import { formatBytes, openDownload } from '../lib/files'
import '../evidence-pack.css'

type PackFileKind = 'zip' | 'pdf' | 'json' | 'txt' | 'other'

interface PackFile {
  file: ServerFile
  kind: PackFileKind
  chip: string
  friendly: string
  icon: LucideIcon
}

function extensionOf(file: ServerFile): string {
  const name = (file.original_name || '').trim().toLowerCase()
  const dot = name.lastIndexOf('.')
  if (dot > 0 && dot < name.length - 1) return name.slice(dot + 1)
  const mediaType = (file.media_type || '').toLowerCase()
  if (mediaType === 'application/zip' || mediaType === 'application/x-zip-compressed') return 'zip'
  if (mediaType === 'application/pdf') return 'pdf'
  if (mediaType === 'application/json') return 'json'
  if (mediaType.startsWith('text/')) return 'txt'
  return ''
}

function describePackFile(file: ServerFile): PackFile {
  const extension = extensionOf(file)
  const lowerName = (file.original_name || '').toLowerCase()
  if (extension === 'zip') {
    return { file, kind: 'zip', chip: 'ZIP', friendly: '存证包（含原件 ZIP）', icon: FileArchive }
  }
  if (extension === 'pdf') {
    return { file, kind: 'pdf', chip: 'PDF', friendly: '存证清单 PDF', icon: FileText }
  }
  if (extension === 'json') {
    return { file, kind: 'json', chip: 'JSON', friendly: '存证清单 JSON', icon: FileJson }
  }
  if (extension === 'txt') {
    const isHashList = lowerName.includes('sha') || lowerName.includes('hash') || lowerName.includes('校验')
    return {
      file,
      kind: 'txt',
      chip: 'TXT',
      friendly: isHashList ? 'SHA-256 校验清单' : '存证说明文本',
      icon: isHashList ? Hash : FileText,
    }
  }
  return {
    file,
    kind: 'other',
    chip: extension ? extension.toUpperCase().slice(0, 4) : 'FILE',
    friendly: file.original_name || '随附文件',
    icon: FileText,
  }
}

function formatCountdown(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds))
  const minutes = Math.floor(safe / 60)
  const seconds = safe % 60
  return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
}

function sumBytes(files: PackFile[]): number {
  return files.reduce(
    (total, item) => total + (Number.isFinite(item.file.size_bytes) ? item.file.size_bytes : 0),
    0,
  )
}

export interface EvidencePackReadyProps {
  files: ServerFile[]
  onRegenerate?: () => void
  regenerating?: boolean
}

/**
 * 「存证包已就绪」交付回执卡。
 * 主文件（含原件 ZIP）单独突出，其余 PDF / JSON / TXT 以带类型 chip 的清单行呈现；
 * 全部文件共用 files[0] 的过期时间，卡片头部只显示一次倒计时。
 */
export function EvidencePackReady({
  files,
  onRegenerate,
  regenerating = false,
}: EvidencePackReadyProps) {
  const titleId = useId()
  const expiredId = useId()
  const mountedAt = useRef(Date.now())
  const fallbackExpiry = useRef<{ key: string; expiresAt: number } | null>(null)
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  // 过期时间优先取 files[0].expires_at；缺失时用 expires_in 兜底，并在首个文件更换时重置。
  const expirySource = files[0]
  if (expirySource && expirySource.expires_at == null) {
    const fallbackKey = expirySource.id || expirySource.download_url
    if (fallbackExpiry.current?.key !== fallbackKey) {
      fallbackExpiry.current = {
        key: fallbackKey,
        expiresAt: Date.now() + (expirySource.expires_in || 600) * 1000,
      }
    }
  }
  const expiresAt = expirySource?.expires_at ?? fallbackExpiry.current?.expiresAt ?? now
  const remainingMs = Math.max(0, expiresAt - now)
  const expired = Boolean(expirySource) && remainingMs <= 0
  const totalWindow =
    expirySource?.expires_in && expirySource.expires_in > 0
      ? expirySource.expires_in * 1000
      : Math.max(1, expiresAt - mountedAt.current)
  // 重新导出后立即刷新计时基准，并把秒数钳制在有效期窗口内，避免刚生成时闪出 10:01。
  useEffect(() => {
    if (expirySource) setNow(Date.now())
  }, [expiresAt, expirySource])
  const remainingSeconds = Math.min(
    Math.max(0, Math.round(totalWindow / 1000)),
    Math.max(0, Math.ceil(remainingMs / 1000)),
  )
  const remainingPercent = expired
    ? 0
    : Math.min(100, Math.max(0, (remainingMs / totalWindow) * 100))
  const timerTone = expired ? 'is-expired' : remainingSeconds <= 60 ? 'is-warning' : ''

  if (!expirySource) return null

  const packFiles = files.map(describePackFile)
  const primaryIndex = Math.max(
    0,
    packFiles.findIndex((item) => item.kind === 'zip'),
  )
  const primary = packFiles[primaryIndex]
  if (!primary) return null
  const supporting = packFiles.filter((_, index) => index !== primaryIndex)
  const primaryTitle = primary.kind === 'zip' ? '存证包（含原件 ZIP）' : primary.friendly
  const primaryAction = primary.kind === 'zip' ? '下载 ZIP' : `下载 ${primary.chip}`
  const PrimaryIcon = primary.icon
  const totalBytes = sumBytes(packFiles)
  const supportingBytes = sumBytes(supporting)
  const lede =
    primary.kind === 'zip'
      ? supporting.length > 0
        ? `含原件 ZIP 与 ${supporting.length} 个随附文件，请及时下载保存。`
        : '含原件 ZIP，请及时下载保存。'
      : `${files.length} 个文件已生成，请及时下载保存。`

  return (
    <section
      className={`pack-ready${expired ? ' is-expired' : ''}`}
      role="status"
      aria-live="polite"
      aria-labelledby={titleId}
    >
      <header className="pack-ready-head">
        <div className="pack-ready-heading">
          <span className="pack-ready-seal" aria-hidden="true">
            <CheckCircle2 size={26} strokeWidth={2.2} />
          </span>
          <div className="pack-ready-heading-text">
            <p className="pack-ready-eyebrow">存证包 · 交付清单</p>
            <h2 className="pack-ready-title" id={titleId}>
              存证包已就绪
            </h2>
            <p className="pack-ready-lede">{lede}</p>
          </div>
        </div>
        <div className="pack-ready-status">
          {/* 计时器每秒刷新，role="timer" + aria-live="off" 避免读屏器逐秒播报；过期时由下方 alert 播报一次。 */}
          <span className={`pack-ready-timer ${timerTone}`} role="timer" aria-live="off">
            <Clock3 size={15} strokeWidth={2.2} aria-hidden="true" />
            {expired ? (
              <span>链接已过期</span>
            ) : (
              <>
                <span>下载链接有效</span>
                <strong>{formatCountdown(remainingSeconds)}</strong>
              </>
            )}
          </span>
          <span className="pack-ready-meta">
            {files.length} 个文件 · 共 {formatBytes(totalBytes)}
          </span>
        </div>
      </header>

      <div
        className={`pack-ready-validity${expired ? ' is-expired' : remainingSeconds <= 60 ? ' is-warning' : ''}`}
        aria-hidden="true"
      >
        <span style={{ width: `${remainingPercent}%` }} />
      </div>

      <div className="pack-ready-body">
        {expired && (
          <div className="pack-ready-expired" id={expiredId} role="alert">
            <AlertTriangle size={17} strokeWidth={2.2} aria-hidden="true" />
            <span className="pack-ready-expired-text">下载链接已过期，请重新生成存证包</span>
            {onRegenerate && (
              <button
                type="button"
                className="pack-ready-regenerate"
                disabled={regenerating}
                onClick={onRegenerate}
              >
                <RefreshCw
                  size={14}
                  strokeWidth={2.2}
                  aria-hidden="true"
                  className={regenerating ? 'pack-ready-spin' : undefined}
                />
                {regenerating ? '正在重新生成…' : '重新生成存证包'}
              </button>
            )}
          </div>
        )}

        <div className="pack-ready-main">
          <div className="pack-ready-main-lead">
            <span className="pack-ready-main-icon" aria-hidden="true">
              <PrimaryIcon size={26} strokeWidth={1.9} />
            </span>
            <div className="pack-ready-main-info">
              <div className="pack-ready-main-tags">
                <span className="pack-ready-badge-main">主文件</span>
                <span className="pack-ready-chip pack-ready-chip-on-dark">{primary.chip}</span>
              </div>
              <h3 className="pack-ready-main-title">{primaryTitle}</h3>
              <p className="pack-ready-main-name" title={primary.file.original_name}>
                {primary.file.original_name}
              </p>
              <p className="pack-ready-main-meta">
                <span>{formatBytes(primary.file.size_bytes)}</span>
                <span aria-hidden="true">·</span>
                <span>{primary.kind === 'zip' ? '含全部已归档原件' : '建议优先下载'}</span>
              </p>
            </div>
          </div>
          <button
            type="button"
            className="pack-ready-main-action"
            disabled={expired}
            aria-label={`${primaryAction}：${primary.file.original_name}`}
            aria-describedby={expired ? expiredId : undefined}
            onClick={() => openDownload(primary.file.download_url)}
          >
            <Download size={17} strokeWidth={2.3} aria-hidden="true" />
            <span>{primaryAction}</span>
          </button>
        </div>

        {supporting.length > 0 && (
          <div className="pack-ready-extras">
            <div className="pack-ready-extras-head">
              <h3 className="pack-ready-extras-title">
                随附文件
                <span className="pack-ready-extras-count">{supporting.length} 项</span>
              </h3>
              <span className="pack-ready-extras-total">共 {formatBytes(supportingBytes)}</span>
            </div>
            <ul className="pack-ready-list">
              {supporting.map((item) => {
                const ItemIcon = item.icon
                return (
                  <li className="pack-ready-row" key={item.file.id}>
                    <span className="pack-ready-chip">
                      <ItemIcon size={13} strokeWidth={2.3} aria-hidden="true" />
                      {item.chip}
                    </span>
                    <div className="pack-ready-row-main">
                      <strong className="pack-ready-row-title">{item.friendly}</strong>
                      <span className="pack-ready-row-file" title={item.file.original_name}>
                        {item.file.original_name}
                      </span>
                    </div>
                    <span className="pack-ready-row-size">{formatBytes(item.file.size_bytes)}</span>
                    <button
                      type="button"
                      className="pack-ready-row-action"
                      disabled={expired}
                      aria-label={`下载${item.friendly}：${item.file.original_name}`}
                      aria-describedby={expired ? expiredId : undefined}
                      onClick={() => openDownload(item.file.download_url)}
                    >
                      <Download size={15} strokeWidth={2.3} aria-hidden="true" />
                      <span>下载 {item.chip}</span>
                    </button>
                  </li>
                )
              })}
            </ul>
          </div>
        )}

        <footer className="pack-ready-foot">
          <ShieldCheck size={15} strokeWidth={2.1} aria-hidden="true" />
          <span>全部文件共用同一有效期；下载链接为临时链接，请及时保存到本地。</span>
        </footer>
      </div>
    </section>
  )
}
