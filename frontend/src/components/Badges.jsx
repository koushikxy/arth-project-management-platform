import { CalendarDays } from 'lucide-react'
import { priorityOf, shortDate, statusOf } from '../utils/format'

export function StatusIcon({ status, className = 'size-3.5' }) {
  if (status === 'completed') {
    return (
      <svg viewBox="0 0 16 16" className={`shrink-0 text-done ${className}`} aria-hidden>
        <circle cx="8" cy="8" r="7" fill="currentColor" />
        <path d="m5 8.2 2 2 4-4.2" fill="none" stroke="#fff" strokeWidth="1.6" />
      </svg>
    )
  }
  if (status === 'in_progress') {
    return (
      <svg viewBox="0 0 16 16" className={`shrink-0 text-progress ${className}`} aria-hidden>
        <circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" strokeWidth="1.6" />
        <path d="M8 4a4 4 0 0 1 0 8z" fill="currentColor" />
      </svg>
    )
  }
  return (
    <svg viewBox="0 0 16 16" className={`shrink-0 text-todo ${className}`} aria-hidden>
      <circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  )
}

export function StatusBadge({ status }) {
  const s = statusOf(status)
  return (
    <span className="inline-flex items-center gap-1.5 text-sm whitespace-nowrap">
      <StatusIcon status={s.value} />
      {s.label}
    </span>
  )
}

const PRIORITY_PATHS = {
  high: 'M3 7.5 6 4.5l3 3M3 10.5l3-3 3 3',
  medium: 'M2.5 4.5h7M2.5 7.5h7',
  low: 'M3 4.5l3 3 3-3',
}

export function PriorityIcon({ priority }) {
  return (
    <svg
      viewBox="0 0 12 12"
      className="size-3 shrink-0"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      <path d={PRIORITY_PATHS[priority] ?? PRIORITY_PATHS.medium} />
    </svg>
  )
}

export function PriorityTag({ priority }) {
  const p = priorityOf(priority)
  return (
    <span
      className={`inline-flex h-5 items-center gap-1 rounded-md border border-line bg-surface px-1.5 text-xs font-medium whitespace-nowrap ${p.color}`}
    >
      <PriorityIcon priority={p.value} />
      {p.label}
      <span className="sr-only"> priority</span>
    </span>
  )
}

export function DueDate({ value, overdue }) {
  if (!value) return null
  return (
    <span
      className={`inline-flex h-5 items-center gap-1 rounded-md border px-1.5 text-xs whitespace-nowrap ${
        overdue ? 'border-red-200 bg-danger-soft font-medium text-danger' : 'border-line text-muted'
      }`}
    >
      <CalendarDays className="size-3" aria-hidden />
      {overdue ? 'Overdue · ' : <span className="sr-only">Due </span>}
      {shortDate(value)}
    </span>
  )
}
