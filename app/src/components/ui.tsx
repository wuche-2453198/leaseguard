import type { ButtonHTMLAttributes, PropsWithChildren, ReactNode } from 'react'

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

export function SectionHeader({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string
  title: string
  description?: string
  action?: ReactNode
}) {
  return (
    <header className="section-header">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action && <div className="section-action">{action}</div>}
    </header>
  )
}

export function Modal({
  open,
  onClose,
  title,
  children,
  footer,
}: PropsWithChildren<{
  open: boolean
  onClose: () => void
  title: string
  footer?: ReactNode
}>) {
  if (!open) return null
  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section
        className="modal"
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
