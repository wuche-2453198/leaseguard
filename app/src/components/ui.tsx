import { useEffect, type ButtonHTMLAttributes, type PropsWithChildren, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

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
