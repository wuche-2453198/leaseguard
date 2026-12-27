import { useEffect, useId, useRef, useState, type ButtonHTMLAttributes, type PropsWithChildren, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import type { ServerFile } from '../api'
import { openDownload } from '../lib/files'

export function Badge({
  tone = 'neutral',
  children,
}: PropsWithChildren<{ tone?: 'neutral' | 'high' | 'medium' | 'low' | 'ok' | 'info' }>) {
  return <span className={`badge badge-${tone}`}>{children}</span>
}

export function Button({
  variant = 'primary',
  className = '',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'line-red' | 'line-green' | 'line-blue'
}) {
  return <button className={`button button-${variant} ${className}`} {...props} />
}

export function PageActions({ children }: PropsWithChildren) {
  return <div className="page-actions">{children}</div>
}

export function PageHeader({
  title,
  description,
  children,
}: {
  title: string
  description?: string
  children?: ReactNode
}) {
  return (
    <header className="page-heading">
      <div>
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {children && <div className="page-heading-actions">{children}</div>}
    </header>
  )
}

export function Modal({
  open,
  onClose,
  title,
  children,
  footer,
  className = '',
}: PropsWithChildren<{
  open: boolean
  onClose: () => void
  title: string
  footer?: ReactNode
  className?: string
}>) {
  useEffect(() => {
    if (!open) return
    const root = document.getElementById('root')
    const previousInert = root?.inert ?? false
    const previousOverflow = document.body.style.overflow
    const previousPaddingRight = document.body.style.paddingRight
    const scrollbarWidth = window.innerWidth - document.documentElement.clientWidth
    if (root) root.inert = true
    document.body.style.overflow = 'hidden'
    if (scrollbarWidth > 0) document.body.style.paddingRight = `${scrollbarWidth}px`
    return () => {
      if (root) root.inert = previousInert
      document.body.style.overflow = previousOverflow
      document.body.style.paddingRight = previousPaddingRight
    }
  }, [open])

  if (!open) return null
  const content = (
    <div
      className="modal-backdrop"
      role="presentation"
      onMouseDown={onClose}
    >
      <section
        className={`modal ${className}`}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-button" aria-label="关闭" onClick={onClose}>
            ×
          </button>
        </div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-footer">{footer}</div>}
      </section>
    </div>
  )
  return createPortal(content, document.body)
}

export function ConfirmCheck({
  checked,
  onChange,
  children,
  disabled = false,
}: PropsWithChildren<{
  checked: boolean
  onChange: (checked: boolean) => void
  disabled?: boolean
}>) {
  return (
    <label className={`confirm-check ${disabled ? 'is-disabled' : ''}`}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span className="checkbox-mark" aria-hidden="true" />
      <span>{children}</span>
    </label>
  )
}

export function EmptyNote({ children }: PropsWithChildren) {
  return <div className="empty-note">{children}</div>
}

export function InfoStrip({
  label,
  value,
  tone = 'neutral',
}: {
  label: string
  value: string
  tone?: 'neutral' | 'warn' | 'ok' | 'blue'
}) {
  return (
    <div className={`info-strip info-${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  )
}

const AN_SEAL_GLYPH = 'M58.176 37.408Q63.272000000000006 37.408 65.932 38.864000000000004Q68.592 40.32 68.592 42.784Q68.592 44.632 67.24799999999999 45.668Q65.904 46.704 63.552 46.704Q62.263999999999996 46.704 61.424 45.808Q60.584 44.912 60.584 43.512Q60.584 39.76 57.56 38.472Q56.832 38.136 56.832 37.772000000000006Q56.832 37.408 58.176 37.408ZM47.928 47.096H78.84Q80.408 43.792 81.416 43.792Q81.976 43.792 83.712 44.968Q85.44800000000001 46.144 86.932 47.376Q88.416 48.608 89.06 49.364Q89.70400000000001 50.12 89.70400000000001 50.792Q89.70400000000001 51.464 89.144 51.8Q88.584 52.135999999999996 87.184 51.912Q85.78399999999999 51.688 84.44 51.688Q83.096 51.688 81.864 52.276Q80.632 52.864000000000004 79.26 54.32Q77.888 55.775999999999996 77.72 55.775999999999996Q77.55199999999999 55.775999999999996 77.55199999999999 55.552Q77.55199999999999 55.328 77.77600000000001 54.6Q78.56 52.36 79.12 48.944H48.432Q48.6 49.728 48.6 50.512Q48.6 53.2 47.032 54.656000000000006Q45.464 56.112 43.448 56.112Q41.432 56.112 40.480000000000004 55.104Q39.528 54.096000000000004 39.528 52.751999999999995Q39.528 51.128 41.488 50.120000000000005Q43.448 49.112 44.232 48.16Q45.016 47.208 45.016 46.172Q45.016 45.136 44.903999999999996 44.492000000000004Q44.792 43.848 44.792 43.568Q44.792 43.288 44.96 43.288Q45.296 43.288 46.304 44.436Q47.312 45.584 47.928 47.096ZM53.08 64.288H40.984Q39.584 64.288 38.856 64.624L37.904 62.16Q39.024 62.44 40.480000000000004 62.44H53.976Q57.448 54.936 59.184 49.448Q62.04 50.232 64.224 51.1Q66.408 51.968 66.968 52.332Q67.528 52.696 67.528 53.088Q67.528 53.480000000000004 66.60400000000001 53.704Q65.68 53.928 65.12 55.048L60.976 62.44H78.616Q79.68 60.760000000000005 80.632 59.444Q81.584 58.128 81.864 57.82Q82.144 57.512 82.536 57.512Q83.376 57.512 86.736 60.144Q90.096 62.775999999999996 90.096 63.532Q90.096 64.288 88.52799999999999 64.288H79.176Q78.392 65.352 77.49600000000001 65.8Q74.64 72.24 72.12 75.208Q78.56 77.672 81.27600000000001 80.136Q83.992 82.6 83.992 84.952Q83.992 86.296 82.9 87.444Q81.80799999999999 88.592 80.632 88.592Q78.84 88.592 76.32 85.736Q73.072 81.984 67.92 79.24Q64.168 82.152 59.29600000000001 84.25200000000001Q54.424 86.352 48.544 87.47200000000001Q42.664 88.592 40.256 88.592Q39.528 88.592 39.528 88.28399999999999Q39.528 87.976 40.647999999999996 87.64Q56.328 83.272 62.879999999999995 77.0Q56.552 74.536 48.096000000000004 73.416Q51.568 67.368 53.08 64.288ZM69.88 64.288H59.912L55.6 71.624Q60.808 72.016 66.072 73.304Q68.75999999999999 69.608 69.88 64.288Z'

export function BrandMark({ size = 38, className = '' }: { size?: number; className?: string }) {
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, '')
  const bg = `lg-bg-${uid}`
  return (
    <svg
      className={`brand-logo ${className}`}
      width={size}
      height={size}
      viewBox="0 0 128 128"
      role="img"
      aria-label="租安 LeaseGuard 标志"
    >
      <defs>
        <linearGradient id={bg} x1="8" y1="4" x2="120" y2="124" gradientUnits="userSpaceOnUse">
          <stop stopColor="#fffdf7" />
          <stop offset="0.58" stopColor="#f7eedc" />
          <stop offset="1" stopColor="#ecdfc5" />
        </linearGradient>
      </defs>
      <rect width="128" height="128" rx="30" fill={`url(#${bg})`} />
      <rect x="1.5" y="1.5" width="125" height="125" rx="28.5" fill="none" stroke="#b5382e" strokeOpacity="0.14" strokeWidth="2" />
      <circle cx="64" cy="64" r="43" fill="none" stroke="#b5382e" strokeWidth="4.6" />
      <circle cx="64" cy="64" r="37" fill="none" stroke="#b5382e" strokeWidth="1.5" strokeOpacity="0.6" />
      <path d={AN_SEAL_GLYPH} fill="#b5382e" />
      <circle cx="64" cy="105" r="2.1" fill="#d9a441" />
    </svg>
  )
}

export function Checkbox({
  checked,
  onChange,
  disabled = false,
  ariaLabel,
  className = '',
  children,
}: PropsWithChildren<{
  checked: boolean
  onChange: (checked: boolean) => void
  disabled?: boolean
  ariaLabel?: string
  className?: string
}>) {
  return (
    <label className={`ui-check ${disabled ? 'is-disabled' : ''} ${className}`}>
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        aria-label={ariaLabel}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span className="ui-check-box" aria-hidden="true" />
      {children && <span className="ui-check-label">{children}</span>}
    </label>
  )
}

export function Notice({
  tone = 'success',
  message,
  onClose,
  autoDismissMs = 0,
  className = '',
}: {
  tone?: 'success' | 'error'
  message: string | null | undefined
  onClose?: () => void
  autoDismissMs?: number
  className?: string
}) {
  const [paused, setPaused] = useState(false)
  const remainingRef = useRef(autoDismissMs)
  const closeRef = useRef(onClose)
  closeRef.current = onClose
  useEffect(() => {
    remainingRef.current = autoDismissMs
    // A toast that was closed while hovered/focused never receives mouseleave
    // or blur; reset the pause flag whenever a new message arrives.
    setPaused(false)
  }, [message, autoDismissMs])
  useEffect(() => {
    if (!message || !autoDismissMs || paused) return
    const started = Date.now()
    const timer = window.setTimeout(() => closeRef.current?.(), remainingRef.current)
    return () => {
      window.clearTimeout(timer)
      remainingRef.current = Math.max(0, remainingRef.current - (Date.now() - started))
    }
  }, [paused, autoDismissMs, message])
  if (!message) return null
  return (
    <div
      className={`${tone === 'error' ? 'form-error' : 'form-success'} notice-toast ${className}`}
      role={tone === 'error' ? 'alert' : 'status'}
      aria-live={tone === 'error' ? 'assertive' : 'polite'}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <span className="notice-toast-icon" aria-hidden="true">{tone === 'error' ? '!' : '✓'}</span>
      <span className="notice-toast-message">{message}</span>
      {onClose && <button type="button" className="notice-toast-close" aria-label="关闭提示" onClick={onClose}>×</button>}
    </div>
  )
}

export function DownloadLink({
  file,
  label,
  className = 'text-link',
}: {
  file: ServerFile
  label?: string
  className?: string
}) {
  const fallbackExpiry = useRef(Date.now() + (file.expires_in || 600) * 1000)
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(timer)
  }, [])
  const expiresAt = file.expires_at ?? fallbackExpiry.current
  const remaining = Math.max(0, Math.floor((expiresAt - now) / 1000))
  if (remaining <= 0) return <span className="download-expired">链接已过期，请重新生成</span>
  const minutes = Math.floor(remaining / 60)
  const seconds = String(remaining % 60).padStart(2, '0')
  return (
    <button
      type="button"
      className={className}
      onClick={() => openDownload(file.download_url)}
      title={`下载链接有效期剩余 ${minutes}:${seconds}`}
    >
      {label ?? `下载 ${file.original_name}`}
      <span className="download-countdown">剩余 {minutes}:{seconds}</span>
    </button>
  )
}
