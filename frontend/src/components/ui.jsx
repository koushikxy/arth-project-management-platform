import { ArrowLeft, Eye, EyeOff } from 'lucide-react'
import { forwardRef, useId, useState } from 'react'
import { Link } from 'react-router'
import { initials } from '../utils/format'

const variants = {
  primary: 'bg-primary text-white shadow-xs hover:bg-primary-hover',
  secondary: 'border border-line bg-surface text-ink shadow-xs hover:bg-subtle',
  ghost: 'text-muted hover:bg-subtle hover:text-ink',
  danger: 'bg-danger text-white hover:bg-red-800',
  dangerOutline: 'border border-line bg-surface text-danger shadow-xs hover:bg-danger-soft',
}

export function Button({ variant = 'primary', loading, className = '', children, ...props }) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-9 items-center justify-center gap-1.5 rounded-lg px-3 text-[13px] font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${variants[variant]} ${className}`}
      disabled={loading || props.disabled}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading && <Spinner className="size-4" />}
      {children}
    </button>
  )
}

export function Spinner({ className = 'size-5', label }) {
  return (
    <span role={label ? 'status' : undefined} className="inline-flex items-center gap-2">
      <svg className={`animate-spin ${className}`} viewBox="0 0 24 24" fill="none" aria-hidden>
        <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity=".25" strokeWidth="3" />
        <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" />
      </svg>
      {label && <span className="text-sm text-muted">{label}</span>}
    </span>
  )
}

const inputClass =
  'block w-full rounded-lg border bg-surface px-3 py-2 text-[15px] text-ink shadow-xs placeholder:text-zinc-400 focus:border-accent aria-invalid:border-danger disabled:bg-subtle'

export const Field = forwardRef(function Field(
  { label, error, hint, as = 'input', className = '', children, ...props },
  ref,
) {
  const id = useId()
  const Tag = as
  const [visible, setVisible] = useState(false)
  const isPassword = props.type === 'password'
  const describedBy = error ? `${id}-error` : hint ? `${id}-hint` : undefined
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      <div className="relative">
        <Tag
          id={id}
          ref={ref}
          className={`${inputClass} ${error ? 'border-danger' : 'border-line'} ${isPassword ? 'pr-10' : ''}`}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          {...props}
          type={isPassword && visible ? 'text' : props.type}
        >
          {children}
        </Tag>
        {isPassword && (
          <button
            type="button"
            onClick={() => setVisible((v) => !v)}
            aria-label={visible ? 'Hide password' : 'Show password'}
            aria-pressed={visible}
            className="absolute inset-y-0 right-0 grid w-10 place-items-center rounded-r-lg text-muted hover:text-ink"
          >
            {visible ? (
              <EyeOff className="size-4" aria-hidden />
            ) : (
              <Eye className="size-4" aria-hidden />
            )}
          </button>
        )}
      </div>
      {error ? (
        <p id={`${id}-error`} className="mt-1.5 text-sm text-danger">
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${id}-hint`} className="mt-1.5 text-sm text-muted">
            {hint}
          </p>
        )
      )}
    </div>
  )
})

const AVATAR_COLORS = [
  'bg-indigo-600',
  'bg-sky-700',
  'bg-emerald-700',
  'bg-amber-700',
  'bg-rose-700',
  'bg-violet-700',
  'bg-teal-700',
  'bg-fuchsia-700',
]

function avatarColor(user) {
  const key = String(user.id ?? user.email ?? user.name)
  let hash = 0
  for (const ch of key) hash = (hash * 31 + ch.charCodeAt(0)) | 0
  return AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length]
}

export function Avatar({ user, size = 'size-7' }) {
  if (!user) return null
  return (
    <span
      title={user.name}
      className={`inline-flex shrink-0 items-center justify-center rounded-full text-[10px] font-semibold text-white ${avatarColor(user)} ${size}`}
    >
      {initials(user.name)}
    </span>
  )
}

export function Skeleton({ className = '' }) {
  return <div className={`animate-pulse rounded-lg bg-zinc-200/70 ${className}`} aria-hidden />
}

export function EmptyState({ title, text, action }) {
  return (
    <div className="rounded-xl border border-dashed border-line-strong bg-surface px-6 py-12 text-center">
      <p className="font-medium">{title}</p>
      {text && <p className="mx-auto mt-1 max-w-sm text-sm text-muted">{text}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export function ErrorState({ message, onRetry }) {
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-danger-soft px-5 py-4">
      <p className="text-sm text-danger">{message}</p>
      {onRetry && (
        <Button variant="secondary" className="mt-3" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  )
}

export function PageHeader({ title, description, actions, children }) {
  return (
    <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div className="min-w-0">
        {children}
        <h1 className="text-[22px] leading-8 font-semibold tracking-tight text-balance [overflow-wrap:anywhere]">
          {title}
        </h1>
        {description && (
          <p className="mt-0.5 max-w-2xl text-muted [overflow-wrap:anywhere]">{description}</p>
        )}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap gap-2">{actions}</div>}
    </header>
  )
}

export function BackLink({ to, children }) {
  return (
    <Link
      to={to}
      className="mb-3 inline-flex items-center gap-1.5 py-1 text-[13px] font-medium text-muted hover:text-ink"
    >
      <ArrowLeft className="size-3.5" aria-hidden />
      {children}
    </Link>
  )
}
